"""Dónde está la cara en un video vertical (fracción del alto), con el detector YuNet que usa el motor de color.

medir_cara(video) -> (nariz, barbilla) o None si no encuentra cara:
  nariz = altura mediana de la nariz; barbilla = percentil 90 del borde de abajo de la cara (0 = arriba, 1 = abajo).
medir_cara(video, frente=True) -> (nariz, barbilla, frente) con frente = percentil 10 del borde de arriba de la cara.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE, HERR


def duracion(video):
    return float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", video]).decode())


def medir_cara(video, dur=None, n=7, frente=False):
    try:
        import numpy as np
        sys.path.insert(0, os.path.join(HERR, "color"))
        import motor as M
    except Exception:
        return None
    dur = dur or duracion(video)
    narices, barbillas, frentes = [], [], []
    for k in range(n):
        t = dur * (k + 0.5) / n
        raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                              "-vf", "scale=1080:1920", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                             capture_output=True).stdout
        if len(raw) != 1080 * 1920 * 3:
            continue
        c = M.detectar_cara(np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3))
        if c is not None:
            narices.append(float(c["pts"][2][1]) / 1920)
            barbillas.append(float(c["caja"][1] + c["caja"][3]) / 1920)
            frentes.append(float(c["caja"][1]) / 1920)
    if not narices:
        return None
    if frente:
        return float(np.median(narices)), float(np.percentile(barbillas, 90)), float(np.percentile(frentes, 10))
    return float(np.median(narices)), float(np.percentile(barbillas, 90))


if __name__ == "__main__":
    m = medir_cara(sys.argv[1])
    print("sin cara" if m is None else f"nariz {m[0]:.0%}  barbilla {m[1]:.0%}")
