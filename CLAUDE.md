# Editar videos con Claude Code

Kit para editar videos verticales (reels, TikToks, shorts) en el computador de la persona, con el estilo que ella
define. Tres tipos: hablando a cámara en pantalla completa, con partes en voz en off cubiertas por animaciones, y
mitad y mitad (la persona abajo, recortada sin pantalla verde, y animaciones arriba). Quien lo usa puede no saber nada de edición ni de programación: habla simple, sin jerga,
y nunca le pidas que escriba comandos.

## Primero
- Si la persona pide instalar, o falta `herramientas/.venv` o `herramientas/remotion/node_modules`: sigue
  `EMPIEZA-AQUI.md` (instala todo tú y explica cada paso en palabras simples).
- Para editar, cortar, subtitular, juntar tomas, animar, cambiar el color o el estilo: usa **siempre** la skill
  `editar-video` (`.claude/skills/editar-video/SKILL.md`) y sigue sus pasos en orden.

## Carpetas
- `videos sin editar/` : grabaciones originales. **NUNCA** modificar, mover, renombrar ni borrar estos archivos.
- `estilo 1/` y `estilo 2/` : dos carpetas de videos de referencia; la persona decide qué pone en cada una (solo
  para sacar el ESTILO: formato, ritmo, subtítulos, gráficos, animaciones, color; nunca el contenido ni elementos de
  otra marca). El pedido nombra la carpeta («…con el estilo de la carpeta estilo 2»); si no la nombra y las dos
  tienen referencias, se pregunta. Cada una puede tener `logos/`, `iconos/`, `fuentes/` y `perfil-color.json`.
- `resultados/` : videos terminados, `<nombre>_v1.mp4`, `_v2.mp4`… Nunca sobrescribir versiones anteriores.
- `trabajo/` : archivos intermedios de cada video (`trabajo/<nombre>/`). Se crea solo.
- `herramientas/` : scripts reutilizables (úsalos y mejóralos aquí en vez de rehacerlos).
- `.claude/skills/editar-video/fichas/estilo-1.md` y `estilo-2.md` : la ficha de estilo de cada carpeta (reglas para
  todos los videos que se editan con esa carpeta). `ficha-base.md` : valores neutros (carpeta vacía o ficha sin definir).

## Herramientas (se instalan con `herramientas/instalar.py`; nada con permisos de administrador)
- Python del kit: `herramientas/.venv/bin/python` (Mac) · `herramientas\.venv\Scripts\python.exe` (Windows).
  En esta guía y en la skill, `python herramientas/x.py` significa ese Python.
- ffmpeg / ffprobe: los ubica `herramientas/comun.py` (Python) y `herramientas/rutas.mjs` (Node). No usar Homebrew ni sudo.
- Node: el del sistema o el portátil `herramientas/.node` (lo usa `comun.NODE`).
- Transcripción: `herramientas/transcribir.py` (faster-whisper, modelo `medium` o `small`, tiempos por palabra).
- Tomas: `herramientas/tomas.py` (agrupa `Video1`, `Video2`… y junta las mejores partes).
- Color, luz y retoque: `herramientas/color_natural.py` (motor en `herramientas/color/`, guía en `herramientas/color/LEEME.md`).
- Encuadre (sube la cara si quedó muy abajo, antes de cortar): `herramientas/encuadrar.py`.
- Luz (Luz de estudio, Bicolor vino y azul, Contraluz morado, Trazo lila, Noche azul; suave/media/fuerte; por
  partes): `herramientas/luz.py` (paso 4b de la skill; usa el recorte de `recortar_persona.py`).
- Mitad y mitad (recorta a la persona y la pone abajo sobre un degradado oscuro; plan B: pared oscurecida y
  desenfocada): `herramientas/recortar_persona.py`.
- Voz en off (une partes a cámara y audio aparte en una sola fuente): `herramientas/armar_fuente.py` +
  `herramientas/tramos_voz.py`.
- Cortes: `herramientas/cortar.py` + `herramientas/remapear_palabras.py`.
- Subtítulos, gráficos, íconos y sonidos: Remotion en `herramientas/remotion/` (`src/reel/Reel.tsx`; animaciones de
  voz en off y mitad y mitad en `src/reel/Escenas.tsx`), se exporta con `herramientas/render.py` (siempre BT.709 y
  audio a −14 LUFS; `--cuadros t1 t2…` saca fotogramas sueltos para mirarlos antes de exportar). Sonidos en
  `herramientas/sfx/` (origen: `herramientas/SONIDOS.md`), fuentes libres en `herramientas/fuentes/`, pictogramas con
  `herramientas/icono.py`.
- Revisión: `herramientas/revisar.py` (hoja de fotogramas). Referencias: `herramientas/analizar_referencia.py`.

## Formato de salida
1080x1920, 30 fps, H.264, audio AAC, mp4. Duración: la del contenido útil; no rellenar.

## Reglas generales
- Español neutro (o el idioma del video), ortografía correcta en subtítulos (tildes y signos de apertura).
- No inventar contenido ni cifras en pantalla: solo lo que la persona dijo. Única excepción: los datos de ejemplo de
  las interfaces genéricas (nombre «Tu Marca», «@tu_cuenta», contadores), que son decorado, sin logos ni marcas reales.
- Si algo es ambiguo o hay que elegir entre dos estilos, preguntar una vez, brevemente.
- **Primer video con cada carpeta: siempre preguntar qué le gusta de cada referencia antes de editar** (paso 0 de la
  skill). Si la carpeta está vacía, se usa la ficha base neutra y se avisa.
- **Tomas**: varios videos con el mismo nombre y un número son tomas del mismo video; se juntan en uno solo con las
  mejores partes, sin silencios, errores ni repeticiones.
- **Cambios**: lo que la persona corrige en un video vale solo para ese video. Cuando pide guardar un cambio general,
  o cuando aprueba un video y acepta guardar lo que pidió, se guarda en la ficha de la carpeta con la que se editó y se
  usa en los videos siguientes con esa carpeta.

## Editores (para ajustar a mano sin gastar créditos)
Páginas en el navegador (estilo CapCut) que corren en el computador: `herramientas/editor/`. Se cierran con Ctrl+C en
la terminal donde corren (o cerrando la ventana). No cambian el estilo de edición: solo color, luz, retoque, cortes,
textos, íconos y sonidos del video abierto. Doble clic en `Abrir editor.command` (Mac) o `Abrir editor.bat` (Windows)
abre la pantalla de inicio.

**Editor de color (después del paso de color, antes de subtítulos)**
1. `python herramientas/editor/analizar_cara.py <video_color.mp4> trabajo/<nombre>/<nombre>_cara.json`
2. En segundo plano: `node herramientas/editor/servidor.mjs --etapa color --video <video_color.mp4> --cara trabajo/<nombre>/<nombre>_cara.json --ajustes trabajo/<nombre>/<nombre>_ajustes_color.json --titulo "<nombre>"` (abre http://localhost:4700).
3. Decirle que lo abriste y esperar a que escriba «listo». No hacer nada mientras tanto.
4. Si el json tiene cambios: `python herramientas/editor/aplicar_ajustes.py <video_color.mp4> trabajo/<nombre>/<nombre>_ajustes_color.json trabajo/<nombre>/<nombre>_color_ajustado.mp4 --cara trabajo/<nombre>/<nombre>_cara.json` y usar ese archivo como base. Cerrar el servidor.
La vista previa y la exportación usan la misma matemática (`herramientas/editor/ajustes.py` ↔ shader de `editor.html`): si se cambia una fórmula, cambiarla en los dos.

**Editor de montaje (video terminado)**
Vista previa en vivo con el mismo `Reel.tsx`. Permite dividir (tecla S) y borrar trozos, recortar bordes, mover o
cambiar íconos y sonidos, corregir textos y ajustar color. «Exportar nueva versión» corta, colorea y renderiza →
`resultados/<nombre>_v(N+1).mp4`, sin usar a Claude.
Al terminar cada video:
1. NO borrar: `<nombre>_color.mp4` (la fuente sin cortar; si hubo luz, encuadre o recorte, en `--fuente` va ese archivo: `_luz`, `_encuadrado` o `_persona`), `base.mp4.mapa.json`, `plan.json` ni `trabajo/<nombre>/public/`.
2. `node herramientas/editor/montaje/preparar.mjs --nombre <nombre> --plan trabajo/<nombre>/plan.json --mapa trabajo/<nombre>/base.mp4.mapa.json --fuente trabajo/<nombre>/<nombre>_color.mp4 --public trabajo/<nombre>/public --ancho 1080 --alto 1920`
3. Para abrirlo (en segundo plano): `node herramientas/editor/montaje/servidor.mjs --estado trabajo/<nombre>/montaje/estado.json` (http://localhost:4701).

**Pantalla de inicio y modo «solo color»**: `node herramientas/editor/inicio.mjs` (http://localhost:4702) lista los
videos preparados y deja subir un video crudo para solo cortar y arreglar luz, color y retoque, sin subtítulos.
Si piden «abre el editor», abrir esta pantalla. Exporta a `resultados/<nombre>_color_v<N>.mp4`.
(En Windows, usa `herramientas\.node\node.exe` si `node` no está instalado en el sistema.)

Tiempos normales (decírselos a la persona): un reel preparado abre al momento; si falta su vista previa se crea sola
(menos de 1 min, con porcentaje) y queda guardada. «Solo color» prepara el video una vez (unos 4 min por cada 20 s)
y su primera exportación es lenta (unos 12 min por cada 20 s); las siguientes tardan menos, porque esa parte ya queda hecha.
Si el editor falla, muestra el motivo en pantalla: pedir ese texto y arreglarlo en `herramientas/editor/`, sin tocar
`Reel.tsx`. Después de cambiar el editor, probarlo SIEMPRE abriéndolo en el navegador con un reel real.
