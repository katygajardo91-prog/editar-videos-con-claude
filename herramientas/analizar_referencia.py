"""Analiza un video de referencia (uno que te gusta): cortes, ritmo, fotogramas y volumen.

Uso: python herramientas/analizar_referencia.py <video> <carpeta_salida> [umbral_escena=0.3]
Deja en la carpeta: resumen.txt (duración, cantidad de cortes, segundos promedio por plano, volumen),
cortes.txt (segundo de cada corte) y frames/ (1 cuadro por segundo, para leer subtítulos y gráficos).
Solo sirve para estudiar el ESTILO; el contenido de otros nunca se copia ni se vuelve a publicar.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE


def main():
    video, out = sys.argv[1], sys.argv[2]
    umbral = sys.argv[3] if len(sys.argv) > 3 else "0.3"
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    dur = float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", video]).decode().strip())
    # 1) cortes
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", video, "-vf", f"select='gt(scene,{umbral})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    cortes = re.findall(r"pts_time:([0-9.]+)", r.stderr)
    open(os.path.join(out, "cortes.txt"), "w").write("\n".join(cortes) + "\n")
    # 2) fotogramas
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", video, "-vf", "fps=1,scale=360:-2",
                    os.path.join(out, "frames", "f_%03d.jpg")], check=True)
    # 3) volumen
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    vol = " ".join(l.strip() for l in r.stderr.splitlines() if re.match(r"\s*(I:|LRA:)", l))
    resumen = (f"duracion={dur:.1f}s cortes={len(cortes)} promedio_plano={dur / (len(cortes) + 1):.2f}s\n"
               f"volumen: {vol}\n")
    open(os.path.join(out, "resumen.txt"), "w", encoding="utf-8").write(resumen)
    print(resumen)


if __name__ == "__main__":
    main()
