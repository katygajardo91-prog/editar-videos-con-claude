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
| `ocultarSubs` | `[desde, hasta]` donde no van subtítulos (porque un gráfico ya muestra esas palabras). |
| `acento` | Color de acento del video (`acento.py`). |
| `estilo` | Look de la persona (ver `tipos.ts`, tipo `Estilo`): fuentes (archivos de `estilo/fuentes/` o `herramientas/fuentes/`), color de texto, posición, tamaño, mayúsculas, caja de los subtítulos, punto del zoom, `alturas` (gancho 0,60 y paneles 0,62 por defecto: bajarlos si tapan la cara). |
| `gancho` | Texto grande que se arma palabra por palabra al inicio. `grande: true` usa la fuente manuscrita. |
| `datos` | Panel al costado con palabras o cifras dichas; `partes` aparecen cuando se dicen; `op` (+ = ≠ → ×) arma cálculos; `logo` arriba; `arriba` = posición vertical (0,74 por defecto). |
| `iconos` | Ficha cuadrada al costado con `imagen` (`iconos/<archivo>` de `estilo/iconos` o `estilo/logos`); `cubrir: true` para fotos o capturas; `centro` = altura (0,44 por defecto). |
| `listas`, `comparaciones`, `cta` | Paneles superpuestos sincronizados con la voz. |
| `tarjetasSeccion`, `tarjetasGrandes` | Pantalla completa (cuentan como cambio de plano). |
| `destellos` | Destello blanco de 3 cuadros. |
| `sfx` | `whoosh`, `pop`, `tick` o `impact` (en `herramientas/sfx/`), `vol` 0,05–0,3. |

Reglas: nada sobre la cara (revisar en los cuadros), nada en el 12 % inferior, máximo un gráfico a la vez, y solo
palabras o cifras que la persona dijo.
