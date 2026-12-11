"""Renderiza el video final con Remotion (subtítulos, gráficos, íconos, sonidos) y deja el audio a -14 LUFS.

Uso: python herramientas/render.py trabajo/<nombre>/plan.json --base trabajo/<nombre>/base.mp4 [--nombre <nombre>]
                                    [--salida resultados/x.mp4] [--desde 0 --hasta 5]  (un tramo, para probar)
- Completa el plan con los valores por defecto (y lo vuelve a guardar así). Si el estilo no fija `zoomOrigen`, mide
  dónde está la cara y centra ahí el zoom; avisa si la barbilla queda cerca de los subtítulos.
- Arma trabajo/<nombre>/public/ con: base.mp4 (el video ya cortado), voz.wav, fonts/ (herramientas/fuentes + estilo/fuentes),
  sfx/ (herramientas/sfx) e iconos/ (estilo/logos + estilo/iconos).
- Sin --salida guarda en resultados/<nombre>_v<N>.mp4 con N = siguiente versión libre (nunca pisa una versión anterior).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, FFPROBE, HERR, NODE, PROYECTO
from cara import medir_cara

REMOTION = os.path.join(HERR, "remotion")
CLI = os.path.join(REMOTION, "node_modules", "@remotion", "cli", "remotion-cli.js")
LISTAS = ["tramos", "palabras", "enfasis", "punches", "blurSalida", "ocultarSubs", "iconos", "datos", "listas",
          "comparaciones", "tarjetasGrandes", "tarjetasSeccion", "destellos", "cta", "sfx"]


def completar(plan, dur_base):
    for k in LISTAS:
        plan.setdefault(k, [])
    plan["video"], plan["audio"] = "base.mp4", "voz.wav"
    plan.setdefault("duracion", dur_base)
    if not plan["tramos"]:
        plan["tramos"] = [{"inicio": 0, "dur": plan["duracion"], "zoom": 1.0}]
    return plan


def ajustar_a_la_cara(plan, base):
    """Si el estilo no fija el punto del zoom, lo pone en la cara (así acercar no la empuja hacia los subtítulos)."""
    est = plan.setdefault("estilo", {})
    m = medir_cara(base, plan["duracion"])
    if m is None:
        return
    nariz, barbilla = m
    if "zoomOrigen" not in est:
        est["zoomOrigen"] = round(nariz, 3)
        print(f"zoom centrado en la cara (altura {nariz:.0%})", flush=True)
    o, z = est["zoomOrigen"], max([t.get("zoom", 1.0) for t in plan["tramos"]] + [1.0])
    barbilla_z = o + (barbilla - o) * z
    subs = (est.get("subtitulos") or {}).get("alto", 0.68)
    if barbilla_z > subs - 0.04:
        print(f"AVISO: la barbilla llega al {barbilla_z:.0%} del alto y los subtítulos están al {subs:.0%}: "
              f"revisa los cuadros; si la tapan, sube la cara con herramientas/encuadrar.py (antes de cortar) o baja estilo.subtitulos.alto.", flush=True)


def copiar_dentro(origen, destino, filtro=lambda f: True):
    if not os.path.isdir(origen):
        return
    os.makedirs(destino, exist_ok=True)
    for f in os.listdir(origen):
        if filtro(f) and os.path.isfile(os.path.join(origen, f)):
            shutil.copyfile(os.path.join(origen, f), os.path.join(destino, f))


def enlazar_o_copiar(a, b):
    if os.path.exists(b):
        os.remove(b)
    try:
        os.link(a, b)
    except OSError:
        shutil.copyfile(a, b)


def siguiente_version(nombre):
    res = os.path.join(PROYECTO, "resultados")
    os.makedirs(res, exist_ok=True)
    vs = [int(m.group(1)) for f in os.listdir(res) if (m := re.fullmatch(re.escape(nombre) + r"_v(\d+)\.mp4", f))]
    return os.path.join(res, f"{nombre}_v{max(vs, default=0) + 1}.mp4")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("--base", required=True); ap.add_argument("--nombre"); ap.add_argument("--salida")
    ap.add_argument("--desde", type=float); ap.add_argument("--hasta", type=float)
    a = ap.parse_args()
    plan_path = os.path.abspath(a.plan)
    carpeta = os.path.dirname(plan_path)
    nombre = a.nombre or os.path.basename(carpeta)
    base = os.path.abspath(a.base)
    dur = float(subprocess.check_output([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base]).decode())

    crudo = json.load(open(plan_path, encoding="utf-8"))
    plan = completar(crudo.get("plan", crudo), dur)
    ajustar_a_la_cara(plan, base)
    json.dump(plan, open(plan_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    pub = os.path.join(carpeta, "public")
    os.makedirs(pub, exist_ok=True)
    enlazar_o_copiar(base, os.path.join(pub, "base.mp4"))
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", base, "-vn", "-c:a", "pcm_s16le", "-ar", "48000",
                    os.path.join(pub, "voz.wav")], check=True)
    copiar_dentro(os.path.join(HERR, "fuentes"), os.path.join(pub, "fonts"), lambda f: f.lower().endswith((".ttf", ".otf", ".woff2")))
    copiar_dentro(os.path.join(PROYECTO, "estilo", "fuentes"), os.path.join(pub, "fonts"), lambda f: f.lower().endswith((".ttf", ".otf", ".woff2")))
    copiar_dentro(os.path.join(HERR, "sfx"), os.path.join(pub, "sfx"), lambda f: f.endswith(".wav"))
    for sub in ("logos", "iconos"):
        copiar_dentro(os.path.join(PROYECTO, "estilo", sub), os.path.join(pub, "iconos"), lambda f: f.lower().endswith((".png", ".svg", ".jpg")))
        copiar_dentro(os.path.join(PROYECTO, "estilo", sub), os.path.join(pub, "logos"), lambda f: f.lower().endswith((".png", ".svg")))

    props = os.path.join(carpeta, "props.json")
    json.dump({"plan": plan}, open(props, "w", encoding="utf-8"), ensure_ascii=False)
    salida = os.path.abspath(a.salida) if a.salida else siguiente_version(nombre)
    tmp = salida + ".render.mp4"
    extra = []
    if a.desde is not None or a.hasta is not None:
        f0 = int(round((a.desde or 0) * 30)); f1 = int(round((a.hasta or plan["duracion"]) * 30)) - 1
        extra.append(f"--frames={f0}-{f1}")
    if os.environ.get("EDITOR_CHROME"):
        extra.append(f"--browser-executable={os.environ['EDITOR_CHROME']}")
    print("renderizando (subtítulos y gráficos)…", flush=True)
    subprocess.run([NODE, CLI, "render", "src/editor/Entrada.tsx", "ReelEditado", tmp, f"--props={props}",
                    f"--public-dir={pub}", "--color-space=bt709", "--log=error", *extra], cwd=REMOTION, check=True)
    # máster de audio: -14 LUFS integrado, pico -1 dBTP (lo que piden Instagram, TikTok y YouTube); la imagen no se recodifica
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", tmp, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1:LRA=9",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", salida], check=True)
    os.remove(tmp)
    print("LISTO:", os.path.relpath(salida, PROYECTO))


if __name__ == "__main__":
    main()
