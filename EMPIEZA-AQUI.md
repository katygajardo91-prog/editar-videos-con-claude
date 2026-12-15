# Empieza aquí

## Para ti (la persona)
1. Instala **Claude Code** (la app de escritorio de Claude, pestaña «Code», o la terminal) y abre **esta carpeta**.
2. Escríbele a Claude:

   > Lee EMPIEZA-AQUI e instala lo que necesito

3. Claude revisa tu computador (Mac o Windows), instala todo lo que falte y te explica cada paso.
   Tú no instalas nada a mano. Si Claude te pide permiso para correr algo, acéptalo. Tarda entre 10 y 30 minutos
   según tu internet (se descargan unos 3 GB) y necesitas unos 6 GB libres.
4. Cuando diga **«TODO LISTO»**: pon de 3 a 5 videos que te gusten en `estilo 1/` y, si quieres un segundo estilo,
   otros en `estilo 2/` (por ejemplo: en la 1 videos hablando a cámara, en la 2 videos mitad y mitad). Pon tus
   grabaciones en `videos sin editar/` y escribe, por ejemplo:
   **«Edita el video llamado Clase con el estilo de la carpeta estilo 1»**. En el primer video con cada carpeta,
   Claude te preguntará qué te gusta de cada referencia para armar ese estilo.

Todo es gratis y corre en tu computador: tus videos no se suben a ningún lado (solo se usan los créditos normales de
tu cuenta de Claude para que Claude trabaje).

---

## Para Claude: cómo instalar

Habla en español simple. Antes de cada paso di en una frase qué vas a instalar y para qué sirve (una frase, sin
jerga). Nunca le pidas a la persona que escriba comandos ni que instale algo a mano: lo haces tú. No uses permisos de
administrador (sudo) ni Homebrew: todo queda dentro de esta carpeta o en la carpeta del usuario.

### 1 · Revisar el computador
- Sistema: `uname -s` (Mac: Darwin) o, en Windows, `$env:OS` / `ver`. Procesador: `uname -m` (arm64 = Apple Silicon).
- Espacio libre en el disco de esta carpeta (hacen falta ~6 GB).
- ¿Está `uv`? (`uv --version`; en Mac también `~/.local/bin/uv`, en Windows `%USERPROFILE%\.local\bin\uv.exe`).
Cuéntale en 2–3 líneas qué encontraste y qué vas a instalar.

### 2 · Instalar `uv` si falta (trae Python sin tocar el sistema)
Explícale: «uv es un instalador que trae la versión de Python que necesitan estas herramientas, sin cambiar nada de tu
computador».
- **Mac**: `curl -LsSf https://astral.sh/uv/install.sh | sh` y luego usa `~/.local/bin/uv` (o abre una terminal nueva).
- **Windows** (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
  y luego usa `%USERPROFILE%\.local\bin\uv.exe`.

### 3 · Instalar todo lo demás
Desde esta carpeta:
```
uv run --python 3.12 herramientas/instalar.py
```
Tarda entre 10 y 30 minutos: córrelo en segundo plano (o con un tiempo de espera largo) y ve contándole a la persona
en qué paso va. Instala, sin permisos de administrador:
1. **Node.js** portátil en `herramientas/.node`, solo si el computador no tiene Node 18 o más nuevo («el motor que
   mueve Remotion y los editores»).
2. **Python 3.12** con **faster-whisper** («escucha el video y escribe lo que dices, con el segundo exacto de cada
   palabra») y **OpenCV** («encuentra tu cara para no taparla y para el color») en `herramientas/.venv`.
3. **ffmpeg** («corta y une el video y el audio»).
4. **Remotion** y su navegador interno («dibuja los subtítulos y los gráficos animados»).
5. **Fuentes libres** (Inter, Instrument Serif, Caveat Brush, Montserrat y Anton), **modelos de cara y persona**
   (OpenCV Zoo) y **efectos de sonido** propios (clic, pop, whoosh, glitch, subir de nivel…).
6. El modelo de **Whisper** (~1,5 GB, una sola vez).
7. Una **prueba de 2 segundos**: si termina con «TODO LISTO», está todo bien (deja `trabajo/prueba-instalacion.mp4`).

Si un paso falla: lee el error, explícalo en una frase simple, arréglalo y vuelve a correr el instalador (retoma
donde quedó). Problemas conocidos:
- Sin internet o con internet muy lento: esperar y repetir.
- Windows: si `uv` no aparece después de instalarlo, usa la ruta completa `%USERPROFILE%\.local\bin\uv.exe`.
- Windows: si el antivirus bloquea Node o ffmpeg, pídele a la persona que lo permita (explicando qué es).
- Mac: si macOS pregunta por «herramientas de desarrollo de línea de comandos», no hacen falta: se puede cancelar.

Para revisar sin instalar: `uv run --python 3.12 herramientas/instalar.py --revisar`.

### 4 · Al terminar
Dile a la persona, en pocas líneas:
- Qué quedó instalado y que todo está dentro de esta carpeta (si quiere desinstalar, basta con borrar la carpeta;
  el modelo de Whisper queda en la caché del usuario: `~/.cache/huggingface`).
- Qué hacer ahora: poner de 3 a 5 referencias en `estilo 1/` (y si quiere, otras en `estilo 2/`), grabaciones en
  `videos sin editar/` (las tomas del mismo video con el mismo nombre y un número: `Clase1`, `Clase2`…; una voz en
  off grabada aparte, con «voz off» en el nombre: `Clase voz off.m4a`) y pedir «Edita el video llamado <nombre> con
  el estilo de la carpeta estilo 1».
- Que en el primer video con cada carpeta le vas a preguntar qué le gusta de cada referencia.
- Que el editor a mano se abre con doble clic en `Abrir editor.command` (Mac) o `Abrir editor.bat` (Windows), y que
  hay que dejar abierta la ventana negra mientras lo usa. Si algo falla, el editor muestra el motivo: basta con copiar
  ese texto y pegarlo en Claude Code.
