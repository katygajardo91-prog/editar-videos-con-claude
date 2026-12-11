// Pantalla de inicio del editor. Corre en tu computador; no usa a Claude ni créditos.
//   node herramientas/editor/inicio.mjs        (o doble clic en «Abrir editor.command» en Mac / «Abrir editor.bat» en Windows)
// 1) Lista los reels que Claude Code ya dejó preparados -> «Editar» abre el editor de montaje de ese reel.
// 2) «Solo color»: subes un video crudo para cortarlo y arreglar luz, color y retoque, sin subtítulos ni gráficos.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {spawn, exec} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const HERR = path.resolve(AQUI, '..');
const PROYECTO = path.resolve(HERR, '..');
import {PY, abrirNavegador} from '../rutas.mjs';
const arg = (n, d = null) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const PUERTO = Number(arg('puerto', 4702));
const TRABAJO = path.join(PROYECTO, 'trabajo');
const SOLO = path.join(TRABAJO, 'solo-color');
const VIDEOS = /\.(mp4|mov|m4v|mkv|hevc)$/i;

const enviar = (res, code, body, tipo = 'application/json; charset=utf-8') => {
  res.writeHead(code, {'Content-Type': tipo, 'Cache-Control': 'no-store'});
  res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
};
const cuerpo = (req) => new Promise((ok) => { let b = ''; req.on('data', (c) => (b += c)); req.on('end', () => ok(b ? JSON.parse(b) : {})); });
const leer = (p, d = null) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return d; } };
const hace = (ms) => { const m = (Date.now() - ms) / 60000; return m < 60 ? `hace ${Math.max(1, Math.round(m))} min` : m < 1440 ? `hace ${Math.round(m / 60)} h` : `hace ${Math.round(m / 1440)} días`; };

// ------------------------------------------------------------------ listas
function reelsPreparados() {
  if (!fs.existsSync(TRABAJO)) return [];
  const out = [];
  for (const d of fs.readdirSync(TRABAJO)) {
    const est = path.join(TRABAJO, d, 'montaje', 'estado.json');
    if (!fs.existsSync(est)) continue;
    const e = leer(est, {}); const ed = path.join(TRABAJO, d, 'montaje', 'edicion.json');
    const ms = Math.max(fs.statSync(est).mtimeMs, fs.existsSync(ed) ? fs.statSync(ed).mtimeMs : 0);
    out.push({nombre: e.nombre || d, estado: path.relative(PROYECTO, est), ms, cuando: hace(ms), conCambios: fs.existsSync(ed)});
  }
  return out.sort((a, b) => b.ms - a.ms);
}
function soloColor() {
  if (!fs.existsSync(SOLO)) return [];
  return fs.readdirSync(SOLO).filter((d) => fs.existsSync(path.join(SOLO, d, 'vista.mp4')) && fs.existsSync(path.join(SOLO, d, 'cara.json')))
    .map((d) => { const ms = fs.statSync(path.join(SOLO, d, 'vista.mp4')).mtimeMs; return {nombre: d, dir: path.relative(PROYECTO, path.join(SOLO, d)), ms, cuando: hace(ms)}; })
    .sort((a, b) => b.ms - a.ms);
}

// ------------------------------------------------------------------ servidores hijos (un editor a la vez de cada tipo)
const hijos = {};
const vivo = (puerto) => new Promise((ok) => { const r = http.get({host: '127.0.0.1', port: puerto, path: '/api/tarea', timeout: 1500}, (x) => { x.resume(); ok(x.statusCode < 500); }); r.on('error', () => ok(false)); r.on('timeout', () => { r.destroy(); ok(false); }); });
async function abrir(clave, puerto, script, args) {
  if (hijos[clave]) { try { hijos[clave].kill(); } catch {} await new Promise((r) => setTimeout(r, 400)); }
  hijos[clave] = spawn(process.execPath, [script, ...args, '--puerto', String(puerto), '--sin-abrir'], {cwd: PROYECTO, stdio: ['ignore', 'inherit', 'inherit']});
  for (let i = 0; i < 120; i++) { if (await vivo(puerto)) return `http://localhost:${puerto}`; await new Promise((r) => setTimeout(r, 750)); }
  throw new Error('El editor no alcanzó a abrir. Mira la ventana de Terminal por si hay un error.');
}

// ------------------------------------------------------------------ preparar un video crudo (base con color + vista liviana + cara)
// preparar_solo.py convierte el crudo (HDR HLG/BT.2020 del iPhone) a SDR BT.709 con tu look de color -> base.mp4, y de ahí
// saca vista.mp4 y cara.json. Vista previa y exportación parten de esa base, nunca del crudo (salía lavado).
let prep = {estado: 'libre', log: '', dir: null};
function preparar(dirRel) {
  prep = {estado: 'trabajando', log: 'Convirtiendo tu video con tu look de color. Tarda varios minutos (unos 12 minutos por cada 20 segundos de video); deja esta pestaña abierta.\n', dir: dirRel};
  const add = (d) => { prep.log += d.toString(); };
  const p = spawn(PY, [path.join(AQUI, 'preparar_solo.py'), path.resolve(PROYECTO, dirRel)], {cwd: PROYECTO});
  p.stdout.on('data', add); p.stderr.on('data', add);
  p.on('close', (c) => { prep.estado = c === 0 ? 'listo' : 'error'; });
}

// ------------------------------------------------------------------ http
const srv = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  try {
    if (url.pathname === '/') return enviar(res, 200, fs.readFileSync(path.join(AQUI, 'inicio.html')), 'text/html; charset=utf-8');
    if (url.pathname === '/api/lista') return enviar(res, 200, {reels: reelsPreparados(), solo: soloColor()});
    if (url.pathname === '/api/subir' && req.method === 'POST') {
      const nombre = url.searchParams.get('nombre') || 'video';
      const ext = (path.extname(nombre) || '.mp4').toLowerCase();
      if (!VIDEOS.test(ext)) return enviar(res, 400, {error: 'Ese archivo no parece un video (mp4, mov, m4v).'});
      const base = path.basename(nombre, path.extname(nombre)).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^A-Za-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '') || 'video';
      let dir = path.join(SOLO, base), n = 2; while (fs.existsSync(dir)) dir = path.join(SOLO, `${base}-${n++}`);
      fs.mkdirSync(dir, {recursive: true});
      const destino = path.join(dir, 'original' + ext);
      await new Promise((ok, mal) => { const w = fs.createWriteStream(destino); req.pipe(w); w.on('finish', ok); w.on('error', mal); req.on('error', mal); });
      return enviar(res, 200, {dir: path.relative(PROYECTO, dir)});
    }
    if (url.pathname === '/api/preparar' && req.method === 'POST') {
      if (prep.estado === 'trabajando') return enviar(res, 409, {error: 'Ya estoy preparando un video.'});
      preparar((await cuerpo(req)).dir); return enviar(res, 200, {ok: true});
    }
    if (url.pathname === '/api/prep') return enviar(res, 200, prep);
    if (url.pathname === '/api/abrir' && req.method === 'POST') {
      const d = await cuerpo(req);
      const u = d.tipo === 'reel'
        ? await abrir('montaje', 4701, path.join(AQUI, 'montaje', 'servidor.mjs'), ['--estado', d.estado])
        : await abrir('solo', 4700, path.join(AQUI, 'servidor.mjs'), ['--etapa', 'solo', '--carpeta', d.dir]);
      return enviar(res, 200, {url: u});
    }
    enviar(res, 404, {error: 'no existe'});
  } catch (e) { enviar(res, 500, {error: String(e.message || e)}); }
});
process.on('SIGINT', () => { for (const k in hijos) try { hijos[k].kill(); } catch {} process.exit(0); });
srv.listen(PUERTO, '127.0.0.1', () => {
  const u = `http://localhost:${PUERTO}`;
  console.log(`Editor abierto en ${u}\nDeja esta ventana abierta mientras editas. Ctrl+C para cerrar.`);
  abrirNavegador(u);
});
