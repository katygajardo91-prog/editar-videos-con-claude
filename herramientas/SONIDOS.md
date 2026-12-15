# Efectos de sonido del kit: de dónde sale cada uno

Todos los sonidos los **crea el propio kit** con `herramientas/generar_sfx.py` (ffmpeg, a partir de ondas y ruido
generados por fórmula). No son grabaciones ni muestras de nadie, así que no tienen derechos de terceros: su licencia
es la del repositorio (**MIT**) y se pueden usar en videos comerciales, regalar y redistribuir en un repositorio
público. Se crean al instalar (`herramientas/instalar.py`, paso 7) en `herramientas/sfx/` (48 kHz, mono, WAV).

| Sonido | Para qué | Cómo se hace |
|---|---|---|
| `whoosh` | entrada de tarjetas y escenas | ruido rosa filtrado (250–2600 Hz) con subida y bajada suaves y un eco corto |
| `pop` | aparece un gráfico o ícono | onda seno que baja de tono rápido (950 Hz → abajo) con caída exponencial |
| `tick` | marcas pequeñas | clic agudo: senos de 2400 y 4800 Hz de 60 ms |
| `impact` | golpe fuerte | seno grave que baja (95 Hz) + ráfaga de ruido marrón |
| `clic` | toques del cursor, botones | dos transitorios muy cortos (3300/1500 Hz y 2700 Hz, 50 ms en total) |
| `glitch` | transición glitch | onda cuadrada que salta de tono cada 25 ms, cortada, con ráfagas de ruido y reducción de bits |
| `nivel` | subir de nivel, niveles que se encienden | arpegio do-mi-sol-do (523–1047 Hz) con armónico y eco corto |
| `notificacion` | llega un mensaje | dos campanitas (880 Hz y 1318,5 Hz con un parcial inarmónico) |

Para cambiar uno: edita su fórmula en `generar_sfx.py` y vuelve a correrlo. Si agregas sonidos de otra fuente,
usa solo licencias que permitan redistribuir (por ejemplo CC0, como los packs de kenney.nl) y anota aquí de dónde
salió cada archivo, su autor y su licencia.
