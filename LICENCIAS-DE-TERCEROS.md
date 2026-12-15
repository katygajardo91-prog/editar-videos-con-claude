# Licencias de terceros

El código de este repositorio es MIT (ver `LICENSE`). Este repositorio **no incluye** programas, fuentes, modelos,
íconos ni sonidos de otras personas: `herramientas/instalar.py` los descarga desde su fuente oficial en tu computador.
Cada uno tiene su licencia, revisada en diciembre de 2026. Las licencias pueden cambiar: revisa el enlace si dudas.

## Remotion (subtítulos animados y gráficos) — licencia propia, NO es código abierto
- Qué es: `remotion`, `@remotion/cli`, `@remotion/player` (versión 4.0.548), instalados con npm.
- Licencia: **Remotion License** — https://github.com/remotion-dev/remotion/blob/main/LICENSE.md y https://www.remotion.dev/docs/license
- **Gratis** para: personas individuales; empresas con fines de lucro de **hasta 3 empleados**; organizaciones sin
  fines de lucro; y para evaluarlo sin uso comercial. Con la licencia gratuita se puede usar para crear videos,
  también comerciales.
- **Empresas de 4 o más empleados necesitan una «Company License»** (de pago, en remotion.dev) para usarlo.
- No se permite vender ni relicenciar una versión propia de Remotion. Este repositorio no incluye código de Remotion:
  solo lo declara como dependencia, y cada persona lo instala y acepta su licencia.
- La licencia anuncia cambios para Remotion 5.0.

## Herramientas que se instalan
| Qué | Para qué | Licencia | Fuente |
|---|---|---|---|
| Node.js (portátil, solo si falta) | correr Remotion y los editores | MIT | nodejs.org |
| uv | instalar Python sin tocar el sistema | MIT / Apache 2.0 | astral.sh/uv |
| Python 3.12 | correr los scripts | PSF License | python.org (vía uv) |
| ffmpeg (paquete `ffmpeg-static` 5.x) | cortar, unir y exportar | paquete npm: GPL-3.0-or-later. **Ojo**: el propio ffmpeg de esta compilación avisa que trae partes «nonfree» y que no se puede redistribuir; por eso este repositorio **no lo incluye**: cada persona lo descarga de npm para su propio uso. | github.com/eugeneware/ffmpeg-static |
| ffprobe (paquete `ffprobe-static` 3.x) | leer datos de los videos | ffprobe: GPL; el paquete npm: MIT | github.com/joshwnj/ffprobe-static |
| faster-whisper + CTranslate2 | transcribir | MIT | github.com/SYSTRAN/faster-whisper |
| Modelo Whisper «medium» (OpenAI, convertido por Systran) | transcribir | MIT | huggingface.co/Systran/faster-whisper-medium |
| NumPy | cálculos de imagen | BSD-3-Clause (y otras permisivas: 0BSD, MIT, Zlib, CC0) | numpy.org |
| OpenCV (`opencv-contrib-python-headless`) | caras, color, imagen | Apache 2.0 | opencv.org |
| React / React DOM | base de Remotion | MIT | react.dev |
| esbuild | vista previa del editor | MIT | esbuild.github.io |
| TypeScript, @types/react | tipos del código | Apache 2.0 / MIT | typescriptlang.org |
| Chrome Headless Shell (lo baja Remotion) | dibujar los cuadros del video | BSD (Chromium) + términos de Google | developer.chrome.com |

## Modelos, fuentes, íconos y sonidos
| Qué | Licencia | Fuente |
|---|---|---|
| YuNet `face_detection_yunet_2026may.onnx` (detección de cara) | MIT | github.com/opencv/opencv_zoo |
| PP-HumanSeg `human_segmentation_pphumanseg_2023mar.onnx` (persona) | Apache 2.0 | github.com/opencv/opencv_zoo |
| Fuentes Inter, Instrument Serif, Caveat Brush, Montserrat y Anton | SIL Open Font License 1.1: se pueden usar, regalar y redistribuir (el texto de la licencia se descarga junto a cada fuente) | github.com/google/fonts |
| Pictogramas Lucide (los baja `icono.py` cuando hacen falta) | ISC (algunos derivados de Feather: MIT) | lucide.dev/license |
| Efectos de sonido (`whoosh`, `pop`, `tick`, `impact`, `clic`, `glitch`, `nivel`, `notificacion`) | MIT: los genera `herramientas/generar_sfx.py` con ffmpeg, no son grabaciones de nadie (detalle de cada uno en `herramientas/SONIDOS.md`) | este repositorio |

## Interfaces animadas
Los perfiles, chats y botones animados (`herramientas/remotion/src/reel/Escenas.tsx`) son dibujos genéricos hechos
con código en este repositorio (MIT): no copian el diseño, los logos ni el nombre de ninguna app real.

## Logos de marcas
Si nombras una app o marca, Claude puede poner su logo en una ficha. Los logos son marcas registradas de sus dueños:
se usan solo para referirse a ellos (no para hacer pensar que la marca te patrocina). Úsalos desde fuentes oficiales
o Wikimedia Commons y guárdalos en `estilo 1/logos/` o `estilo 2/logos/`.

## Música
El kit no trae música. Si agregas música, usa solo la tuya o música con licencia que permita usarla en tus videos.
