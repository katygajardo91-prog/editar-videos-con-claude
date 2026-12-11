#!/bin/bash
# Doble clic para abrir el editor en el navegador (Mac). Para cerrarlo: cierra esta ventana o aprieta Ctrl+C.
cd "$(dirname "$0")" || exit 1
NODE="herramientas/.node/bin/node"; [ -x "$NODE" ] || NODE="$(command -v node)"
if [ -z "$NODE" ]; then echo "Falta instalar el kit: abre Claude Code en esta carpeta y escribe «Lee EMPIEZA-AQUI e instala lo que necesito»."; read -r; exit 1; fi
"$NODE" herramientas/editor/inicio.mjs
