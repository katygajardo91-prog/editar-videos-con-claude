# Formato del plan (`trabajo/<nombre>/plan.json`)

El plan describe todo lo que va encima del video ya cortado (`base.mp4`). Lo lee
`herramientas/remotion/src/reel/Reel.tsx` (tipos en `tipos.ts`). **Tiempos en segundos del video cortado**
(los de `palabras.json`). Todo lo que falte se completa con listas vacías al exportar (`render.py`).

```json
{
  "duracion": 38.4,
  "tramos": [{"inicio": 0, "dur": 3.2, "zoom": 1.0}, {"inicio": 3.2, "dur": 2.9, "zoom": 1.12}],
  "palabras": [{"p": "Hoy", "i": 0.10, "f": 0.32, "tramo": 0}],
  "enfasis": [5, 17],
  "punches": [],
  "blurSalida": [],
  "ocultarSubs": [],
  "acento": "#7FB3FF",
  "estilo": {"subtitulos": {"alto": 0.68, "tam": 64, "peso": 600, "mayusculas": false, "enfasisColor": "acento"}},
  "gancho": {"pantallas": [{"desde": 0, "hasta": 2.4, "lineas": [{"palabras": [/* palabras del gancho */], "grande": false}]}]},
  "datos": [{"t": 6.1, "dur": 2.5, "lado": "der", "etiqueta": "ahorras", "partes": [{"texto": "3 horas", "t": 6.3}],
             "numero": {"valor": 3, "t": 6.3, "sufijo": " h"}}],
  "iconos": [{"t": 9.0, "dur": 2.0, "lado": "izq", "imagen": "iconos/clock.svg"}],
  "listas": [{"desde": 12, "hasta": 16, "titulo": "errores", "items": [{"texto": "no planificar", "t": 12.6}]}],
  "comparaciones": [{"desde": 18, "hasta": 21, "a": {"texto": "rápido", "t": 18.2}, "o": {"texto": "o", "t": 18.8}, "b": {"texto": "bien hecho", "t": 19.3}}],
  "tarjetasSeccion": [{"desde": 22, "hasta": 23.5, "chico": {"texto": "paso", "t": 22.1}, "grande": {"texto": "dos", "t": 22.4}}],
  "tarjetasGrandes": [],
  "cta": [{"desde": 35, "hasta": 38, "pregunta": {"texto": "¿te sirvió?", "t": 35.2}, "texto": {"texto": "guárdalo", "t": 36.0}, "emoji": ""}],
  "destellos": [22.0],
  "sfx": [{"t": 6.1, "nombre": "pop", "vol": 0.12}, {"t": 22.0, "nombre": "whoosh", "vol": 0.15}]
}
```

| Campo | Qué es |
|---|---|
| `tramos` | Uno por segmento de `cortes.json` (mismo orden): `inicio` y `dur` del mapa (`base.mp4.mapa.json`), `zoom` 1,0 = normal. |
| `palabras` | De `palabras.json` (las escribe `remapear_palabras.py`). Corrige aquí la ortografía si hace falta. |
| `enfasis` | Índices de `palabras` que van como palabra destacada (1 por frase como máximo). |
| `punches` | Segundos donde la cámara se acerca de golpe a 1,30 (hasta el fin del tramo). |
| `blurSalida` | Segundos donde el plano sale con desenfoque (antes de una tarjeta). |
| `ocultarSubs` | `[desde, hasta]` donde no van subtítulos (porque un gráfico ya muestra esas palabras; siempre durante el `gancho`). |
| `acento` | Color de acento del video (`acento.py`). |
| `estilo` | Look de la persona (ver `tipos.ts`, tipo `Estilo`): fuentes (archivos de `estilo N/fuentes/` o `herramientas/fuentes/`), color de texto, posición, tamaño, mayúsculas, caja de los subtítulos, punto del zoom, `alturas` (gancho 0,60 y paneles 0,62 por defecto: bajarlos si tapan la cara), `animaciones.colores` (colores vivos de escenas y píldora destacada; por defecto salen del acento con más brillo). |
| `gancho` | Texto grande que se arma palabra por palabra al inicio. `grande: true` usa la fuente manuscrita. |
| `datos` | Panel al costado con palabras o cifras dichas; `partes` aparecen cuando se dicen; `op` (+ = ≠ → ×) arma cálculos; `logo` arriba; `arriba` = posición vertical (0,74 por defecto). |
| `iconos` | Ficha cuadrada al costado con `imagen` (`iconos/<archivo>` de `estilo/iconos` o `estilo/logos`); `cubrir: true` para fotos o capturas; `centro` = altura (0,44 por defecto). |
| `listas`, `comparaciones`, `cta` | Paneles superpuestos sincronizados con la voz. |
| `tarjetasSeccion`, `tarjetasGrandes` | Pantalla completa (cuentan como cambio de plano). |
| `destellos` | Destello blanco de 3 cuadros. |
| `sfx` | `whoosh`, `pop`, `tick`, `impact`, `clic`, `glitch`, `nivel` o `notificacion` (en `herramientas/sfx/`), `vol` 0,05–0,3. |
| `carpetaEstilo` | `"estilo 1"` o `"estilo 2"`: de dónde salen logos, íconos, fuentes y color. |
| `formato` | `"completo"` (por defecto) o `"mitad"` (la fuente viene de `recortar_persona.py`; las escenas van arriba). |
| `escenas` | Animaciones (abajo). |
| `glitches` | Segundos con transición glitch (6 cuadros, sobre todo el cuadro). |

Reglas: nada sobre la cara (revisar en los cuadros), nada en el 12 % inferior, máximo un gráfico a la vez, y solo
palabras o cifras que la persona dijo.

## Escenas (voz en off y mitad y mitad) — `herramientas/remotion/src/reel/Escenas.tsx`

```json
"formato": "mitad",
"estilo": {"subtitulos": {"pildora": true, "alto": 0.48, "tam": 54}, "mitad": {"division": 0.5}},
"escenas": [
  {"desde": 0, "hasta": 3.9, "zona": "arriba", "tipo": "texto",
   "lineas": [{"texto": "este video", "t": 0.1}, {"texto": "con Claude", "t": 2.9, "acento": true}]},
  {"desde": 3.9, "hasta": 5.9, "zona": "arriba", "tipo": "perfil", "entrada": "glitch",
   "perfil": {"nombre": "Tu Marca", "usuario": "@tu_cuenta", "bio": "…", "boton": "Seguir", "botonHecho": "Siguiendo", "tBoton": 4.7,
              "stats": [{"valor": "128", "etiqueta": "videos"}]},
   "cursor": [{"t": 4.0, "x": 0.3, "y": 0.95}, {"t": 4.7, "objetivo": "boton", "toque": true}]},
  {"desde": 5.9, "hasta": 8.1, "zona": "arriba", "tipo": "niveles", "forma": "escalera",
   "niveles": [{"texto": "aquí te cuento", "t": 5.9}, {"texto": "paso a paso", "t": 7.3}],
   "acercamientos": [{"t": 7.3, "escala": 1.12, "x": 0.5, "y": 0.3}]}
]
```

| Campo de la escena | Qué es |
|---|---|
| `desde`, `hasta` | Cuándo está (segundos del video cortado). Una tras otra, sin huecos. |
| `zona` | `completa` (tapa todo el cuadro: voz en off) o `arriba` (mitad de arriba, solo con `formato: "mitad"`). |
| `tipo` | `texto` (`lineas` grandes en mayúsculas), `niveles` (`niveles` que se encienden de abajo arriba; `forma` `piramide` o `escalera`), `diagrama` (`nodos` unidos con flechas; ≤3 en fila, más en columna; `icono` opcional), `perfil` (perfil genérico de una app), `mensajes` (`chat` con burbujas `yo`/`otro`; antes de cada `otro`, «escribiendo…»), `boton` (botón grande que se toca en `boton.t`), `iconos` (fichas con `imagen` y `texto`). |
| `entrada` | `subir` (por defecto), `fundido`, `corte` o `glitch` (agrega la transición glitch en `desde`). |
| `titulo` | `{texto, t}`: título chico arriba, en color acento. |
| `cursor` | Puntos `{t, x, y}` (fracción de la zona) u `{t, objetivo: "boton"}` (llega solo al botón del perfil, del chat o del botón grande); `toque: true` hace el toque con onda. |
| `acercamientos` | `{t, escala, x, y, hasta?}`: acerca la animación a ese punto (vuelve en `hasta`). |
| `fondo` | Fondo CSS de una escena completa (por defecto el degradado oscuro de `estilo.mitad.fondo`). |

- Cada `t` de líneas, niveles, nodos, mensajes e íconos es el momento en que la persona lo dice: el texto aparece
  recién ahí (los niveles apagados no muestran su texto).
- Las interfaces son genéricas: nombre «Tu Marca», «@tu_cuenta» y contadores de ejemplo (decorado). Nada de logos ni
  marcas reales en ellas. Lo que importa para el mensaje: solo palabras de la persona.
- Íconos de escenas: `iconos/<archivo>.svg` (de `icono.py --estilo …` o de `estilo N/iconos`/`logos`).
- Subtítulos en píldora (`estilo.subtitulos.pildora: true`): cápsula `caja` (blanca por defecto) con texto
  `colorTexto` (casi negro), en mayúsculas, fuente `estilo.fuentes.pildora` (Montserrat); la palabra destacada va en
  una píldora color acento. Los textos grandes usan `estilo.fuentes.display` (Anton).
- Revisar siempre con `render.py … --cuadros` antes de exportar.

## Escenas tipo tutorial — `herramientas/remotion/src/reel/EscenasTutorial.tsx`

Para explicar un **proceso paso a paso** (cómo se usa una app, qué se pide, qué pasa después), como en el video
«Edición con Claude». Se usan igual que las otras escenas (`plan.escenas[]`, `zona: "completa"` en voz en off o
`"arriba"` en mitad y mitad) y se pueden mezclar con ellas. Ejemplo completo y real (14 escenas, 101 s):
`herramientas/ejemplos/escenas-tutorial.json`.

```json
{"desde": 0, "hasta": 10.6, "zona": "completa", "tipo": "tarjetas",
 "encabezado": {"chico": "para esto", "grande": "vas a necesitar", "t": 0.0},
 "tarjetas": [{"titulo": "skills", "sub": "te las voy a regalar", "imagen": "iconos/gift.svg", "t": 1.6},
              {"titulo": "Claude Code", "sub": "versión escritorio", "t": 5.0}],
 "fila": [{"texto": "plan Pro en adelante", "t": 7.3, "activo": true},
          {"texto": "versión gratuita", "t": 8.6, "tacha": {"t": 9.3}}]},
{"desde": 52.5, "hasta": 62.4, "zona": "completa", "tipo": "pedido", "ventana": "Claude Code",
 "encabezado": {"chico": "luego le pides a Claude", "grande": "que junte las tomas", "t": 52.6},
 "pedido": {"texto": "Junta todas las tomas en un solo video…", "t": 53.6, "hasta": 61.9},
 "tomas": {"cantidad": 3, "t": 54.4, "juntar": {"t": 55.0}, "sinSilencios": {"t": 58.6}, "sinRepeticiones": {"t": 59.1}}}
```

| Campo (todas, opcional) | Qué es |
|---|---|
| `encabezado` | `{chico?, grande, t}`: etiqueta chica + frase grande en cursiva, arriba. Con palabras que dijo. |
| `ventana` | Título de la ventana de app (carpetas, reels, archivos, pedido, conversación). |
| `logo` | Imagen de la app de la que habla (`logos/<archivo>`), **solo si la nombra** y el logo está en `estilo N/logos/` (de su página de prensa oficial). Sin logo, no se dibuja nada. |
| `fila` | Píldoras abajo: `{texto, t, activo?, tacha?: {t}, antes?: "o" \| "→"}`. |

| `tipo` | Campos | Qué dibuja |
|---|---|---|
| `tarjetas` | `tarjetas: [{titulo, t, sub?, chico?, imagen?, destacada?, tacha?: {t}}]` | Fichas de vidrio lado a lado (lo que necesitas, planes, opciones). |
| `carpetas` | `carpetas: [{texto, t}]` | Ventana con carpetas que aparecen. |
| `reels` | `reels: [{t, texto?, marca?: {t}}]`, `nota?: {texto, t}` | Fichas de video abstractas (nunca contenido de otros), con tic opcional. |
| `archivos` | `archivos: [{texto, t, ext?}]` | Lista de archivos; el número final va en color (tomas). |
| `pedido` | `pedido: {texto, t, hasta, etiqueta?}` | Caja de chat donde el texto se escribe solo entre `t` y `hasta` y se envía. |
| `conversacion` | `conversacion: [{texto, t, de: "app" \| "yo"}]` | Burbujas: la app pregunta (con `logo`), la persona responde. |
| `checklist` | `checklist: {titulo?, items: [{texto, t, icono?}], barra?: {texto?, t, hasta}}` | Lista que se va marcando, con barra de progreso. |
| `versiones` | `versiones: [{texto, t}]`, `favorita?: {n, t}` | v1, v2, v3… y un corazón en la elegida. |
| `documento` | `documento: {titulo, sub?, t}` | Hoja (manual, ficha, guía) que se va llenando. |
| `comentario` | `comentario: {texto, t, enviado?: {t}}`, `regalo?: {chico?, grande, sub?, t}` | Caja de comentario que escribe la palabra y se envía; panel de lo que regala. |
| `tomas` | `tomas: {cantidad: 1 \| 3, t, juntar?: {t}, sinSilencios?: {t}, sinRepeticiones?: {t}}` | Tiras de audio que se juntan y pierden silencios y repeticiones (un dibujo, no el audio real). En otra escena (ej. `pedido`), `tomas` dibuja las tiras chicas abajo. |

- Todos los tiempos van en campos `t`, `desde` o `hasta` (así el editor de montaje los mueve solos al cortar).
- Cada elemento aparece cuando la persona lo dice. Textos: sus palabras, o el pedido exacto que muestra.
- Una escena cada 4–12 s; la siguiente empieza en la mitad del silencio entre frases.
- Íconos de `tarjetas` y `checklist`: `python herramientas/icono.py --estilo "estilo N" <nombre>` → `iconos/<nombre>.svg`.
