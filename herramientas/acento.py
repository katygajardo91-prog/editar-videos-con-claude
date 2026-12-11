"""Mide el color de acento del video: el color que más sobresale en la toma, normalmente la ropa de la persona.

Uso: python herramientas/acento.py <video_con_color.mp4> [--cuadros 6] [--muestra salida.jpg]
Imprime el hex (sin #) para `acento` del plan.

Cómo: en varios cuadros busca la cara, toma la zona del torso (debajo de la cara), agrupa los colores (k-means en Lab) y
elige el grupo con más color (croma × cuánto ocupa). Si el resultado es oscuro lo aclara para que se lea sobre vidrio oscuro.
Si todo es gris/negro/blanco (croma baja), propone un amarillo suave de respaldo (F2C14E) y lo avisa.
"""
import argparse, sys
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('--cuadros', type=int, default=6); ap.add_argument('--muestra')
a = ap.parse_args()

cap = cv2.VideoCapture(a.video)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
caras = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
pix, muestra = [], None
for k in range(a.cuadros):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / a.cuadros))
    ok, f = cap.read()
    if not ok: continue
    h, w = f.shape[:2]
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    fs = caras.detectMultiScale(g, 1.1, 6, minSize=(w // 10, w // 10))
    if len(fs):
        x, y, fw, fh = max(fs, key=lambda r: r[2])
        cx = x + fw / 2; y0 = int(y + fh * 1.35); y1 = int(min(h, y + fh * 3.4))
        x0 = int(max(0, cx - fw * 1.3)); x1 = int(min(w, cx + fw * 1.3))
    else:  # sin cara: centro-abajo del cuadro
        y0, y1, x0, x1 = int(h * .45), int(h * .8), int(w * .25), int(w * .75)
    zona = f[y0:y1, x0:x1]
    if zona.size == 0: continue
    if muestra is None: muestra = (f.copy(), (x0, y0, x1, y1))
    pix.append(cv2.resize(zona, (60, 60), interpolation=cv2.INTER_AREA).reshape(-1, 3))
if not pix: sys.exit('No pude leer cuadros del video')

bgr = np.concatenate(pix).astype(np.float32) / 255
lab = cv2.cvtColor(bgr.reshape(-1, 1, 3), cv2.COLOR_BGR2Lab).reshape(-1, 3)
_, etq, centros = cv2.kmeans(lab, 5, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
etq = etq.ravel()
mejor, puntaje = None, 0
for i, c in enumerate(centros):
    parte = (etq == i).mean(); croma = float(np.hypot(c[1], c[2]))
    print(f'  grupo {i}: L {c[0]:.0f} croma {croma:.0f} ocupa {parte:.0%}', file=sys.stderr)
    if parte >= 0.12 and croma * parte > puntaje: mejor, puntaje = c.copy(), croma * parte
if mejor is None or np.hypot(mejor[1], mejor[2]) < 12:
    print('F2C14E'); print('Nada destaca (todo gris/negro/blanco): usar el respaldo o mirar un objeto protagonista.', file=sys.stderr); sys.exit()
mejor[0] = max(mejor[0], 68)  # que se lea sobre vidrio oscuro
rgb = cv2.cvtColor(np.array([[mejor]], np.float32), cv2.COLOR_Lab2RGB)[0, 0]
hexa = ''.join(f'{int(round(np.clip(v, 0, 1) * 255)):02X}' for v in rgb)
print(hexa)
if a.muestra and muestra is not None:
    f, (x0, y0, x1, y1) = muestra
    cv2.rectangle(f, (x0, y0), (x1, y1), (255, 255, 255), 4)
    cv2.rectangle(f, (20, 20), (220, 220), tuple(int(hexa[i:i + 2], 16) for i in (4, 2, 0)), -1)
    cv2.imwrite(a.muestra, f)
