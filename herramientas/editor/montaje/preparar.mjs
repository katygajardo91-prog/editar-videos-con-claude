// Deja listo el editor de montaje de un reel. Lo llama Claude Code al terminar cada video (ver CLAUDE.md):
//   node herramientas/editor/montaje/preparar.mjs --nombre X --plan trabajo/X/plan.json \
//        --mapa <base.mp4.mapa.json o mapa_X.json> --fuente <video con color, SIN cortar> --public <carpeta public del render> \
//        [--ancho 1440 --alto 2560]   (los mismos que se usaron con cortar.py)
// Crea trabajo/X/montaje/estado.json (+ fuente_cara.json para el retoque). No modifica nada del proyecto.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {planAJson} from './plan_a_json.mjs';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const HERR = path.resolve(AQUI, '..', '..'); const PROYECTO = path.resolve(HERR, '..');
const arg = (n, d = null) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const rel = (p) => path.relative(PROYECTO, path.resolve(PROYECTO, p));
const nombre = arg('nombre');
for (const k of ['nombre', 'plan', 'mapa', 'fuente', 'public']) if (!arg(k)) { console.error('Falta --' + k); process.exit(1); }
const dir = path.join(PROYECTO, 'trabajo', nombre, 'montaje'); fs.mkdirSync(dir, {recursive: true});

const plan = await planAJson(path.resolve(PROYECTO, arg('plan')));
const mapa = JSON.parse(fs.readFileSync(path.resolve(PROYECTO, arg('mapa')), 'utf8'));
if (mapa.tramos.length !== plan.tramos.length) throw new Error('El mapa y el plan no tienen la misma cantidad de tramos');
const segs = mapa.tramos.map((t, k) => ({a: t.src_inicio, b: t.src_fin, zoom: plan.tramos[k].zoom}));
import {FFPROBE, PY} from '../../rutas.mjs';
const fuente = path.resolve(PROYECTO, arg('fuente'));
const durFuente = Number(execFileSync(FFPROBE, ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', fuente]).toString().trim());

const cara = path.join(dir, 'fuente_cara.json');
if (!fs.existsSync(cara)) execFileSync(PY, [path.join(HERR, 'editor', 'analizar_cara.py'), fuente, cara], {stdio: 'inherit'});

// Íconos: copia tu biblioteca (estilo/logos y estilo/iconos) a public/iconos/ para el render y el editor
const pubIconos = path.join(path.resolve(PROYECTO, arg('public')), 'iconos'); fs.mkdirSync(pubIconos, {recursive: true});
for (const [carpeta, filtro] of [['estilo/logos', (f) => /\.(png|svg)$/i.test(f) && !f.includes('_blanco')], ['estilo/iconos', (f) => /\.(png|svg)$/i.test(f)]]) {
  const d = path.join(PROYECTO, carpeta); if (!fs.existsSync(d)) continue;
  for (const f of fs.readdirSync(d).filter(filtro)) fs.copyFileSync(path.join(d, f), path.join(pubIconos, f));
}

const estado = {nombre, fuente: rel(fuente), duracion_fuente: durFuente, public_dir: rel(arg('public')), ancho: Number(arg('ancho', 1440)), alto: Number(arg('alto', 2560)),
  plan_archivo: rel(arg('plan')), cara: rel(cara), segs, plan, creado: new Date().toISOString()};
fs.writeFileSync(path.join(dir, 'estado.json'), JSON.stringify(estado));
console.log(`listo: ${rel(path.join(dir, 'estado.json'))}\nAbrir: node herramientas/editor/montaje/servidor.mjs --estado ${rel(path.join(dir, 'estado.json'))}`);
