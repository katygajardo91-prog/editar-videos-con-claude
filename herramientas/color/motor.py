"""Motor de color, luz y retoque natural.

Módulos (cada uno se puede apagar en el perfil):
  A  normalización técnica: HDR (HLG/PQ, BT.2020) -> luz lineal BT.709 en float32 con zscale; tone mapping propio con hombro
     suave. SDR BT.709 -> lineal con BT.1886. Nada de estilo.
  B  corrección primaria adaptativa: balance (von Kries), exposición, negros, contraste, vibrance. Se decide UNA vez por clip.
  C  colorización selectiva: piel a su ventana de croma/tono, el resto protegido.
  D  luz facial localizada: relleno suave solo si la cara lo necesita.
  E  retoque: separación de frecuencias con filtro guiado, ojeras (luz + crominancia local), manchas de color.
  F  temporal: cara suavizada en el tiempo, máscaras estables, fundido si se pierde la cara. Sin auto-exposición por cuadro.

Toda la imagen se trabaja en float32; solo se cuantiza a 16 bits al salir hacia ffmpeg, y ffmpeg convierte a YUV BT.709
con la matriz correcta y etiqueta el archivo (bt709/bt709/bt709, rango limitado).
"""
import json, os, subprocess, sys
import numpy as np, cv2
from oklab import lin_a_oklab, oklab_a_lin, LUMA, enc_gamma, dec_gamma

AQUI = os.path.dirname(os.path.abspath(__file__))
HERR = os.path.dirname(AQUI)
sys.path.insert(0, HERR)
from comun import FFMPEG, FFPROBE
MODELOS = os.path.join(HERR, 'modelos')
W, H, FPS = 1080, 1920, 30


# ============================================================== A · normalización técnica
def sondear(ruta):
    out = subprocess.check_output([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-show_format', ruta]).decode()
    d = {}
    for l in out.splitlines():
        if '=' in l:
            k, v = l.split('=', 1); d.setdefault(k, v)
    hdr = d.get('color_transfer') in ('arib-std-b67', 'smpte2084')
    rot = abs(int(float(d.get('rotation', d.get('TAG:rotate', 0)) or 0))) % 180 == 90
    w, h = int(d['width']), int(d['height'])
    if rot: w, h = h, w
    return dict(hdr=hdr, transfer=d.get('color_transfer', 'unknown'), primaries=d.get('color_primaries', 'unknown'),
                matriz=d.get('color_space', 'unknown'), rango=d.get('color_range', 'tv'), pix_fmt=d.get('pix_fmt'),
                ancho=w, alto=h, duracion=float(d.get('duration', 0)), dolby_vision='dv_profile' in d,
                fps=d.get('r_frame_rate'))

def _filtro_decod(info):
    """Cadena ffmpeg que entrega RGB LINEAL BT.709 float (planar gbrpf32le), W x H (1080x1920), 30 fps, orientación aplicada.
    W y H se leen al llamar: el modo «solo color» (editor/preparar_solo.py) los cambia para conservar la proporción del video."""
    w, h = info['ancho'], info['alto']
    crop = ''
    if abs(w / h - W / H) > .01:                         # recorta al centro a la proporción de salida (9:16) si hace falta
        cw = min(w, int(h * W / H)) // 2 * 2; ch = min(h, int(w * H / W)) // 2 * 2
        crop = f'crop={cw}:{ch},'
    if info['hdr']:
        tin = info['transfer']
        return (f'fps={FPS},{crop}zscale=w={W}:h={H}:filter=lanczos:tin={tin}:pin=bt2020:min=bt2020nc:rin=tv:t=linear:npl=203,'
                f'format=gbrpf32le,zscale=p=bt709')
    m = info['matriz'] if info['matriz'] in ('bt709', 'bt470bg', 'smpte170m') else 'bt709'
    rin = 'full' if info['rango'] == 'pc' or (info['pix_fmt'] or '').startswith('yuvj') else 'tv'
    return f'fps={FPS},{crop}zscale=w={W}:h={H}:filter=lanczos:min={m}:rin={rin}:m=bt709,format=gbrpf32le'

def decodificar(ruta, info, desde=None, hasta=None, n=None):
    """Generador de cuadros RGB float32 (H, W, 3). HDR: luz lineal (1.0 = 203 nits). SDR: señal 0-1 (se linealiza aparte)."""
    rango = (['-ss', f'{desde:.3f}'] if desde else []) + (['-to', f'{hasta:.3f}'] if hasta else [])
    cmd = [FFMPEG, '-v', 'error', *rango, '-i', ruta, '-vf', _filtro_decod(info)]
    if n: cmd += ['-frames:v', str(n)]
    cmd += ['-f', 'rawvideo', '-pix_fmt', 'gbrpf32le', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    tam = W * H * 3 * 4
    try:
        while True:
            buf = p.stdout.read(tam)
            if len(buf) < tam: break
            g, b, r = np.frombuffer(buf, np.float32).reshape(3, H, W)
            x = np.dstack([r, g, b])
            yield x if info['hdr'] else dec_gamma(x)          # SDR: BT.1886 (gamma 2.4) -> luz de pantalla
    finally:
        p.stdout.close(); p.wait()

def cuadro(ruta, info, t):
    return next(decodificar(ruta, info, desde=max(t, 0), n=1))

def gamut_suave(x):
    """Colores fuera de BT.709 tras la conversión desde BT.2020: se desaturan hacia su luminancia lo justo (sin recortes duros)."""
    Y = (x @ LUMA)[..., None]
    m = x.min(-1, keepdims=True)
    k = np.where(m < 0, Y / np.maximum(Y - m, 1e-6), 1.0)
    return Y + (x - Y) * np.clip(k, 0, 1)

def hombro(v, k=.70):
    t = np.maximum(v - k, 0)
    return np.where(v < k, v, k + (1 - k) * (1 - np.exp(-t / (1 - k))))

def tonemap(x, k=.70, desat=.35):
    """Luz lineal de escena -> luz de pantalla SDR (0-1). Hombro por luminancia (conserva el tono) mezclado con un poco de
    hombro por canal en las luces más altas (desaturación natural de los brillos, como una buena cámara)."""
    x = gamut_suave(np.maximum(x, -1))
    Y = (x @ LUMA)[..., None]
    Yt = hombro(Y, k)
    xl = x * np.where(Y > 1e-6, Yt / np.maximum(Y, 1e-6), 1)
    xc = hombro(np.maximum(x, 0), k)
    w = np.clip((Y - k) / (1.2 - k), 0, 1) * desat
    return np.clip(xl * (1 - w) + xc * w, 0, 1)


# ============================================================== detección (cara, landmarks, persona)
_DET = None; _SEG = None
def detectar_cara(bgr8):
    """YuNet sobre media resolución. Devuelve dict con caja y 5 puntos (ojos, nariz, comisuras) en coords de 1080x1920."""
    global _DET
    h, w = bgr8.shape[:2]; s = .5
    peq = cv2.resize(bgr8, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    if _DET is None:
        _DET = cv2.FaceDetectorYN.create(os.path.join(MODELOS, 'face_detection_yunet_2026may.onnx'), '', (peq.shape[1], peq.shape[0]), 0.75)
    _DET.setInputSize((peq.shape[1], peq.shape[0]))
    _, f = _DET.detect(peq)
    if f is None: return None
    f = max(f, key=lambda r: r[2] * r[3]) / s
    return dict(caja=f[:4].astype(np.float32), pts=f[4:14].reshape(5, 2).astype(np.float32), conf=float(f[14] * s))

def persona(bgr8):
    global _SEG
    if _SEG is None: _SEG = cv2.dnn.readNet(os.path.join(MODELOS, 'human_segmentation_pphumanseg_2023mar.onnx'))
    blob = cv2.dnn.blobFromImage(cv2.resize(bgr8, (192, 192)), 1 / 127.5, (192, 192), (127.5, 127.5, 127.5), swapRB=True)
    _SEG.setInput(blob); p = _SEG.forward()[0]
    e = np.exp(p - p.max(0)); prob = (e[1] / e.sum(0)).astype(np.float32)
    return cv2.GaussianBlur(np.clip(cv2.resize(prob, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1), (0, 0), 5)

def a_bgr8(disp):
    return (enc_gamma(disp)[..., ::-1] * 255 + .5).astype(np.uint8)


# ============================================================== geometría de la cara (máscaras suaves)
def _elipse(shape, c, ax, ang=0.0, pluma=1.0):
    """Elipse suave: 1 dentro, cae a 0 con un borde gaussiano de ancho 'pluma' (en unidades del semieje)."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ca, sa = np.cos(ang), np.sin(ang)
    dx, dy = xx - c[0], yy - c[1]
    u = (dx * ca + dy * sa) / ax[0]; v = (-dx * sa + dy * ca) / ax[1]
    r = np.sqrt(u * u + v * v)
    return np.clip(np.exp(-np.maximum(r - 1, 0) ** 2 / (2 * (pluma * .5) ** 2)), 0, 1).astype(np.float32)

def geometria(cara):
    p = cara['pts']; ojo_d, ojo_i, nariz, boca_d, boca_i = p
    d = float(np.linalg.norm(ojo_i - ojo_d)); ang = float(np.arctan2(ojo_i[1] - ojo_d[1], ojo_i[0] - ojo_d[0]))
    abajo = np.array([-np.sin(ang), np.cos(ang)], np.float32)            # dirección "hacia la barbilla"
    ojos_c = (ojo_d + ojo_i) / 2; boca_c = (boca_d + boca_i) / 2
    return dict(d=d, ang=ang, abajo=abajo, ojos=(ojo_d, ojo_i), nariz=nariz, boca=(boca_d, boca_i), boca_c=boca_c,
                centro=(ojos_c + boca_c) / 2 + abajo * .05 * d, boca_w=float(np.linalg.norm(boca_i - boca_d)))

def roi(g, margen=1.9):
    c = g['centro']; r = g['d'] * margen
    x0, y0 = int(max(c[0] - r, 0)), int(max(c[1] - r * 1.25, 0)); x1, y1 = int(min(c[0] + r, W)), int(min(c[1] + r * 1.2, H))
    return slice(y0, y1), slice(x0, x1), (x0, y0)

def mascaras(g, shape, off):
    """Máscaras en el recorte de la cara: óvalo, protección (ojos, cejas, labios, fosas nasales), ojeras, mejillas."""
    o = np.array(off, np.float32); d, ang, ab = g['d'], g['ang'], g['abajo']
    E = lambda c, a, b, pl=1.0: _elipse(shape, c - o, (a, b), ang, pl)
    ovalo = E(g['centro'], 1.02 * d, 1.42 * d, .6)
    prot = np.zeros(shape, np.float32); ojeras = np.zeros(shape, np.float32)
    for ojo in g['ojos']:
        ojo_m = E(ojo, .32 * d, .17 * d, .5)
        prot = np.maximum(prot, ojo_m)
        prot = np.maximum(prot, E(ojo - ab * .34 * d, .40 * d, .12 * d, .5))          # ceja
        cr = E(ojo + ab * .27 * d, .25 * d, .10 * d, .6) * (1 - ojo_m)                 # media luna bajo el ojo
        ojeras = np.maximum(ojeras, cr)
    puente = E((g['ojos'][0] + g['ojos'][1]) / 2 + ab * .22 * d, .13 * d, .30 * d, .5)
    ojeras = ojeras * (1 - puente)
    prot = np.maximum(prot, E(g['boca_c'] + ab * .03 * d, .56 * g['boca_w'] + .04 * d, .20 * d, .5))   # labios
    prot = np.maximum(prot, .6 * E(g['nariz'] + ab * .10 * d, .26 * d, .09 * d, .6))                   # fosas nasales
    mej = [ojo + ab * .62 * d for ojo in g['ojos']]
    return dict(ovalo=ovalo, prot=np.clip(prot, 0, 1), ojeras=cv2.GaussianBlur(ojeras, (0, 0), .04 * d), mejillas=mej)


# ============================================================== B · corrección primaria (decisiones por clip)
def medir_neutros(lab, piel_o_persona):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    m = (C < .035) & (L > .45) & (L < .96) & (piel_o_persona < .3)
    if m.sum() < 3000: return None
    return float(np.median(a[m])), float(np.median(b[m])), int(m.sum())

def ganancias_balance(lab_neutro_ab, L_ref, frac, maxc, caja=((-.004, .006), (-.002, .010))):
    """Ganancias RGB (von Kries aprox.) que llevan el gris medido hasta el borde de la caja de neutros aceptada
    (un blanco crema o una luz apenas cálida son naturales: solo se corrige el exceso), con tope de corrección."""
    a, b = lab_neutro_ab
    da = float(np.clip(a, *caja[0]) - a); db = float(np.clip(b, *caja[1]) - b)
    n = np.hypot(da, db)
    if n > maxc: da, db = da * maxc / n, db * maxc / n
    da, db = da * frac, db * frac
    src = oklab_a_lin(np.array([L_ref, a, b], np.float32)); dst = oklab_a_lin(np.array([L_ref, a + da, b + db], np.float32))
    g = dst / np.maximum(src, 1e-6)
    return (g / (g @ LUMA)).astype(np.float32)          # conserva la luminancia


def curva_tonal(L, negro_baja, contraste, pivote):
    """Curva en L de Oklab: baja el punto negro con pie suave y aplica un S suave alrededor del pivote (cara/escena)."""
    if negro_baja > 0:
        L = np.where(L < .35, L - negro_baja * (1 - L / .35) ** 2, L)
    if contraste:
        t = L - pivote
        L = L + contraste * t * np.clip(1 - np.abs(t) / .55, 0, 1) ** 1.5
    return np.clip(L, 0, 1)

def vibrance(lab, v, proteger):
    if not v: return lab
    a, b = lab[..., 1], lab[..., 2]; C = np.hypot(a, b)
    k = 1 + v * np.clip(1 - C / .16, 0, 1) * (1 - proteger)
    lab[..., 1] = a * k; lab[..., 2] = b * k
    return lab


# ============================================================== C · piel
class ModeloPiel:
    """Color de la piel de ESTE clip (mediana y dispersión en Oklab de las mejillas de varios cuadros; se fija en el plan)."""
    def __init__(self, mu, sd):
        self.mu = np.array(mu, np.float32)
        self.inv = np.diag(1 / np.array(sd, np.float32) ** 2).astype(np.float32)

    def mascara(self, lab):
        dd = lab - self.mu
        dd[..., 0] *= .35                                   # la luz cambia sobre la cara: L pesa poco
        md = np.sqrt((dd * dd) @ np.diag(self.inv))
        return np.clip((3.2 - md) / 1.4, 0, 1).astype(np.float32)

def muestra_mejillas(lab, g):
    out = []
    for c in (ojo + g['abajo'] * .62 * g['d'] for ojo in g['ojos']):
        r = int(max(.10 * g['d'], 3)); x, y = int(c[0]), int(c[1])
        p = lab[max(y - r, 0):y + r, max(x - r, 0):x + r].reshape(-1, 3)
        if len(p): out.append(p)
    return np.concatenate(out, 0) if out else np.zeros((0, 3), np.float32)

def ajustar_piel(lab, m, croma_k, giro):
    if croma_k == 1 and not giro: return lab
    a, b = lab[..., 1], lab[..., 2]
    gr = np.radians(giro) * m; ca, sa = np.cos(gr), np.sin(gr)
    k = 1 + (croma_k - 1) * m
    lab[..., 1] = (a * ca - b * sa) * k; lab[..., 2] = (a * sa + b * ca) * k
    return lab


# ============================================================== E · retoque
def retoque(lab_r, piel, prot, ojeras, ovalo, d, fuerza, f_ojeras, f_manchas, ref_mejilla):
    """Separación de frecuencias en L (y crominancia): quita la banda media (granitos, arrugas finas, textura irregular)
    y conserva la textura fina (poros). Ojeras: luz y color locales hacia la mejilla. Todo dentro de la piel, fuera de ojos/cejas/labios."""
    L = lab_r[..., 0].copy()
    zona = piel * ovalo * (1 - prot)
    if fuerza > 0:
        fino = cv2.GaussianBlur(L, (0, 0), max(.9, d * .006))               # se conserva L - fino (poros)
        r = max(int(d * .045), 4)
        base = cv2.ximgproc.guidedFilter(L, L, r, 4e-4)                       # base que respeta bordes (contornos, nariz)
        medio = fino - base
        lab_r[..., 0] = L - fuerza * medio * zona
        if f_manchas > 0:
            for k in (1, 2):
                c = lab_r[..., k]
                cf = cv2.GaussianBlur(c, (0, 0), max(1.2, d * .01)); cb = cv2.GaussianBlur(c, (0, 0), d * .06)
                lab_r[..., k] = c - f_manchas * (cf - cb) * zona
    if f_ojeras > 0 and ref_mejilla is not None:
        Lb = cv2.GaussianBlur(lab_r[..., 0], (0, 0), d * .05)
        dif = np.clip(ref_mejilla[0] - .015 - Lb, 0, .05)                      # cuánto más oscura que la mejilla
        mo = ojeras * piel
        lab_r[..., 0] += f_ojeras * dif * mo
        for k in (1, 2):
            cb = cv2.GaussianBlur(lab_r[..., k], (0, 0), d * .05)
            lab_r[..., k] += f_ojeras * .5 * (ref_mejilla[k] - cb) * mo        # quita lo violáceo/marrón, sin pintar
    return lab_r


# ============================================================== F · seguimiento temporal
class Seguidor:
    def __init__(self, alfa=.45, retencion=8, fundido=10):
        self.alfa, self.ret, self.fund = alfa, retencion, fundido
        self.pts = None; self.perdidos = 0; self.peso = 0.0; self.pers = None

    def __call__(self, det):
        if det is not None and (self.pts is None or np.abs(det['pts'] - self.pts).max() < 260):
            self.pts = det['pts'] if self.pts is None else self.pts + (det['pts'] - self.pts) * self.alfa
            self.perdidos = 0; self.peso = min(1.0, self.peso + 1 / 4)
        else:
            self.perdidos += 1
            if self.perdidos > self.ret: self.peso = max(0.0, self.peso - 1 / self.fund)
            if det is not None and self.perdidos > self.ret: self.pts = det['pts']
        return (dict(pts=self.pts), self.peso) if self.pts is not None and self.peso > 0 else (None, 0.0)

    def persona(self, p):
        self.pers = p if self.pers is None else self.pers * .4 + p * .6
        return self.pers


# ============================================================== motor completo
class Motor:
    def __init__(self, perfil, plan, modulos=None):
        self.P = perfil; self.plan = plan
        m = perfil['modulos']
        self.on = {k: m[k]['activo'] if 'activo' in m[k] else True for k in m}
        if modulos is not None:
            for k in self.on:
                if k[0] not in modulos and k != 'F_temporal': self.on[k] = False
        t = m['F_temporal']
        self.seg = Seguidor(t['suavizado_cara'], t['retencion_cuadros'], t['fundido_cuadros'])
        self.piel = ModeloPiel(plan['piel_mu'], plan['piel_sd']) if plan.get('piel_mu') else None
        self.ref_mej = None

    def base(self, x):
        """A (+ balance y exposición de B, que se aplican en luz lineal antes del hombro)."""
        A = self.P['modulos']['A_normalizacion']; pl = self.plan
        if pl['hdr']:
            g = np.array(pl['balance'] if self.on['B_primaria'] else [1, 1, 1], np.float32)
            e = pl['expo_A'] * (pl['expo_B'] if self.on['B_primaria'] else 1.0)
            return tonemap(x * g * e, A['hombro_luces'], A['desat_luces'])
        if self.on['B_primaria']:
            x = x * np.array(pl['balance'], np.float32) * pl['expo_B']
        return tonemap(x, .80, A['desat_luces']) if self.on['B_primaria'] else np.clip(x, 0, 1)

    def __call__(self, x):
        pl = self.plan; E = self.P['modulos']['E_retoque']; D = self.P['modulos']['D_luz_cara']
        disp = self.base(x)
        lab = lin_a_oklab(disp)
        locales = self.on['C_selectiva'] or self.on['D_luz_cara'] or self.on['E_retoque'] or self.on['B_primaria']
        bgr8 = a_bgr8(disp) if locales else None
        det = detectar_cara(bgr8) if locales else None
        cara, peso = self.seg(det)
        pers = self.seg.persona(persona(bgr8)) if locales else None
        piel_full = None
        if self.piel is not None and pers is not None:
            piel_full = self.piel.mascara(lab) * np.clip(pers * 1.4, 0, 1)
        if self.on['B_primaria']:
            lab[..., 0] = curva_tonal(lab[..., 0], pl['negro_baja'], pl['contraste'], pl['pivote'])
            lab = vibrance(lab, pl['vibrance'], piel_full if piel_full is not None else 0)
        if self.on['C_selectiva'] and piel_full is not None:
            lab = ajustar_piel(lab, piel_full, pl['piel_croma_k'], pl['piel_giro'])
        if cara is not None and peso > 0 and (self.on['D_luz_cara'] or self.on['E_retoque']):
            g = geometria(cara); ys, xs, off = roi(g)
            r = lab[ys, xs].copy(); sh = r.shape[:2]
            M = mascaras(g, sh, off)
            pr = piel_full[ys, xs] if piel_full is not None else np.ones(sh, np.float32)
            pe = pers[ys, xs]
            mej = muestra_mejillas(lab, g)
            if len(mej):
                ref = np.median(mej, 0); self.ref_mej = ref if self.ref_mej is None else self.ref_mej + (ref - self.ref_mej) * .3
            if self.on['D_luz_cara'] and (pl['luz_cara'] > 0 or pl['relleno'] > 0):
                mk = cv2.GaussianBlur(M['ovalo'] * pe, (0, 0), g['d'] * .25) * peso * D['intensidad']
                Lr = r[..., 0]; Lb = cv2.GaussianBlur(Lr, (0, 0), g['d'] * .12)
                ref_L = self.ref_mej[0] if self.ref_mej is not None else float(np.median(Lb))
                r[..., 0] = Lr + mk * (pl['luz_cara'] * np.clip((1 - Lr) / .35, 0, 1) + pl['relleno'] * np.clip(ref_L - .03 - Lb, 0, .15))
            if self.on['D_luz_cara']:
                # brillos de piel (frente, pómulos): se comprimen hacia el tono de la piel sin quitar el volumen
                zb = cv2.GaussianBlur(M['ovalo'] * pr, (0, 0), g['d'] * .03) * peso
                Lr = r[..., 0]; ex = np.clip(Lr - D['brillo_umbral'], 0, None)
                r[..., 0] = Lr - D['brillo'] * ex * zb
            if self.on['E_retoque']:
                r = retoque(r, pr, M['prot'], M['ojeras'], M['ovalo'], g['d'], E['intensidad'] * peso,
                            E['ojeras'] * peso, E['manchas_color'] * peso, self.ref_mej)
            lab[ys, xs] = r
        out = np.clip(oklab_a_lin(lab), 0, 1)
        return out


# ============================================================== análisis del clip -> plan (B, C, D decididos una vez)
def _stats(disp, pers=None, cara=None):
    lab = lin_a_oklab(disp); L = lab[..., 0]; C = np.hypot(lab[..., 1], lab[..., 2])
    r = dict(negro=float(np.percentile(L, 1)), blanco=float(np.percentile(L, 99)), contraste=float(L.std()),
             escenaC75=float(np.percentile(C, 75)), escenaC99=float(np.percentile(C, 99)))
    if cara is not None:
        g = geometria(cara); mej = muestra_mejillas(lab, g)
        ys, xs, off = roi(g, 1.0)
        if len(mej):
            r['cara_L'] = float(np.median(mej[:, 0])); r['piel_C'] = float(np.median(np.hypot(mej[:, 1], mej[:, 2])))
            r['piel_h'] = float(np.degrees(np.arctan2(np.median(mej[:, 2]), np.median(mej[:, 1]))))
            lr = lab[ys, xs]; Cr = np.hypot(lr[..., 1], lr[..., 2]); hr = np.degrees(np.arctan2(lr[..., 2], lr[..., 1]))
            ov = mascaras(g, lr.shape[:2], off)
            pielr = (ov['ovalo'] > .9) & (ov['prot'] < .1) & (Cr > .03) & (hr > 15) & (hr < 75)
            if pielr.sum() > 500: r['cara_p10'] = float(np.percentile(lr[..., 0][pielr], 10))
            lados = []
            for ojo in g['ojos']:
                c = ojo + g['abajo'] * .62 * g['d']; rr = int(max(.10 * g['d'], 3)); x, y = int(c[0]), int(c[1])
                lados.append(float(np.median(lab[max(y - rr, 0):y + rr, max(x - rr, 0):x + rr, 0])))
            r['mejillas_dif'] = abs(lados[0] - lados[1]); r['mej_ilum'] = max(lados); r['mej_sombra'] = min(lados)
            if pers is not None:
                bg = pers < .2
                if bg.sum() > 5000: r['fondo_L'] = float(np.median(L[bg])); r['cara_sobre_fondo'] = r['cara_L'] - r['fondo_L']
    return r, lab

def planificar(ruta, perfil, n=9, verbose=True):
    info = sondear(ruta); O = perfil['objetivos']; S = perfil['limites_seguridad']; A = perfil['modulos']['A_normalizacion']
    tiempos = list(np.linspace(info['duracion'] * .05, info['duracion'] * .95, n))
    xs = [cuadro(ruta, info, t) for t in tiempos]
    plan = dict(archivo=os.path.basename(ruta), hdr=info['hdr'], fuente=info, tiempos=[round(t, 2) for t in tiempos],
                balance=[1, 1, 1], expo_A=1.0, expo_B=1.0, negro_baja=0.0, contraste=0.0, pivote=.6, vibrance=0.0,
                piel_croma_k=1.0, piel_giro=0.0, luz_cara=0.0, relleno=0.0, decisiones=[])
    dec = plan['decisiones']
    # --- A: exposición técnica del tone mapping (escena, no cara): el 99,5 % de la luz cae en el hombro
    if info['hdr']:
        p995 = float(np.median([np.percentile(x @ LUMA, 99.5) for x in xs]))
        plan['expo_A'] = round(float(np.clip(1.15 / max(p995, 1e-3), .08, 2.0)), 4)
        dec.append(f'A: HDR {info["transfer"]}/BT.2020 -> SDR BT.709 en luz lineal; exposición técnica {plan["expo_A"]} (p99.5 de la escena al hombro)')
    else:
        dec.append('A: ya es SDR BT.709: sin tone mapping, solo linealizar')
    tm = lambda x, g=np.ones(3, np.float32), e=1.0: (tonemap(x * g * e * plan['expo_A'], A['hombro_luces'], A['desat_luces'])
                                                    if info['hdr'] else np.clip(x * g * e, 0, 1))
    base = [tm(x) for x in xs]
    caras = [detectar_cara(a_bgr8(b)) for b in base]; pers = [persona(a_bgr8(b)) for b in base]
    st = [_stats(b, p, c)[0] for b, p, c in zip(base, pers, caras)]
    med = lambda k, ss=None: float(np.median([s[k] for s in (ss or st) if k in s])) if any(k in s for s in (ss or st)) else None
    plan['medido_base'] = {k: round(med(k), 4) for k in st[0] if med(k) is not None}
    # --- B1 balance de blancos (por clip)
    neu = [medir_neutros(lin_a_oklab(b), p) for b, p in zip(base, pers)]; neu = [n for n in neu if n]
    if neu:
        a_, b_ = float(np.median([n[0] for n in neu])), float(np.median([n[1] for n in neu]))
        dom = np.hypot(a_, b_)
        plan['neutro_medido_ab'] = [round(a_, 4), round(b_, 4)]
        caja = (tuple(O['neutros_ab']['caja_a']), tuple(O['neutros_ab']['caja_b']))
        if not (caja[0][0] <= a_ <= caja[0][1] and caja[1][0] <= b_ <= caja[1][1]):
            g = ganancias_balance((a_, b_), .75, S['balance_fraccion'], S['balance_max_correccion_ab'], caja)
            plan['balance'] = [round(float(v), 4) for v in g]
            tipo = 'cálida/amarilla' if b_ > 0 else 'fría/azul'
            dec.append(f'B: dominante {tipo} en blancos/grises (a={a_:+.3f}, b={b_:+.3f}); se corrige solo el exceso sobre la caja natural (von Kries)')
        else:
            dec.append(f'B: blancos dentro de lo natural (a={a_:+.3f}, b={b_:+.3f}): sin balance')
    gb = np.array(plan['balance'], np.float32)
    # --- B2 exposición: la MEJILLA ILUMINADA a su ventana (el lado en sombra lo resuelve D, no la exposición global)
    base = [tm(x, gb) for x in xs]
    st = [_stats(b, p, c)[0] for b, p, c in zip(base, pers, caras)]
    cl = med('mej_ilum')
    if cl is not None:
        lo, hi = O['mejilla_iluminada_L']['ventana']; obj = None
        if cl < lo: obj = lo + .01
        elif cl > hi: obj = hi - .01
        if obj is not None:
            e = 1.0; cl0 = cl
            for _ in range(6):                                  # L de Oklab ~ raíz cúbica de Y
                e *= float(np.clip((obj / cl) ** 3, .8, 1.25)); e = float(np.clip(e, *S['exposicion_factor']))
                st = [_stats(tm(x, gb, e), p, c)[0] for x, p, c in zip(xs, pers, caras)]; cl = med('mej_ilum')
                if abs(cl - obj) < .006: break
            plan['expo_B'] = round(e, 4)
            dec.append(f'B: mejilla iluminada L {cl0:.3f} (fuera de {lo}-{hi}); exposición x{e:.2f} -> {cl:.3f}')
        else:
            dec.append(f'B: mejilla iluminada L {cl:.3f}, dentro de {lo}-{hi}: exposición sin cambios')
    base = [tm(x, gb, plan['expo_B']) for x in xs]
    st = [_stats(b, p, c)[0] for b, p, c in zip(base, pers, caras)]
    # --- B3 negros, contraste, vibrance
    ng = med('negro')
    if ng > O['negro_L_p1']['ventana'][1]:
        plan['negro_baja'] = round(min(ng - .05, S['negro_bajar_max']), 4); dec.append(f'B: negros lavados (L p1 {ng:.3f}): punto negro -{plan["negro_baja"]:.3f}')
    ct = med('contraste'); lo, hi = O['contraste_L_std']['ventana']; lo, hi = lo - .02, hi + .03      # solo desvíos claros
    if ct < lo: plan['contraste'] = round(min((lo + .02 - ct) * 4, S['contraste_max']), 3)
    elif ct > hi: plan['contraste'] = round(max((hi - .01 - ct) * 4, -S['contraste_max']), 3)
    plan['pivote'] = round(med('cara_L') or .6, 3)
    if plan['contraste']: dec.append(f'B: contraste (desv. L {ct:.3f}) {plan["contraste"]:+.2f} alrededor de la cara')
    sc = med('escenaC75'); lo, hi = O['escena_C_p75']['ventana']
    if sc < lo: plan['vibrance'] = round(min((O['escena_C_p75']['ventana'][0] + .006) / sc - 1, S['vibrance_max']), 3)
    elif med('escenaC99') > O['escena_C_p99_max']:                # solo si algo se ve fluorescente (la ropa/escena con color NO se desatura)
        plan['vibrance'] = round(max(O['escena_C_p99_max'] / med('escenaC99') - 1, -.15), 3)
    if plan['vibrance']: dec.append(f'B: color de la escena (C p75 {sc:.3f}) vibrance {plan["vibrance"]:+.2f}, piel protegida')
    # --- C piel: modelo de color + ventana de croma/tono
    mus = []
    for b, c in zip(base, caras):
        if c is not None:
            lab = lin_a_oklab(b); mus.append(muestra_mejillas(lab, geometria(c)))
    if mus:
        s = np.concatenate(mus, 0); plan['piel_mu'] = np.median(s, 0).round(4).tolist(); plan['piel_sd'] = np.maximum(s.std(0), [.03, .006, .006]).round(4).tolist()
        pc, ph = med('piel_C'), med('piel_h')
        lo, hi = O['piel_C']['ventana']
        if pc < lo: plan['piel_croma_k'] = round(min((lo + .004) / pc, S['piel_croma_factor'][1]), 3)       # mínima intervención:
        elif pc > hi: plan['piel_croma_k'] = round(max((hi - .003) / pc, S['piel_croma_factor'][0]), 3)     # solo hasta el borde
        lo, hi = O['piel_h']['ventana']
        if ph > hi: plan['piel_giro'] = round(-min(ph - (hi - 2), S['piel_giro_max_grados']), 2)       # solo lo que sobra + margen
        elif ph < lo: plan['piel_giro'] = round(min((lo + 2) - ph, S['piel_giro_max_grados']), 2)
        dec.append(f'C: piel C {pc:.3f} / tono {ph:.1f}° -> croma x{plan["piel_croma_k"]}, giro {plan["piel_giro"]:+.1f}° (solo piel)')
        # --- D luz de cara: solo si la cara queda baja respecto del fondo o con sombras fuertes
        cf = med('cara_sobre_fondo'); p10 = med('cara_p10'); cl = med('cara_L')
        if cf is not None and cf < O['cara_sobre_fondo_L']['ventana'][0]:
            plan['luz_cara'] = round(min(O['cara_sobre_fondo_L']['ventana'][0] + .02 - cf, S['luz_cara_max_L']), 3)
            dec.append(f'D: la cara se confunde con el fondo (+{cf:.3f}): luz suave local +{plan["luz_cara"]:.3f}')
        ms, mi = med('mej_sombra'), med('mej_ilum')
        objs = O['mejilla_sombra_L']['minimo']
        if ms is not None and mi - ms > .12 and ms < objs:       # luz lateral marcada: se levanta el lado en sombra
            hueco = max((mi + ms) / 2 - .03 - ms, .02)
            plan['relleno'] = round(float(np.clip(min(objs - ms, S['luz_cara_max_L'] + .02) / hueco, 0, .8)), 2)
            dec.append(f'D: luz lateral (mejilla en sombra {ms:.3f} vs iluminada {mi:.3f}): relleno local {plan["relleno"]} (objetivo sombra ~{objs})')
        if not plan['luz_cara'] and not plan['relleno']: dec.append('D: la cara ya está bien iluminada: sin luz local')
    plan['medido_plan'] = {k: round(med(k), 4) for k in st[0] if med(k) is not None}
    if verbose:
        for d_ in dec: print('  ' + d_)
    return plan


# ============================================================== salida
def codificador(salida, audio_de=None, desde=None, hasta=None, crf=14):
    """ffmpeg que recibe RGB 16 bits (señal BT.709) y escribe H.264 yuv420p BT.709 de rango limitado, bien etiquetado."""
    rango = (['-ss', f'{desde:.3f}'] if desde else []) + (['-to', f'{hasta:.3f}'] if hasta else [])
    aud = [*rango, '-i', audio_de, '-map', '0:v', '-map', '1:a?', '-c:a', 'aac', '-b:a', '192k', '-shortest'] if audio_de else ['-an']
    cmd = [FFMPEG, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *aud,
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', salida]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)

def a_rgb48(disp):
    return (enc_gamma(disp) * 65535 + .5).astype('<u2').tobytes()

def leer_mp4(ruta, t):
    """Lee un cuadro del MP4 exportado con la matriz BT.709 explícita (como lo vería un reproductor correcto)."""
    raw = subprocess.check_output([FFMPEG, '-v', 'error', '-ss', f'{t:.3f}', '-i', ruta, '-frames:v', '1',
                                   '-vf', 'scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb48le',
                                   '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'])
    return np.frombuffer(raw, '<u2').reshape(H, W, 3).astype(np.float32) / 65535
