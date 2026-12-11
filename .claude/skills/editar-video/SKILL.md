---
name: editar-video
description: Edita videos verticales de una persona hablando a cámara (reels, shorts, TikToks) de principio a fin en el computador, con el estilo que la persona define. Úsala SIEMPRE que pidan editar, cortar, subtitular, juntar tomas, corregir color o luz, poner gráficos, íconos o sonidos, exportar un video de «videos sin editar», definir o cambiar el estilo de edición, o abrir el editor. También cuando digan «guarda esto para todos los videos».
---

# Editar videos con Claude

Quien te escribe puede no saber nada de edición ni de programación. Háblale en español simple, sin jerga técnica.
Antes de cada paso largo, di en una frase qué vas a hacer y cuánto puede tardar. Nunca le pidas que escriba comandos:
los corres tú. Si algo falla, explícalo en palabras simples y arréglalo tú.

## Archivos
- `videos sin editar/` — grabaciones originales. **NUNCA** modificar, mover, renombrar ni borrar nada de aquí.
- `estilo/` — videos de referencia (que le gustan a la persona), y si quiere: `estilo/logos/`, `estilo/iconos/`, `estilo/fuentes/`.
- `resultados/` — videos terminados: `<nombre>_v1.mp4`, `_v2.mp4`… Nunca sobrescribir una versión.
- `trabajo/<nombre>/` — todo lo intermedio de cada video (transcripciones, cortes, plan, notas). No se borra al terminar.
- `.claude/skills/editar-video/mi-estilo.md` — **el estilo guardado de la persona** (reglas generales). Solo se cambia
  cuando la persona lo pide (ver «Cambios»).
- `.claude/skills/editar-video/plan.md` — formato del plan del video (subtítulos, gráficos, sonidos).
- `herramientas/` — scripts. Python: `herramientas/.venv/bin/python` (Mac) o `herramientas\.venv\Scripts\python.exe`
  (Windows). Si falta algo, corre `uv run --python 3.12 herramientas/instalar.py` (ver EMPIEZA-AQUI.md).

## Reglas que nunca cambian
- No inventar contenido, cifras ni frases en pantalla: solo lo que la persona dijo en el video.
- Ortografía correcta en subtítulos y textos (tildes, ¿ ¡), en el idioma del video.
- Nada tapa la cara: subtítulos, gráficos e íconos van donde no la cubren. Se revisa en los cuadros, no se supone.
- Mirar el resultado antes de entregarlo (paso 7). Nunca dar algo por bueno sin haberlo mirado.
- Logos e íconos solo de fuentes con licencia libre (Lucide, Wikimedia Commons, sitios oficiales de prensa) o de la
  persona. Música solo si la persona la trae o es de uso libre; los efectos de sonido del kit son propios.

---

## Paso 0 · ¿Hay estilo definido?
Lee `mi-estilo.md`. Si dice **«Estado: SIN DEFINIR»**, este es el primer video: **antes de editar nada**, define el
estilo con la persona (abajo). Si ya está definido, úsalo tal cual y salta al paso 1.

### Definir el estilo (primer video, o cuando la persona pida cambiarlo entero)
1. Mira `estilo/`. Por cada video de referencia: `python herramientas/analizar_referencia.py "estilo/<video>" trabajo/_referencias/<n>`
   y mira los cuadros de `frames/` (subtítulos, gráficos, zooms, color) y `resumen.txt` (ritmo, volumen).
2. Cuéntale en 1–2 líneas por referencia qué ves (ritmo, subtítulos, gráficos, color). **Si las referencias son
   distintas entre sí, díselo y pregunta de cuál toma cada cosa** (ej.: «los subtítulos de la 1 y el ritmo de la 3»).
   Si no hay referencias, pregunta igual con ejemplos descritos en palabras.
3. Pregunta, en dos tandas cortas (usa preguntas con opciones si puedes; siempre con una opción recomendada):
   - **Ritmo**: cortar todas las pausas (muy dinámico) o dejar respiros naturales.
   - **Subtítulos**: ¿sí o no? tamaño, posición, mayúsculas o normal, con o sin caja de fondo, palabra destacada
     (¿más grande? ¿en color?), cuántas palabras a la vez.
   - **Zooms**: acercamientos en los cortes y en las palabras fuertes, o cámara quieta.
   - **Gráficos**: datos al costado cuando dice una cifra o un nombre, listas, tarjetas de sección, llamado a la acción.
   - **Íconos y logos** al nombrar apps o marcas; **emojis** sí o no.
   - **Sonido**: efectos suaves (pop, whoosh) sí o no; música de fondo sí o no.
   - **Color**: natural tal cual, más luminoso, más cálido o frío; retoque de piel (nada, suave, medio).
   - **Cierre**: terminar justo al final o con un llamado a la acción en pantalla.
4. Escribe las respuestas en `mi-estilo.md` como reglas concretas y medibles (cambia «Estado» a «DEFINIDO <fecha>»).
   Si el color pedido no es el neutro: copia `herramientas/perfiles/natural.json` a `estilo/perfil-color.json` y
   ajústalo (retoque `E_retoque.intensidad` 0–0,7 o `activo: false`; luz de cara `D_luz_cara.intensidad`; ventanas de
   `objetivos` para más luminoso/cálido). Muestra el resumen y pide su OK antes de seguir.
5. Para lo que la persona no sepa o no le importe, usa los **valores neutros** de `mi-estilo.md` y díselo.

---

## Paso 1 · ¿Qué video y cuántas tomas?
`python herramientas/tomas.py listar "videos sin editar"`
- **Varios videos con el mismo nombre y un número** (`Clase1.mov`, `Clase2.mov`, `Clase 3.mp4`) **son tomas del
  mismo video**: se juntan en uno solo con las mejores partes (paso 3b). Nombres de cámara como `IMG_8301` no son tomas.
- Si hay varios videos o grupos y la persona no dijo cuál, pregunta cuál editar. El `<nombre>` del video es el nombre
  sin número (ej. `Clase`).
- Si en la grabación habla otra persona además de la protagonista (alguien detrás de cámara), usa
  `python herramientas/tono_voz.py <video> <transcripcion.json>` para separar las voces y quedarte solo con la principal.

## Paso 2 · Color, luz y retoque
Motor: `herramientas/color_natural.py` (detalle técnico en `herramientas/color/LEEME.md`). Convierte bien los videos
HDR del teléfono a SDR, corrige solo lo que está fuera de rango y aplica el retoque del perfil de la persona.
1. `color_natural.py plan "<video>" trabajo/<nombre>/color/plan.json` (con tomas: un plan por toma, `plan1.json`…).
2. `color_natural.py foto "<video>" trabajo/<nombre>/color/f --plan ... --tiempos 3 10 20 --etapas A ABCD ABCDE`
   y muéstrale 3 cuadros (original normalizado / color y luz / final con retoque) y qué decidió el plan, en palabras.
3. Con su OK: un solo video → `color_natural.py video "<video>" trabajo/<nombre>/<nombre>_color.mp4 --plan ...`.
   Con tomas, el color se aplica al juntar (paso 3b). Ese archivo es la base de todo lo demás.
4. Pregunta: **«¿Sigo o te abro el editor de color?»**. Si pide el editor: ver «Editores» en CLAUDE.md, esperar a que
   escriba «listo» y usar el video con sus ajustes.
El motor es lento (~1 cuadro por segundo): un video de 1 minuto tarda unos 30 minutos. Corre en segundo plano y avisa.

## Paso 3 · Transcribir
`python herramientas/transcribir.py <video> trabajo/<nombre>/transcripcion.json [modelo] [idioma]`
(modelo `medium` por defecto; `small` si el computador es lento; idioma `es` por defecto, o `en`, `pt`…). Da tiempos por palabra.
Revisa y corrige a mano palabras mal escuchadas (nombres propios, marcas) en `transcripcion_corregida.json`.

### 3b · Juntar tomas (solo si hay varias)
1. Transcribe **cada toma original** (`trabajo/<nombre>/transcripcion/toma1.json`…).
2. Lee todas y arma el guion en orden: por cada frase, elige el **último intento completo y sin errores** (la persona
   suele repetir hasta que le sale bien). Quita errores, arranques en falso, repeticiones y silencios largos.
3. Escribe `trabajo/<nombre>/tomas.json` (formato en `herramientas/tomas.py`) con los trozos elegidos y un
   `"nota"` por trozo. Si hay dudas de cuál intento es mejor, muéstrale la lista y pregunta.
4. `python herramientas/tomas.py juntar trabajo/<nombre>/tomas.json trabajo/<nombre>/<nombre>_color.mp4`
   (colorea cada trozo con el plan de su toma y los pega en orden).
5. Transcribe `<nombre>_color.mp4` y sigue con el paso 4 como si fuera un solo video.

## Paso 4 · Cortes
Según `mi-estilo.md` (ritmo): quita silencios, muletillas («eh», «este»), arranques en falso y repeticiones.
Deja ~0,06 s de aire antes y después de cada frase. Escribe `trabajo/<nombre>/cortes.json`:
`{"segmentos": [[inicio, fin], ...]}` (tiempos de `<nombre>_color.mp4`). Si los cortes son agresivos, muéstrale la lista.
- Primero, la altura de la cara: `python herramientas/encuadrar.py trabajo/<nombre>/<nombre>_color.mp4 trabajo/<nombre>/<nombre>_encuadrado.mp4`.
  Si la cara está baja, acerca un poco y la sube (si no, avisa y no crea nada). Si creó el archivo, ese pasa a ser la
  fuente: úsalo en lugar de `<nombre>_color.mp4` en cortar.py y en el editor de montaje (los tiempos no cambian: la transcripción sirve igual).
- `python herramientas/cortar.py trabajo/<nombre>/<nombre>_color.mp4 trabajo/<nombre>/cortes.json trabajo/<nombre>/base.mp4 1080 1920`
  Escribe también `base.mp4.mapa.json`. (El kit hace videos verticales 1080x1920; horizontal todavía no.)
- `python herramientas/remapear_palabras.py trabajo/<nombre>/transcripcion_corregida.json trabajo/<nombre>/base.mp4.mapa.json trabajo/<nombre>/palabras.json`

## Paso 5 · Plan del video (subtítulos, gráficos, íconos, sonidos)
Escribe `trabajo/<nombre>/plan.json` siguiendo `plan.md` y `mi-estilo.md`:
- `palabras` de `palabras.json`, `tramos` del mapa (con el zoom de cada uno, si el estilo usa zooms).
- `acento`: mídelo con `python herramientas/acento.py base.mp4 --muestra trabajo/<nombre>/acento.jpg`, mira la muestra
  y corrige a mano si eligió algo raro (una pared, un sillón).
- `estilo`: tamaños, posición y fuentes de `mi-estilo.md`.
- Gráficos, íconos y sonidos solo donde el estilo lo pide y solo con palabras o cifras que la persona dijo.
  Íconos: logo en `estilo/logos/` (si falta, conseguirlo de una fuente libre y guardarlo ahí) o pictograma con
  `python herramientas/icono.py <nombre>` (nombres en lucide.dev/icons).

## Paso 6 · Exportar
`python herramientas/render.py trabajo/<nombre>/plan.json --base trabajo/<nombre>/base.mp4`
→ `resultados/<nombre>_v<N>.mp4` (siguiente versión libre; 30 fps, H.264, AAC, audio a −14 LUFS).
Para probar un tramo rápido: `--desde 0 --hasta 6 --salida trabajo/<nombre>/prueba.mp4`.

## Paso 7 · Revisar antes de entregar
`python herramientas/revisar.py resultados/<nombre>_vN.mp4 trabajo/<nombre>/revision.jpg --cada 2` y además en cada
momento con gráfico, ícono o palabra destacada (`... <t1> <t2> ...`). Mira la hoja y busca: subtítulos cortados o
fuera de pantalla, algo sobre la cara (si el gancho o un panel tapa la boca o el mentón, baja `estilo.alturas`; si son los subtítulos, `estilo.subtitulos.alto`), faltas de ortografía, cortes bruscos, textos que no dijo. Corrige y vuelve a
exportar (nueva versión) antes de entregar.

## Paso 8 · Contarle qué hiciste
En pocas líneas: duración final, qué cortaste (y de qué tomas salió cada parte), qué gráficos/íconos/sonidos puso y
en qué segundo, qué color de acento midió, y **qué decisiones tomaste por tu cuenta**.

## Paso 9 · Editor de montaje
Déjalo listo (ver «Editores» en CLAUDE.md) y pregúntale si quiere abrirlo para cambiar algún detalle a mano
(sin gastar créditos).

---

## Cambios: ¿solo este video o para todos?
- **Por defecto, un cambio vale solo para el video en curso.** Aplícalo en `trabajo/<nombre>/` (plan, cortes, color)
  y anótalo en `trabajo/<nombre>/notas.md`. **No toques `mi-estilo.md`.**
- **Cuando la persona pide guardar un cambio general** («guárdalo», «de ahora en adelante», «en todos los videos»,
  «siempre así»), escríbelo en `mi-estilo.md`, en la sección que corresponde, como regla concreta con la fecha.
  Desde ahí se usa en todos los videos siguientes. Confírmale qué regla quedó guardada.
- Si no está claro si es general, pregunta una sola vez: «¿Lo dejo solo para este video o lo guardo para todos?».
- Nunca cambies las «Reglas que nunca cambian» por un pedido de estilo; si un pedido choca con ellas, explícalo.
