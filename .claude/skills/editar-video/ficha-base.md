# Ficha base (neutra)

> Valores de partida para cualquier carpeta de estilo. **No se edita para una persona**: se usa cuando una carpeta
> está vacía o su ficha todavía dice «SIN DEFINIR» (avisándole a la persona), y es el molde de cada ficha nueva.
> Las fichas de cada carpeta están en `fichas/estilo-1.md` y `fichas/estilo-2.md`. Cada regla guardada lleva la fecha.

## Formato
- Pantalla completa hablando a cámara (secciones 1–9). Si el pedido o las referencias dicen «mitad y mitad»,
  sección 10. Partes con voz en off: sección 11.

## 1. Ritmo y cortes (neutro)
- Cortar pausas de más de 0,4 s; dejar ~0,06 s de aire antes y después de cada frase.
- Quitar muletillas, arranques en falso y repeticiones (quedarse con el último intento completo).
- Volumen final: −14 LUFS, pico −1 dBTP.

## 2. Zooms (neutro)
- Alternar en los cortes entre plano normal (zoom 1,0) y cercano (1,12), nunca el mismo dos cortes seguidos.
- Sin punch-in en palabras (lista `punches` vacía) salvo que la persona lo pida.

## 3. Subtítulos (neutro)
- Sí. Fuente Inter, peso 600, 64 px (lienzo 1080x1920), blancos con sombra suave, sin caja.
- 1 a 3 palabras por bloque (máx. 16 caracteres). Sin punto final; con tildes y ¿ ¡.
- Centro vertical al 68 % del alto (debajo de la cara). Nunca en el 12 % inferior (botones de la app).
- Palabra destacada: 1 por frase como máximo, en su propia línea, más grande; blanca.

## 4. Gráficos (neutro)
- Solo cuando dice una cifra, una lista o una comparación, y solo con sus palabras.
- Datos al costado: panel de vidrio oscuro debajo de los subtítulos (`arriba` 0,74), máximo 1 a la vez.
- Sin tarjetas de pantalla completa salvo que el video tenga partes numeradas.

## 5. Íconos y logos (neutro)
- Ficha con el logo cuando nombra una app o marca (máx. 1 cada 4 s). Pictogramas de Lucide para cosas concretas.
- Emojis: no.

## 6. Color de acento (neutro)
- Un acento por video, medido con `herramientas/acento.py` (lo que más sobresale: ropa u objeto).

## 7. Sonido (neutro)
- Voz siempre protagonista. Efectos suaves (pop al entrar un gráfico o ícono, whoosh en tarjetas) 12–18 dB bajo la voz.
- Sin música salvo que la pida.

## 8. Color, luz y retoque (neutro)
- Perfil `herramientas/perfiles/natural.json`: corrige solo lo que está fuera de rango, retoque suave (0,2).
- (Si la persona pide otro look, su perfil queda en `<carpeta>/perfil-color.json` y se anota en la ficha qué cambió.)

## 8b. Luz (neutro)
- `ninguna` (el video queda con la luz del paso de color). Opciones y cómo pedirlas: paso 0d de la skill
  (`estudio`, `bicolor`, `contraluz`, `trazo`, `noche`; suave / media / fuerte).

## 9. Cierre (neutro)
- Terminar 0,4 s después de la última palabra útil. Si dice un llamado a la acción, panel con sus palabras exactas.

## 10. Formato mitad y mitad (neutro)
- Persona abajo, recortada sin pantalla verde (`herramientas/recortar_persona.py`, modo `auto`: si el recorte falla
  usa el plan B, pared oscurecida y desenfocada), nariz al 71 % del alto, escala automática (agranda si grabó lejos).
- Fondo: degradado oscuro `#1C1B23` → `#08080B` (el mismo arriba y abajo, sin costura).
- Arriba (mitad superior, `estilo.mitad.division` 0,5): siempre una escena (`zona: 'arriba'`), una tras otra, cada
  2–4 s, con lo que la persona está diciendo: texto grande, niveles, diagrama, interfaz genérica, botón o íconos.
- Subtítulos: píldora blanca con texto casi negro, Montserrat 800, MAYÚSCULAS, 54 px, al 48 % del alto (en la unión),
  1 a 3 palabras; palabra destacada en píldora de color vivo (degradado, texto blanco).
- Colores de las animaciones: llamativos y brillantes, nunca apagados. Por defecto salen solos del acento (mismo tono,
  con más saturación y luz, en degradado de dos colores con brillo y texto blanco). Si la persona quiere otros, van en
  `estilo.animaciones.colores` (ej. `["#FF3D7F", "#FF8A3D"]`).
- Transiciones: glitch (con sonido `glitch`, vol 0,12) al cambiar a una interfaz; el resto, subir o fundido.
- Acercamientos: en la animación, al decir lo más importante de cada escena (escala 1,12). En la persona, zoom
  alternado 1,0 / 1,08 en los cortes.
- Cursor y toques: en las interfaces, el cursor va al botón (`objetivo: 'boton'`) y lo toca cuando lo dice
  (sonido `clic`, vol 0,2). Niveles: sonido `nivel` (vol 0,1) al encenderse cada uno.

## 11. Voz en off (neutro)
- Las partes con voz en off (audio aparte, o la parte que el pedido diga) van con escenas a pantalla completa
  (`zona: 'completa'`) sobre el mismo degradado oscuro, una cada 2–4 s, siempre con lo que se dice en ese momento.
- Interfaces genéricas (perfil, mensajes, botones) con datos de ejemplo inventados y sin logos ni marcas reales; los
  pasos, cifras y nombres importantes, solo los que dijo la persona.
- Subtítulos: los mismos del formato del video. Si la escena ya muestra esas palabras en grande, se ocultan (`ocultarSubs`).
- Sonidos: whoosh suave al entrar cada escena (vol 0,1), clic en los toques, nivel al encender niveles.

## Lo que le gusta de cada referencia
- (Por referencia: qué le gusta y qué no. Se pregunta en el primer video con cada carpeta.)

## Cambios guardados
- (Aquí se anotan, con fecha, las reglas que la persona pidió guardar para todos los videos de esta carpeta.)
