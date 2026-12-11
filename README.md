# Editar videos con Claude

Un sistema gratuito para que **Claude Code** edite tus videos verticales (reels, TikToks, shorts) en tu propio
computador: junta tus tomas, corta silencios y errores, arregla el color y la luz, pone subtítulos animados,
gráficos, íconos y sonidos, y exporta listo para subir. Tú defines el estilo; Claude lo recuerda.

Funciona en **Mac** y **Windows**. No necesitas saber programar ni editar.

## Cómo empezar
1. Descarga este repositorio (botón verde **Code → Download ZIP**) y descomprímelo.
2. Abre la carpeta con **Claude Code** y escríbele: **«Lee EMPIEZA-AQUI e instala lo que necesito»**.
3. Pon videos que te gusten en `estilo/`, tus grabaciones en `videos sin editar/` y pide: **«Edita mi video …»**.

Detalles en [EMPIEZA-AQUI.md](EMPIEZA-AQUI.md).

## Qué hace
- **Tu estilo**: en el primer video, Claude mira tus referencias y te pregunta cómo quieres los cortes, subtítulos,
  gráficos, sonidos y color. Lo guarda y lo usa en todos los videos siguientes.
- **Tomas**: `Clase1.mov`, `Clase2.mov`… se juntan en un solo video con las mejores partes.
- **Cambios**: lo que corriges en un video queda solo en ese video; si dices «guárdalo para todos», pasa a tu estilo.
- **Editor a mano** en el navegador (estilo CapCut) para cortar, cambiar textos, íconos, sonidos y color sin gastar créditos.

## Carpetas
| Carpeta | Qué va |
|---|---|
| `videos sin editar/` | tus grabaciones originales (nunca se modifican) |
| `estilo/` | videos de referencia, y opcionalmente tus logos, íconos y fuentes |
| `resultados/` | los videos terminados (`nombre_v1.mp4`, `_v2`…) |
| `herramientas/` | los programas (los instala Claude) |

## Necesitas
- Claude Code (con tu cuenta de Claude).
- ~6 GB libres y conexión a internet para la instalación (una vez).

## Licencias
El código y los textos de este repositorio son [MIT](LICENSE). Lo que se descarga al instalar (Remotion, ffmpeg,
Whisper, fuentes, modelos) tiene su propia licencia: ver [LICENCIAS-DE-TERCEROS.md](LICENCIAS-DE-TERCEROS.md).
**Ojo con Remotion**: es gratis para personas y empresas de hasta 3 empleados; empresas más grandes necesitan su licencia.
