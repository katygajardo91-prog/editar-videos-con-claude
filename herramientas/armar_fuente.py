"""Une partes grabadas a cámara y partes con voz en off (audio aparte) en UN solo video fuente.

La voz en off no tiene imagen: su parte queda con fondo oscuro y encima van animaciones a pantalla completa
(Reel.tsx, `plan.escenas` con zona 'completa'). Como todo queda en una sola fuente, el resto del kit funciona igual:
transcribir.py, cortes, cortar.py, remapear_palabras.py, render.py y el editor de montaje.

Uso: python herramientas/armar_fuente.py trabajo/<nombre>/partes.json trabajo/<nombre>/<nombre>_color.mp4

partes.json (en el orden en que van en el video; tiempos del archivo de cada parte, en segundos):
  {"partes": [
    {"tipo": "camara", "archivo": "trabajo/Clase/Clase_camara_color.mp4", "desde": 0.0, "hasta": 9.5, "nota": "gancho"},
    {"tipo": "voz", "archivo": "videos sin editar/Clase voz off.m4a", "desde": 0.2, "hasta": 31.0},
    {"tipo": "camara", "archivo": "trabajo/Clase/Clase_camara_color.mp4", "desde": 40.1, "hasta": 46.0, "nota": "cierre"}
  ]}
- «camara»: un video que ya pasó por el color (color_natural.py, tomas.py o recortar_persona.py).
- «voz»: un audio (m4a, mp3, wav…) o un video del que solo se usa el sonido (por ejemplo «Clase VozOFF.MOV»).
  Sin «desde»/«hasta» se usa entero.
- Cada parte se lleva a −16 LUFS para que la voz en off y la cámara suenen igual de fuerte.
Escribe también <salida>.partes.json: dónde quedó cada parte en la fuente (para poner las escenas en la voz en off).
No modifica los originales.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE, PROYECTO

W, H, FPS = 1080, 1920, 30
FONDO = "0x121117"


def ruta(x):
    return x if os.path.isabs(x) else os.path.join(PROYECTO, x)


def duracion(f):
    return float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())


def main():
    cfg_path, salida = sys.argv[1], ruta(sys.argv[2])
    cfg = json.load(open(ruta(cfg_path), encoding="utf-8"))
    entradas, filtros, etiquetas, mapa, t = [], [], [], [], 0.0
    for k, p in enumerate(cfg["partes"]):
        f = ruta(p["archivo"])
        a = float(p.get("desde", 0.0))
        b = float(p["hasta"]) if p.get("hasta") is not None else duracion(f)
        n = round((b - a) * FPS)
        d = n / FPS
        entradas += ["-ss", f"{a:.4f}", "-t", f"{d:.4f}", "-i", f]
        audio = (f"[{k}:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=mono,atrim=end={d:.4f},"
                 f"apad=whole_dur={d:.4f},loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000,"
                 f"afade=t=in:d=0.01,afade=t=out:st={max(0, d - 0.01):.4f}:d=0.01[a{k}];")
        if p["tipo"] == "camara":
            video = (f"[{k}:v]setpts=PTS-STARTPTS,fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,"
                     f"crop={W}:{H},setsar=1,trim=end_frame={n}[v{k}];")
        elif p["tipo"] == "voz":
            video = f"color=c={FONDO}:s={W}x{H}:r={FPS}:d={d:.4f},setsar=1,format=yuv420p[v{k}];"
        else:
            raise SystemExit(f"Parte {k}: tipo «{p['tipo']}» desconocido (usa «camara» o «voz»)")
        filtros.append(video + audio)
        etiquetas.append(f"[v{k}][a{k}]")
        mapa.append({"parte": k, "tipo": p["tipo"], "archivo": p["archivo"], "src_inicio": a, "src_fin": a + d,
                     "inicio": round(t, 4), "fin": round(t + d, 4), "nota": p.get("nota", "")})
        t += d
    fc = "".join(filtros) + "".join(etiquetas) + f"concat=n={len(etiquetas)}:v=1:a=1[v][a]"
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *entradas, "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", salida], check=True)
    json.dump({"duracion": round(t, 4), "partes": mapa}, open(salida + ".partes.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for m in mapa:
        print(f"{m['tipo']:6s} {m['inicio']:7.2f}–{m['fin']:7.2f}  {os.path.basename(m['archivo'])} {m['nota']}")
    print(f"listo: {salida} ({t:.2f} s)")


if __name__ == "__main__":
    main()
