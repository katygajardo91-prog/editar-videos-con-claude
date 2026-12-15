"""Analiza un video de referencia (uno que te gusta): cortes, ritmo, formato, fotogramas y volumen.

Uso: python herramientas/analizar_referencia.py "estilo 2/<video>" trabajo/_referencias/estilo-2/<n> [umbral_escena=0.3]
Deja en la carpeta: resumen.txt (duración, cantidad de cortes, segundos promedio por plano, formato, volumen),
cortes.txt (segundo de cada corte) y frames/ (1 cuadro por segundo, para leer subtítulos y gráficos).
Formato: «pantalla completa» (la persona habla a cámara ocupando el cuadro), «mitad» (la persona abajo y
animaciones arriba) o «sin persona». Es una pista: confírmalo mirando los cuadros.
Solo sirve para estudiar el ESTILO; el contenido de otros nunca se copia ni se vuelve a publicar.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE, HERR


def formato(video, dur, n=24):
    """Pista del formato: dónde está la cara y si hay una línea horizontal fija que parte el cuadro en dos."""
    try:
        import cv2
        import numpy as np
    except Exception:
        return "sin datos (falta OpenCV)"
    det = cv2.FaceDetectorYN.create(os.path.join(HERR, "modelos", "face_detection_yunet_2026may.onnx"), "", (270, 480), 0.7)
    caras, bordes, vistos = [], [], 0
    for k in range(n):
        t = dur * (k + 0.5) / n
        raw = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf",
                              "scale=270:480:force_original_aspect_ratio=increase,crop=270:480", "-f", "rawvideo",
                              "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(raw) != 270 * 480 * 3:
            continue
        vistos += 1
        img = np.frombuffer(raw, np.uint8).reshape(480, 270, 3)
        _, f = det.detect(img)
        if f is not None:
            f = max(f, key=lambda r: r[2] * r[3])
            caras.append(((f[1] + f[3] / 2) / 480, f[3] / 480))
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        bordes.append(np.abs(np.diff(g, axis=0)).mean(1))
    if not vistos:
        return "sin datos"
    perfil = np.median(np.array(bordes), axis=0)
    zona = perfil[int(480 * 0.33):int(480 * 0.67)]
    linea = float(zona.max() / (np.median(perfil) + 1e-3))
    altura_linea = (int(480 * 0.33) + int(zona.argmax())) / 480
    con_cara = len(caras) / vistos
    if con_cara < 0.3:
        return f"sin persona la mayor parte (cara en {con_cara:.0%} de los cuadros)"
    cy = float(np.median([c[0] for c in caras])); alto = float(np.median([c[1] for c in caras]))
    datos = f"cara en {con_cara:.0%} de los cuadros, centro de la cara al {cy:.0%} del alto, cara de {alto:.0%} del alto"
    if cy > 0.55 or (linea > 4 and cy > altura_linea):
        extra = f", línea fija al {altura_linea:.0%}" if linea > 4 else ""
        return f"mitad (persona abajo, animaciones arriba): {datos}{extra}"
    return f"pantalla completa (hablando a cámara): {datos}"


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
               f"formato: {formato(video, dur)}\n"
               f"volumen: {vol}\n")
    open(os.path.join(out, "resumen.txt"), "w", encoding="utf-8").write(resumen)
    print(resumen)


if __name__ == "__main__":
    main()
