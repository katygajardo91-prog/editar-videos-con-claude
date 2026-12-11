"""Pruebas de regresión del sistema de color. Uso (desde la carpeta del proyecto):
  python herramientas/color/test_regresion.py [video_HDR_opcional]
Comprueban errores técnicos (no imponen un tono de piel): ida y vuelta al MP4, neutros, una toma ya buena casi intacta,
límites de seguridad del plan, conversión HDR sin recortes ni negros lavados.
"""
import json, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motor as M
from oklab import lin_a_oklab, dec_gamma

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import PERFIL_COLOR
PERFIL = json.load(open(PERFIL_COLOR, encoding='utf-8'))
fallos = []
def ok(cond, msg):
    print(('  ok  ' if cond else '  FALLA ') + msg); (None if cond else fallos.append(msg))

def dE(a, b): return np.linalg.norm(lin_a_oklab(a) - lin_a_oklab(b), axis=-1)

print('1) la imagen que se previsualiza es la que queda en el MP4 (matriz BT.709, rango limitado)')
yy, xx = np.mgrid[0:M.H, 0:M.W].astype(np.float32)
sint = np.dstack([xx / M.W, yy / M.H, (1 - xx / M.W) * .8 + .1]).astype(np.float32)        # rampas de color
sint[:400, :] = (xx[:400] / M.W)[..., None]                                                    # rampa de grises
sint[400:700, :300] = [.85, .62, .52]                                                         # parche tipo piel
sint = dec_gamma(sint)
with tempfile.TemporaryDirectory() as td:
    f = os.path.join(td, 't.mp4'); enc = M.codificador(f)
    for _ in range(3): enc.stdin.write(M.a_rgb48(sint))
    enc.stdin.close(); enc.wait()
    back = dec_gamma(M.leer_mp4(f, 1 / 30))
d = dE(sint, back)
ok(np.median(d) < .006, f'ΔE Oklab mediana {np.median(d):.4f} < 0.006 (solo compresión)')
ok(np.abs(lin_a_oklab(back[8:380, 40:-40])[..., 1:]).max() < .012, 'la rampa de grises sigue gris tras el MP4 (sin dominante por matriz equivocada)')
ok(np.linalg.norm(lin_a_oklab(back[450:650, 50:250]).mean((0, 1)) - lin_a_oklab(sint[450:650, 50:250]).mean((0, 1))) < .006,
   'el parche de piel conserva su color tras el MP4')

print('2) la corrección primaria no inventa dominantes sobre grises neutros')
g = M.ganancias_balance((0.0, 0.0), .75, .8, .03)
ok(np.allclose(g, 1, atol=1e-3), f'balance sobre gris neutro = identidad {np.round(g, 4)}')
g = M.ganancias_balance((0.004, 0.030), .75, .8, .03, ((-.004, .006), (-.002, .014)))
lab = lin_a_oklab(M.oklab_a_lin(np.array([.75, .004, .030], np.float32)) * g)
ok(.010 < lab[2] < .020, f'gris muy cálido -> apenas cálido, nunca azul (a={lab[1]:+.4f}, b={lab[2]:+.4f})')

print('3) (opcional) HDR -> SDR sin blancos quemados ni negros lavados: test_regresion.py <video_HDR>')
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    src = sys.argv[1]; p = M.planificar(src, PERFIL, n=6, verbose=False)
    info = M.sondear(src); x = M.cuadro(src, info, min(5, float(info.get('duracion', 10)) / 2))
    b = M.tonemap(x * p['expo_A'], PERFIL['modulos']['A_normalizacion']['hombro_luces'])
    L = lin_a_oklab(b)[..., 0]
    ok((L > .995).mean() < .005, f'recorte de blancos {(L > .995).mean() * 100:.2f} % < 0.5 %')
    ok((b.min(-1) < 0).sum() == 0, 'sin valores negativos tras el ajuste de gamut')
    S = PERFIL['limites_seguridad']
    ok(S['exposicion_factor'][0] <= p['expo_B'] <= S['exposicion_factor'][1] and p['vibrance'] <= S['vibrance_max'], 'el plan respeta los límites del perfil')

print('\nRESULTADO:', 'TODO OK' if not fallos else f'{len(fallos)} FALLOS'); sys.exit(1 if fallos else 0)
