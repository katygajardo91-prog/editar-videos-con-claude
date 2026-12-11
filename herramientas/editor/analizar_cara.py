"""
Sigue la cara a lo largo del video (cada 0,2 s) y aprende el color de piel de las mejillas.
Lo usan el editor (vista previa del retoque) y aplicar_ajustes.py (exportación), para que ambos marquen la misma piel.

Uso:  python herramientas/editor/analizar_cara.py trabajo/X_color.mp4 trabajo/X_cara.json
"""
import json, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ajustes import srgb_a_lab

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # herramientas/
MODELO = os.path.join(AQUI, 'modelos', 'face_detection_yunet_2026may.onnx')
sys.path.insert(0, AQUI)
from comun import FFMPEG, FFPROBE
PASO = 0.2

def info(ruta):
    # -show_streams (y no stream_side_data en -show_entries): el ffprobe 4.4 del proyecto no entiende esa sección
    o = json.loads(subprocess.check_output([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-show_format',
                                            '-of', 'json', ruta]))
    s = o['streams'][0]; w, h = s['width'], s['height']
    rot = abs(int(next((d.get('rotation', 0) for d in s.get('side_data_list', []) if 'rotation' in d), 0)))
    if rot in (90, 270): w, h = h, w
    return w, h, float(o['format']['duration'])

def main(video, salida):
    w, h, dur = info(video)
    esc = min(1.0, 1080 / w); W, H = int(round(w * esc)) // 2 * 2, int(round(h * esc)) // 2 * 2
    det = cv2.FaceDetectorYN.create(MODELO, '', (W, H), 0.7)
    proc = subprocess.Popen([FFMPEG, '-v', 'error', '-i', video, '-vf', f'fps={1 / PASO},scale={W}:{H}', '-f', 'rawvideo',
                             '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    muestras, parches, n = [], [], 0
    while True:
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3); t = round(n * PASO, 3); n += 1
        _, f = det.detect(img)
        if f is None: continue
        r = max(f, key=lambda r: r[2] * r[3])
        x, y, cw, ch = r[:4]
        # ojos: YuNet da ojo derecho (x,y) y ojo izquierdo (x,y) en r[4:8]
        muestras.append(dict(t=t, caja=[x / W, y / H, cw / W, ch / H], ojos=[r[4] / W, r[5] / H, r[6] / W, r[7] / H]))
        if n % 3 == 1:
            x0, x1 = int(x + cw * .25), int(x + cw * .75); y0, y1 = int(y + ch * .45), int(y + ch * .70)
            p = img[max(y0, 0):y1, max(x0, 0):x1, ::-1].reshape(-1, 3).astype(np.float32) / 255
            if len(p): parches.append(p[:: max(1, len(p) // 1500)])
    proc.wait()
    # suaviza la caja y los ojos en el tiempo (mediana de 5) para que el retoque no tiemble
    if len(muestras) >= 5:
        for key in ('caja', 'ojos'):
            arr = np.array([m[key] for m in muestras])
            sm = np.array([np.median(arr[max(0, i - 2):i + 3], 0) for i in range(len(arr))])
            for m, s in zip(muestras, sm): m[key] = [round(float(v), 5) for v in s]
    piel = None
    if parches:
        rgb = np.concatenate(parches)
        lab = srgb_a_lab(rgb)
        mu = np.median(lab, 0); cov = np.cov(lab.T) + np.eye(3) * 2
        piel = dict(media=[round(float(v), 3) for v in mu], inv_cov=np.linalg.inv(cov).round(6).tolist(),
                    luma=round(float(np.median(rgb @ np.array([.2126, .7152, .0722]))), 4))
    out = dict(video=os.path.basename(video), ancho=W, alto=H, duracion=dur, paso=PASO, muestras=muestras, piel=piel)
    with open(salida, 'w', encoding='utf-8') as fh: json.dump(out, fh)
    print(f'{salida}: {len(muestras)} muestras con cara de {n}; piel {"ok" if piel else "NO detectada"}')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
