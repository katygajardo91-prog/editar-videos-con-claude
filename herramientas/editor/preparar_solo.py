"""
Prepara un video del modo «solo color» (lo llama inicio.mjs al subir un video; no usa a Claude).

Por qué existe: los videos crudos del iPhone son HEVC 10 bits HLG / BT.2020 (Dolby Vision 8.4). Si se pasan a H.264 SDR
sin conversión salen lavados y desaturados. Por eso el modo solo color NO trabaja sobre el crudo: primero hace una BASE con
el motor de color (herramientas/color/motor.py, el mismo de color_natural.py) y todo lo demás (vista previa, cara, cortes,
barras del editor, exportación) parte de esa base.

Base = look completo de la persona, módulos ABCDE (perfil de color de comun.PERFIL_COLOR), decidido con un plan propio
de este clip (= `color_natural.py plan` + `color_natural.py video --modulos ABCDE`). Así las barras en 0 del editor
significan lo mismo que en el editor de color normal: «como lo dejaría Claude». Con --modulos A queda solo la
normalización técnica (HDR -> SDR BT.709, sin estilo).

Uso:  python herramientas/editor/preparar_solo.py trabajo/solo-color/<nombre> [--modulos ABCDE] [--procesos 3]
Deja en la carpeta (el original.* no se toca):
  plan.json  lo que decidió el motor        base.mp4  video completo SDR BT.709 (bt709/bt709/bt709, rango tv), 30 fps
  base.json  cómo se hizo la base           vista.mp4 copia liviana para el navegador (de base.mp4)
  cara.json  cara y piel medidas en base.mp4 (para el retoque del editor)
Tamaño: 9:16 -> 1080x1920 (formato del proyecto). Otra proporción se conserva sin recortar (lado largo 1920).
El motor es lento (~1 cuadro/s con ABCDE en un computador de 8 GB: ~1 min por cada 2 s de video), así que el video se reparte en 2 trozos en paralelo; cada trozo
arranca 1 s antes y descarta ese segundo, para que el seguimiento de la cara llegue asentado y no se note la unión.
"""
import argparse, json, multiprocessing as mp, os, re, signal, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
HERR = os.path.dirname(AQUI)
PROYECTO = os.path.dirname(HERR)
sys.path.insert(0, os.path.join(HERR, 'color'))
import motor as M

sys.path.insert(0, HERR)
from comun import PERFIL_COLOR as PERFIL
CALENTAR = 30          # cuadros que cada trozo procesa antes de su inicio y descarta
ETIQUETAS = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv']

def log(t): print(t, flush=True)

def tamano(info):
    w, h = info['ancho'], info['alto']
    if abs(w / h - 9 / 16) <= .01: return 1080, 1920
    if h >= w: return int(round(1920 * w / h / 2)) * 2, 1920
    return 1920, int(round(1920 * h / w / 2)) * 2

def _trozo(k, original, perfil, plan, modulos, W, H, ini, n, salida, contador):
    """Proceso hijo: cuadros [ini, ini+n) de la salida (n=None: hasta el final)."""
    M.W, M.H = W, H
    info = M.sondear(original); mot = M.Motor(perfil, plan, modulos)
    cal = min(CALENTAR, ini); desde = (ini - cal) / M.FPS
    enc = M.codificador(salida, crf=14)
    for i, x in enumerate(M.decodificar(original, info, desde=desde or None, n=(n + cal) if n else None)):
        y = mot(x)
        if i >= cal: enc.stdin.write(M.a_rgb48(y))
        with contador.get_lock(): contador.value += 1          # el progreso cuenta también el calentamiento
    enc.stdin.close()
    if enc.wait() != 0: raise SystemExit(f'falló la codificación del trozo {k}')

def hacer_base(original, carpeta, modulos='ABCDE', procesos=None):
    info = M.sondear(original)
    W, H = tamano(info); M.W, M.H = W, H
    perfil = json.load(open(PERFIL, encoding='utf-8'))
    log(f'Video: {info["ancho"]}x{info["alto"]}, {info["transfer"]}/{info["primaries"]}'
        f'{" (HDR" + (", Dolby Vision" if info["dolby_vision"] else "") + ")" if info["hdr"] else " (SDR)"}, {info["duracion"]:.1f} s')
    plan_f = os.path.join(carpeta, 'plan.json')
    if os.path.exists(plan_f):
        plan = json.load(open(plan_f, encoding='utf-8'))
    else:
        log('Analizando la toma (luz, color, piel)…')
        plan = M.planificar(original, perfil, verbose=False)
        json.dump(plan, open(plan_f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for d in plan['decisiones']: log('  ' + d)

    total = max(1, int(info['duracion'] * M.FPS))
    if procesos is None:          # medido en un Mac de 8 GB: 1 -> 0,9 cuadros/s, 2 -> 1,2, 3 -> 1,1 (se queda sin memoria)
        procesos = 2
    procesos = max(1, min(procesos, total // 150 or 1))          # trozos de al menos 5 s
    cortes = [round(total * i / procesos) for i in range(procesos + 1)]
    ctx = mp.get_context('spawn')
    contador = ctx.Value('i', 0)
    trozos = [os.path.join(carpeta, f'base_trozo{k}.mp4') for k in range(procesos)]
    trabajo = total + sum(min(CALENTAR, c) for c in cortes[1:-1])
    hijos = []
    def cerrar(*_):              # si cancelan la preparación, que no queden procesos sueltos
        for p in hijos:
            if p.is_alive(): p.terminate()
        raise SystemExit('preparación cancelada')
    signal.signal(signal.SIGTERM, cerrar); signal.signal(signal.SIGINT, cerrar)
    for k in range(procesos):
        n = cortes[k + 1] - cortes[k] if k < procesos - 1 else None
        p = ctx.Process(target=_trozo, args=(k, original, perfil, plan, modulos, W, H, cortes[k], n, trozos[k], contador))
        p.daemon = True; p.start(); hijos.append(p)
    log(f'Aplicando luz, color y retoque ({modulos}) a {total} cuadros de {W}x{H}, en {procesos} partes a la vez…')
    t0 = time.time(); ultimo = -1
    while any(p.is_alive() for p in hijos):
        time.sleep(2)
        hecho = contador.value; pct = min(99, int(100 * hecho / trabajo))
        if pct != ultimo and hecho:
            resta = (time.time() - t0) / hecho * max(trabajo - hecho, 0) / 60
            log(f'Color: {pct} %  (faltan ~{max(1, round(resta))} min)'); ultimo = pct
    for p in hijos: p.join()
    if any(p.exitcode != 0 for p in hijos): raise SystemExit('Falló el procesamiento de color (mira el error de arriba).')

    log('Uniendo las partes y el audio…')
    lista = os.path.join(carpeta, 'base_trozos.txt')
    with open(lista, 'w') as fh:
        for t in trozos: fh.write(f"file '{t}'\n")
    tmp = os.path.join(carpeta, 'base_tmp.mp4')
    subprocess.check_call([M.FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-i', original,
                           '-map', '0:v', '-map', '1:a?', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                           *ETIQUETAS, '-movflags', '+faststart', tmp])
    base = os.path.join(carpeta, 'base.mp4'); os.replace(tmp, base)
    for t in trozos + [lista]: os.remove(t)
    json.dump(dict(modulos=modulos, perfil=os.path.relpath(PERFIL, PROYECTO), plan='plan.json', ancho=W, alto=H, fps=M.FPS,
                   fuente=dict((k, info[k]) for k in ('transfer', 'primaries', 'matriz', 'hdr', 'dolby_vision', 'ancho', 'alto')),
                   salida='H.264 yuv420p BT.709 (primaries/trc/colorspace bt709, rango tv)', creado=time.strftime('%Y-%m-%d %H:%M')),
              open(os.path.join(carpeta, 'base.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log(f'Base lista en {time.time() - t0:.0f} s')
    return base

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('carpeta'); ap.add_argument('--modulos', default='ABCDE'); ap.add_argument('--procesos', type=int)
    ap.add_argument('--rehacer', action='store_true', help='vuelve a hacer la base aunque ya exista')
    a = ap.parse_args()
    carpeta = a.carpeta if os.path.isabs(a.carpeta) else os.path.join(PROYECTO, a.carpeta)
    original = next(os.path.join(carpeta, f) for f in sorted(os.listdir(carpeta)) if re.match(r'original\.', f))
    base = os.path.join(carpeta, 'base.mp4')
    if a.rehacer or not os.path.exists(base):
        hacer_base(original, carpeta, a.modulos, a.procesos)
    log('Preparando la vista previa…')
    subprocess.check_call([M.FFMPEG, '-v', 'error', '-y', '-i', base, '-vf', "scale=-2:'min(960,ih)'", '-c:v', 'libx264',
                           '-preset', 'veryfast', '-crf', '20', '-g', '15', '-pix_fmt', 'yuv420p', *ETIQUETAS,
                           '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', os.path.join(carpeta, 'vista.mp4')])
    log('Buscando tu cara en el video…')
    subprocess.check_call([sys.executable, os.path.join(AQUI, 'analizar_cara.py'), base, os.path.join(carpeta, 'cara.json')])
    log('LISTO')

if __name__ == '__main__':
    main()
