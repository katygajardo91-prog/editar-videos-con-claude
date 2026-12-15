# Motor de color, luz y retoque

Busca que el video se vea como una buena grabación con buena luz, no como un filtro: piel natural, blancos sin
quemar, negros con textura. **Mínima intervención**: mide cada grabación y corrige solo lo que cae fuera de rango.

## Uso (desde la carpeta del proyecto, con el Python de `herramientas/.venv`)
```
python herramientas/color_natural.py plan  "videos sin editar/X.mov" trabajo/X/color/plan.json
python herramientas/color_natural.py foto  "videos sin editar/X.mov" trabajo/X/color/f --plan trabajo/X/color/plan.json --tiempos 3 10 20 --etapas A ABCD ABCDE
python herramientas/color_natural.py video "videos sin editar/X.mov" trabajo/X/X_color.mp4 --plan trabajo/X/color/plan.json
```
1. `plan` mide la toma (9 cuadros) y decide una sola vez qué necesita; las decisiones quedan escritas en el JSON.
2. `foto` renderiza cuadros por la MISMA ruta que el video y los lee de vuelta del MP4 (lo que se ve es lo que sale).
3. `video` procesa el clip completo -> MP4 1080x1920, 30 fps, H.264, BT.709 etiquetado, con el audio original.

## Módulos (`--modulos` / `--etapas`)
| Letra | Qué hace |
|---|---|
| A | Conversión técnica: HDR del teléfono (HLG/PQ, BT.2020) -> SDR BT.709 sin lavar el color. Siempre. |
| B | Corrección primaria: balance (solo el exceso), exposición por la cara, negros, contraste, vibrance. |
| C | Piel: la lleva a un rango natural si se sale; el resto de la imagen queda protegido. |
| D | Luz de cara: relleno suave del lado en sombra, brillos controlados. |
| E | Retoque: suaviza la piel conservando la textura; ojeras más suaves. |
| F | Temporal: decisiones fijas por clip, cara suavizada en el tiempo (sin parpadeos). |

Controles: `--modulos ABCD` (sin retoque), `--retoque 0..0.7`, `--luz 0..1`.

## Perfil
Los objetivos y límites están en un perfil JSON: `<carpeta de estilo>/perfil-color.json` (el de la persona para «estilo 1» o «estilo 2», si existe) o
`herramientas/perfiles/natural.json` (neutro, el que viene con el kit). Para otro look, se copia el neutro a
`<carpeta de estilo>/perfil-color.json` y se cambian las ventanas de `objetivos` o las intensidades de `modulos`.

## Cosas que aprendimos (no repetir)
- Los videos HDR del teléfono se ven lavados si se tratan como SDR: siempre pasar por el módulo A.
- Exportar con Remotion siempre con `--color-space=bt709` (`render.py` ya lo hace); si no, el color cambia según el reproductor.
- Subir la exposición de toda la imagen para iluminar un lado de la cara blanquea el otro: para eso está el módulo D.
- No copiar el color de otras escenas ni usar máscaras de piel solo por color (agarran paredes y madera).
- Revisar en el navegador o el teléfono, no solo en QuickTime (muestra BT.709 más lavado).

## Ajustes de luz (aparte)
Los efectos de luz con estilo (Luz de estudio, Bicolor, Contraluz, Trazo, Noche azul) no están en este motor:
van después, con `herramientas/luz.py` (paso 4b de la skill). Este motor solo deja la toma bien corregida.

## Pruebas
`python herramientas/color/test_regresion.py [video_HDR]` (ida y vuelta al MP4, neutros, límites del perfil).
Monitores: `python herramientas/color/scopes.py <png> <jpg>` (forma de onda, vectorscopio, histograma).
Velocidad: ~1 cuadro por segundo con todos los módulos (un minuto de video ≈ 30 minutos).
