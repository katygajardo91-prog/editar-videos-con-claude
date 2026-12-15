---
name: editar-video
description: Edita videos verticales (reels, shorts, TikToks) de principio a fin en el computador, con el estilo que la persona define en sus carpetas «estilo 1» y «estilo 2». Tres tipos - hablando a cámara en pantalla completa, con partes en voz en off cubiertas por animaciones, y mitad y mitad (persona abajo recortada, animaciones arriba). Úsala SIEMPRE que pidan editar, cortar, subtitular, juntar tomas, corregir color o luz, poner gráficos, animaciones, íconos o sonidos, exportar un video de «videos sin editar», definir o cambiar el estilo de edición, o abrir el editor. También cuando digan «guarda esto para todos los videos» o aprueben un video.
---

# Editar videos con Claude

Quien te escribe puede no saber nada de edición ni de programación. Háblale en español simple, sin jerga técnica.
Antes de cada paso largo, di en una frase qué vas a hacer y cuánto puede tardar. Nunca le pidas que escriba comandos:
los corres tú. Si algo falla, explícalo en palabras simples y arréglalo tú.

## Archivos
- `videos sin editar/` — grabaciones originales (y audios aparte de voz en off). **NUNCA** modificar, mover,
  renombrar ni borrar nada de aquí.
- `estilo 1/` y `estilo 2/` — dos carpetas de referencias; la persona decide qué pone en cada una (ej.: en la 1,
  videos hablando a cámara; en la 2, videos mitad y mitad). Cada una puede tener `logos/`, `iconos/`, `fuentes/` y
  `perfil-color.json`. Los logos e íconos de una carpeta también se encuentran desde la otra.
- `resultados/` — videos terminados: `<nombre>_v1.mp4`, `_v2.mp4`… Nunca sobrescribir una versión.
- `trabajo/<nombre>/` — todo lo intermedio de cada video (transcripciones, cortes, plan, notas). No se borra al terminar.
- `.claude/skills/editar-video/fichas/estilo-1.md` y `fichas/estilo-2.md` — **la ficha de estilo de cada carpeta**
  (reglas generales de los videos que se editan con esa carpeta). Solo se cambian cuando la persona lo pide.
- `.claude/skills/editar-video/ficha-base.md` — valores neutros (para carpetas vacías o fichas sin definir) y molde
  de las fichas. No se edita para una persona.
- `.claude/skills/editar-video/plan.md` — formato del plan del video (subtítulos, gráficos, escenas, sonidos).
- `herramientas/` — scripts. Python: `herramientas/.venv/bin/python` (Mac) o `herramientas\.venv\Scripts\python.exe`
  (Windows). Si falta algo, corre `uv run --python 3.12 herramientas/instalar.py` (ver EMPIEZA-AQUI.md).

## Reglas que nunca cambian
- No inventar contenido, cifras ni frases en pantalla: solo lo que la persona dijo en el video.
- Ortografía correcta en subtítulos y textos (tildes, ¿ ¡), en el idioma del video.
- Nada tapa la cara: subtítulos, gráficos e íconos van donde no la cubren. Se revisa en los cuadros, no se supone.
- Mirar el resultado antes de entregarlo (paso 7). Nunca dar algo por bueno sin haberlo mirado.
- Logos e íconos solo de fuentes con licencia libre (Lucide, Wikimedia Commons, sitios oficiales de prensa) o de la
  persona. Música solo si la persona la trae o es de uso libre; los efectos de sonido del kit son propios.
- Interfaces animadas (perfil, mensajes, botones): siempre genéricas, sin logos ni marcas reales. Sus datos de
  ejemplo (nombre «Tu Marca», «@tu_cuenta», contadores) son decorados inventados; lo que transmite el mensaje
  (pasos, cifras, nombres de herramientas) sale solo de lo que dijo la persona. Excepción: en las escenas **tipo
  tutorial**, la ventana de la app de la que habla la persona puede llevar su logo (`logo`), solo si la nombra y el
  logo está en `estilo N/logos/` (de la página de prensa oficial de esa app).

---

## Paso 0 · Carpeta, ficha y formato
### 0a · ¿Qué carpeta de estilo?
- **Si el pedido nombra la carpeta**, se usa esa («…con el estilo de la carpeta estilo 2», «con estilo 1», «estilo2»).
- Si dice «la carpeta estilo» **sin número** (así se dice en el video de Kathy), cuenta como que no la nombra: aplica
  la regla de abajo.
- Si no la nombra: mira qué carpetas tienen videos de referencia. **Si las dos tienen, pregunta cuál usar** (una
  pregunta, con lo que hay en cada una, ej.: «estilo 1: 4 videos hablando a cámara · estilo 2: 3 videos mitad y
  mitad»). Si solo una tiene, usa esa y díselo. Si ninguna tiene, usa «estilo 1» con la ficha base.
- Anota la carpeta en el plan (`carpetaEstilo`) y pásala a las herramientas: `--estilo "estilo 2"` en
  `color_natural.py` e `icono.py`, `"estilo"` en `tomas.json`.
- Versión anterior del kit: si existe la carpeta `estilo/` con videos o logos, díselo y ofrece pasarlos a
  `estilo 1/` (no muevas nada sin su OK). Mientras tanto se siguen leyendo sus logos, íconos y fuentes.

### 0b · ¿Qué ficha?
Lee `fichas/estilo-N.md` de esa carpeta.
- **DEFINIDA** → úsala tal cual (aunque la carpeta esté vacía) y salta a 0c.
- **SIN DEFINIR y la carpeta está vacía** → usa `ficha-base.md` (neutra) y **avísale**: «la carpeta estilo 2 está
  vacía: uso un estilo base neutro; si pones 3 a 5 videos de referencia ahí, armo tu estilo».
- **SIN DEFINIR y la carpeta tiene referencias** → es el primer video con esa carpeta: **antes de editar nada**,
  define la ficha con la persona (abajo).
- En los dos casos SIN DEFINIR, lo que esté en la sección «Ya guardado» de la ficha se aplica igual (encima de la
  ficha base) y se copia tal cual al definirla.

### Definir la ficha (primer video con una carpeta, o cuando la persona pida cambiarla entera)
1. Por cada video de la carpeta: `python herramientas/analizar_referencia.py "estilo N/<video>" trabajo/_referencias/estilo-N/<n>`
   y mira los cuadros de `frames/` (subtítulos, gráficos, animaciones, zooms, color) y `resumen.txt` (ritmo,
   **formato**, volumen). El formato del resumen es una pista: confírmalo en los cuadros.
2. Cuéntale en 1–2 líneas por referencia qué ves (formato, ritmo, subtítulos, gráficos o animaciones, color) y
   **pregúntale qué le gusta de cada referencia y qué quiere que mantengas** (y qué no). Si son distintas entre sí,
   pregunta de cuál toma cada cosa (ej.: «los subtítulos de la 1 y el ritmo de la 3»).
3. Después pregunta, en dos tandas cortas (con opciones y una recomendada), lo que sus respuestas no dejaron claro:
   - **Formato**: pantalla completa hablando a cámara, o mitad y mitad (persona abajo, animaciones arriba).
   - **Ritmo**: cortar todas las pausas (muy dinámico) o dejar respiros naturales.
   - **Subtítulos**: ¿sí o no? tamaño, posición, mayúsculas o normal, con o sin caja, en píldora, palabra destacada
     (¿más grande? ¿en color?), cuántas palabras a la vez.
   - **Zooms**: acercamientos en los cortes y en las palabras fuertes, o cámara quieta.
   - **Gráficos y animaciones**: datos al costado, listas, tarjetas; en mitad y mitad o voz en off: qué animaciones
     arriba (textos grandes, niveles, diagramas, interfaces, íconos, o **tipo tutorial**: ventanas, carpetas, un
     pedido que se escribe solo, una lista que se va marcando, como en el video de Kathy), glitch o transiciones
     suaves, cursor y toques.
   - **Íconos y logos** al nombrar apps o marcas; **emojis** sí o no.
   - **Sonido**: efectos (pop, whoosh, clic, glitch, subir de nivel) sí o no; música de fondo sí o no.
   - **Color**: natural tal cual, más luminoso, más cálido o frío; retoque de piel (nada, suave, medio).
   - **Cierre**: terminar justo al final o con un llamado a la acción en pantalla.
4. Escribe `fichas/estilo-N.md`: copia las secciones de `ficha-base.md` con los valores elegidos como reglas
   concretas y medibles, la sección «Lo que le gusta de cada referencia», y cambia «Estado» a «DEFINIDO <fecha>».
   Si el color pedido no es el neutro: copia `herramientas/perfiles/natural.json` a `estilo N/perfil-color.json` y
   ajústalo (retoque `E_retoque.intensidad` 0–0,7 o `activo: false`; luz de cara `D_luz_cara.intensidad`; ventanas de
   `objetivos` para más luminoso/cálido). Muestra el resumen y pide su OK antes de seguir.
5. Para lo que la persona no sepa o no le importe, usa los **valores neutros** de `ficha-base.md` y díselo.

### 0c · ¿Qué tipo de video?
- **Formato**: si el pedido dice el formato («mitad y mitad», «persona abajo», «pantalla completa»), **manda el
  pedido**. Si no, el de la ficha. Si la ficha no lo dice, pantalla completa.
- **Voz en off**: si el pedido dice que una parte es voz en off, o si en `videos sin editar/` hay un audio aparte
  para este video (`tomas.py listar` lo marca «VOZ EN OFF»: audios sueltos, o archivos con «voz off» / «vozoff» en
  el nombre, como `Clase VozOFF1.MOV`), esas partes van con animaciones a pantalla completa (paso 3c).
- Resultado: **A** pantalla completa (pasos 1–9, sin cambios) · **B** con voz en off (+ paso 3c y escenas
  completas) · **C** mitad y mitad (+ paso 2b y escenas arriba). B y C se pueden combinar.

### 0d · ¿Qué luz?
Ajustes de luz (como «Adición de iluminación» de CapCut), con 3 intensidades: **suave, media, fuerte**.
| Ajuste (`--ajuste`) | Cómo lo pide | Qué hace |
|---|---|---|
| `estudio` | «luz de estudio» | Sin color: más luz en la cara, más contraste, piel un poco más cálida, negros limpios, viñeta suave y brillo suave en las luces altas. Arregla lo «plano y opaco». |
| `bicolor` | «bicolor», «vino y azul» | Luz vino tinto desde la izquierda y azul desde la derecha, sobre la persona y un poco sobre el fondo. |
| `contraluz` | «contraluz morado», «luz atrás» | Halo morado detrás de la cabeza y los hombros. |
| `trazo` | «trazo lila», «borde de luz» | Línea fina de luz lila en el borde de la silueta (pelo, hombros, brazos). |
| `noche` | «noche azul» | Fondo más oscuro y frío, la cara bien iluminada. |
| `ninguna` | «sin luz» | Como hasta ahora. |
- **El pedido manda** («…con el estilo de la carpeta estilo 2 y luz contraluz morado, intensidad media»). Si no dice
  intensidad, media.
- **Si no dice nada de luz**, la de la ficha («Ya guardado» o sección «Luz»). Si la ficha no dice: `ninguna`.
  Hoy: estilo 1 → `ninguna` (queda como siempre); estilo 2 → `estudio`, media.
- **Por partes**: «el hook con bicolor y el resto con luz de estudio» → `estudio` para todo y una parte `bicolor`
  en el tramo del gancho (tiempos del video terminado; ver paso 4b).
- Si pide luz pero no sabe cuál, o quiere elegir: hoja de comparación (paso 4b) y que elija.

---

## Paso 1 · ¿Qué video y cuántas tomas?
`python herramientas/tomas.py listar "videos sin editar"`
- **Varios videos con el mismo nombre y un número** (`Clase1.mov`, `Clase2.mov`, `Clase 3.mp4`) **son tomas del
  mismo video**: se juntan en uno solo con las mejores partes (paso 3b). Nombres de cámara como `IMG_8301` no son tomas.
- Si hay varios videos o grupos y la persona no dijo cuál, pregunta cuál editar. El `<nombre>` del video es el nombre
  sin número (ej. `Clase`).
- Los archivos marcados «VOZ EN OFF» no son tomas de cámara: van al paso 3c.
- Si en la grabación habla otra persona además de la protagonista (alguien detrás de cámara), usa
  `python herramientas/tono_voz.py <video> <transcripcion.json>` para separar las voces y quedarte solo con la principal.

## Paso 2 · Color, luz y retoque
Motor: `herramientas/color_natural.py` (detalle técnico en `herramientas/color/LEEME.md`). Convierte bien los videos
HDR del teléfono a SDR, corrige solo lo que está fuera de rango y aplica el retoque del perfil de la persona.
Siempre con `--estilo "<carpeta>"` (usa el `perfil-color.json` de esa carpeta, o el neutro).
1. `color_natural.py plan "<video>" trabajo/<nombre>/color/plan.json` (con tomas: un plan por toma, `plan1.json`…).
2. `color_natural.py foto "<video>" trabajo/<nombre>/color/f --plan ... --tiempos 3 10 20 --etapas A ABCD ABCDE`
   y muéstrale 3 cuadros (original normalizado / color y luz / final con retoque) y qué decidió el plan, en palabras.
3. Con su OK: un solo video → `color_natural.py video "<video>" trabajo/<nombre>/<nombre>_color.mp4 --plan ...`.
   Con tomas, el color se aplica al juntar (paso 3b). Ese archivo es la base de todo lo demás.
4. Pregunta: **«¿Sigo o te abro el editor de color?»**. Si pide el editor: ver «Editores» en CLAUDE.md, esperar a que
   escriba «listo» y usar el video con sus ajustes.
El motor es lento (~1 cuadro por segundo): un video de 1 minuto tarda unos 30 minutos. Corre en segundo plano y avisa.
La voz en off (audio aparte) no pasa por el color.

### 2b · Mitad y mitad: recortar a la persona (solo formato C)
`python herramientas/recortar_persona.py trabajo/<nombre>/<nombre>_color.mp4 trabajo/<nombre>/<nombre>_persona.mp4 --muestra trabajo/<nombre>/recorte.jpg --solo-muestra`
- Con el teléfono fijo (trípode o apoyado), el recorte arma una foto de la pared sola y separa a la persona punto por
  punto: bordes limpios en cara, pelo y dedos. Si la cámara se mueve, lo dice («pared sola: la cámara se mueve») y el
  borde queda más suave: avísale que para la próxima grabe con el teléfono fijo. Tarda cerca de 2 s por cuadro
  (un video de 30 s, unos 30 minutos): avísale antes y córrelo en segundo plano.
- Mira la hoja (original / recorte / plan B) y muéstrasela: dile qué modo eligió y por qué. Si el recorte se come
  pelo, manos o cara, o deja restos de pared, usa `--modo pared` (plan B: oscurece y desenfoca la pared real).
- Con su OK, la misma línea sin `--solo-muestra` (y con `--modo` si eligieron uno). `--nariz` y `--escala` mueven y
  agrandan a la persona (por defecto la agranda sola si grabó lejos; si se ve borrosa por agrandarla mucho, sugiere
  grabar más cerca); `--fondo` cambia los colores del degradado (los de la ficha).
- `<nombre>_persona.mp4` pasa a ser la fuente (en lugar de `<nombre>_color.mp4`) para transcribir, cortar y el
  editor de montaje. No uses `encuadrar.py` en este formato.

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

### 3c · Voz en off: unir cámara y voz en una sola fuente (solo tipo B con audio aparte)
1. Transcribe la voz en off (`transcribir.py "<audio o video VozOFF>" trabajo/<nombre>/transcripcion/voz1.json`).
   Si son varias tomas de voz, elige los trozos como en 3b.
2. Decide el orden: si el pedido lo dice, ese. Si no, pregunta una vez dónde va la voz en off, recomendando
   «gancho a cámara → voz en off → cierre a cámara» (y muestra en qué frase cortarías la cámara).
3. Escribe `trabajo/<nombre>/partes.json` (formato en `herramientas/armar_fuente.py`): partes `camara` (videos con
   color) y `voz` (audio aparte, o el sonido de un video VozOFF), con sus tiempos.
4. `python herramientas/armar_fuente.py trabajo/<nombre>/partes.json trabajo/<nombre>/<nombre>_fuente.mp4`
   → una sola fuente (la voz en off queda con fondo oscuro) y `<nombre>_fuente.mp4.partes.json`. Esa es la fuente
   para transcribir, cortar y el editor de montaje.
5. Transcribe la fuente y sigue con el paso 4. Si la voz en off va en la misma grabación (el pedido dice «de tal a
   tal frase es voz en off»), no hace falta este paso: las escenas completas tapan esa parte (paso 5).

## Paso 4 · Cortes
Según la ficha (ritmo): quita silencios, muletillas («eh», «este»), arranques en falso y repeticiones.
Deja ~0,06 s de aire antes y después de cada frase. Escribe `trabajo/<nombre>/cortes.json`:
`{"segmentos": [[inicio, fin], ...]}` (tiempos de `<nombre>_color.mp4`). Si los cortes son agresivos, muéstrale la lista.
- Primero, la altura de la cara (solo formato A y B): `python herramientas/encuadrar.py trabajo/<nombre>/<nombre>_color.mp4 trabajo/<nombre>/<nombre>_encuadrado.mp4`.
  Si la cara está baja, acerca un poco y la sube (si no, avisa y no crea nada). Si creó el archivo, ese pasa a ser la
  fuente: úsalo en lugar de `<nombre>_color.mp4` en cortar.py y en el editor de montaje (los tiempos no cambian: la transcripción sirve igual).
- Si hay luz (paso 0d), **antes de cortar** va el paso 4b; luego se corta desde `<nombre>_luz.mp4`.
- `python herramientas/cortar.py trabajo/<nombre>/<nombre>_color.mp4 trabajo/<nombre>/cortes.json trabajo/<nombre>/base.mp4 1080 1920`
  (con la fuente que corresponda: `_luz`, `_encuadrado`, `_persona` o `_color`).
  Escribe también `base.mp4.mapa.json`. (El kit hace videos verticales 1080x1920; horizontal todavía no.)
- `python herramientas/remapear_palabras.py trabajo/<nombre>/transcripcion_corregida.json trabajo/<nombre>/base.mp4.mapa.json trabajo/<nombre>/palabras.json`

## Paso 4b · Luz (si el paso 0d eligió una; si es `ninguna`, se salta)
Va sobre la fuente de ese momento (`_encuadrado`, `_persona` o `_color`), ya con `cortes.json` escrito:
`python herramientas/luz.py video trabajo/<nombre>/<fuente>.mp4 trabajo/<nombre>/<nombre>_luz.mp4 --ajuste contraluz --intensidad media`
- **Por partes**: `--ajuste estudio --partes "0-3.2 bicolor media" --cortes trabajo/<nombre>/cortes.json`. Con
  `--cortes`, los tiempos de las partes son del **video terminado** (el gancho = desde 0 hasta que termina su frase;
  sácalo de `palabras` o calcúlalo con los cortes). Entre partes hay un fundido de 0,3 s. Anota la elección en
  `trabajo/<nombre>/luz.json` (`{"ajuste": …, "intensidad": …, "partes": […]}`; se puede pasar con `--config`).
- **Para elegir**: `python herramientas/luz.py comparar trabajo/<nombre>/<fuente>.mp4 trabajo/<nombre>/luz_comparar.jpg --tiempo <t> [--intensidad media]`
  (el mismo cuadro antes y con los 5 ajustes). Mírala tú primero y muéstrasela.
- Tarda: `estudio` ~0,2 s por cuadro; los otros (usan el recorte de la persona) ~1–3 s por cuadro (30 s de video,
  15–45 min): avísale y córrelo en segundo plano. Si dice «la cámara se mueve», el borde de la luz queda más suave.
- Mira 2–3 cuadros del resultado antes de seguir: piel natural (ni verde ni gris), sin línea clara alrededor de la
  persona, el halo o el trazo donde corresponde. Si algo se ve raro, baja la intensidad o cambia de ajuste y díselo.
- `<nombre>_luz.mp4` pasa a ser **la fuente** para cortar y para el editor de montaje (`--fuente`).

## Paso 5 · Plan del video (subtítulos, gráficos, animaciones, íconos, sonidos)
Escribe `trabajo/<nombre>/plan.json` siguiendo `plan.md` y la ficha de la carpeta (o `ficha-base.md`):
- `palabras` de `palabras.json`, `tramos` del mapa (con el zoom de cada uno, si el estilo usa zooms).
- `acento`: mídelo con `python herramientas/acento.py base.mp4 --muestra trabajo/<nombre>/acento.jpg`, mira la muestra
  y corrige a mano si eligió algo raro (una pared, un sillón).
- `carpetaEstilo` y `estilo`: la carpeta elegida y los tamaños, posición y fuentes de la ficha.
- Gráficos, íconos y sonidos solo donde el estilo lo pide y solo con palabras o cifras que la persona dijo.
  Íconos: logo en `estilo N/logos/` (si falta, conseguirlo de una fuente libre y guardarlo ahí) o pictograma con
  `python herramientas/icono.py --estilo "estilo N" <nombre>` (nombres en lucide.dev/icons).
- **Tipo B (voz en off)**: `python herramientas/tramos_voz.py trabajo/<nombre>/<nombre>_fuente.mp4.partes.json trabajo/<nombre>/base.mp4.mapa.json`
  dice en qué segundos cae la voz en off. Cúbrelos enteros con `escenas` de `zona: 'completa'`, una tras otra
  (cada 2–4 s), cada una con lo que se dice en ese momento (ver `plan.md`: texto grande, niveles, diagrama,
  perfil, mensajes, botón, íconos; cursor y toques; acercamientos; glitch). Sin huecos: si no hay nada que mostrar,
  un texto grande con la frase clave. Nunca una pantalla vacía: el primer elemento (o el `titulo`) aparece antes de
  0,5 s desde que empieza la escena. En los mensajes, solo frases dichas (sin agregar preguntas).
- **Animaciones tipo tutorial**: si el pedido dice «tipo tutorial», «paso a paso con ventanas», «como en el video de
  Kathy», o la ficha lo pide, las escenas que tapan la voz en off (o la mitad de arriba) usan los tipos de
  `EscenasTutorial.tsx`: `tarjetas`, `carpetas`, `reels`, `archivos`, `pedido` (+ `tomas`), `conversacion`,
  `checklist` (+ `barra`), `versiones`, `documento`, `comentario` (+ `regalo`) y `tomas`, con `encabezado` arriba y
  `fila` de píldoras abajo (ver `plan.md`). Duran más que las otras (4–12 s), porque cada una muestra un paso, y
  sus elementos aparecen cuando se dicen. Elige el tipo según lo que dice en ese momento: lo que se necesita →
  `tarjetas`; dónde va algo → `carpetas` o `archivos`; qué se le pide a la app → `pedido`; qué pregunta la app →
  `conversacion`; qué hace la app → `checklist` con `barra`; elegir una versión → `versiones`; guardar reglas →
  `documento`; «comenta X» → `comentario`. Ejemplo real completo: `herramientas/ejemplos/escenas-tutorial.json`.
  Si no pide «tipo tutorial», usa los tipos de siempre (o mézclalos).
- **Tipo C (mitad y mitad)**: `formato: 'mitad'`, subtítulos en píldora de la ficha, y `escenas` de
  `zona: 'arriba'` de principio a fin, una tras otra, con lo que la persona dice (mismas reglas).
- Sonidos de las escenas: `whoosh` al entrar, `clic` en cada toque, `nivel` al encender niveles, `glitch` con la
  transición glitch, `notificacion` cuando llega un mensaje.

## Paso 5b · Fotogramas antes de exportar (siempre que haya escenas; opcional en el tipo A)
`python herramientas/render.py trabajo/<nombre>/plan.json --base trabajo/<nombre>/base.mp4 --cuadros <t1> <t2> …`
(un momento por escena, y los toques) → PNG en `trabajo/<nombre>/cuadros/`. Míralos tú primero (textos cortados,
algo que tape la cara, cursor fuera del botón, palabras que aparecen antes de decirse) y muéstrale una hoja a la
persona antes de exportar. Es rápido: no renderiza el video entero.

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
En pocas líneas: con qué carpeta y ficha editaste (y si fue la base neutra), el formato, duración final, qué cortaste
(y de qué tomas salió cada parte), qué gráficos, animaciones, íconos y sonidos puso y en qué segundo, qué color de
acento midió, qué modo de recorte usó (formato C), y **qué decisiones tomaste por tu cuenta**.

## Paso 9 · Editor de montaje
Déjalo listo (ver «Editores» en CLAUDE.md) y pregúntale si quiere abrirlo para cambiar algún detalle a mano
(sin gastar créditos).

---

## Cambios: ¿solo este video o para todos?
- **Por defecto, un cambio vale solo para el video en curso.** Aplícalo en `trabajo/<nombre>/` (plan, cortes, color)
  y anótalo en `trabajo/<nombre>/notas.md`. **No toques la ficha.**
- **Cuando la persona pide guardar un cambio general** («guárdalo», «de ahora en adelante», «en todos los videos»,
  «siempre así»), escríbelo en la ficha **de la carpeta con la que se editó ese video** (`fichas/estilo-N.md`), en
  la sección que corresponde, como regla concreta con la fecha. Si la ficha estaba SIN DEFINIR y la carpeta tiene
  referencias, créala primero desde `ficha-base.md` (Estado «DEFINIDO <fecha>»); si la carpeta está vacía, anótalo en
  «Ya guardado» y deja la ficha SIN DEFINIR (así, cuando ponga referencias, igual se le pregunta qué le gusta).
  Confírmale qué regla quedó guardada y en qué carpeta.
- **Cuando la persona aprueba un video** («me gusta», «quedó perfecto», «listo», «aprobado») y en ese video pidió
  cambios (los de `notas.md`), **ofrécele guardarlos en la ficha de esa carpeta**: muéstrale la lista corta de
  cambios y pregunta cuáles guardar para los próximos videos con esa carpeta. Guarda solo los que diga.
- Si no está claro si es general, pregunta una sola vez: «¿Lo dejo solo para este video o lo guardo para todos los
  de estilo N?».
- Nunca cambies las «Reglas que nunca cambian» por un pedido de estilo; si un pedido choca con ellas, explícalo.
