"""Estabilidad temporal: compara un clip procesado con su versión solo-normalizada (etapa A), cuadro a cuadro.
Mide si el EFECTO (procesado - A) parpadea: variación cuadro a cuadro de exposición y color en la cara y en el fondo.

  python herramientas/color/estabilidad.py <clip_A.mp4> <clip_final.mp4>
Umbrales (ΔE Oklab entre cuadros consecutivos del efecto): < 0.004 estable · 0.004–0.008 revisar · > 0.008 parpadeo.
"""
import os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motor as M
from oklab import lin_a_oklab, dec_gamma

def cuadros(ruta):
    p = subprocess.Popen([M.FFMPEG, '-v', 'error', '-i', ruta, '-vf', 'scale=in_color_matrix=bt709:in_range=tv,scale=270:480,format=rgb24',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(270 * 480 * 3)
        if len(b) < 270 * 480 * 3: break
        yield np.frombuffer(b, np.uint8).reshape(480, 270, 3)

def medir(ruta_a, ruta_f):
    caras, fondos, n = [], [], 0
    caja = None
    for a, f in zip(cuadros(ruta_a), cuadros(ruta_f)):
        if caja is None:
            big = cv2.resize(a, (M.W, M.H))[..., ::-1].copy(); c = M.detectar_cara(big)
            if c is None: continue
            x, y, w, h = (c['caja'] / 4).astype(int); caja = (slice(y, y + h), slice(x, x + w))
        la = lin_a_oklab(dec_gamma(a / 255.)); lf = lin_a_oklab(dec_gamma(f / 255.)); ef = lf - la
        caras.append(ef[caja].reshape(-1, 3).mean(0)); m = np.ones(ef.shape[:2], bool); m[caja] = False
        fondos.append(ef[m].mean(0)); n += 1
    caras, fondos = np.array(caras), np.array(fondos)
    dc = np.linalg.norm(np.diff(caras, axis=0), axis=1); df = np.linalg.norm(np.diff(fondos, axis=0), axis=1)
    r = dict(cuadros=n, cara_p95=float(np.percentile(dc, 95)), cara_max=float(dc.max()), fondo_p95=float(np.percentile(df, 95)), fondo_max=float(df.max()))
    est = 'ESTABLE' if max(r['cara_p95'], r['fondo_p95']) < .004 and r['cara_max'] < .012 else ('REVISAR' if r['cara_max'] < .02 else 'PARPADEO')
    print(f"{os.path.basename(ruta_f)}: {n} cuadros · efecto en cara Δ p95 {r['cara_p95']:.4f} máx {r['cara_max']:.4f} · fondo Δ p95 {r['fondo_p95']:.4f} máx {r['fondo_max']:.4f} -> {est}")
    return r, est

if __name__ == '__main__':
    medir(sys.argv[1], sys.argv[2])
