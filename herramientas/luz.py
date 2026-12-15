"""Ajustes de luz (como «Adición de iluminación > Ambiente» de CapCut): dan luz y sensación de producción a un video
que se ve plano. Se aplican DESPUÉS del color (color_natural.py) y, en mitad y mitad, después del recorte; el resultado
pasa a ser la fuente para cortar y para el editor de montaje. Los tiempos no cambian. Nunca toca el original.

Ajustes (colores de la persona: vino tinto, azul, morado y lila; nada de rosado):
  estudio   Luz de estudio: sin color. Más luz en la cara, más contraste, piel un poco más cálida, negros limpios,
            viñeta suave y un brillo suave en las luces altas. Es la base de todos los demás.
  bicolor   Bicolor vino y azul: luz vino tinto desde la izquierda y azul desde la derecha, sobre la persona y un
            poco sobre el fondo. El centro de la cara queda con su color natural.
  contraluz Contraluz morado: halo morado detrás de la persona (cabeza y hombros), como una luz de color en la espalda.
  trazo     Trazo lila: una línea fina de luz lila en el borde de la silueta (pelo, hombros, brazos).
  noche     Noche azul: fondo más oscuro y frío, la cara bien iluminada.
Intensidad: suave, media (por defecto) o fuerte (o un número: 0,55 / 1 / 1,5).

Uso (con el Python de herramientas/.venv):
  # todo el video con un ajuste
  python herramientas/luz.py video <fuente.mp4> trabajo/<n>/<n>_luz.mp4 --ajuste contraluz --intensidad media
  # por partes: los tiempos de --partes son del video TERMINADO si se da --cortes (si no, de la fuente)
  python herramientas/luz.py video <fuente.mp4> trabajo/<n>/<n>_luz.mp4 --ajuste estudio \
         --partes "0-3 bicolor media" --cortes trabajo/<n>/cortes.json
  # o todo en un archivo: {"ajuste": "estudio", "intensidad": "media", "partes": [{"desde": 0, "hasta": 3, "ajuste": "bicolor"}]}
  python herramientas/luz.py video <fuente.mp4> <salida.mp4> --config trabajo/<n>/luz.json --cortes trabajo/<n>/cortes.json
  # hoja para elegir: el mismo cuadro antes y con cada ajuste
  python herramientas/luz.py comparar <fuente.mp4> trabajo/<n>/luz_comparar.jpg --tiempo 4 [--intensidad media]
  # un tramo corto para probar: --desde 2 --hasta 7

Contraluz, trazo, bicolor y noche usan el recorte de la persona de recortar_persona.py (pared sola si el teléfono
está fijo). Tardan cerca de 1 s por cuadro; «estudio» solo, unas 6 veces menos. Entre partes hay un fundido de 0,3 s.
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recortar_persona as rp
from comun import FFMPEG

W, H, FPS = rp.W, rp.H, rp.FPS
INTENSIDADES = {"suave": 0.55, "media": 1.0, "fuerte": 1.5}
NOMBRES = {"estudio": "Luz de estudio", "bicolor": "Bicolor vino y azul", "contraluz": "Contraluz morado",
           "trazo": "Trazo lila", "noche": "Noche azul", "ninguna": "Sin luz"}
SINONIMOS = {"luz de estudio": "estudio", "bicolor vino y azul": "bicolor", "contraluz morado": "contraluz",
             "trazo lila": "trazo", "noche azul": "noche", "sin luz": "ninguna", "nada": "ninguna"}
CON_MASCARA = {"bicolor", "contraluz", "trazo", "noche"}
FUNDIDO = 0.3


def _rgb(h):
    """#RRGGBB -> color de luz en BGR lineal, normalizado a su canal más alto (una luz, no una pintura)."""
    c = rp.hex_bgr(h) ** 2.2
    return (c / c.max()).astype(np.float32)


# Colores (vino #8C1C2E, azul #2E6BFF, morado #7B3FE4, lila #C4A8FF): como luz (lineal) para iluminar a la persona
# y como color de pantalla para los halos y trazos.
VINO, AZUL = _rgb("#8C1C2E"), _rgb("#2E6BFF")
VINO_U, AZUL_U = VINO / float((VINO * np.array([0.0722, 0.7152, 0.2126])).sum()), AZUL / float((AZUL * np.array([0.0722, 0.7152, 0.2126])).sum())
MORADO_P, LILA_P = rp.hex_bgr("#8A4BF0"), rp.hex_bgr("#C9AEFF")
LUMA = np.array([0.0722, 0.7152, 0.2126], np.float32)                 # BGR
_YY4, _XX4 = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4


def _ss(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def _sube(m):
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


def _baja(m):
    return cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)


def _difuso(m, sigma):
    """Desenfoque grande hecho a 1/4 de tamaño (mismo resultado a la vista, mucho más rápido)."""
    return _sube(cv2.GaussianBlur(_baja(m), (0, 0), sigma / 4, borderType=cv2.BORDER_REPLICATE))


def _pantalla(y, capa):
    """Modo trama (screen): suma luz sin quemar."""
    return 1 - (1 - y) * (1 - np.clip(capa, 0, 1))


def _elipse(cx, cy, ax, ay, dentro, fuera):
    d = np.sqrt(((_XX4 - cx) / ax) ** 2 + ((_YY4 - cy) / ay) ** 2)
    return _sube(1 - _ss((d - dentro) / (fuera - dentro)))


def leer_ajuste(txt):
    t = (txt or "estudio").strip().lower()
    t = SINONIMOS.get(t, t)
    if t not in NOMBRES:
        raise SystemExit(f"No conozco el ajuste de luz «{txt}». Opciones: {', '.join(NOMBRES)}")
    return t


def leer_intensidad(v):
    if v is None:
        return 1.0
    if isinstance(v, (int, float)):
        return float(v)
    v = str(v).strip().lower()
    return INTENSIDADES[v] if v in INTENSIDADES else float(v.replace(",", "."))


# ---------------------------------------------------------------- las capas de luz
class Escena:
    """Lo que se mide una vez por cuadro y comparten los ajustes: la cara (suavizada) y el alfa de la persona."""

    def __init__(self, x, caja, a):
        cx, cy, w, h = caja[0] + caja[2] / 2, caja[1] + caja[3] / 2, caja[2], caja[3]
        self.x = x
        if a is None:
            self.a = self.af = self.borde = None
        else:
            self.a = a
            # Junto a los bordes del cuadro el recorte se equivoca más (un antebrazo o una manga quieta contra el borde
            # se confunde con la pared). Ahí la luz trata todo como fondo y los efectos de borde se apagan, así un error
            # del recorte no se ve como manchas.
            dist = np.minimum(np.minimum(_XX4, W - _XX4), H - _YY4)
            cerca = 1 - _ss((dist - 0.02 * W) / (0.22 * W))
            bajo = _ss((_YY4 - (cy + 0.9 * h)) / (0.9 * h))
            self.borde = _sube(cerca * bajo)
            # alfa «firme» para oscurecer o teñir el fondo: el borde mezclado (pelo con pared detrás) cuenta como fondo,
            # así no queda una línea clara de pared alrededor de la persona. En la zona dudosa, mitad y mitad parejo.
            self.af = _ss((a - 0.35) / 0.6) * (1 - self.borde) + 0.5 * self.borde
        self.cx, self.cy, self.w, self.h = cx, cy, w, h
        self.luz_cara = _elipse(cx, cy + 0.18 * h, 0.95 * w, 1.3 * h, 0.55, 1.6)      # cara y cuello
        self.centro_cara = _elipse(cx, cy + 0.05 * h, 0.42 * w, 0.55 * h, 0.4, 1.3)   # mejillas, nariz, frente
        # qué tan iluminada está ya la cara (0 = ya muy clara, 1 = en sombra): la luz extra se ajusta a eso, así una
        # cara clara (por ejemplo sobre fondo oscuro) no se quema
        Yc = (x * LUMA).sum(2)[self.centro_cara > 0.5]
        med = float(np.median(Yc)) if Yc.size > 50 else 0.55
        self.falta_luz = float(np.clip((0.78 - med) / 0.25, 0, 1))


def _piel(bgr8):
    """Qué tanto es piel (0..1), por color, a 1/4 de tamaño."""
    ycc = cv2.cvtColor(cv2.resize(bgr8, (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2YCrCb).astype(np.float32)
    yy, cr, cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    m = _ss((cr - 132) / 8) * _ss((178 - cr) / 8) * _ss((cb - 76) / 8) * _ss((130 - cb) / 8) * _ss((yy - 60) / 30)
    return _sube(cv2.GaussianBlur(m, (0, 0), 2))


def estudio(e, lin, s, bgr8):
    """Base de estudio en luz lineal: luz en la cara y piel un poco más cálida."""
    mk = e.luz_cara * (e.a if e.a is not None else 1.0)
    Yg = (e.x * LUMA).sum(2)
    sube = np.clip((0.92 - Yg) / 0.45, 0, 1)                           # más donde la cara está en sombra; nada en lo ya claro
    lin = lin * (1 + 0.55 * s * e.falta_luz * mk * sube)[..., None]
    calida = (_piel(bgr8) * mk * s)[..., None]
    return lin * (1 + calida * np.array([-0.045, 0.004, 0.035], np.float32))


def tono(y, s):
    """Negros limpios y contraste en curva S suave (extremos fijos, sin quemar ni empastar)."""
    Y = np.maximum((y * LUMA).sum(2), 1e-4)
    b = 0.022 * s
    Yb = np.clip((Y - b) / (1 - b), 0, 1)
    k = 0.26 * s * (1 - 0.6 * _ss((Yb - 0.55) / 0.35))                 # más suave en las luces altas (piel clara)
    Y2 = np.clip(Yb + k * 4 * Yb * (1 - Yb) * (Yb - 0.42), 0, 1)
    r = np.minimum(Y2 / Y, 2.0)
    return np.clip(y * r[..., None], 0, 1)


def final(e, y, vineta, brillo):
    """Viñeta (centrada un poco hacia la cara) y brillo suave en las luces altas (cantidades ya con su intensidad)."""
    cx = 0.5 * W * 0.5 + 0.5 * e.cx
    v = _elipse(cx, H * 0.47, W * 0.78, H * 0.62, 0.55, 1.45)
    y = y * (1 - vineta * (1 - v))[..., None]
    Y = (y * LUMA).sum(2)
    alto = np.clip((Y - 0.78) / 0.22, 0, 1) ** 1.5
    bloom = _difuso(alto, 60)
    return _pantalla(y, (brillo * bloom)[..., None] * np.array([0.93, 0.97, 1.0], np.float32))


def bicolor(e, lin, s, piel):
    """Vino desde la izquierda, azul desde la derecha. Golpea los costados (pelo, mejillas, hombros) y deja el
    centro de la cara natural."""
    # Una luz vino o azul sobre algo claro se ve rosada o celeste; para que se vea vino y azul de verdad, donde llega
    # la luz el color pasa a ser el de la luz con la luminosidad contenida (como un neón en un cuarto más oscuro).
    # La persona la recibe por los costados y el centro de la cara queda natural; el fondo se oscurece un poco.
    mitad = max(1.6 * e.w, 120)
    lado = (_XX4[0] - e.cx) / mitad                                   # -1 izquierda .. +1 derecha (por columna)
    iz = _sube(np.tile(_ss(-lado), (H // 4, 1)))
    de = _sube(np.tile(_ss(lado), (H // 4, 1)))
    # la piel recibe menos color (vino sobre piel clara se ve rosado)
    prot = (1 - 0.7 * e.centro_cara) * (1 - 0.7 * piel)
    X = _XX4[0] / W
    fi = _sube(np.tile(_ss((0.6 - X) / 0.5), (H // 4, 1)))
    fd = _sube(np.tile(_ss((X - 0.4) / 0.5), (H // 4, 1)))
    a = e.a
    pf = 1 - 0.7 * piel                                                # piel que cae en zona de fondo (manos)
    mi = np.clip(0.62 * s * iz * prot * e.af + 0.8 * s * fi * pf * (1 - e.af), 0, 0.95)
    md = np.clip(0.62 * s * de * prot * e.af + 0.8 * s * fd * pf * (1 - e.af), 0, 0.95)
    tope = 0.24 * e.af + 0.075 * (1 - e.af)                                   # la persona queda más iluminada que el fondo
    Y = (lin * LUMA).sum(2)
    Yt = (Y * tope / (Y + tope))[..., None]
    af = e.af[..., None]
    # el fondo se oscurece casi igual en suave: un vino claro sobre pared blanca se vería rosado
    lin = lin * max(0.3, 1 - 0.45 * max(s, 0.9)) * (1 - af) + lin * af
    lin = lin * (1 - mi - md)[..., None] + mi[..., None] * VINO_U * Yt + md[..., None] * AZUL_U * Yt
    return lin


def noche_lin(e, lin, s):
    """Fondo más oscuro y frío; la persona apenas más fría en las sombras."""
    a = e.af[..., None]
    fondo = lin * np.array([1.45, 0.85, 0.5], np.float32)             # BGR: más azul, menos rojo
    fondo = fondo * max(0.08, 1 - 0.8 * s)
    Y = (lin * LUMA).sum(2, keepdims=True)
    sombra = np.clip(1 - Y / 0.18, 0, 1) * 0.10 * s
    persona = lin * (1 + sombra * (np.array([1.0, 0.25, -0.35], np.float32)))
    persona = persona * (1 + 0.15 * s * e.falta_luz * e.luz_cara)[..., None]   # la cara bien iluminada
    return persona * a + fondo * (1 - a)


def contraluz(e, y, s):
    """Halo morado detrás de la cabeza y los hombros, y un poco de esa luz envolviendo el borde."""
    a = e.a
    a4 = _baja(a)
    ancho = cv2.GaussianBlur(cv2.dilate(a4, np.ones((7, 7), np.uint8)), (0, 0), 11, borderType=cv2.BORDER_REPLICATE)
    lejos = cv2.GaussianBlur(a4, (0, 0), 26, borderType=cv2.BORDER_REPLICATE)
    alto = 1 - _ss((_YY4 - (e.cy + 1.3 * e.h)) / (1.7 * e.h))              # cabeza y hombros; se apaga hacia abajo
    detras = _baja(_elipse(e.cx, e.cy + 0.6 * e.h, 2.2 * e.w, 2.6 * e.h, 0.2, 1.5))
    cabeza = _baja(_elipse(e.cx, e.cy + 0.9 * e.h, 2.6 * e.w, 2.4 * e.h, 0.35, 1.25))   # cabeza y hombros, no las manos
    halo = _sube(np.clip((0.6 * ancho + 0.45 * lejos) * (0.2 + 0.8 * cabeza) + 0.45 * detras, 0, 1) * alto)
    alto = _sube(alto)
    halo = halo * (1 - e.af) * (1 - e.borde)
    y = y * (1 - min(0.7, 0.42 * s) * (1 - e.af))[..., None]           # el fondo baja para que el halo se vea
    y = _pantalla(y, (min(1.0, 0.9 * s) * halo)[..., None] * MORADO_P)
    envuelve = a * (1 - cv2.GaussianBlur(a, (0, 0), 9, borderType=cv2.BORDER_REPLICATE)) * alto * (1 - e.borde)
    return _pantalla(y, (0.55 * s * np.clip(envuelve * 2, 0, 1))[..., None] * MORADO_P)


def trazo(e, y, s):
    """Línea fina de luz lila en el borde de la silueta, con un resplandor corto hacia afuera."""
    a = e.a
    r = np.clip(a * (1 - cv2.GaussianBlur(a, (0, 0), 2.2 + 0.6 * s, borderType=cv2.BORDER_REPLICATE)) * 2.6, 0, 1)
    r = r * (1 - e.borde)
    resp = cv2.GaussianBlur(r, (0, 0), 6, borderType=cv2.BORDER_REPLICATE) * (1 - a)
    baja = _sube(1 - 0.85 * _ss((_YY4 - (e.cy + 2.0 * e.h)) / (1.8 * e.h)))     # pelo, hombros y brazos arriba
    capa = np.clip((0.95 * s * r + 0.55 * s * resp) * baja, 0, 1)
    return _pantalla(y, capa[..., None] * LILA_P)


def aplicar(bgr8, caja, a, ajuste, s):
    """Un cuadro (BGR uint8) -> BGR float 0..1 con el ajuste de luz."""
    x = bgr8.astype(np.float32) / 255
    if ajuste == "ninguna" or s <= 0:
        return x
    e = Escena(x, caja, a)
    base = 1.0 if ajuste == "estudio" else 0.8                        # los ajustes de color llevan la base de estudio
    sb = s * base if ajuste == "estudio" else base
    lin = x ** 2.2
    lin = estudio(e, lin, sb, bgr8)
    if ajuste == "bicolor":
        lin = bicolor(e, lin, s, _piel(bgr8))
    elif ajuste == "noche":
        lin = noche_lin(e, lin, s)
    y = np.clip(lin, 0, 1) ** (1 / 2.2)
    y = tono(y, sb if ajuste != "noche" else sb + 0.3 * s)
    if ajuste == "contraluz":
        y = contraluz(e, y, s)
    elif ajuste == "trazo":
        y = trazo(e, y, s)
    vineta = 0.24 * sb + (0.2 * s if ajuste == "noche" else 0)
    return np.clip(final(e, y, vineta, 0.30 * sb), 0, 1)


# ---------------------------------------------------------------- seguimiento de cara y recorte
def quitar_islas(a):
    """Manchas sueltas que el recorte cree que son persona (un reflejo en la pared, una sombra) se borran: se queda
    solo con la persona (el trozo más grande) y con trozos grandes pegados a ella."""
    m = (a > 0.08).astype(np.uint8)                                  # también las manchas tenues
    n, et, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 2:
        return a
    areas = st[1:, cv2.CC_STAT_AREA]
    grande = areas.max()
    quitar = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 0.12 * grande:
            quitar[et == i] = 1
    if not quitar.any():
        return a
    quitar = cv2.dilate(quitar, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    quitar = cv2.GaussianBlur(quitar.astype(np.float32), (0, 0), 4)
    return a * (1 - np.clip(quitar * 2.0, 0, 1))


def rellenar_huecos(a, max_area=9000):
    """Huecos chicos dentro de la persona (un micrófono negro en la mano, un reflejo) no son fondo: se rellenan para
    que la luz no los pinte. Los huecos grandes (pared entre el brazo y el cuerpo) se dejan."""
    fondo = (a < 0.5).astype(np.uint8)
    n, et, st, _ = cv2.connectedComponentsWithStats(fondo, connectivity=4)
    hueco = np.zeros_like(fondo)
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area <= max_area and x > 0 and y > 0 and x + w < W and y + h < H:
            hueco[et == i] = 1
    if not hueco.any():
        return a
    hueco = cv2.GaussianBlur(cv2.dilate(hueco, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.5)
    return np.maximum(a, hueco)



class Medidor:
    def __init__(self, video, con_mascara):
        self.pared = self.conf = None
        self.rec = None
        self.caja = None
        self.con_mascara = con_mascara
        if con_mascara:
            self.pared, self.conf, msg = rp.pared_sola(video, rp.duracion(video))
            print("recorte de la persona:", msg, flush=True)
            if self.pared is None:
                print("AVISO: la cámara se mueve; el borde de la luz será más suave.", flush=True)

    def __call__(self, bgr8, mascara):
        f = rp.cara(bgr8)
        if f is not None:
            c = np.array(f["caja"], np.float32)
            self.caja = c if self.caja is None else self.caja + (c - self.caja) * 0.35
        caja = self.caja if self.caja is not None else np.array([W * 0.3, H * 0.25, W * 0.4, H * 0.22], np.float32)
        a = None
        if mascara:
            if self.rec is None:
                self.rec = rp.Recorte(self.pared, self.conf)
            a = rellenar_huecos(quitar_islas(self.rec(bgr8).astype(np.float32)))
        return caja, a


# ---------------------------------------------------------------- partes y tiempos
def tramos_fuente(cortes):
    """[(ini_final, fin_final, ini_fuente)] con los mismos redondeos a cuadros que cortar.py."""
    out, t = [], 0.0
    for a, b in json.load(open(cortes))["segmentos"]:
        d = round((b - a) * FPS) / FPS
        out.append((t, t + d, a)); t += d
    return out


def a_fuente(desde, hasta, tramos):
    """Un intervalo del video terminado -> intervalos de la fuente."""
    res = []
    for i0, i1, f0 in tramos:
        lo, hi = max(desde, i0), min(hasta, i1)
        if hi > lo:
            res.append((f0 + lo - i0, f0 + hi - i0))
    return res


def leer_partes(textos):
    partes = []
    for t in textos or []:
        rango, *resto = t.split()
        d, h = rango.replace(",", ".").split("-")
        partes.append({"desde": float(d), "hasta": float(h), "ajuste": resto[0] if resto else "estudio",
                       "intensidad": resto[1] if len(resto) > 1 else "media"})
    return partes


class Programa:
    """Qué ajuste (o qué mezcla de dos) va en cada momento de la fuente."""

    def __init__(self, ajuste, intensidad, partes, cortes=None):
        self.base = (leer_ajuste(ajuste), leer_intensidad(intensidad))
        self.rangos = []
        tr = tramos_fuente(cortes) if cortes else None
        for p in partes:
            aj = (leer_ajuste(p.get("ajuste")), leer_intensidad(p.get("intensidad", "media")))
            trozos = a_fuente(p["desde"], p["hasta"], tr) if tr else [(p["desde"], p["hasta"])]
            for k, (d, h) in enumerate(trozos):
                # fundido solo en los bordes reales de la parte (no en los cortes de adentro ni al inicio del video)
                self.rangos.append((d, h, aj, k == 0 and p["desde"] > 0.01, k == len(trozos) - 1))

    def todos(self):
        return {self.base[0]} | {r[2][0] for r in self.rangos}

    def __call__(self, t):
        """[(ajuste, intensidad, peso)] con fundido de FUNDIDO s al entrar y salir de cada parte."""
        f2 = FUNDIDO / 2
        for d, h, aj, fe, fs in self.rangos:
            lo, hi = (d - f2 if fe else d), (h + f2 if fs else h)
            if lo <= t < hi:
                w_in = float(_ss((t - lo) / FUNDIDO)) if fe else 1.0
                w_out = float(_ss((hi - t) / FUNDIDO)) if fs else 1.0
                w = min(w_in, w_out)
                if w >= 0.999 or aj == self.base:
                    return [(aj[0], aj[1], 1.0)]
                return [(aj[0], aj[1], w), (self.base[0], self.base[1], 1 - w)]
        return [(self.base[0], self.base[1], 1.0)]


def cuadro_con_luz(bgr8, med, mezcla):
    caja, a = med(bgr8, any(aj in CON_MASCARA for aj, _, _ in mezcla))
    out = 0
    for aj, s, w in mezcla:
        out = out + w * aplicar(bgr8, caja, a, aj, s)
    return out


# ---------------------------------------------------------------- comandos
def cmd_video(a):
    cfg = json.load(open(a.config)) if a.config else {}
    prog = Programa(a.ajuste or cfg.get("ajuste", "estudio"), a.intensidad or cfg.get("intensidad", "media"),
                    leer_partes(a.partes) + cfg.get("partes", []), a.cortes)
    if prog.todos() == {"ninguna"}:
        raise SystemExit("Ajuste «ninguna»: no hay luz que agregar (usa la fuente tal cual).")
    med = Medidor(a.entrada, bool(prog.todos() & CON_MASCARA))
    rango = (["-ss", f"{a.desde:.3f}"] if a.desde else []) + (["-to", f"{a.hasta:.3f}"] if a.hasta else [])
    dec = subprocess.Popen([FFMPEG, "-v", "error", *rango, "-i", a.entrada, "-vf", rp.DEC, "-f", "rawvideo",
                            "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", *rango, "-i", a.entrada, "-map", "0:v", "-map", "1:a?",
                            "-c:a", "aac", "-b:a", "192k",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                            "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-shortest", a.salida],
                           stdin=subprocess.PIPE)
    n, t0 = 0, a.desde or 0.0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        c = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        out = cuadro_con_luz(c, med, prog(t0 + n / FPS))
        enc.stdin.write((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        n += 1
        if n % 90 == 0:
            print(f"{n} cuadros", flush=True)
    enc.stdin.close(); enc.wait(); dec.wait()
    desc = {"ajuste": prog.base[0], "intensidad": prog.base[1],
            "partes_en_la_fuente": [{"desde": round(d, 3), "hasta": round(h, 3), "ajuste": aj[0], "intensidad": aj[1]}
                                    for d, h, aj, _, _ in prog.rangos]}
    json.dump(desc, open(a.salida + ".json", "w"), indent=1, ensure_ascii=False)
    print(f"listo: {a.salida} ({n} cuadros, {NOMBRES[prog.base[0]]})")


def cmd_comparar(a):
    s = leer_intensidad(a.intensidad)
    med = Medidor(a.entrada, True)
    for k in range(8):                                                  # que el suavizado se asiente
        c = rp.leer_cuadro(a.entrada, max(0, a.tiempo - (8 - k) / FPS))
        if c is not None:
            med(c, True)
    c = rp.leer_cuadro(a.entrada, a.tiempo)
    caja, alfa = med(c, True)
    lista = ["antes"] + [aj for aj in NOMBRES if aj != "ninguna"]
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
    ims = []
    for aj in lista:
        full = c.astype(np.float32) / 255 if aj == "antes" else aplicar(c, caja, alfa, aj, s)
        im = (np.clip(cv2.resize(full, (432, 768), interpolation=cv2.INTER_AREA), 0, 1) * 255).astype(np.uint8)
        txt = "Antes" if aj == "antes" else NOMBRES[aj]
        cv2.rectangle(im, (0, 0), (432, 44), (0, 0, 0), -1)
        cv2.putText(im, txt, (12, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        ims.append(im)
        if a.completos:
            cv2.imwrite(os.path.splitext(a.salida)[0] + f"_{aj}.png", (np.clip(full, 0, 1) * 255).astype(np.uint8))
    hoja = np.vstack([np.hstack(ims[:3]), np.hstack(ims[3:])])
    cv2.imwrite(a.salida, hoja, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("comparación:", a.salida)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video"); v.add_argument("entrada"); v.add_argument("salida")
    v.add_argument("--ajuste"); v.add_argument("--intensidad")
    v.add_argument("--partes", nargs="*", help='«desde-hasta ajuste intensidad», ej. "0-3 bicolor media"')
    v.add_argument("--config"); v.add_argument("--cortes")
    v.add_argument("--desde", type=float); v.add_argument("--hasta", type=float)
    c = sub.add_parser("comparar"); c.add_argument("entrada"); c.add_argument("salida")
    c.add_argument("--tiempo", type=float, default=3.0); c.add_argument("--intensidad", default="media")
    c.add_argument("--completos", action="store_true", help="guarda además cada cuadro a tamaño completo (PNG)")
    a = ap.parse_args()
    {"video": cmd_video, "comparar": cmd_comparar}[a.cmd](a)


if __name__ == "__main__":
    main()
