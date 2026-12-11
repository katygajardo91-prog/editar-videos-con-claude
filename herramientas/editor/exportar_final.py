"""
Exporta una nueva versión del reel con los cambios hechos en el editor final (etapa 2), sin usar a Claude:
  1. color/retoque -> se aplican al video base (sin textos) que usa Remotion; textos y gráficos no se colorean
  2. correcciones de subtítulos -> se cambia SOLO el texto de esas palabras (estilo, tiempos e íconos quedan igual)
  3. vuelve a renderizar con el mismo comando de siempre -> resultados/<nombre>_v<N+1>.mp4 (nunca sobrescribe)

Uso (lo llama el editor): python herramientas/editor/exportar_final.py trabajo/X/final.json trabajo/X/ajustes_final.json

final.json lo escribe Claude Code al terminar cada reel (ver CLAUDE.md):
{"nombre": "mi-video", "video": "resultados/mi-video_v3.mp4",
 "base": "<video sin textos que lee Remotion>", "base_sin_ajustes": "trabajo/mi-video/base_original.mp4",
 "cara": "trabajo/mi-video/base_cara.json", "palabras": "<json de palabras que lee el plan>",
 "render": "<comando de render con {salida} donde va el archivo de salida>", "resultados": "resultados"}
"""
import json, os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from ajustes import cargar, es_neutro

def ruta(p): return os.path.join(PROYECTO, p) if p and not os.path.isabs(p) else p
def paso(t): print(f'\n== {t}', flush=True)

def main(final_json, ajustes_json):
    cfg = json.load(open(final_json, encoding='utf-8'))
    aj = cargar(ajustes_json)
    textos = json.load(open(ajustes_json, encoding='utf-8')).get('textos', {}) if os.path.exists(ajustes_json) else {}
    base, base0 = ruta(cfg['base']), ruta(cfg['base_sin_ajustes'])
    if not os.path.exists(base0):
        os.makedirs(os.path.dirname(base0), exist_ok=True); shutil.copyfile(base, base0)
        print('copia intacta del video base:', os.path.relpath(base0, PROYECTO))

    paso('Color y retoque')
    if es_neutro(aj):
        shutil.copyfile(base0, base); print('sin cambios de color')
    else:
        cara = ruta(cfg.get('cara')) or os.path.splitext(base0)[0] + '_cara.json'
        if not os.path.exists(cara):
            subprocess.check_call([sys.executable, os.path.join(AQUI, 'analizar_cara.py'), base0, cara])
        subprocess.check_call([sys.executable, os.path.join(AQUI, 'aplicar_ajustes.py'), base0, ajustes_json, base, '--cara', cara])

    paso('Textos')
    pal = ruta(cfg['palabras']); orig = os.path.splitext(pal)[0] + '.original.json'
    if not os.path.exists(orig): shutil.copyfile(pal, orig)      # respaldo de la primera versión
    datos = json.load(open(pal, encoding='utf-8'))
    lista = datos['palabras'] if isinstance(datos, dict) else datos
    for i, txt in textos.items():
        i = int(i)
        if 0 <= i < len(lista): print(f'  «{lista[i]["p"]}» -> «{txt}»'); lista[i]['p'] = txt
    json.dump(datos, open(pal, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if not textos: print('sin cambios de texto')

    paso('Render (en tu computador, sin Claude)')
    res = ruta(cfg.get('resultados', 'resultados')); nombre = cfg['nombre']
    vs = [int(m.group(1)) for f in os.listdir(res) if (m := re.fullmatch(re.escape(nombre) + r'_v(\d+)\.mp4', f))]
    salida = os.path.join(res, f'{nombre}_v{max(vs, default=0) + 1}.mp4')
    subprocess.check_call(cfg['render'].replace('{salida}', f'"{salida}"'), shell=True, cwd=PROYECTO)
    if not os.path.exists(salida): raise SystemExit('El render terminó pero no encontré ' + salida)
    cfg['video'] = os.path.relpath(salida, PROYECTO)
    json.dump(cfg, open(final_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # los cambios ya quedaron en esta versión: el video base actual pasa a ser el punto de partida y el editor vuelve a 0
    inicial = os.path.splitext(base0)[0] + '_inicial.mp4'
    if not os.path.exists(inicial): shutil.copyfile(base0, inicial)
    shutil.copyfile(base, base0)
    os.replace(ajustes_json, os.path.splitext(ajustes_json)[0] + f'_aplicados_v{max(vs, default=0) + 1}.json')
    print('LISTO:', os.path.relpath(salida, PROYECTO), flush=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
