"""Rutas compartidas por todas las herramientas (funciona igual en Mac y en Windows).

Uso desde otro script de herramientas/:
    from comun import FFMPEG, FFPROBE, PYTHON, HERR, PROYECTO, PERFIL_COLOR, carpeta_estilo, perfil_color
"""
import os
import platform
import re
import shutil
import sys

HERR = os.path.dirname(os.path.abspath(__file__))          # carpeta herramientas/
PROYECTO = os.path.dirname(HERR)                          # carpeta del proyecto
ES_WINDOWS = os.name == "nt"
EXE = ".exe" if ES_WINDOWS else ""


def _ffprobe_static():
    so = {"darwin": "darwin", "win32": "win32"}.get(sys.platform, "linux")
    maq = platform.machine().lower()
    arq = "arm64" if maq in ("arm64", "aarch64") else ("ia32" if maq in ("x86", "i386", "i686") else "x64")
    return os.path.join(HERR, "node_modules", "ffprobe-static", "bin", so, arq, "ffprobe" + EXE)


def _o_sistema(ruta, nombre):
    return ruta if os.path.exists(ruta) else (shutil.which(nombre) or nombre)


FFMPEG = _o_sistema(os.path.join(HERR, "node_modules", "ffmpeg-static", "ffmpeg" + EXE), "ffmpeg")
FFPROBE = _o_sistema(_ffprobe_static(), "ffprobe")
PYTHON = os.path.join(HERR, ".venv", "Scripts", "python.exe") if ES_WINDOWS else os.path.join(HERR, ".venv", "bin", "python")
if not os.path.exists(PYTHON):
    PYTHON = sys.executable

# ---------------------------------------------------------------- carpetas de estilo
# Hay dos carpetas de estilo («estilo 1» y «estilo 2»); cada persona decide qué referencias pone en cada una.
# Cada carpeta puede tener además: logos/, iconos/, fuentes/ y perfil-color.json.
# La carpeta antigua «estilo/» (versiones anteriores del kit) se sigue leyendo como respaldo.
CARPETAS_ESTILO = ["estilo 1", "estilo 2"]
ESTILO_POR_DEFECTO = "estilo 1"


def carpeta_estilo(nombre=None):
    """Ruta de la carpeta de estilo elegida. Acepta «estilo 2», «estilo2», «2» o una ruta. Por defecto «estilo 1»."""
    n = str(nombre or os.environ.get("EDITAR_ESTILO") or ESTILO_POR_DEFECTO).strip().strip("/\\")
    if os.path.isabs(n):
        return n
    if n.isdigit():
        n = f"estilo {n}"
    m = re.fullmatch(r"estilo[\s_-]*(\d+)", n, re.I)
    if m:
        n = f"estilo {m.group(1)}"
    return os.path.join(PROYECTO, n)


def carpetas_recursos(sub, nombre=None):
    """Carpetas donde buscar logos/, iconos/ o fuentes/: primero la del estilo elegido, después las otras
    (así un logo guardado en «estilo 1» también sirve en «estilo 2»). Solo las que existen."""
    elegida = carpeta_estilo(nombre)
    todas = [elegida] + [os.path.join(PROYECTO, c) for c in CARPETAS_ESTILO + ["estilo"]]
    vistas, salida = set(), []
    for c in todas:
        d = os.path.join(c, sub)
        if os.path.normcase(d) not in vistas and os.path.isdir(d):
            vistas.add(os.path.normcase(d)); salida.append(d)
    return salida


def perfil_color(nombre=None):
    """Perfil de color de la carpeta elegida (perfil-color.json) si la persona lo definió; si no, el neutro del kit."""
    for c in (carpeta_estilo(nombre), os.path.join(PROYECTO, "estilo") if nombre is None else None):
        if c and os.path.exists(os.path.join(c, "perfil-color.json")):
            return os.path.join(c, "perfil-color.json")
    return os.path.join(HERR, "perfiles", "natural.json")


# Perfil de color por defecto (estilo 1, o la carpeta de la variable EDITAR_ESTILO). Los scripts que trabajan con una
# carpeta concreta reciben --estilo y usan perfil_color(<carpeta>).
PERFIL_COLOR = perfil_color()

# Node: el portátil del kit (herramientas/.node) si existe; si no, el del sistema.
_NODE_LOCAL = os.path.join(HERR, ".node", "node.exe") if ES_WINDOWS else os.path.join(HERR, ".node", "bin", "node")
NODE = _NODE_LOCAL if os.path.exists(_NODE_LOCAL) else (shutil.which("node") or "node")
