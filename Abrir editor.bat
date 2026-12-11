@echo off
rem Doble clic para abrir el editor en el navegador (Windows). Para cerrarlo: cierra esta ventana.
cd /d "%~dp0"
set "NODE=herramientas\.node\node.exe"
if not exist "%NODE%" set "NODE=node"
"%NODE%" herramientas\editor\inicio.mjs
if errorlevel 1 (
  echo Falta instalar el kit: abre Claude Code en esta carpeta y escribe "Lee EMPIEZA-AQUI e instala lo que necesito".
  pause
)
