"""
Aplica al video los ajustes guardados en el editor (misma matemática que la vista previa).

Uso:
  python herramientas/editor/aplicar_ajustes.py ENTRADA.mp4 AJUSTES.json SALIDA.mp4 [--cara X_cara.json]
  ... --foto 12.5 salida.png      (solo un cuadro, para revisar)
Si los ajustes están todos en 0, copia el video tal cual.
"""
import argparse, json, multiprocessing as mp, os, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ajustes import cargar, aplicar, es_neutro
from analizar_cara import info, FFMPEG, FFPROBE

_CTX = None
def _uno(item):
    buf, t = item; aj, cara, w, h = _CTX
    return aplicar(np.frombuffer(buf, np.uint8).reshape(h, w, 3), aj, cara, t).tobytes()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('entrada'); ap.add_argument('ajustes'); ap.add_argument('salida'); ap.add_argument('--cara')
    ap.add_argument('--foto', type=float)
    a = ap.parse_args()
    aj = cargar(a.ajustes)
    cara = json.load(open(a.cara, encoding='utf-8')) if a.cara and os.path.exists(a.cara) else None
    w, h, dur = info(a.entrada)
    if a.foto is not None:
        raw = subprocess.check_output([FFMPEG, '-v', 'error', '-ss', str(a.foto), '-i', a.entrada, '-frames:v', '1',
                                       '-vf', 'scale=in_color_matrix=bt709:in_range=tv',      # BT.709 explícito
                                       '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'])
        img = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        import cv2; cv2.imwrite(a.salida, aplicar(img, aj, cara, a.foto)); print('ok', a.salida); return
    if es_neutro(aj):
        shutil.copyfile(a.entrada, a.salida); print('ajustes en 0: copiado tal cual ->', a.salida); return
    fps = subprocess.check_output([FFPROBE,
                                   '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', a.entrada]).decode().strip()
    num, den = (fps.split('/') + ['1'])[:2]; fps_f = float(num) / float(den or 1)
    dec = subprocess.Popen([FFMPEG, '-v', 'error', '-i', a.entrada, '-vf', 'scale=in_color_matrix=bt709:in_range=tv',
                            '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen([FFMPEG, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', fps, '-i', '-',
                            '-i', a.entrada, '-map', '0:v', '-map', '1:a?',
                            '-vf', 'scale=out_color_matrix=bt709:out_range=tv',   # sin esto swscale usa BT.601 y la etiqueta miente
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                            '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                            '-c:a', 'copy', a.salida], stdin=subprocess.PIPE)
    # sin -shortest: en ffmpeg 6.0, con el video entrando por tubería, -shortest corta los últimos cuadros
    # (perdía ~2 s al final). Audio y video salen del mismo archivo, así que ya duran lo mismo.
    def cuadros():
        n = 0
        while True:
            buf = dec.stdout.read(w * h * 3)
            if len(buf) < w * h * 3: return
            yield (buf, n / fps_f); n += 1
    global _CTX; _CTX = (aj, cara, w, h)
    n = 0
    with mp.get_context('fork').Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:   # todos los núcleos del Mac
        for out in pool.imap(_uno, cuadros(), chunksize=2):
            enc.stdin.write(out); n += 1
            if n % 60 == 0: print(f'{n} cuadros ({n / fps_f:.0f} s de {dur:.0f} s)', flush=True)
    enc.stdin.close(); enc.wait(); dec.wait()
    print('listo:', a.salida, n, 'cuadros')

if __name__ == '__main__':
    main()
