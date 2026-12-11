"""Arma el video base cortado a partir de una lista de cortes (JSON).

Uso: python herramientas/cortar.py <video_original> <cortes.json> <salida.mp4> [ancho=1440] [alto=2560]

cortes.json: {"segmentos": [[inicio, fin], ...], "zoom": [1.0, 1.18, ...] (opcional)}
- Recorta cada tramo (tiempos del original), escala a vertical (cover) (el color ya viene de color_natural.py)
  a 30 fps, y concatena.
- Audio: fundido de 10 ms en cada borde para que los cortes no hagan clic; voz normalizada a -16 LUFS.
- Escribe <salida>.mapa.json con el inicio de cada tramo en la línea de tiempo nueva.
No modifica el original.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG
FPS = 30


def main():
    src, cortes_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    W = int(sys.argv[4]) if len(sys.argv) > 4 else 1440
    H = int(sys.argv[5]) if len(sys.argv) > 5 else 2560
    segs = json.load(open(cortes_path))["segmentos"]

    # Ajustar cada tramo a fotogramas enteros para que video y audio queden alineados
    tramos, t = [], 0.0
    for a, b in segs:
        n = round((b - a) * FPS)
        b = a + n / FPS
        tramos.append({"src_inicio": a, "src_fin": b, "inicio": t, "dur": n / FPS})
        t += n / FPS

    parts, labels = [], []
    for k, tr in enumerate(tramos):
        a, b, d = tr["src_inicio"], tr["src_fin"], tr["dur"]
        parts.append(
            f"[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS,fps={FPS},"
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"setsar=1[v{k}];"   # el color va antes, con color_natural.py
            f"[0:a]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.01,afade=t=out:st={max(0, d - 0.01):.4f}:d=0.01[a{k}];")
        labels.append(f"[v{k}][a{k}]")
    # Voz: limpieza de graves, compresión suave y normalización a -16 LUFS
    # (el máster final con efectos se lleva a -14 LUFS)
    fc = ("".join(parts) + "".join(labels) + f"concat=n={len(tramos)}:v=1:a=1[v][a0];"
          "[a0]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,"
          "loudnorm=I=-16:TP=-1.5:LRA=7[a]")

    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", src,
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", out]
    subprocess.run(cmd, check=True)
    json.dump({"fps": FPS, "duracion": t, "tramos": tramos},
              open(out + ".mapa.json", "w"), indent=1)
    print(f"ok {out} duracion={t:.2f}s tramos={len(tramos)}")


if __name__ == "__main__":
    main()
