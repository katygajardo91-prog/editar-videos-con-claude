// Editor de montaje (etapa final), estilo CapCut, en el navegador. Corre en tu computador; no usa a Claude.
//   node herramientas/editor/montaje/servidor.mjs --estado trabajo/<nombre>/montaje/estado.json [--puerto 4701]
// estado.json lo crea preparar.mjs al terminar cada reel. Los cambios se guardan en edicion.json (al lado).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawn, exec} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const HERR = path.resolve(AQUI, '..', '..');
const PROYECTO = path.resolve(HERR, '..');
const REMOTION = path.join(HERR, 'remotion');
const esbuild = createRequire(path.join(REMOTION, 'package.json'))('esbuild');
import {FFMPEG, PY, abrirNavegador} from '../../rutas.mjs';

const arg = (n, d = null) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const ESTADO = path.resolve(PROYECTO, arg('estado'));
const DIR = path.dirname(ESTADO);
const EDICION = path.join(DIR, 'edicion.json');
const VISTAS = path.join(DIR, 'vistas'); fs.mkdirSync(VISTAS, {recursive: true});
const PUERTO = Number(arg('puerto', 4701));
const est = JSON.parse(fs.readFileSync(ESTADO, 'utf8'));
const abs = (p) => (p && !path.isAbsolute(p) ? path.join(PROYECTO, p) : p);
const FUENTE = abs(est.fuente), PUBLICO = abs(est.public_dir);

// --------------------------------------------------------------- app (React + Remotion Player + Reel.tsx sin tocar)
let APP = null;
async function construir() {
  const r = await esbuild.build({
    entryPoints: [path.join(AQUI, 'app.tsx')], bundle: true, write: false, format: 'iife', platform: 'browser',
    nodePaths: [path.join(REMOTION, 'node_modules')], jsx: 'automatic', loader: {'.json': 'json'},
    define: {'process.env.NODE_ENV': '"production"'}, logLevel: 'error', minify: true,
  });
  APP = r.outputFiles[0].text;
}

// --------------------------------------------------------------- vista previa: el video fuente cortado con los trozos actuales
const enCurso = new Map();
function vista(segs) {
  const clave = crypto.createHash('sha1').update(JSON.stringify(segs.map((s) => [s.a.toFixed(4), s.b.toFixed(4)]))).digest('hex').slice(0, 12);
  const archivo = path.join(VISTAS, clave + '.mp4');
  if (fs.existsSync(archivo)) return Promise.resolve(clave);
  if (enCurso.has(clave)) return enCurso.get(clave);
  // una entrada por trozo (-ss/-t antes de -i): decodifica solo lo necesario, rápido y con poca memoria
  const entradas = [], partes = [], etiquetas = [];
  segs.forEach((s, k) => {
    const n = Math.round((s.b - s.a) * 30), d = n / 30;
    entradas.push('-ss', s.a.toFixed(4), '-t', d.toFixed(4), '-i', FUENTE);
    partes.push(`[${k}:v]setpts=PTS-STARTPTS,fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,trim=end_frame=${n}[v${k}];` +
      `[${k}:a]asetpts=PTS-STARTPTS,atrim=end=${d.toFixed(4)},apad=whole_dur=${d.toFixed(4)},afade=t=in:d=0.01,afade=t=out:st=${Math.max(0, d - 0.01).toFixed(4)}:d=0.01[a${k}];`);
    etiquetas.push(`[v${k}][a${k}]`);
  });
  const fc = partes.join('') + etiquetas.join('') + `concat=n=${segs.length}:v=1:a=1[v][a]`;
  const tmp = archivo + '.tmp.mp4';
  const p = new Promise((ok, mal) => {
    const pr = spawn(FFMPEG, ['-v', 'error', '-y', ...entradas, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast',
      '-crf', '22', '-g', '15', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', tmp]);
    let err = ''; pr.stderr.on('data', (d) => (err += d));
    pr.on('close', (c, sig) => { enCurso.delete(clave); if (c === 0) { fs.renameSync(tmp, archivo); ok(clave); } else mal(new Error(`ffmpeg salió con ${c ?? sig}: ${err}`)); });
  });
  enCurso.set(clave, p); return p;
}

// --------------------------------------------------------------- exportar (en el computador, sin Claude)
let tarea = {estado: 'libre', log: '', version: null};
function exportar() {
  tarea = {estado: 'trabajando', log: '', version: null};
  const pr = spawn(PY, [path.join(AQUI, 'exportar.py'), ESTADO, EDICION], {cwd: PROYECTO});
  const add = (d) => { tarea.log += d.toString(); const m = tarea.log.match(/LISTO: (.+)/); if (m) tarea.version = m[1].trim(); };
  pr.stdout.on('data', add); pr.stderr.on('data', add);
  pr.on('close', (c) => { tarea.estado = c === 0 && tarea.version ? 'listo' : 'error'; });
}

// --------------------------------------------------------------- http
const TIPOS = {'.mp4': 'video/mp4', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff2': 'font/woff2',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.json': 'application/json', '.js': 'text/javascript'};
const enviar = (res, code, body, tipo = 'application/json; charset=utf-8') => {
  res.writeHead(code, {'Content-Type': tipo, 'Cache-Control': 'no-store'});
  res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
};
const cuerpo = (req) => new Promise((ok) => { let b = ''; req.on('data', (c) => (b += c)); req.on('end', () => ok(b ? JSON.parse(b) : {})); });
function archivo(req, res, f) {
  if (!f || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return enviar(res, 404, {error: 'no existe'});
  const tam = fs.statSync(f).size, tipo = TIPOS[path.extname(f).toLowerCase()] || 'application/octet-stream';
  const r = req.headers.range;
  if (!r) { res.writeHead(200, {'Content-Type': tipo, 'Content-Length': tam, 'Accept-Ranges': 'bytes'}); return fs.createReadStream(f).pipe(res); }
  const [a, b] = r.replace('bytes=', '').split('-'); const ini = Number(a), fin = b ? Number(b) : Math.min(ini + 8 * 1024 * 1024, tam - 1);
  res.writeHead(206, {'Content-Type': tipo, 'Content-Length': fin - ini + 1, 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${ini}-${fin}/${tam}`});
  fs.createReadStream(f, {start: ini, end: fin}).pipe(res);
}
const dentroDe = (base, p) => { const r = path.resolve(base, '.' + p); return r.startsWith(path.resolve(base)) ? r : null; };

const srv = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'); const p = decodeURIComponent(url.pathname);
  try {
    if (p === '/' ) return enviar(res, 200, fs.readFileSync(path.join(AQUI, 'montaje.html')), 'text/html; charset=utf-8');
    if (p === '/app.js') { if (!APP || url.searchParams.has('rehacer')) await construir(); return enviar(res, 200, APP, 'text/javascript; charset=utf-8'); }
    if (p === '/color_gl.js') return enviar(res, 200, fs.readFileSync(path.join(AQUI, '..', 'color_gl.js')), 'text/javascript; charset=utf-8');
    if (p === '/api/estado') {
      const cara = est.cara ? JSON.parse(fs.readFileSync(abs(est.cara), 'utf8')) : null;
      const ed = fs.existsSync(EDICION) ? JSON.parse(fs.readFileSync(EDICION, 'utf8')) : null;
      return enviar(res, 200, {...est, cara, edicion: ed, tarea});
    }
    if (p === '/api/vista' && req.method === 'POST') { const {segs} = await cuerpo(req); return enviar(res, 200, {video: 'vistas/' + (await vista(segs)) + '.mp4'}); }
    if (p === '/api/guardar' && req.method === 'POST') {
      const d = await cuerpo(req); fs.writeFileSync(EDICION, JSON.stringify({...d, guardado: new Date().toISOString()}));
      return enviar(res, 200, {ok: true});
    }
    if (p === '/api/exportar' && req.method === 'POST') {
      if (tarea.estado === 'trabajando') return enviar(res, 409, {error: 'ya hay una exportación en curso'});
      const d = await cuerpo(req); fs.writeFileSync(EDICION, JSON.stringify({...d, guardado: new Date().toISOString()}));
      exportar(); return enviar(res, 200, {ok: true});
    }
    if (p === '/api/tarea') return enviar(res, 200, tarea);
    if (p === '/api/iconos') {   // fichas disponibles para los íconos (logos y pictogramas)
      const d = path.join(PUBLICO, 'iconos');
      const lista = fs.existsSync(d) ? fs.readdirSync(d).filter((f) => /\.(svg|png|jpe?g)$/i.test(f)).sort().map((f) => 'iconos/' + f) : [];
      return enviar(res, 200, lista);
    }
    if (p === '/resultado' && tarea.version) return archivo(req, res, path.join(PROYECTO, tarea.version));
    if (p.startsWith('/vistas/')) return archivo(req, res, dentroDe(VISTAS, p.slice(7)));
    return archivo(req, res, dentroDe(PUBLICO, p));            // fuentes, sonidos, imágenes que usa Reel.tsx
  } catch (e) { console.error(e); enviar(res, 500, {error: String(e.message || e)}); }
});

await construir();
srv.listen(PUERTO, '127.0.0.1', () => {
  const u = `http://localhost:${PUERTO}`;
  console.log(`Editor de montaje de ${est.nombre} abierto en ${u}`);
  abrirNavegador(u);
});
