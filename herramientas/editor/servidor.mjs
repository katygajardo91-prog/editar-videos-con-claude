// Editor (color, retoque y detalles finales), estilo CapCut, en el navegador. Sin dependencias: solo Node.
//
// Etapa 1 (antes de subtítulos):
//   node herramientas/editor/servidor.mjs --etapa color --video trabajo/X/X_color.mp4 \
//        --cara trabajo/X/X_cara.json --ajustes trabajo/X/X_ajustes_color.json --titulo "X · color"
// Etapa 2 (video terminado):
//   node herramientas/editor/servidor.mjs --etapa final --final trabajo/X/final.json --titulo "X · final"
// Abre http://localhost:4700 en el navegador. Ctrl+C para cerrar.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const PROYECTO = path.resolve(AQUI, '..', '..');
import {PY, abrirNavegador, escuchar} from '../rutas.mjs';

const arg = (n, d = null) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const abs = (p) => (p ? path.resolve(PROYECTO, p) : null);
const etapa = arg('etapa', 'color');
const PUERTO = Number(arg('puerto', 4700));
let cfg = {};
if (etapa === 'final') {
  const f = abs(arg('final'));
  cfg = JSON.parse(fs.readFileSync(f, 'utf8'));
  cfg._archivo = f;
  for (const k of ['video', 'base', 'base_sin_ajustes', 'cara', 'palabras', 'ajustes']) if (cfg[k]) cfg[k] = abs(cfg[k]);
  if (!cfg.ajustes) cfg.ajustes = path.join(path.dirname(f), 'ajustes_final.json');
} else if (etapa === 'solo') {
  // video crudo subido solo para arreglar luz, color y retoque: --carpeta trabajo/solo-color/<nombre>  (original.*, vista.mp4, cara.json)
  const d = abs(arg('carpeta'));
  cfg = {video: path.join(d, 'vista.mp4'), cara: path.join(d, 'cara.json'), ajustes: path.join(d, 'ajustes.json'), _dir: d,
    original: fs.readdirSync(d).map((f) => path.join(d, f)).find((f) => /^original\./.test(path.basename(f)))};
} else {
  cfg = {video: abs(arg('video')), cara: abs(arg('cara')), ajustes: abs(arg('ajustes'))};
  if (!cfg.ajustes) cfg.ajustes = cfg.video.replace(/\.[^.]+$/, '') + '_ajustes.json';
}
if (!cfg.video || !fs.existsSync(cfg.video)) { console.error(`No encuentro el video: ${cfg.video}`); process.exit(1); }
const titulo = arg('titulo', etapa === 'solo' ? path.basename(cfg._dir) : path.basename(cfg.video || 'video'));
let tarea = {estado: 'libre', log: '', version: null};

const leerJSON = (p, d = null) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return d; } };
const enviar = (res, code, body, tipo = 'application/json; charset=utf-8') => {
  res.writeHead(code, {'Content-Type': tipo, 'Cache-Control': 'no-store'});
  res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
};
const cuerpo = (req) => new Promise((ok) => { let b = ''; req.on('data', (c) => (b += c)); req.on('end', () => ok(b ? JSON.parse(b) : {})); });

function servirVideo(req, res, archivo) {
  if (!archivo || !fs.existsSync(archivo)) return enviar(res, 404, {error: 'video no encontrado'});
  const tam = fs.statSync(archivo).size;
  const mandar = (op) => { const s = fs.createReadStream(archivo, op); s.on('error', () => res.destroy()); res.on('close', () => s.destroy()); s.pipe(res); };
  const rango = req.headers.range;
  if (!rango) {
    res.writeHead(200, {'Content-Type': 'video/mp4', 'Content-Length': tam, 'Accept-Ranges': 'bytes'});
    return mandar({});
  }
  const [a, b] = rango.replace('bytes=', '').split('-');
  const ini = a === '' ? Math.max(0, tam - Number(b)) : Number(a), fin = a !== '' && b ? Math.min(Number(b), tam - 1) : a === '' ? tam - 1 : Math.min(ini + 4 * 1024 * 1024, tam - 1);
  if (!(ini <= fin)) { res.writeHead(416, {'Content-Range': `bytes */${tam}`}); return res.end(); }
  res.writeHead(206, {'Content-Type': 'video/mp4', 'Content-Length': fin - ini + 1, 'Accept-Ranges': 'bytes',
    'Content-Range': `bytes ${ini}-${fin}/${tam}`});
  mandar({start: ini, end: fin});
}

function exportarFinal(datos) {
  tarea = {estado: 'trabajando', log: 'Empezando…\n', version: null};
  const args = etapa === 'solo' ? [path.join(AQUI, 'exportar_solo.py'), cfg._dir] : [path.join(AQUI, 'exportar_final.py'), cfg._archivo, cfg.ajustes];
  const p = spawn(PY, args, {cwd: PROYECTO});
  const add = (d) => { tarea.log += d.toString(); const m = tarea.log.match(/LISTO: (.+)/); if (m) tarea.version = m[1].trim(); };
  p.stdout.on('data', add); p.stderr.on('data', add);
  p.on('error', (e) => { tarea.estado = 'error'; add(`\nNo pude empezar: ${e.message}`); });
  p.on('close', (code) => { tarea.estado = code === 0 ? 'listo' : 'error'; });
}

const srv = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  try {
    if (url.pathname === '/' || url.pathname === '/index.html')
      return enviar(res, 200, fs.readFileSync(path.join(AQUI, 'editor.html')), 'text/html; charset=utf-8');
    if (url.pathname === '/color_gl.js')
      return enviar(res, 200, fs.readFileSync(path.join(AQUI, 'color_gl.js')), 'text/javascript; charset=utf-8');
    if (url.pathname === '/video') {
      const v = etapa === 'final' && url.searchParams.get('capa') === 'base' ? cfg.base_sin_ajustes || cfg.base : cfg.video;
      return servirVideo(req, res, v);
    }
    if (url.pathname === '/api/estado') {
      const guardado = leerJSON(cfg.ajustes, {});
      let palabras = null;
      if (etapa === 'final' && cfg.palabras) {
        const pj = leerJSON(cfg.palabras, {}); palabras = (pj.palabras || pj).map((w) => ({p: w.p, i: w.i, f: w.f}));
      }
      return enviar(res, 200, {etapa, titulo, cara: cfg.cara ? leerJSON(cfg.cara) : null, ajustes: guardado.ajustes || {},
        textos: guardado.textos || {}, cortes: guardado.cortes || null, palabras, tarea, base: cfg._dir ? fs.existsSync(path.join(cfg._dir, 'base.mp4')) : null});
    }
    if (url.pathname === '/api/guardar' && req.method === 'POST') {
      const d = await cuerpo(req);
      const previo = leerJSON(cfg.ajustes, {});
      const out = {...previo, ajustes: d.ajustes, textos: d.textos || previo.textos || {}, cortes: d.cortes ?? previo.cortes ?? null, aprobado: !!d.aprobado,
        guardado: new Date().toISOString(), etapa, video: path.relative(PROYECTO, cfg.video)};
      fs.mkdirSync(path.dirname(cfg.ajustes), {recursive: true});
      fs.writeFileSync(cfg.ajustes, JSON.stringify(out, null, 1));
      if (d.aprobado) console.log(`\n✔ Terminaste (${etapa}). Ajustes en ${path.relative(PROYECTO, cfg.ajustes)}`);
      return enviar(res, 200, {ok: true, archivo: path.relative(PROYECTO, cfg.ajustes)});
    }
    if (url.pathname === '/api/exportar' && req.method === 'POST') {
      if (etapa !== 'final' && etapa !== 'solo') return enviar(res, 400, {error: 'solo en la etapa final'});
      if (tarea.estado === 'trabajando') return enviar(res, 409, {error: 'ya hay una exportación en curso'});
      exportarFinal(await cuerpo(req));
      return enviar(res, 200, {ok: true});
    }
    if (url.pathname === '/api/tarea') return enviar(res, 200, tarea);
    if (url.pathname === '/resultado' && tarea.version) return servirVideo(req, res, path.resolve(PROYECTO, tarea.version));
    enviar(res, 404, {error: 'no existe'});
  } catch (e) { enviar(res, 500, {error: String(e)}); }
});

escuchar(srv, PUERTO, (u) => {
  console.log(`Editor (${etapa}) abierto en ${u}  ·  video: ${path.relative(PROYECTO, cfg.video)}`);
  abrirNavegador(u);
});
