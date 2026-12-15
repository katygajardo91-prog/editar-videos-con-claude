"""Tomas: varios videos con el mismo nombre y un número (Clase1.mov, Clase2.mov…) son tomas del MISMO video.

1) Ver qué videos van juntos:
     python herramientas/tomas.py listar "videos sin editar"
   Agrupa por el nombre sin el número final (1 o 2 cifras: «Clase 1», «clase_02», «Clase3»). Los nombres de cámara
   con números largos (IMG_8301) NO se agrupan: son videos distintos.
   También lista los audios aparte (m4a, mp3, wav…) y marca como «voz en off» los audios y los videos cuyo nombre
   dice «voz off», «vozoff» o «voz en off»: esa parte se arma con herramientas/armar_fuente.py y lleva animaciones.

2) Juntar las mejores partes en un solo video con color (después de transcribir cada toma y elegir los trozos):
     python herramientas/tomas.py juntar trabajo/<nombre>/tomas.json trabajo/<nombre>/<nombre>_color.mp4 [--procesos 2]
   tomas.json:
     {"fuentes": {"1": "videos sin editar/Clase1.mov", "2": "videos sin editar/Clase2.mov"},
      "planes_color": {"1": "trabajo/Clase/color/plan1.json", "2": "trabajo/Clase/color/plan2.json"},
      "modulos": "ABCDE", "estilo": "estilo 1",
      "trozos": [{"toma": "2", "desde": 0.40, "hasta": 6.10, "nota": "gancho, último intento"},
                 {"toma": "1", "desde": 12.0, "hasta": 31.5}]}
   Cada trozo se pasa por el motor de color (con el plan de SU toma) y se pegan en orden. Los tiempos son los del
   archivo original de cada toma (los de su transcripción). Sin «planes_color», el plan se calcula solo.
   «estilo» = carpeta de estilo cuyo perfil de color se usa («estilo 1» por defecto).
   El resultado es la fuente para cortar silencios (cortar.py), igual que si fuera un solo video.
Nunca modifica los originales.
"""
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, PROYECTO

VIDEOS = re.compile(r"\.(mov|mp4|m4v|mkv|avi|webm|hevc|m4a|mp3|wav|aac|aif|aiff|caf|ogg|opus|flac)$", re.I)
AUDIOS = re.compile(r"\.(m4a|mp3|wav|aac|aif|aiff|caf|ogg|opus|flac)$", re.I)
VOZ_OFF = re.compile(r"voz[\s_\-.]*(en[\s_\-.]*)?off|voice[\s_\-.]*over", re.I)
NUM_FINAL = re.compile(r"^(.*?)[\s_\-.]*\(?(\d{1,2})\)?$")


def grupos(carpeta):
    g = defaultdict(list)
    for f in sorted(os.listdir(carpeta)):
        if not VIDEOS.search(f) or f.startswith("."):
            continue
        base = os.path.splitext(f)[0]
        m = NUM_FINAL.match(base)
        if m and m.group(1).strip():
            g[m.group(1).strip()].append((int(m.group(2)), f))
        else:
            g[base].append((0, f))
    out = {}
    for nombre, lista in g.items():
        if len(lista) == 1 and lista[0][0] != 0:  # un solo archivo con número: es un video suelto
            out[os.path.splitext(lista[0][1])[0]] = [lista[0][1]]
        else:
            out[nombre] = [f for _, f in sorted(lista)]
    return out


def p(x):
    return x if os.path.isabs(x) else os.path.join(PROYECTO, x)


def _render_trozo(args):
    k, fuente, plan_json, modulos, desde, hasta, salida, perfil_json = args
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "color"))
    import color_natural as C
    import motor as M
    perfil = json.load(open(perfil_json, encoding="utf-8"))
    if plan_json and os.path.exists(plan_json):
        plan = json.load(open(plan_json, encoding="utf-8"))
    else:
        plan = M.planificar(fuente, perfil, verbose=False)
        if plan_json:
            os.makedirs(os.path.dirname(plan_json), exist_ok=True)
            json.dump(plan, open(plan_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = C.render(fuente, salida, perfil, plan, modulos, desde, hasta, log=False)
    return f"trozo {k}: {n} cuadros"


def juntar(cfg_json, salida, procesos=2):
    cfg = json.load(open(cfg_json, encoding="utf-8"))
    dir_trozos = os.path.join(os.path.dirname(p(salida)), "trozos")
    os.makedirs(dir_trozos, exist_ok=True)
    modulos = cfg.get("modulos", "ABCDE")
    from comun import perfil_color
    perfil_json = perfil_color(cfg.get("estilo"))
    # el plan de color se calcula una vez por toma (antes de repartir el trabajo)
    planes = {t: p(v) for t, v in cfg.get("planes_color", {}).items()}
    for t in {tr["toma"] for tr in cfg["trozos"]}:
        if t not in planes:
            planes[t] = os.path.join(os.path.dirname(p(salida)), "color", f"plan{t}.json")
        if not os.path.exists(planes[t]):
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "color"))
            import color_natural as C
            import motor as M
            print(f"analizando el color de la toma {t}…", flush=True)
            plan = M.planificar(p(cfg["fuentes"][t]), json.load(open(perfil_json, encoding="utf-8")), verbose=False)
            os.makedirs(os.path.dirname(planes[t]), exist_ok=True)
            json.dump(plan, open(planes[t], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    trabajos, archivos = [], []
    for k, tr in enumerate(cfg["trozos"]):
        out = os.path.join(dir_trozos, f"{k:02d}.mp4")
        archivos.append(out)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            print(f"trozo {k}: ya estaba", flush=True)
            continue
        trabajos.append((k, p(cfg["fuentes"][tr["toma"]]), planes[tr["toma"]], modulos, float(tr["desde"]), float(tr["hasta"]), out, perfil_json))
    if trabajos:
        print(f"coloreando {len(trabajos)} trozos (puede tardar varios minutos)…", flush=True)
        with ProcessPoolExecutor(max_workers=max(1, procesos)) as ex:
            for r in ex.map(_render_trozo, trabajos):
                print(r, flush=True)
    entradas, filtros, etiquetas = [], [], []
    for k, a in enumerate(archivos):
        entradas += ["-i", a]
        filtros.append(f"[{k}:v]setsar=1,fps=30[v{k}];[{k}:a]aresample=48000,afade=t=in:d=0.01[a{k}];")
        etiquetas.append(f"[v{k}][a{k}]")
    fc = "".join(filtros) + "".join(etiquetas) + f"concat=n={len(archivos)}:v=1:a=1[v][a]"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *entradas, "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", p(salida)], check=True)
    # mapa: dónde quedó cada trozo en el video unido (para volver a los tiempos originales si hace falta)
    mapa, t = [], 0.0
    for tr in cfg["trozos"]:
        d = float(tr["hasta"]) - float(tr["desde"])
        mapa.append({"toma": tr["toma"], "desde": tr["desde"], "hasta": tr["hasta"], "inicio": round(t, 3)})
        t += d
    json.dump({"trozos": mapa, "duracion": round(t, 3)}, open(p(salida) + ".tomas.json", "w", encoding="utf-8"), indent=1)
    print(f"listo: {salida} ({t:.1f} s, {len(archivos)} trozos)")


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("listar", "juntar"):
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "listar":
        for nombre, archivos in grupos(p(sys.argv[2])).items():
            audio = all(AUDIOS.search(f) for f in archivos)
            tipo = (f"{len(archivos)} tomas" if len(archivos) > 1 else ("audio suelto" if audio else "video suelto"))
            if audio or VOZ_OFF.search(nombre):
                tipo += " · VOZ EN OFF (va con animaciones)"
            print(f"{nombre}: {tipo} -> {', '.join(archivos)}")
    else:
        procesos = int(sys.argv[sys.argv.index("--procesos") + 1]) if "--procesos" in sys.argv else 2
        juntar(sys.argv[2], sys.argv[3], procesos)


if __name__ == "__main__":
    main()
