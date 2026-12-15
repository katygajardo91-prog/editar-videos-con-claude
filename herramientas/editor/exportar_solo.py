"""
Exporta el video del modo «solo color» (sin Claude): aplica tus cortes y después luz, color y retoque.
El original NUNCA se toca. El resultado queda en resultados/<nombre>_color_v<N>.mp4 (no pisa versiones anteriores).

Uso (lo llama el editor): python herramientas/editor/exportar_solo.py trabajo/solo-color/<nombre>
La carpeta tiene: original.<ext>, base.mp4 (+ plan.json, base.json), vista.mp4, cara.json y ajustes.json
(con "ajustes" y "cortes": [{"a":s,"b":s},…]).
Se parte SIEMPRE de base.mp4 (preparar_solo.py: el crudo HDR del iPhone ya convertido a SDR BT.709 con el look de la persona),
nunca del crudo: cortar el HLG/BT.2020 directo a H.264 sin tone mapping lo dejaba lavado. Si falta la base, se hace aquí.
Salida: H.264 yuv420p etiquetado bt709/bt709/bt709, rango tv.
"""
import json, os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from analizar_cara import info, FFMPEG, FFPROBE
from preparar_solo import ETIQUETAS

def paso(t): print(f'\n== {t}', flush=True)

def fps_de(ruta):
    r = subprocess.check_output([FFPROBE, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate',
                                 '-of', 'csv=p=0', ruta]).decode().strip()
    n, d = (r.split('/') + ['1'])[:2]; return float(n) / float(d or 1)

def cortar(fuente, segs, salida):
    """Una entrada por trozo (-ss/-t antes de -i): poca memoria, aunque el video sea largo.
    La entrada es base.mp4 (yuv420p BT.709): yuv -> yuv sin cambio de matriz; solo se conservan las etiquetas BT.709."""
    fps = fps_de(fuente); entradas, partes, et = [], [], []
    for k, (a, b) in enumerate(segs):
        n = max(1, round((b - a) * fps)); d = n / fps
        entradas += ['-ss', f'{a:.4f}', '-t', f'{d:.4f}', '-i', fuente]
        partes.append(f'[{k}:v]setpts=PTS-STARTPTS,fps={fps:.5f},setsar=1,trim=end_frame={n}[v{k}];'
                      f'[{k}:a]asetpts=PTS-STARTPTS,atrim=end={d:.4f},apad=whole_dur={d:.4f},'
                      f'afade=t=in:d=0.01,afade=t=out:st={max(0, d - 0.01):.4f}:d=0.01[a{k}];')
        et.append(f'[v{k}][a{k}]')
    fc = ''.join(partes) + ''.join(et) + f'concat=n={len(segs)}:v=1:a=1[v][a]'
    subprocess.check_call([FFMPEG, '-v', 'error', '-y', *entradas, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', *ETIQUETAS,
                           '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', salida])

def main(carpeta):
    carpeta = carpeta if os.path.isabs(carpeta) else os.path.join(PROYECTO, carpeta)
    nombre = os.path.basename(carpeta.rstrip('/'))
    base = os.path.join(carpeta, 'base.mp4')
    if not os.path.exists(base):        # la vista del editor es a media resolución: la calidad completa se hace aquí, una vez
        paso('Convirtiendo el video en calidad completa con tu look de color (solo la primera vez)')
        subprocess.check_call([sys.executable, os.path.join(AQUI, 'preparar_solo.py'), carpeta, '--completa'])
    ajustes = os.path.join(carpeta, 'ajustes.json')
    datos = json.load(open(ajustes, encoding='utf-8')) if os.path.exists(ajustes) else {}
    _, _, dur = info(base)
    segs = [(max(0.0, c['a']), min(dur, c['b'])) for c in datos.get('cortes') or [] if c['b'] - c['a'] > 0.05]
    hay_cortes = bool(segs) and not (len(segs) == 1 and segs[0][0] < 0.05 and segs[0][1] > dur - 0.05)
    entrada, cara = base, os.path.join(carpeta, 'cara.json')
    if hay_cortes:
        paso(f'Cortes ({len(segs)} trozo(s))')
        entrada = os.path.join(carpeta, 'corte_temporal.mp4'); cortar(base, segs, entrada)
        cara = os.path.join(carpeta, 'cara_corte.json')
        paso('Buscando la cara en el video cortado')
        subprocess.check_call([sys.executable, os.path.join(AQUI, 'analizar_cara.py'), entrada, cara])
    paso('Luz, color y retoque')
    res = os.path.join(PROYECTO, 'resultados'); os.makedirs(res, exist_ok=True)
    vs = [int(m.group(1)) for f in os.listdir(res) if (m := re.fullmatch(re.escape(nombre) + r'_color_v(\d+)\.mp4', f))]
    salida = os.path.join(res, f'{nombre}_color_v{max(vs, default=0) + 1}.mp4')
    subprocess.check_call([sys.executable, os.path.join(AQUI, 'aplicar_ajustes.py'), entrada, ajustes, salida, '--cara', cara])
    if not os.path.exists(salida): raise SystemExit('No encontré el archivo de salida ' + salida)
    print('LISTO:', os.path.relpath(salida, PROYECTO), flush=True)

if __name__ == '__main__':
    main(sys.argv[1])
