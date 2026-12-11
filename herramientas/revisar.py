"""Hoja de fotogramas para revisar un video (Claude la mira antes de entregar).

Uso: python herramientas/revisar.py <video> <salida.jpg> <t1> <t2> ...   (segundos; 6 columnas)
     python herramientas/revisar.py <video> <salida.jpg> --cada 3          (un cuadro cada 3 s)
Cada cuadro lleva escrito su segundo arriba a la izquierda.
"""
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE


def cuadro(video, t, ancho=360):
    raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                          "-vf", f"scale={ancho}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
                         check=True, capture_output=True).stdout
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    txt = f"{t:g} s"
    cv2.putText(img, txt, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 5)
    cv2.putText(img, txt, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    return img


def main():
    video, salida, resto = sys.argv[1], sys.argv[2], sys.argv[3:]
    if resto[:1] == ["--cada"]:
        dur = float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", video]).decode().strip())
        paso = float(resto[1])
        tiempos = list(np.arange(0.5, dur, paso).round(2))
    else:
        tiempos = [float(t) for t in resto]
    ims = [cuadro(video, t) for t in tiempos]
    h, w = ims[0].shape[:2]
    cols = 6
    filas = []
    for i in range(0, len(ims), cols):
        fila = ims[i:i + cols]
        fila += [np.zeros((h, w, 3), np.uint8)] * (cols - len(fila))
        filas.append(np.hstack([cv2.resize(x, (w, h)) for x in fila]))
    cv2.imwrite(salida, np.vstack(filas), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(salida)


if __name__ == "__main__":
    main()
