"""Hojas de comparación a partir de los PNG de `color_natural.py foto` (leídos del MP4 exportado).

  python herramientas/color/hojas.py etapas <carpeta> <prefijo> <salida.jpg> --tiempos 3 10 --etapas A ABC ABCDE [--nombres ...]
  python herramientas/color/hojas.py caras  <carpeta> <prefijo> <salida.jpg> --tiempos 3 10 --etapas A ABCD ABCDE
  python herramientas/color/hojas.py refs   <salida.jpg> <img1> <img2> ...   (cuadros de referencia, misma altura)
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def leer8(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.ndim == 3 and im.shape[2] == 4: im = im[..., :3]
    return (im / 257 + .5).astype(np.uint8) if im.dtype == np.uint16 else im

def rot(im, t, col=(255, 255, 255), esc=.8):
    for c, g in (((0, 0, 0), 5), (col, 2)): cv2.putText(im, t, (12, 36), cv2.FONT_HERSHEY_SIMPLEX, esc, c, g, cv2.LINE_AA)
    return im

def cara_caja(im):
    import motor as M
    c = M.detectar_cara(im)
    if c is None: return None
    g = M.geometria(c); cx, cy = g['centro']; r = g['d'] * 1.35
    return int(max(cx - r, 0)), int(max(cy - r * 1.15, 0)), int(min(cx + r, im.shape[1])), int(min(cy + r * 1.05, im.shape[0]))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('modo'); ap.add_argument('args', nargs='+')
    ap.add_argument('--tiempos', nargs='+', default=[]); ap.add_argument('--etapas', nargs='+', default=[]); ap.add_argument('--nombres', nargs='+')
    ap.add_argument('--ancho', type=int, default=300)
    a = ap.parse_args()
    if a.modo == 'refs':
        sal, ims = a.args[0], a.args[1:]
        fil = [rot(cv2.resize(leer8(p), (a.ancho, int(a.ancho * 16 / 9))), os.path.splitext(os.path.basename(p))[0], (0, 255, 255), .6) for p in ims]
        cv2.imwrite(sal, np.hstack(fil), [cv2.IMWRITE_JPEG_QUALITY, 90]); sys.exit()
    carpeta, pre, sal = a.args
    nombres = a.nombres or a.etapas
    filas = []
    for t in a.tiempos:
        ims = [leer8(f'{carpeta}/{pre}_{t}s_{e}.png') for e in a.etapas]
        if a.modo == 'caras':
            box = cara_caja(ims[0])
            if box is None: continue
            x0, y0, x1, y1 = box
            ims = [cv2.resize(im[y0:y1, x0:x1], (a.ancho * 2, int(a.ancho * 2 * (y1 - y0) / (x1 - x0)))) for im in ims]
        else:
            ims = [cv2.resize(im, (a.ancho, int(a.ancho * 16 / 9)), interpolation=cv2.INTER_AREA) for im in ims]
        filas.append(np.hstack([rot(im, f'{n} {t}s', esc=.6 if a.modo == 'etapas' else .8) for im, n in zip(ims, nombres)]))
    w = max(f.shape[1] for f in filas)
    cv2.imwrite(sal, np.vstack([cv2.resize(f, (w, int(f.shape[0] * w / f.shape[1]))) for f in filas]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(sal)
