"""Color, luz y retoque (motor en herramientas/color/motor.py; perfil: perfil-color.json de la carpeta de estilo elegida con --estilo, si existe; si no herramientas/perfiles/natural.json).

Uso (con el Python de herramientas/.venv, desde la carpeta del proyecto):
  # 1) analizar la toma y decidir qué necesita (se guarda un plan legible; nada se aplica todavía)
  python herramientas/color_natural.py plan "videos sin editar/X.MOV" trabajo/X/color/plan.json
  # 2) fotogramas de prueba SACADOS DEL MP4 EXPORTADO (misma ruta que el video final), por etapas
  python herramientas/color_natural.py foto "videos sin editar/X.MOV" trabajo/X/color/f --plan trabajo/X/color/plan.json --tiempos 3 10 20 --etapas A AB ABC ABCD ABCDE
  # 3) video completo o un tramo -> mp4 1080x1920 30 fps H.264 BT.709 con el audio original
  python herramientas/color_natural.py video "videos sin editar/X.MOV" trabajo/X/X_color.mp4 --plan trabajo/X/color/plan.json [--desde 0 --hasta 10]

--etapas / --modulos: letras de los módulos activos. A = solo conversión técnica (el «original bien normalizado»),
  B = corrección primaria, C = piel, D = luz de cara, E = retoque. Ej.: --modulos ABCD = todo menos retoque.
--retoque 0..0.7 y --luz 0..1 cambian la intensidad sin tocar el perfil.
Nunca modifica el original.
"""
import argparse, json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'color'))
import motor as M

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import perfil_color

def cargar_perfil(a):
    p = json.load(open(a.perfil or perfil_color(getattr(a, 'estilo', None))))
    if getattr(a, 'retoque', None) is not None: p['modulos']['E_retoque']['intensidad'] = a.retoque
    if getattr(a, 'luz', None) is not None: p['modulos']['D_luz_cara']['intensidad'] = a.luz
    return p

def cargar_plan(a, perfil):
    if a.plan and os.path.exists(a.plan): return json.load(open(a.plan))
    print('analizando la toma…', flush=True)
    plan = M.planificar(a.entrada, perfil)
    if a.plan:
        os.makedirs(os.path.dirname(a.plan) or '.', exist_ok=True); json.dump(plan, open(a.plan, 'w'), ensure_ascii=False, indent=1)
    return plan

def render(entrada, salida, perfil, plan, modulos, desde=None, hasta=None, audio=True, log=True):
    info = M.sondear(entrada); mot = M.Motor(perfil, plan, modulos)
    enc = M.codificador(salida, entrada if audio else None, desde, hasta)
    n = 0
    for x in M.decodificar(entrada, info, desde, hasta):
        enc.stdin.write(M.a_rgb48(mot(x))); n += 1
        if log and n % 30 == 0: print(f'{n} cuadros', flush=True)
    enc.stdin.close(); enc.wait()
    return n

def cmd_plan(a):
    perfil = cargar_perfil(a); plan = M.planificar(a.entrada, perfil)
    os.makedirs(os.path.dirname(a.salida) or '.', exist_ok=True); json.dump(plan, open(a.salida, 'w'), ensure_ascii=False, indent=1)
    print('plan ->', a.salida)

def cmd_video(a):
    perfil = cargar_perfil(a); plan = cargar_plan(a, perfil)
    n = render(a.entrada, a.salida, perfil, plan, a.modulos, a.desde, a.hasta)
    print(f'listo: {a.salida} ({n} cuadros, módulos {a.modulos})')

def cmd_foto(a):
    """Cada fotograma se renderiza como un clip corto (para que el suavizado temporal se asiente), se codifica a MP4
    con la misma ruta que el video final y se LEE DE VUELTA del MP4."""
    perfil = cargar_perfil(a); plan = cargar_plan(a, perfil)
    os.makedirs(os.path.dirname(a.salida) or '.', exist_ok=True)
    tmp = a.salida + '_tmp.mp4'
    for t in a.tiempos:
        for et in a.etapas:
            d0 = max(t - .5, 0)
            render(a.entrada, tmp, perfil, plan, et, d0, t + .1, audio=False, log=False)
            img = M.leer_mp4(tmp, t - d0)
            cv2.imwrite(f'{a.salida}_{t:g}s_{et}.png', (img[..., ::-1] * 65535 + .5).astype(np.uint16))
        print(f'{t:g}s listo', flush=True)
    os.remove(tmp)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan'); p.add_argument('entrada'); p.add_argument('salida')
    v = sub.add_parser('video'); v.add_argument('entrada'); v.add_argument('salida')
    v.add_argument('--desde', type=float); v.add_argument('--hasta', type=float); v.add_argument('--modulos', default='ABCDE')
    f = sub.add_parser('foto'); f.add_argument('entrada'); f.add_argument('salida')
    f.add_argument('--tiempos', type=float, nargs='+', required=True); f.add_argument('--etapas', nargs='+', default=['A', 'ABCD', 'ABCDE'])
    for s in (p, v, f):
        s.add_argument('--perfil'); s.add_argument('--estilo', help='carpeta de estilo: «estilo 1» (por defecto) o «estilo 2»')
        s.add_argument('--retoque', type=float); s.add_argument('--luz', type=float)
    for s in (v, f): s.add_argument('--plan')
    a = ap.parse_args()
    dict(plan=cmd_plan, video=cmd_video, foto=cmd_foto)[a.cmd](a)
