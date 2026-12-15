"""
Exporta una versión nueva del reel con lo editado en el editor de montaje, en tu computador (sin Claude):
  1. corta el video fuente con los trozos editados (mismos filtros, audio y calidad que herramientas/cortar.py)
  2. aplica color/retoque (si hay) al video base, sin textos
  3. renderiza el MISMO Reel.tsx con el plan editado -> resultados/<nombre>_v<N+1>.mp4 (nunca sobrescribe)
Uso (lo llama el editor): python herramientas/editor/montaje/exportar.py trabajo/X/montaje/estado.json trabajo/X/montaje/edicion.json
"""
import json, os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
HERR = os.path.dirname(os.path.dirname(AQUI)); PROYECTO = os.path.dirname(HERR)
sys.path.insert(0, os.path.dirname(AQUI))
from ajustes import cargar, es_neutro
sys.path.insert(0, HERR)
from comun import FFMPEG, NODE

def p(x): return x if os.path.isabs(x) else os.path.join(PROYECTO, x)
def enlazar(origen, destino):
    """Enlace simbólico si se puede; si no (Windows sin permisos), copia."""
    try: os.symlink(origen, destino)
    except OSError:
        (shutil.copytree if os.path.isdir(origen) else shutil.copyfile)(origen, destino)
def paso(t): print(f'\n== {t}', flush=True)
def correr(cmd, **kw): print('$', ' '.join(str(c) for c in cmd)[:300], flush=True); subprocess.check_call(cmd, **kw)

def cortar(src, segs, out, W, H, FPS=30):
    """Mismo resultado que herramientas/cortar.py (mismos filtros, audio y calidad), pero con una entrada por trozo:
    usa mucha menos memoria con videos largos o con muchos cortes."""
    entradas, parts, labels = [], [], []
    for k, s in enumerate(segs):
        a = s['a']; n = round((s['b'] - a) * FPS); d = n / FPS
        entradas += ['-ss', f'{a:.4f}', '-t', f'{d:.4f}', '-i', src]
        parts.append(f"[{k}:v]setpts=PTS-STARTPTS,fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                     f"setsar=1,trim=end_frame={n}[v{k}];"
                     f"[{k}:a]asetpts=PTS-STARTPTS,atrim=end={d:.4f},apad=whole_dur={d:.4f},"
                     f"afade=t=in:d=0.01,afade=t=out:st={max(0, d - 0.01):.4f}:d=0.01[a{k}];")
        labels.append(f"[v{k}][a{k}]")
    fc = ("".join(parts) + "".join(labels) + f"concat=n={len(segs)}:v=1:a=1[v][a0];"
          "[a0]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5:LRA=7[a]")
    correr([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', *entradas, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', out])

def main(estado_json, edicion_json):
    est = json.load(open(estado_json, encoding='utf-8')); ed = json.load(open(edicion_json, encoding='utf-8'))
    salida_dir = os.path.join(os.path.dirname(estado_json), 'export'); os.makedirs(salida_dir, exist_ok=True)
    pub = os.path.join(salida_dir, 'public')
    if os.path.isdir(pub): shutil.rmtree(pub)
    os.makedirs(pub)

    paso('1/3 Cortes')
    cortes = os.path.join(salida_dir, 'cortes.json')
    json.dump({'segmentos': [[s['a'], s['b']] for s in ed['segs']], 'zoom': [s['zoom'] for s in ed['segs']]}, open(cortes, 'w'))
    base = os.path.join(salida_dir, 'base.mp4')
    cortar(p(est['fuente']), ed['segs'], base, int(est['ancho']), int(est['alto']))

    paso('2/3 Color y retoque')
    aj_json = os.path.join(salida_dir, 'ajustes.json'); json.dump({'ajustes': ed.get('ajustes', {})}, open(aj_json, 'w'))
    if es_neutro(cargar(aj_json)): print('sin cambios de color')
    else:
        cara = os.path.join(salida_dir, 'base_cara.json')
        correr([sys.executable, os.path.join(os.path.dirname(AQUI), 'analizar_cara.py'), base, cara])
        con = os.path.join(salida_dir, 'base_color.mp4')
        correr([sys.executable, os.path.join(os.path.dirname(AQUI), 'aplicar_ajustes.py'), base, aj_json, con, '--cara', cara])
        os.replace(con, base)
    correr([FFMPEG, '-v', 'error', '-y', '-i', base, '-vn', '-c:a', 'pcm_s16le', '-ar', '48000', os.path.join(pub, 'voz.wav')])
    try: os.link(base, os.path.join(pub, 'base.mp4'))
    except OSError: shutil.copyfile(base, os.path.join(pub, 'base.mp4'))
    # fuentes, sonidos y demás archivos del render original
    orig = p(est['public_dir'])
    for n in os.listdir(orig):
        if n in ('base.mp4', 'voz.wav'): continue
        enlazar(os.path.join(orig, n), os.path.join(pub, n))
    if not os.path.exists(os.path.join(pub, 'sfx')): enlazar(os.path.join(HERR, 'sfx'), os.path.join(pub, 'sfx'))

    paso('3/3 Render (en tu computador, sin Claude)')
    plan = ed['plan']; plan['video'] = 'base.mp4'; plan['audio'] = 'voz.wav'
    props = os.path.join(salida_dir, 'props.json'); json.dump({'plan': plan}, open(props, 'w', encoding='utf-8'), ensure_ascii=False)
    res = os.path.join(PROYECTO, 'resultados'); os.makedirs(res, exist_ok=True); nombre = est['nombre']
    vs = [int(m.group(1)) for f in os.listdir(res) if (m := re.fullmatch(re.escape(nombre) + r'_v(\d+)\.mp4', f))]
    salida = os.path.join(res, f'{nombre}_v{max(vs, default=0) + 1}.mp4')
    remotion = os.path.join(HERR, 'remotion')
    cli = os.path.join(remotion, 'node_modules', '@remotion', 'cli', 'remotion-cli.js')
    extra = [f'--browser-executable={os.environ["EDITOR_CHROME"]}'] if os.environ.get('EDITOR_CHROME') else []
    correr([NODE, cli, 'render', 'src/editor/Entrada.tsx', 'ReelEditado', salida, f'--props={props}', f'--public-dir={pub}', '--color-space=bt709', '--log=error', *extra], cwd=remotion)  # bt709: sin esto el color cambia según el reproductor
    if not os.path.exists(salida): raise SystemExit('El render terminó pero no encontré ' + salida)
    # máster final de audio (-14 LUFS, pico -1 dBTP); la imagen no se recodifica
    tmp = salida + '.tmp.mp4'
    correr([FFMPEG, '-v', 'error', '-y', '-i', salida, '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1:LRA=9', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', tmp])
    os.replace(tmp, salida)
    print('LISTO:', os.path.relpath(salida, PROYECTO), flush=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
