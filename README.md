# Editar videos con Claude

Un sistema gratuito para que **Claude Code** edite tus videos verticales (reels, TikToks, shorts) en tu propio
computador: junta tus tomas, corta silencios y errores, arregla el color y la luz, pone subtítulos animados,
gráficos, animaciones, íconos y sonidos, y exporta listo para subir. Tú defines el estilo; Claude lo recuerda.

Sirve para tres tipos de video:
- **Hablando a cámara** en pantalla completa.
- **Con voz en off**: las partes en voz en off se cubren con animaciones (textos grandes, diagramas, interfaces
  genéricas, íconos) y se unen con lo que grabaste a cámara.
- **Mitad y mitad**: tú abajo (recortada sin pantalla verde, sobre un fondo oscuro) y animaciones arriba. Para que
  el recorte quede limpio, graba con el teléfono fijo (trípode o apoyado) y muévete un poco: así el kit ve la pared sola.

Funciona en **Mac** y **Windows**. No necesitas saber programar ni editar.

## Cómo empezar
1. Descarga este repositorio (botón verde **Code → Download ZIP**) y descomprímelo.
2. Abre la carpeta con **Claude Code** y escríbele: **«Lee EMPIEZA-AQUI e instala lo que necesito»**.
3. Pon de 3 a 5 videos que te gusten en `estilo 1/` y otros en `estilo 2/` (tú decides qué va en cada una; por
   ejemplo, en la 1 videos hablando a cámara y en la 2 videos mitad y mitad), tus grabaciones en
   `videos sin editar/` y pide, por ejemplo: **«Edita el video llamado mi primer reel con el estilo de la carpeta estilo 2»**.

Detalles en [EMPIEZA-AQUI.md](EMPIEZA-AQUI.md).

## Qué hace
- **Tus dos estilos**: en el primer video con cada carpeta, Claude mira esas referencias (también si son pantalla
  completa o mitad y mitad), te pregunta qué te gusta de cada una y guarda una ficha de estilo para esa carpeta.
  Si una carpeta está vacía, usa un estilo base neutro y te avisa.
- **Voz en off**: si grabas un audio aparte (o un video con «VozOFF» en el nombre), o dices qué parte es voz en
  off, esa parte va con animaciones a pantalla completa. También **tipo tutorial**, como en el video «Edición con
  Claude»: ventanas, carpetas, un pedido que se escribe solo y una lista que se va marcando (pide «animaciones tipo
  tutorial»).
- **Tomas**: `Clase1.mov`, `Clase2.mov`… se juntan en un solo video con las mejores partes.
- **Cambios**: lo que corriges en un video queda solo en ese video; si dices «guárdalo para todos», o cuando apruebas
  un video y aceptas guardar lo que pediste, pasa a la ficha de esa carpeta.
- **Luz**: cinco ajustes para que el video no se vea plano ni opaco (ver abajo).
- **Editor a mano** en el navegador (estilo CapCut) para cortar, cambiar textos, íconos, sonidos y color sin gastar créditos.

## Ajustes de luz
Como la «Adición de iluminación» de CapCut, con tus colores (vino tinto, azul, morado y lila). Cada uno tiene tres
intensidades: **suave**, **media** y **fuerte**.

| Ajuste | Qué hace |
|---|---|
| **Luz de estudio** | Sin color: más luz en la cara, más contraste, piel un poco más cálida, negros limpios, viñeta y brillo suaves. Arregla lo «plano y opaco». |
| **Bicolor vino y azul** | Luz vino tinto desde un lado y azul desde el otro, sobre ti y un poco sobre el fondo. |
| **Contraluz morado** | Un halo morado detrás de ti, como una luz de color en la espalda. |
| **Trazo lila** | Una línea fina de luz lila en el borde de tu silueta (pelo, hombros, brazos). |
| **Noche azul** | Fondo más oscuro y frío, con tu cara bien iluminada. |

Pídelo así: **«Edita mi primer reel con el estilo de la carpeta estilo 2 y luz contraluz morado, intensidad media»**.
También por partes: **«el hook con bicolor y el resto con luz de estudio»**. Si no dices nada, «estilo 1» queda como
siempre y «estilo 2» usa Luz de estudio. Si no sabes cuál, pide «muéstrame las luces» y Claude te arma una imagen
con el mismo cuadro en cada ajuste para que elijas. Los ajustes con color se ven mejor si grabas con el teléfono fijo.

## Carpetas
| Carpeta | Qué va |
|---|---|
| `videos sin editar/` | tus grabaciones originales (nunca se modifican) |
| `estilo 1/` y `estilo 2/` | videos de referencia (3 a 5 en cada una), y opcionalmente tus logos, íconos y fuentes |
| `resultados/` | los videos terminados (`nombre_v1.mp4`, `_v2`…) |
| `herramientas/` | los programas (los instala Claude) |

## Necesitas
- Claude Code (con tu cuenta de Claude).
- ~6 GB libres y conexión a internet para la instalación (una vez).

## Si tenías la versión anterior
Antes había una sola carpeta `estilo/`. Pasa sus videos a `estilo 1/` (o pídele a Claude que lo haga). Tu estilo
guardado estaba en `.claude/skills/editar-video/mi-estilo.md`: pídele a Claude que lo pase a la ficha de «estilo 1».

## Licencias
El código y los textos de este repositorio son [MIT](LICENSE). Lo que se descarga al instalar (Remotion, ffmpeg,
Whisper, fuentes, modelos) tiene su propia licencia: ver [LICENCIAS-DE-TERCEROS.md](LICENCIAS-DE-TERCEROS.md).
Los efectos de sonido los crea el propio kit (MIT; detalle en [herramientas/SONIDOS.md](herramientas/SONIDOS.md)) y
las fuentes son libres (SIL OFL): todo se puede regalar y redistribuir.
**Ojo con Remotion**: es gratis para personas y empresas de hasta 3 empleados; empresas más grandes necesitan su licencia.
