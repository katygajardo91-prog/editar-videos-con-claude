"""Rutas compartidas por todas las herramientas (funciona igual en Mac y en Windows).

Uso desde otro script de herramientas/:
    from comun import FFMPEG, FFPROBE, PYTHON, HERR, PROYECTO, PERFIL_COLOR
"""
import os
import platform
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

# Perfil de color: el de la persona (estilo/perfil-color.json) si ya lo definió; si no, el neutro que viene con el kit.
PERFIL_COLOR = os.path.join(PROYECTO, "estilo", "perfil-color.json")
if not os.path.exists(PERFIL_COLOR):
    PERFIL_COLOR = os.path.join(HERR, "perfiles", "natural.json")

# Node: el portátil del kit (herramientas/.node) si existe; si no, el del sistema.
_NODE_LOCAL = os.path.join(HERR, ".node", "node.exe") if ES_WINDOWS else os.path.join(HERR, ".node", "bin", "node")
NODE = _NODE_LOCAL if os.path.exists(_NODE_LOCAL) else (shutil.which("node") or "node")
