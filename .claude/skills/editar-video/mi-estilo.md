# Mi estilo de edición

Estado: SIN DEFINIR

> Este archivo guarda las reglas GENERALES de edición de la persona: se usan en todos sus videos.
> Claude lo completa en el primer video (con preguntas) y lo cambia solo cuando la persona pide guardar un cambio
> para todos los videos. Los cambios de un solo video van en `trabajo/<nombre>/notas.md`, no aquí.
> Cada regla nueva lleva la fecha. Mientras una sección diga «(neutro)», se usan los valores de abajo.

## Referencias
- (Qué video de `estilo/` le gusta y para qué: ritmo, subtítulos, gráficos, color…)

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
- (Si la persona pide otro look, su perfil queda en `estilo/perfil-color.json` y se anota aquí qué cambió.)

## 9. Cierre (neutro)
- Terminar 0,4 s después de la última palabra útil. Si dice un llamado a la acción, panel con sus palabras exactas.

## Cambios guardados
- (Aquí se anotan, con fecha, las reglas que la persona pidió guardar para todos los videos.)
