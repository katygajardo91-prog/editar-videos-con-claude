"""Descarga pictogramas para las fichas al costado a estilo/iconos/.

Fuente: Lucide (lucide.dev, licencia ISC: libre, también para uso comercial).
Uso: python herramientas/icono.py users brain clock ...   (nombres en https://lucide.dev/icons)
Los deja en tinta oscura (#23232A) para que se lean sobre la ficha blanca.
"""
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import PROYECTO

VERSION = "1.89.0"
DESTINO = os.path.join(PROYECTO, "estilo", "iconos")


def main():
    os.makedirs(DESTINO, exist_ok=True)
    for n in sys.argv[1:]:
        dest = os.path.join(DESTINO, n + ".svg")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print("ya está:", n)
            continue
        url = f"https://unpkg.com/lucide-static@{VERSION}/icons/{n}.svg"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "editar-videos/1.0"})
            svg = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        except Exception:
            svg = ""
        if "<svg" not in svg:
            print(f"NO EXISTE en Lucide: {n} (buscar otro nombre en https://lucide.dev/icons)")
            continue
        svg = svg.replace('stroke="currentColor"', 'stroke="#23232A"').replace('stroke-width="2"', 'stroke-width="1.75"')
        open(dest, "w", encoding="utf-8").write(svg)
        print("ok:", n)


if __name__ == "__main__":
    main()
