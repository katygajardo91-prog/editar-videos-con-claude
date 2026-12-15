"""Formato «mitad y mitad»: recorta a la persona (sin pantalla verde) y la pone en la mitad de abajo, sobre un fondo
oscuro en degradado. La mitad de arriba queda libre para las animaciones (Reel.tsx, `plan.escenas` con zona 'arriba').

Uso (después del color, ANTES de cortar; el resultado pasa a ser la fuente, también la del editor de montaje):
  python herramientas/recortar_persona.py <video_color.mp4> <salida.mp4> [--modo auto|recorte|pared]
         [--nariz 0.71] [--escala auto] [--fondo "#1C1B23" "#08080B"] [--muestra trabajo/<nombre>/recorte.jpg]

Modos:
- recorte: si la cámara está fija (lo normal), arma una foto de la pared sola juntando cuadros de todo el video y
  separa a la persona punto por punto comparando cada cuadro con esa pared: borde nítido en dedos, pelo y mejillas,
  sin pared clara pegada. El modelo de persona del kit (PP-HumanSeg, Apache 2.0, ya instalado) solo dice dónde
  buscar. Si la cámara se mueve, usa el modelo de persona afinado con un filtro guiado (menos preciso).
  Limpia el color de la pared que queda en el borde y suaviza el parpadeo. Funciona con pared clara.
- pared (plan B): no recorta; oscurece y desenfoca la pared real alrededor de la persona (sirve siempre).
- auto (por defecto): prueba el recorte en varios cuadros y, si falla (la cara queda cortada, el borde tiembla o el
  recorte cambia mucho de tamaño), usa el plan B. Dice qué eligió y por qué.
--nariz: altura final de la nariz (fracción del alto; 0,71 = en la mitad de abajo). --escala: tamaño de la persona
  (por defecto automático: si la persona grabó lejos y su cara se ve chica, se agranda para que llene la mitad de abajo;
  nunca se achica).
--muestra: guarda una hoja con 3 momentos en los dos modos, para mostrársela a la persona antes de seguir.
Escribe también <salida>.json con lo que decidió. Los tiempos no cambian (la transcripción sirve igual). No toca el original.
"""
import argparse
import json
import os
import subprocess
import sys
import warnings

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE, HERR

W, H, FPS = 1080, 1920, 30
MODELO = os.path.join(HERR, "modelos", "human_segmentation_pphumanseg_2023mar.onnx")
YUNET = os.path.join(HERR, "modelos", "face_detection_yunet_2026may.onnx")
DEC = "scale=1080:1920:force_original_aspect_ratio=increase:in_color_matrix=bt709:in_range=tv,crop=1080:1920,fps=30,format=bgr24"


def hex_bgr(h):
    h = h.lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32) / 255


def duracion(video):
    return float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]).decode())


def leer_cuadro(video, t):
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", DEC,
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3) if len(raw) == W * H * 3 else None


# ---------------------------------------------------------------- detección
_det, _seg = None, None


def cara(bgr):
    global _det
    peq = cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    if _det is None:
        _det = cv2.FaceDetectorYN.create(YUNET, "", (W // 2, H // 2), 0.7)
    _, f = _det.detect(peq)
    if f is None:
        return None
    f = max(f, key=lambda r: r[2] * r[3]) * 2
    return {"caja": f[:4], "nariz": f[8:10]}


def _prob(cuadro_bgr):
    global _seg
    if _seg is None:
        _seg = cv2.dnn.readNet(MODELO)
    blob = cv2.dnn.blobFromImage(cv2.resize(cuadro_bgr, (192, 192), interpolation=cv2.INTER_AREA), 1 / 127.5, (192, 192),
                                 (127.5, 127.5, 127.5), swapRB=True)
    _seg.setInput(blob)
    p = _seg.forward()[0]
    if p.min() < 0 or abs(float(p.sum(0).mean()) - 1) > 0.01:      # el modelo del kit ya entrega probabilidades
        e = np.exp(p - p.max(0))
        p = e / e.sum(0)
    return p[1].astype(np.float32)


def segmentar(bgr):
    """Probabilidad de persona a 540x960. El modelo trabaja en cuadrados de 192: se pasa en dos cuadrados (arriba y
    abajo) para tener el doble de detalle que con el cuadro entero aplastado."""
    h2, w2 = H // 2, W // 2                                       # se arma directo a 540x960 (más rápido)
    a = cv2.resize(_prob(bgr[0:W]), (w2, w2), interpolation=cv2.INTER_LINEAR)
    b = cv2.resize(_prob(bgr[H - W:H]), (w2, w2), interpolation=cv2.INTER_LINEAR)
    # en la parte donde los dos cuadrados se tapan, se pasa de uno a otro de a poco (sin costura)
    y = np.arange(h2, dtype=np.float32)[:, None]
    wb = np.clip((y - (h2 - w2)) / (2 * w2 - h2), 0, 1)
    p = np.zeros((h2, w2), np.float32)
    p[0:w2] += a * (1 - wb[0:w2])
    p[h2 - w2:h2] += b * wb[h2 - w2:h2]
    return p


_YY, _XX = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
_YYF, _XXF = np.mgrid[0:H, 0:W].astype(np.float32)
_K9 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
_K13 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
_K7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
_K17 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
_K21 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))


# ---------------------------------------------------------------- pared sola (cámara fija)
def pared_sola(video, dur, n=48):
    """Arma una foto de la pared sin la persona: junta cuadros de todo el video y, en cada punto, toma la mediana de
    los cuadros donde ahí NO estaba la persona. Lo que la persona tapa siempre se rellena con la pared de al lado.
    Devuelve (pared 540x960 en 0..1, confianza 540x960 en 0..1, motivo), o (None, None, motivo) si la cámara se mueve
    o no hay datos. La confianza es baja donde la pared casi nunca se vio (detrás de un brazo que no se mueve)."""
    paso = max(dur / n, 1 / FPS)
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-i", video, "-vf", f"{DEC},fps={1 / paso:.4f}", "-f", "rawvideo",
                            "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    cuadros, mascaras = [], []
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    while len(cuadros) < n * 2:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        c = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        p = segmentar(c)
        persona = cv2.dilate((p > 0.15).astype(np.uint8), k)          # margen: nada de pelo ni borde en la pared
        cuadros.append(cv2.resize(c, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
        mascaras.append(persona == 0)
    dec.stdout.close(); dec.wait()
    if len(cuadros) < 8:
        return None, None, "muy pocos cuadros para armar la pared"
    pila = np.stack(cuadros).astype(np.float32) / 255
    vale = np.stack(mascaras)
    pared = np.zeros(pila.shape[1:], np.float32)
    for y in range(0, H // 2, 120):                                    # por franjas: poca memoria
        trozo = np.where(vale[:, y:y + 120, :, None], pila[:, y:y + 120], np.nan)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            pared[y:y + 120] = np.nan_to_num(np.nanmedian(trozo, axis=0), nan=0)
    vista = vale.any(0)
    if vista.mean() < 0.25:
        return None, None, "la persona tapa casi todo el cuadro"
    # ¿cámara fija? en la pared vista, cada cuadro debe parecerse a la mediana
    dif = [float(np.median(np.abs(pila[i] - pared).mean(2)[vale[i]])) for i in range(len(pila)) if vale[i].mean() > 0.1]
    mov = float(np.percentile(dif, 80)) if dif else 1.0
    if mov > 0.035:
        return None, None, f"la cámara se mueve (diferencia {mov:.3f})"
    hueco = (~vista).astype(np.uint8)
    p8 = (pared * 255 + 0.5).astype(np.uint8)
    p8 = cv2.inpaint(p8, hueco, 9, cv2.INPAINT_TELEA)                 # lo que la persona tapó siempre
    veces = vale.sum(0).astype(np.float32)
    conf = np.clip((veces - 1) / 4.0, 0, 1)                            # con 5 cuadros que la vean ya sirve
    conf = cv2.GaussianBlur(cv2.erode(conf, np.ones((15, 15), np.uint8)), (0, 0), 6)
    return p8.astype(np.float32) / 255, conf, f"pared armada con {len(pila)} cuadros (cámara fija, diferencia {mov:.3f})"


def _lab(bgr_f):
    return cv2.cvtColor(np.ascontiguousarray(bgr_f, np.float32), cv2.COLOR_BGR2Lab)


class Recorte:
    """Alfa de la persona a tamaño completo, estable en el tiempo.
    Con pared sola (cámara fija): cada punto que se distingue de la pared es persona; el modelo de persona solo dice
    dónde buscar. Así el borde es nítido (dedos, pelo, mejillas) y no queda pared clara pegada a la cara.
    Sin pared sola: el modelo de persona afinado con un filtro guiado (menos preciso)."""

    def __init__(self, pared=None, conf=None):
        self.prev = None
        self.caja = None
        self.pared = None
        if pared is not None:
            self.pared = cv2.resize(pared, (W, H), interpolation=cv2.INTER_LINEAR)
            self.pared_chica = pared
            self.conf = cv2.resize(conf if conf is not None else np.ones(pared.shape[:2], np.float32), (W, H),
                                   interpolation=cv2.INTER_LINEAR)
        self.fondo = None                                              # pared del cuadro actual (para limpiar color)

    def elipse_cara(self, bgr, ancho, alto):
        """Óvalo dentro de la cara (no llega a la pared), a tamaño completo, 0..1."""
        self.n = getattr(self, "n", 0) + 1
        c = cara(bgr) if (self.caja is None or self.n % 2) else None
        if c is not None:
            x = c["caja"]
            self.caja = x if self.caja is None else self.caja * 0.6 + x * 0.4
        if self.caja is None:
            return None
        x, y, w, h = self.caja
        d = ((_XXF - (x + w / 2)) / (w * ancho)) ** 2 + ((_YYF - (y + h * 0.52)) / (h * alto)) ** 2
        return np.clip((1.0 - d) * 4, 0, 1)

    def _con_pared(self, bgr, x):
        chico = cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        pc = segmentar(bgr)                                         # 540x960
        # misma luz que el cuadro (el teléfono a veces cambia la exposición)
        lejos = pc[::4, ::4] < 0.05
        g = np.ones(3, np.float32)
        if lejos.mean() > 0.05:
            pared_c = self.pared_chica[::4, ::4]
            g = np.clip(np.median(chico[::4, ::4][lejos], 0) / np.maximum(np.median(pared_c[lejos], 0), 1e-3), 0.8, 1.25)
        fondo = np.clip(self.pared * g, 0, 1)
        self.fondo = fondo
        d = _lab(cv2.GaussianBlur(x, (0, 0), 1.0)) - _lab(fondo)
        dist = np.sqrt((0.7 * d[..., 0]) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)  # la luminosidad pesa algo menos (sombras)
        # 1) lo que se distingue claro de la pared es persona (borde nítido: dedos, pelo)
        a_dif = np.clip((dist - 6.0) / 8.0, 0, 1)
        a_dif = a_dif * a_dif * (3 - 2 * a_dif)
        # 2) lo que el modelo ve como persona también, salvo donde es igual a la pared (piel clara contra pared clara
        #    sigue siendo persona; la franja de pared que el modelo agrega en el borde se va). Esto va a 540x960.
        seg = cv2.ximgproc.guidedFilter(chico, pc, 4, 1e-3)
        seg = np.clip((seg - 0.3) / 0.4, 0, 1)
        seg = seg * seg * (3 - 2 * seg)
        cerca = cv2.dilate((pc > 0.3).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        cerca = cv2.GaussianBlur(cerca.astype(np.float32), (0, 0), 5)
        nucleo = cv2.erode((pc > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
        nucleo = cv2.GaussianBlur(nucleo.astype(np.float32), (0, 0), 3)
        seg, cerca, nucleo = (cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR) for m in (seg, cerca, nucleo))
        es_pared = 1 - np.clip((dist - 2.5) / 3.5, 0, 1)
        a = np.maximum(a_dif, seg * (1 - es_pared))
        a = a * self.conf + seg * (1 - self.conf)                   # donde la pared casi no se vio, manda el modelo
        a = a * cerca                                               # solo cerca de la persona (lo lejano es ruido)
        a = np.maximum(a, nucleo)                                   # centro seguro del cuerpo (ropa igual a la pared)
        cara_m = self.elipse_cara(bgr, 0.40, 0.52)
        if cara_m is not None:
            a = np.maximum(a, cara_m)
        # tapa hoyitos sueltos y quita motas sueltas
        a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        a = cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        a = np.clip(cv2.ximgproc.guidedFilter(x, a, 2, 1e-4), 0, 1)
        return self._borde_exacto(x, a, fondo)

    def _borde_exacto(self, x, a, fondo):
        """En la franja del borde (pelo, hombros), cuánto de cada punto es persona y cuánto pared: el color del punto
        es una mezcla de la persona de al lado (F) y la pared de atrás (B), y a = (I-B)·(F-B) / |F-B|². Así no queda
        la línea clara de pared pegada al pelo. Donde F y B se parecen (piel clara contra pared clara) no se toca."""
        fg = (a > 0.5).astype(np.uint8)
        franja = (cv2.dilate(fg, _K13) - cv2.erode(fg, _K17)).astype(bool)   # ~6 px afuera, ~8 px adentro
        if not franja.any():
            return a
        seguro = cv2.erode((a > 0.97).astype(np.uint8), _K21).astype(np.float32)
        den = cv2.GaussianBlur(seguro, (0, 0), 6)
        F = cv2.GaussianBlur(x * seguro[..., None], (0, 0), 6) / np.maximum(den, 1e-4)[..., None]
        ys, xs = np.nonzero(franja)
        I, B, Fv = x[ys, xs], fondo[ys, xs], F[ys, xs]
        FB = Fv - B
        n2 = (FB * FB).sum(1)
        a_proy = np.clip(((I - B) * FB).sum(1) / np.maximum(n2, 1e-4), 0, 1)
        fiable = np.clip((np.sqrt(n2) - 0.10) / 0.12, 0, 1) * np.clip(den[ys, xs] / 0.05, 0, 1)
        # donde no se puede separar (persona y pared del mismo color), el borde se mete 3 px hacia adentro: un poco
        # menos de mejilla no se nota; un hilo de pared clara sobre el fondo oscuro sí
        adentro = cv2.GaussianBlur(cv2.erode(a, _K7), (0, 0), 1.2)
        a_dudosa = np.minimum(a, adentro)[ys, xs]
        out = a.copy()
        out[ys, xs] = a_dudosa * (1 - fiable) + a_proy * fiable
        suave = cv2.GaussianBlur(out, (0, 0), 0.8)                  # sin dientes en el borde
        out[ys, xs] = suave[ys, xs]
        return out

    def _sin_pared(self, bgr, x):
        chico = cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        p = segmentar(bgr)
        cara_m = self.elipse_cara(bgr, 0.45, 0.58)
        if cara_m is not None:
            p = np.maximum(p, cv2.resize(cara_m, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
        a = cv2.ximgproc.guidedFilter(chico.astype(np.float32) / 255, p, 8, 1e-3)
        a = np.clip((a - 0.45) / 0.35, 0, 1)
        a = a * a * (3 - 2 * a)
        self.fondo = None
        return cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)

    def __call__(self, bgr):
        x = bgr.astype(np.float32) / 255
        a = self._con_pared(bgr, x) if self.pared is not None else self._sin_pared(bgr, x)
        a = np.clip(a, 0, 1)
        if self.prev is not None:                                   # menos parpadeo: mezcla con el cuadro anterior
            d = np.abs(a - self.prev)
            k = np.clip(0.6 + d * 3.0, 0.6, 1.0)                   # donde la persona se mueve, sigue rápido
            a = self.prev + (a - self.prev) * k
        self.prev = a
        return a


def limpiar_color(bgr_f, a, fondo=None):
    """Quita el color de la pared que queda mezclado en el borde (pelo, dedos): F = (I - (1 - a) * B) / a.
    B es la pared sola si la hay; si no, se estima con la pared que rodea a la persona."""
    if fondo is None:
        i = cv2.resize(bgr_f, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        ac = cv2.resize(a, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        peso = (1 - ac) ** 4                                         # solo pared segura (lejos de la persona)
        num = cv2.GaussianBlur(i * peso[..., None], (0, 0), 14)
        den = cv2.GaussianBlur(peso, (0, 0), 14)[..., None]
        fondo = cv2.resize(num / np.maximum(den, 1e-3), (W, H), interpolation=cv2.INTER_LINEAR)
    a3 = a[..., None]
    f = (bgr_f - (1 - a3) * fondo) / np.maximum(a3, 0.08)
    borde = np.clip((1 - a3) * 8, 0, 1)                            # solo se corrige cerca del borde
    return np.clip(bgr_f * (1 - borde) + f * borde, 0, 1), a3


# ---------------------------------------------------------------- composición
def degradado(c1, c2):
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    g = c1[None, None, :] * (1 - y) + c2[None, None, :] * y
    g = np.repeat(g, W, axis=1)
    # halo suave detrás de la persona (separa el pelo oscuro del fondo oscuro)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    halo = np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.66) / (H * 0.30)) ** 2))
    return np.clip(g + 0.05 * halo[..., None], 0, 1)


def transformar(img, escala, dy, borde=0):
    M = np.float32([[escala, 0, (1 - escala) * W / 2], [0, escala, dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=borde)


def mascara_pared(c):
    """Plan B: zona que se deja nítida (cabeza y torso), elipse muy suave a partir de la cara."""
    x, y, w, h = c["caja"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cab = ((xx - (x + w / 2)) / (w * 0.80)) ** 2 + ((yy - (y + h * 0.40)) / (h * 0.85)) ** 2
    torso = ((xx - (x + w / 2)) / (w * 2.1)) ** 2 + ((yy - (y + h * 2.6)) / (h * 2.0)) ** 2
    m = np.clip(1.25 - np.minimum(cab, torso), 0, 1)
    return cv2.GaussianBlur(m, (0, 0), 30)


def componer(bgr, modo, rec, fondo, escala, dy, cara_ref):
    x = bgr.astype(np.float32) / 255
    if modo == "recorte":
        a = rec(bgr)
        f, a = limpiar_color(x, a, rec.fondo)
        f = transformar(f, escala, dy); a = transformar(a[..., 0], escala, dy)[..., None]
        return fondo * (1 - a) + f * a
    # pared: oscurecer y desenfocar todo lo que no es la persona, y fundir el borde de arriba con el degradado
    m = mascara_pared(cara_ref)[..., None]
    borroso = cv2.GaussianBlur(x, (0, 0), 24)
    borroso = (borroso * 0.6 + borroso.mean(2, keepdims=True) * 0.4) * 0.22   # pared oscura y casi sin color
    mezcla = x * m + borroso * (1 - m)
    mezcla = transformar(mezcla, escala, dy)
    top = max(0.0, dy)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    fundido = np.clip((yy - top) / 220.0, 0, 1)
    return fondo * (1 - fundido) + mezcla * fundido


# ---------------------------------------------------------------- calidad del recorte (modo auto)
def evaluar(video, dur, pared=None, conf=None):
    """Prueba el recorte en 8 cuadros seguidos de 3 momentos. Devuelve (sirve, motivo, métricas)."""
    caras, areas, temblor, cobertura = [], [], [], []
    for t in (dur * 0.2, dur * 0.5, dur * 0.8):
        rec = Recorte(pared, conf); prev = None
        for k in range(8):
            c = leer_cuadro(video, t + k / FPS)
            if c is None:
                continue
            a = rec(c)
            areas.append(float(a.mean()))
            if prev is not None:
                temblor.append(float(np.abs(a - prev)[a > 0.02].mean()) if (a > 0.02).any() else 0.0)
            prev = a
            cc = cara(c)
            if cc is not None:
                caras.append(cc)
                x, y, w, h = cc["caja"].astype(int)
                zona = a[max(0, y):y + h, max(0, x):x + w]
                cobertura.append(float((zona > 0.5).mean()) if zona.size else 0.0)
    m = {"cobertura_cara": round(float(np.mean(cobertura)) if cobertura else 0, 3),
         "area_media": round(float(np.mean(areas)) if areas else 0, 3),
         "variacion_area": round(float(np.std(areas) / max(1e-6, np.mean(areas))) if areas else 1, 3),
         "temblor_borde": round(float(np.mean(temblor)) if temblor else 1, 3)}
    if not caras:
        return False, "no encontré una cara", m, caras
    if m["cobertura_cara"] < 0.85:
        return False, "el recorte se come parte de la cara", m, caras
    if not 0.06 < m["area_media"] < 0.75:
        return False, "el recorte toma demasiado o muy poco del cuadro", m, caras
    if m["variacion_area"] > 0.25:
        return False, "el tamaño del recorte cambia mucho entre cuadros", m, caras
    if m["temblor_borde"] > 0.12:
        return False, "el borde tiembla", m, caras
    return True, "el recorte se ve estable", m, caras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("salida")
    ap.add_argument("--modo", default="auto", choices=["auto", "recorte", "pared"])
    ap.add_argument("--nariz", type=float, default=0.71); ap.add_argument("--escala", type=float)
    ap.add_argument("--fondo", nargs=2, default=["#1C1B23", "#08080B"])
    ap.add_argument("--muestra"); ap.add_argument("--solo-muestra", action="store_true")
    a = ap.parse_args()
    dur = duracion(a.entrada)
    pared = conf = None
    if a.modo != "pared":
        pared, conf, sobre_pared = pared_sola(a.entrada, dur)
        print("pared sola:", sobre_pared, flush=True)
    sirve, motivo, metr, caras = evaluar(a.entrada, dur, pared, conf)
    modo = a.modo if a.modo != "auto" else ("recorte" if sirve else "pared")
    print(f"recorte: {motivo} {metr} -> modo «{modo}»", flush=True)
    if not caras:
        c0 = leer_cuadro(a.entrada, dur / 2); caras = [cara(c0)] if c0 is not None and cara(c0) else []
    if not caras:
        raise SystemExit("No encontré una cara en el video: el formato mitad necesita ver a la persona.")
    nariz_src = float(np.median([c["nariz"][1] for c in caras])) / H
    cara_ref = {"caja": np.median([c["caja"] for c in caras], axis=0)}
    if a.escala is None:                                            # cara de ~26 % del alto, como a medio cuerpo
        alto_cara = float(cara_ref["caja"][3])
        a.escala = round(float(np.clip(0.26 * H / max(alto_cara, 1), 1.0, 2.2)), 2)
    dy = a.nariz * H - nariz_src * H * a.escala
    fondo = degradado(hex_bgr(a.fondo[0]), hex_bgr(a.fondo[1]))
    print(f"nariz al {nariz_src:.0%} -> al {a.nariz:.0%} (escala {a.escala:.2f}, baja {dy:.0f} px)", flush=True)

    if a.muestra:
        filas = []
        for t in (dur * 0.2, dur * 0.5, dur * 0.8):
            c = leer_cuadro(a.entrada, t)
            if c is None:
                continue
            rec = Recorte(pared, conf)
            for k in range(4):                                       # que el suavizado se asiente
                cc = leer_cuadro(a.entrada, max(0, t - (4 - k) / FPS))
                if cc is not None:
                    rec(cc)
            ims = [c.astype(np.float32) / 255, componer(c, "recorte", rec, fondo, a.escala, dy, cara_ref),
                   componer(c, "pared", None, fondo, a.escala, dy, cara_ref)]
            filas.append(np.hstack([cv2.resize(i, (360, 640), interpolation=cv2.INTER_AREA) for i in ims]))
        hoja = (np.vstack(filas) * 255).astype(np.uint8)
        for k, txt in enumerate(["original", "recorte", "plan B: pared"]):
            cv2.putText(hoja, txt, (k * 360 + 12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        os.makedirs(os.path.dirname(os.path.abspath(a.muestra)), exist_ok=True)
        cv2.imwrite(a.muestra, hoja, [cv2.IMWRITE_JPEG_QUALITY, 88])
        print("muestra:", a.muestra, flush=True)
        if a.solo_muestra:
            return

    dec = subprocess.Popen([FFMPEG, "-v", "error", "-i", a.entrada, "-vf", DEC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", a.entrada, "-map", "0:v", "-map", "1:a?", "-c:a", "copy",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                            "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-shortest", a.salida],
                           stdin=subprocess.PIPE)
    rec = Recorte(pared, conf); n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        c = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        out = componer(c, modo, rec, fondo, a.escala, dy, cara_ref)
        enc.stdin.write((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        n += 1
        if n % 90 == 0:
            print(f"{n} cuadros", flush=True)
    enc.stdin.close(); enc.wait(); dec.wait()
    json.dump({"modo": modo, "motivo": motivo, "pared_sola": pared is not None, "metricas": metr, "nariz_original": round(nariz_src, 3), "nariz": a.nariz,
               "escala": a.escala, "baja_px": round(dy), "fondo": a.fondo}, open(a.salida + ".json", "w"), indent=1, ensure_ascii=False)
    print(f"listo: {a.salida} ({n} cuadros, modo {modo})")


if __name__ == "__main__":
    main()
