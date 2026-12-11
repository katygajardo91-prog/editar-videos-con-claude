"""
Matemática de los ajustes del editor (la MISMA que el shader WebGL de editor.js, para que lo exportado
se vea igual que la vista previa). Si cambias una fórmula aquí, cámbiala igual en editor.js (y al revés).

Ajustes (enteros, como en CapCut):
  brillo, contraste, saturacion, intensidad, temperatura, tono, blancos, luces, sombras, negros   -100..100 (0 = sin cambio)
  nitidez 0..100 · vineta -100 (bordes más negros) .. 100 (bordes más blancos) · vineta_tamano, vineta_suavidad 0..100 (50)
  piel, imperfecciones, ojeras, arrugas 0..100
0 en todo = el video tal como lo dejó Claude en la primera pasada.
"""
import json
import numpy as np, cv2

AJUSTES_CERO = dict(brillo=0, contraste=0, saturacion=0, intensidad=0, temperatura=0, tono=0, blancos=0, luces=0,
                    sombras=0, negros=0, nitidez=0, vineta=0, vineta_tamano=50, vineta_suavidad=50,
                    piel=0, imperfecciones=0, ojeras=0, arrugas=0)
RETOQUE = ('piel', 'imperfecciones', 'ojeras', 'arrugas')
LUMA = np.array([.2126, .7152, .0722], np.float32)

def cargar(ruta):
    a = dict(AJUSTES_CERO)
    try:
        with open(ruta, encoding='utf-8') as f: a.update({k: v for k, v in json.load(f).get('ajustes', {}).items() if k in a})
    except FileNotFoundError: pass
    return a

def es_neutro(a):
    return all(a[k] == AJUSTES_CERO[k] for k in AJUSTES_CERO)

# ---------------------------------------------------------------- color: sRGB -> Lab (D65), igual que en el shader
def srgb_a_lab(rgb):
    c = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    X = (c[..., 0] * .4124 + c[..., 1] * .3576 + c[..., 2] * .1805) / .95047
    Y = (c[..., 0] * .2126 + c[..., 1] * .7152 + c[..., 2] * .0722)
    Z = (c[..., 0] * .0193 + c[..., 1] * .1192 + c[..., 2] * .9505) / 1.08883
    f = lambda t: np.where(t > .008856, np.cbrt(t), 7.787 * t + 16 / 116)
    fx, fy, fz = f(X), f(Y), f(Z)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1).astype(np.float32)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def luma(x): return x @ LUMA

# ---------------------------------------------------------------- muestras (taps): idénticas al shader
def _desplazar(img, dx, dy):
    """Pixel en (x+dx, y+dy) con borde repetido (CLAMP_TO_EDGE del shader)."""
    h, w = img.shape[:2]
    ys = np.clip(np.arange(h) + dy, 0, h - 1); xs = np.clip(np.arange(w) + dx, 0, w - 1)
    return img[ys][:, xs]

def anillo(radio, n=8, fase=0.0):
    return [(int(np.floor(radio * np.cos(2 * np.pi * k / n + fase) + .5)), int(np.floor(radio * np.sin(2 * np.pi * k / n + fase) + .5))) for k in range(n)]

# ---------------------------------------------------------------- cara en el tiempo
def cara_en(cara, t):
    """Interpola la cara (normalizada 0..1) al tiempo t. cara = json de analizar_cara.py"""
    ms = cara.get('muestras') or []
    if not ms: return None
    ts = [m['t'] for m in ms]
    if t <= ts[0]: return ms[0]
    if t >= ts[-1]: return ms[-1]
    i = int(np.searchsorted(ts, t)); a, b = ms[i - 1], ms[i]; k = (t - a['t']) / max(b['t'] - a['t'], 1e-6)
    return {key: [va + (vb - va) * k for va, vb in zip(a[key], b[key])] for key in ('caja', 'ojos')}

# ---------------------------------------------------------------- receta completa (un cuadro)
def aplicar(img_bgr, a, cara=None, t=0.0):
    """img_bgr uint8 -> uint8 con los ajustes. cara: json de analizar_cara.py (o None)."""
    if es_neutro(a): return img_bgr
    h, w = img_bgr.shape[:2]
    c0 = img_bgr[..., ::-1].astype(np.float32) / 255          # RGB 0..1
    x = c0.copy()
    v = {k: a[k] / 100 for k in a}
    f = cara_en(cara, t) if cara else None

    M2 = np.zeros((h, w, 1), np.float32)
    if f is not None and cara.get('piel') and any(a[k] > 0 for k in RETOQUE):
        bx, by, bw, bh = f['caja']; fw, fh = bw * w, bh * h
        cx, cy = (bx + bw / 2) * w, (by + bh / 2) * h
        r1 = max(2, int(np.floor(.035 * fw + .5))); r2 = max(3, int(np.floor(.08 * fw + .5)))
        # solo se calcula en el recuadro de la cara+cuello (fuera de él la máscara es 0): mismo resultado, mucho más rápido
        x0 = int(max(0, np.floor(cx - .85 * fw * 1.15 - 2))); x1 = int(min(w, np.ceil(cx + .85 * fw * 1.15 + 2)))
        y0 = int(max(0, np.floor(cy + .15 * fh - 1.05 * fh * 1.15 - 2))); y1 = int(min(h, np.ceil(cy + .15 * fh + 1.05 * fh * 1.15 + 2)))
        if x1 > x0 and y1 > y0:
            P = cv2.copyMakeBorder(c0, r2 + 1, r2 + 1, r2 + 1, r2 + 1, cv2.BORDER_REPLICATE)
            o = r2 + 1
            tap = lambda dx, dy: P[y0 + o + dy:y1 + o + dy, x0 + o + dx:x1 + o + dx]
            c = c0[y0:y1, x0:x1]; xc = c.copy()
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            # región: cara + cuello (elipse suave)
            r = np.sqrt(((xx - cx) / (.85 * fw)) ** 2 + ((yy - (cy + .15 * fh)) / (1.05 * fh)) ** 2)
            R = 1 - smoothstep(.8, 1.15, r)
            dentro = [tap(dx, dy) for dx, dy in anillo(r1 * .5, 8, .39)]
            fuera = [tap(dx, dy) for dx, dy in anillo(r1, 8)]
            taps = dentro + fuera
            media = (c + sum(taps)) / 17
            media_in = sum(dentro) / 8
            sig2 = 2 * .06 ** 2
            pesos = [np.exp(-((t_ - c) ** 2).sum(-1, keepdims=True) / sig2) for t_ in taps]
            suave = (c + sum(p * t_ for p, t_ in zip(pesos, taps))) / (1 + sum(pesos))
            mu = np.array(cara['piel']['media'], np.float32); inv = np.array(cara['piel']['inv_cov'], np.float32)
            lab = srgb_a_lab(media) - mu
            md = np.sqrt(np.maximum(np.einsum('...i,ij,...j->...', lab, inv, lab), 0))
            M = (np.clip((3.0 - md) / 1.2, 0, 1) * R)[..., None]
            Yc = luma(c)[..., None]; Ym = luma(media)[..., None]
            if a['piel'] > 0:
                k = v['piel'] * M * .85
                xc = xc + k * (suave - xc) + k * .3 * (c - media_in)
            # piel del propio pixel (umbral más amplio): deja fuera cejas, pestañas, fosas nasales y labios
            labc = srgb_a_lab(c) - mu
            mdc = np.sqrt(np.maximum(np.einsum('...i,ij,...j->...', labc, inv, labc), 0))
            Mc = np.clip((4.0 - mdc) / 1.2, 0, 1)[..., None]
            if a['imperfecciones'] > 0:
                dd = Ym - Yc; corta = 1 - smoothstep(.06, .12, dd)          # solo manchas suaves, no rasgos oscuros
                hueco = np.clip(dd * 8, 0, 1) * corta
                xc = xc + v['imperfecciones'] * M * Mc * np.maximum(dd - .01, 0) * corta
                xc = xc + (media - xc) * v['imperfecciones'] * M * Mc * hueco * .7
            if a['arrugas'] > 0:
                media2 = sum(tap(dx, dy) for dx, dy in anillo(r2, 8, .2)) / 8
                d2 = luma(media2)[..., None] - Yc
                xc = xc + v['arrugas'] * M * Mc * np.maximum(d2, 0) * (1 - smoothstep(.08, .16, d2)) * .8
            if a['ojeras'] > 0:
                yref = float(cara['piel']['luma'])
                for ex, ey in ((f['ojos'][0], f['ojos'][1]), (f['ojos'][2], f['ojos'][3])):
                    re = np.sqrt(((xx - ex * w) / (.13 * fw)) ** 2 + ((yy - (ey * h + .13 * fh)) / (.06 * fh)) ** 2)
                    E = (1 - smoothstep(.5, 1.0, re))[..., None]
                    do = yref - Yc
                    sube = v['ojeras'] * E * np.maximum(do, 0) * (1 - smoothstep(.18, .30, do)) * .8
                    xc = xc + sube; xc[..., 0:1] += sube * .1
            x[y0:y1, x0:x1] = xc; M2[y0:y1, x0:x1] = M

    # ---- ajustes globales
    x[..., 0] += .05 * v['temperatura']; x[..., 2] -= .05 * v['temperatura']
    x[..., 1] -= .04 * v['tono']; x[..., 0] += .01 * v['tono']; x[..., 2] += .01 * v['tono']
    x = np.clip(x, 0, 1)
    if a['brillo']: x = x ** np.exp(-.55 * v['brillo'])
    x = (x - .5) * (1 + .5 * v['contraste']) + .5
    Y = luma(np.clip(x, 0, 1))[..., None]
    dY = .18 * (v['blancos'] * smoothstep(.55, 1, Y) + v['luces'] * np.exp(-((Y - .68) / .16) ** 2)
                + v['sombras'] * np.exp(-((Y - .30) / .16) ** 2)) + .12 * v['negros'] * (1 - smoothstep(0, .3, Y))
    x = x + dY
    Y = luma(x)[..., None]
    x = Y + (x - Y) * (1 + v['saturacion'])
    sat = x.max(-1, keepdims=True) - x.min(-1, keepdims=True)
    kv = 1 + v['intensidad'] * np.clip(1 - sat * 2, .2, 1) * (1 - .5 * M2)
    x = Y + (x - Y) * kv
    if a['nitidez']:
        P1 = cv2.copyMakeBorder(c0, 1, 1, 1, 1, cv2.BORDER_REPLICATE)
        b4 = (P1[1:-1, 2:] + P1[1:-1, :-2] + P1[2:, 1:-1] + P1[:-2, 1:-1]) / 4
        x = x + v['nitidez'] * (c0 - b4)
    if a['vineta']:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx + .5) / w - .5) ** 2 + ((yy + .5) / h - .5) ** 2) * 1.414
        inner = .25 + .6 * v['vineta_tamano']; outer = inner + .15 + .6 * v['vineta_suavidad']
        wv = smoothstep(inner, outer, d)[..., None]
        if v['vineta'] < 0: x = x * (1 - (-v['vineta']) * .85 * wv)
        else: x = x + (1 - x) * v['vineta'] * .8 * wv
    return (np.clip(x, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)
