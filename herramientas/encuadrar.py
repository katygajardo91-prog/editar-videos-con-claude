"""Sube la cara en el cuadro cuando quedó muy abajo (así los subtítulos y paneles no le tapan la boca ni el mentón).

Uso: python herramientas/encuadrar.py <video_color.mp4> <salida.mp4> [--nariz 0.42] [--escala 1.2]
- Mide dónde está la nariz (herramientas/cara.py). Si está más abajo que --nariz (42 % del alto por defecto),
  acerca el video lo justo y recorta dejando fijo el borde de abajo: la cara sube sin cortar la cabeza.
  Con --escala se fuerza el acercamiento (1,0–1,4). Máximo 1,4 para no perder nitidez.
- Si no hace falta, lo dice y no crea nada (sigue usando el mismo video).
- Usar ANTES de cortar.py: el resultado pasa a ser la fuente (también la del editor de montaje). No toca el original.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE
from cara import medir_cara


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("salida")
    ap.add_argument("--nariz", type=float, default=0.42); ap.add_argument("--escala", type=float)
    a = ap.parse_args()
    if a.escala:
        e = a.escala
    else:
        m = medir_cara(a.entrada)
        if m is None:
            print("no encontré una cara: no hace falta encuadrar"); return
        nariz = m[0]
        if nariz <= a.nariz + 0.01:
            print(f"la cara ya está bien arriba (nariz al {nariz:.0%}): no hace falta encuadrar"); return
        e = (1 - a.nariz) / (1 - nariz)
        print(f"nariz al {nariz:.0%} -> acerco x{min(e, 1.4):.2f} para dejarla al {1 - min(e, 1.4) * (1 - nariz):.0%}")
    e = max(1.0, min(e, 1.4))
    w, h = map(int, subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height", "-of", "csv=p=0", a.entrada]).decode().split(",")[:2])
    W, H = int(round(w * e / 2) * 2), int(round(h * e / 2) * 2)
    vf = f"scale={W}:{H}:flags=lanczos,crop={w}:{h}:{(W - w) // 2}:{H - h},setsar=1"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", a.entrada, "-vf", vf,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                    "-c:a", "copy", a.salida], check=True)
    print(f"listo: {a.salida}")


if __name__ == "__main__":
    main()
