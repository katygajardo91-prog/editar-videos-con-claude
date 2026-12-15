"""Revisa el computador e instala todo lo que el kit necesita, dentro de esta carpeta (sin permisos de administrador).

Uso (lo corre Claude Code; la persona no tiene que escribir nada):
    uv run --python 3.12 herramientas/instalar.py            revisa, instala lo que falte y hace una prueba
    uv run --python 3.12 herramientas/instalar.py --revisar  solo revisa y dice qué falta (no instala nada)

Qué instala (todo gratis):
  - Node.js portátil en herramientas/.node (solo si el computador no tiene Node 18 o más nuevo)
  - Python 3.12 + faster-whisper, numpy y OpenCV en herramientas/.venv
  - ffmpeg y ffprobe (paquetes de npm) en herramientas/node_modules
  - Remotion en herramientas/remotion/node_modules y su navegador para renderizar
  - Fuentes libres (Inter, Instrument Serif, Caveat Brush; licencia SIL OFL) en herramientas/fuentes
  - Modelos de detección de cara y persona (OpenCV Zoo; MIT y Apache 2.0) en herramientas/modelos
  - Efectos de sonido propios (los genera ffmpeg) en herramientas/sfx
  - El modelo de transcripción de Whisper (se guarda en la caché del usuario)
Al final hace una prueba de 2 segundos (video con subtítulo y sonido) y escribe «TODO LISTO».
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

HERR = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(HERR)
WIN = os.name == "nt"
MAC = sys.platform == "darwin"
VENV_PY = os.path.join(HERR, ".venv", "Scripts", "python.exe") if WIN else os.path.join(HERR, ".venv", "bin", "python")
NODE_LOCAL = os.path.join(HERR, ".node")
MODELO_WHISPER = "medium"

FUENTES = {
    "Inter.ttf": "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
    "InstrumentSerif-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf",
    "InstrumentSerif-Italic.ttf": "https://github.com/google/fonts/raw/main/ofl/instrumentserif/InstrumentSerif-Italic.ttf",
    "CaveatBrush-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/caveatbrush/CaveatBrush-Regular.ttf",
    "OFL-Inter.txt": "https://github.com/google/fonts/raw/main/ofl/inter/OFL.txt",
    "OFL-InstrumentSerif.txt": "https://github.com/google/fonts/raw/main/ofl/instrumentserif/OFL.txt",
    "OFL-CaveatBrush.txt": "https://github.com/google/fonts/raw/main/ofl/caveatbrush/OFL.txt",
    # formato mitad y mitad: píldoras en mayúsculas (Montserrat) y textos grandes (Anton)
    "Montserrat.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    "Anton-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
    "OFL-Montserrat.txt": "https://github.com/google/fonts/raw/main/ofl/montserrat/OFL.txt",
    "OFL-Anton.txt": "https://github.com/google/fonts/raw/main/ofl/anton/OFL.txt",
}
ZOO = "https://github.com/opencv/opencv_zoo/raw/refs/heads/main/models"
MODELOS = {
    "face_detection_yunet_2026may.onnx": f"{ZOO}/face_detection_yunet/face_detection_yunet_2026may.onnx",
    "human_segmentation_pphumanseg_2023mar.onnx": f"{ZOO}/human_segmentation_pphumanseg/human_segmentation_pphumanseg_2023mar.onnx",
    "LICENCIA-yunet.txt": f"{ZOO}/face_detection_yunet/LICENSE",
    "LICENCIA-pphumanseg.txt": f"{ZOO}/human_segmentation_pphumanseg/LICENSE",
}


def paso(n, texto):
    print(f"\n== {n}. {texto}", flush=True)


def ok(texto):
    print(f"   ✓ {texto}", flush=True)


def falta(texto):
    print(f"   ✗ {texto}", flush=True)


def correr(cmd, **kw):
    kw.setdefault("check", True)
    return subprocess.run([str(c) for c in cmd], **kw)


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "editar-videos-con-claude/1.0"})
    tmp = destino + ".parcial"
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(tmp, destino)


# ---------------------------------------------------------------- Node
def node_local():
    if WIN:
        return os.path.join(NODE_LOCAL, "node.exe"), os.path.join(NODE_LOCAL, "node_modules", "npm", "bin", "npm-cli.js")
    return os.path.join(NODE_LOCAL, "bin", "node"), os.path.join(NODE_LOCAL, "lib", "node_modules", "npm", "bin", "npm-cli.js")


def version_node(node):
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
        return int(v.lstrip("v").split(".")[0]), v
    except Exception:
        return 0, ""


def buscar_node():
    """Devuelve (node, npm_cli o None) usables: primero el portátil del kit, después el del sistema."""
    n, npm = node_local()
    if os.path.exists(n) and version_node(n)[0] >= 18:
        return n, npm
    sis = shutil.which("node")
    if sis and version_node(sis)[0] >= 18 and not os.environ.get("EDITAR_NODE_PORTATIL"):
        return sis, None
    return None, None


def instalar_node():
    idx = json.load(urllib.request.urlopen("https://nodejs.org/dist/index.json", timeout=60))
    v = next(x["version"] for x in idx if x.get("lts"))
    arq = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    so = "darwin" if MAC else ("win" if WIN else "linux")
    nombre = f"node-{v}-{so}-{arq}"
    url = f"https://nodejs.org/dist/{v}/{nombre}.{'zip' if WIN else 'tar.gz'}"
    print(f"   descargando Node.js {v} (portátil, unos 50 MB)…", flush=True)
    with tempfile.TemporaryDirectory() as td:
        arch = os.path.join(td, "node" + (".zip" if WIN else ".tar.gz"))
        bajar(url, arch)
        if WIN:
            zipfile.ZipFile(arch).extractall(td)
        else:
            with tarfile.open(arch) as t:
                if hasattr(tarfile, "data_filter"):
                    t.extractall(td, filter="data")
                else:
                    t.extractall(td)
        if os.path.exists(NODE_LOCAL):
            shutil.rmtree(NODE_LOCAL)
        shutil.move(os.path.join(td, nombre), NODE_LOCAL)


def npm(node, npm_cli, args, cwd):
    if npm_cli:
        cmd = [node, npm_cli, *args]
    else:
        cmd = [shutil.which("npm") or "npm", *args]
    env = dict(os.environ)
    env["PATH"] = os.path.dirname(node) + os.pathsep + env.get("PATH", "")
    correr(cmd, cwd=cwd, env=env)


# ---------------------------------------------------------------- revisión
def revisar():
    estado = {}
    print(f"Sistema: {platform.system()} {platform.release()} ({platform.machine()})")
    libre = shutil.disk_usage(PROYECTO).free / 1e9
    estado["disco"] = libre >= 6
    (ok if estado["disco"] else falta)(f"espacio libre: {libre:.0f} GB (hacen falta unos 6 GB)")
    node, _ = buscar_node()
    estado["node"] = bool(node)
    (ok if node else falta)(f"Node.js: {version_node(node)[1] if node else 'no está (se instala uno portátil dentro de la carpeta)'}")
    estado["python"] = os.path.exists(VENV_PY)
    (ok if estado["python"] else falta)("Python con faster-whisper y OpenCV" + ("" if estado["python"] else ": falta"))
    estado["ffmpeg"] = os.path.isdir(os.path.join(HERR, "node_modules", "ffmpeg-static"))
    (ok if estado["ffmpeg"] else falta)("ffmpeg" + ("" if estado["ffmpeg"] else ": falta"))
    estado["remotion"] = os.path.exists(os.path.join(HERR, "remotion", "node_modules", "@remotion", "cli", "remotion-cli.js"))
    (ok if estado["remotion"] else falta)("Remotion" + ("" if estado["remotion"] else ": falta"))
    estado["fuentes"] = all(os.path.exists(os.path.join(HERR, "fuentes", f)) for f in FUENTES)
    (ok if estado["fuentes"] else falta)("fuentes libres" + ("" if estado["fuentes"] else ": faltan"))
    estado["modelos"] = all(os.path.exists(os.path.join(HERR, "modelos", f)) for f in MODELOS)
    (ok if estado["modelos"] else falta)("modelos de cara" + ("" if estado["modelos"] else ": faltan"))
    estado["sfx"] = os.path.exists(os.path.join(HERR, "sfx", "pop.wav"))
    (ok if estado["sfx"] else falta)("efectos de sonido" + ("" if estado["sfx"] else ": faltan"))
    return estado


# ---------------------------------------------------------------- instalación
def instalar(estado):
    paso(1, "Node.js (para Remotion y los editores)")
    node, npm_cli = buscar_node()
    if not node:
        instalar_node()
        node, npm_cli = buscar_node()
    ok(f"Node.js {version_node(node)[1]}")

    paso(2, "Python 3.12 + transcripción (faster-whisper) + OpenCV")
    uv = os.environ.get("UV") or shutil.which("uv")
    if not os.path.exists(VENV_PY):
        if uv:
            correr([uv, "venv", "--python", "3.12", os.path.join(HERR, ".venv")])
        else:
            correr([sys.executable, "-m", "venv", os.path.join(HERR, ".venv")])
    req = os.path.join(HERR, "requirements.txt")
    if uv:
        correr([uv, "pip", "install", "--python", VENV_PY, "-r", req])
    else:
        correr([VENV_PY, "-m", "pip", "install", "--upgrade", "pip"])
        correr([VENV_PY, "-m", "pip", "install", "-r", req])
    ok("Python listo")

    paso(3, "ffmpeg y ffprobe")
    npm(node, npm_cli, ["install", "--no-fund", "--no-audit"], HERR)
    ff = os.path.join(HERR, "node_modules", "ffmpeg-static", "ffmpeg" + (".exe" if WIN else ""))
    if not os.path.exists(ff):  # npm nuevo puede saltarse el script que baja ffmpeg: se corre a mano
        correr([node, "install.js"], cwd=os.path.join(HERR, "node_modules", "ffmpeg-static"))
    if not os.path.exists(ff):
        raise SystemExit("No se pudo descargar ffmpeg. Revisa la conexión a internet y vuelve a correr el instalador.")
    ok("ffmpeg listo")

    paso(4, "Remotion (subtítulos animados y gráficos)")
    npm(node, npm_cli, ["install", "--no-fund", "--no-audit"], os.path.join(HERR, "remotion"))
    cli = os.path.join(HERR, "remotion", "node_modules", "@remotion", "cli", "remotion-cli.js")
    correr([node, cli, "browser", "ensure"], cwd=os.path.join(HERR, "remotion"))
    ok("Remotion listo")

    paso(5, "Fuentes libres (licencia SIL OFL)")
    os.makedirs(os.path.join(HERR, "fuentes"), exist_ok=True)
    for f, url in FUENTES.items():
        d = os.path.join(HERR, "fuentes", f)
        if not os.path.exists(d):
            bajar(url, d)
    ok("Inter, Instrument Serif y Caveat Brush")

    paso(6, "Modelos de detección de cara y persona (OpenCV Zoo)")
    os.makedirs(os.path.join(HERR, "modelos"), exist_ok=True)
    for f, url in MODELOS.items():
        d = os.path.join(HERR, "modelos", f)
        if not os.path.exists(d):
            bajar(url, d)
    ok("modelos listos")

    paso(7, "Efectos de sonido (se crean aquí mismo, son tuyos)")
    correr([VENV_PY, os.path.join(HERR, "generar_sfx.py")])

    paso(8, f"Modelo de transcripción Whisper «{MODELO_WHISPER}» (se descarga una vez, ~1,5 GB)")
    correr([VENV_PY, "-c", f"from faster_whisper import WhisperModel; WhisperModel('{MODELO_WHISPER}', device='cpu', compute_type='int8'); print('   ✓ Whisper listo')"])
    return node


def prueba(node):
    paso(9, "Prueba de 2 segundos (video + subtítulo + sonido + render)")
    sys.path.insert(0, HERR)
    from comun import FFMPEG
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "base.mp4")
        correr([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=2", "-f", "lavfi",
                "-i", "sine=f=220:d=2:sample_rate=48000", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", base])
        plan = {"duracion": 2, "tramos": [{"inicio": 0, "dur": 1, "zoom": 1.0}, {"inicio": 1, "dur": 1, "zoom": 1.18}],
                "palabras": [{"p": "¡Todo", "i": 0.1, "f": 0.6, "tramo": 0}, {"p": "listo!", "i": 0.6, "f": 1.4, "tramo": 0}],
                "enfasis": [1], "sfx": [{"t": 0.6, "nombre": "pop", "vol": 0.2}], "acento": "#7FB3FF"}
        carpeta = os.path.join(td, "prueba")
        os.makedirs(carpeta)
        json.dump(plan, open(os.path.join(carpeta, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False)
        salida = os.path.join(td, "prueba.mp4")
        env = dict(os.environ)
        env["PATH"] = os.path.dirname(node) + os.pathsep + env.get("PATH", "")
        correr([VENV_PY, os.path.join(HERR, "render.py"), os.path.join(carpeta, "plan.json"), "--base", base, "--salida", salida], env=env)
        if not os.path.exists(salida) or os.path.getsize(salida) < 10_000:
            raise SystemExit("La prueba no generó el video.")
        os.makedirs(os.path.join(PROYECTO, "trabajo"), exist_ok=True)
        shutil.copyfile(salida, os.path.join(PROYECTO, "trabajo", "prueba-instalacion.mp4"))
    ok("prueba OK: trabajo/prueba-instalacion.mp4")


def main():
    print("Revisando tu computador…")
    estado = revisar()
    if "--revisar" in sys.argv:
        print("\nLISTO PARA USAR" if all(estado.values()) else "\nFALTAN COSAS: corre el instalador sin --revisar")
        return
    if not estado["disco"]:
        raise SystemExit("No hay espacio suficiente (hacen falta unos 6 GB libres).")
    node = instalar(estado)
    prueba(node)
    print("\nTODO LISTO. Ya puedes poner tus videos en «videos sin editar» y pedirle a Claude que los edite.")


if __name__ == "__main__":
    main()
