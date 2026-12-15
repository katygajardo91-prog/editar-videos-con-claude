// Vista previa del editor de montaje: rápida y con avance real.
//   1) UNA vez por video: copia liviana de la fuente (720x1280, 30 fps, todos los cuadros completos) + su audio.
//      La deja lista preparar.mjs al terminar el reel; si falta, se hace al abrir el editor (con porcentaje).
//   2) Cada vez que cambian los cortes: se pegan los pedazos de esa copia SIN volver a codificar la imagen (1–2 s).
// Solo es para mirar en el editor: al exportar se usa siempre la fuente en calidad completa (exportar.py).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawn} from 'node:child_process';
import {FFMPEG, FFPROBE} from '../../rutas.mjs';

const FPS = 30, HZ = 48000, BYTES = 4;                 // audio: 48 kHz, estéreo, 16 bits
const GUARDAR = 6;                                      // vistas cortadas que se conservan (para deshacer rápido)
const NOMBRE = /^corte_[0-9a-f]{12}\.mp4$/;

function ffmpeg(args, alAvanzar) {
  return new Promise((ok, mal) => {
    const pr = spawn(FFMPEG, ['-hide_banner', '-v', 'error', '-nostdin', '-y', '-progress', 'pipe:1', '-nostats', ...args], {stdio: ['ignore', 'pipe', 'pipe']});
    let err = '';
    pr.stdout.on('data', (d) => { const m = [...d.toString().matchAll(/out_time_(?:us|ms)=(\d+)/g)].pop(); if (m && alAvanzar) alAvanzar(Number(m[1]) / 1e6); });
    pr.stderr.on('data', (d) => { err = (err + d).slice(-3000); });
    pr.on('error', (e) => mal(new Error(`No pude usar ffmpeg (${e.message}). Pídele a Claude Code: «revisa la instalación del kit».`)));
    pr.on('close', (c, s) => (c === 0 ? ok() : mal(new Error(`ffmpeg salió con ${c ?? s}: ${err || 'sin detalle'}`))));
  });
}
function tieneAudio(f) {
  return new Promise((ok) => {
    let o = ''; const pr = spawn(FFPROBE, ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', f], {stdio: ['ignore', 'pipe', 'ignore']});
    pr.stdout.on('data', (d) => (o += d)); pr.on('error', () => ok(true)); pr.on('close', () => ok(!!o.trim()));
  });
}

export function crearVistas({fuente, dir, duracion}) {
  fs.mkdirSync(dir, {recursive: true});
  const avance = {paso: '', pct: 0};
  if (!fs.existsSync(fuente)) return {avance, liviana: () => Promise.reject(new Error(`No encuentro el video de este reel: ${fuente}. Si lo moviste o lo borraste, vuelve a ponerlo ahí.`)), cortar() { return this.liviana(); }};
  const st = fs.statSync(fuente);
  const id = crypto.createHash('sha1').update(`${fuente}|${st.size}|${Math.round(st.mtimeMs)}`).digest('hex').slice(0, 10);
  const video = path.join(dir, `liviana_${id}.mp4`), audio = path.join(dir, `liviana_${id}.pcm`);
  // restos de una vez que se cerró a medias
  for (const f of fs.readdirSync(dir)) if (/^tmp_/.test(f) && Date.now() - fs.statSync(path.join(dir, f)).mtimeMs > 3600e3) fs.rmSync(path.join(dir, f), {force: true});

  let haciendo = null;
  function liviana() {
    if (fs.existsSync(video) && fs.existsSync(audio)) return Promise.resolve();
    if (haciendo) return haciendo;
    const tv = path.join(dir, `tmp_${process.pid}_${id}.mp4`), ta = path.join(dir, `tmp_${process.pid}_${id}.pcm`);
    haciendo = (async () => {
      avance.paso = 'Preparando la vista previa (solo la primera vez)'; avance.pct = 0;
      const conAudio = await tieneAudio(fuente);
      await ffmpeg(['-i', fuente,
        '-map', '0:v:0', '-vf', `fps=${FPS},scale=720:1280:force_original_aspect_ratio=increase:flags=bilinear,crop=720:1280,setsar=1`,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '1', '-bf', '0', '-crf', '24', '-pix_fmt', 'yuv420p', '-an', tv,
        ...(conAudio ? ['-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', '2', '-ar', String(HZ), '-f', 's16le', ta] : [])],
      (s) => { avance.pct = Math.max(avance.pct, Math.min(99, Math.round((s / Math.max(duracion, 0.1)) * 100))); });
      if (!conAudio) fs.writeFileSync(ta, '');
      fs.renameSync(ta, audio); fs.renameSync(tv, video);
      avance.pct = 100;
    })().finally(() => { haciendo = null; for (const f of [tv, ta]) fs.rmSync(f, {force: true}); });
    return haciendo;
  }

  // audio de los trozos: se copian las muestras exactas, con fundidos de 10 ms (igual que cortar.py)
  function audioCortado(trozos, salida) {
    const fe = fs.openSync(audio, 'r'), fs_ = fs.openSync(salida, 'w'), tam = fs.fstatSync(fe).size, fundido = HZ / 100;
    try {
      for (const {a, n} of trozos) {
        const muestras = Math.round((n * HZ) / FPS), buf = Buffer.alloc(muestras * BYTES), desde = Math.round(a * HZ) * BYTES;
        if (desde < tam) fs.readSync(fe, buf, 0, Math.min(buf.length, tam - desde), desde);
        for (let k = 0; k < Math.min(fundido, muestras); k++) for (const m of [k, muestras - 1 - k]) for (const c of [0, 2])
          buf.writeInt16LE(Math.round(buf.readInt16LE(m * BYTES + c) * (k / fundido)), m * BYTES + c);
        fs.writeSync(fs_, buf);
      }
    } finally { fs.closeSync(fe); fs.closeSync(fs_); }
  }

  const enCurso = new Map();
  function cortar(segs) {
    const trozos = segs.map((s) => ({a: Number(s.a), n: Math.max(1, Math.round((s.b - s.a) * FPS))}));
    if (!trozos.length || trozos.some((t) => !Number.isFinite(t.a) || !Number.isFinite(t.n))) return Promise.reject(new Error('Los cortes de este reel están dañados (hay un tiempo vacío).'));
    const clave = crypto.createHash('sha1').update(id + JSON.stringify(trozos.map((t) => [t.a.toFixed(4), t.n]))).digest('hex').slice(0, 12);
    const nombre = `corte_${clave}.mp4`, archivo = path.join(dir, nombre);
    if (fs.existsSync(archivo)) { const ya = new Date(); fs.utimesSync(archivo, ya, ya); return Promise.resolve(nombre); }
    if (enCurso.has(clave)) return enCurso.get(clave);
    const t = (ext) => path.join(dir, `tmp_${process.pid}_${clave}.${ext}`);
    const p = (async () => {
      await liviana();
      avance.paso = 'Aplicando los cortes'; avance.pct = 99;
      const cuadros = Math.max(1, Math.floor(duracion * FPS));
      // cuadro inicial = el primero que cae en «a» o después (igual que la exportación); ±0,25 de cuadro para no caer en el vecino
      const lista = trozos.map(({a, n}) => {
        const i = Math.min(Math.ceil(a * FPS - 0.01), Math.max(0, cuadros - n));
        return `file '${path.basename(video)}'\ninpoint ${((i + 0.25) / FPS).toFixed(6)}\noutpoint ${((i + n - 0.25) / FPS).toFixed(6)}`;
      });
      fs.writeFileSync(t('txt'), 'ffconcat version 1.0\n' + lista.join('\n') + '\n');
      audioCortado(trozos, t('pcm'));
      await ffmpeg(['-f', 'concat', '-safe', '0', '-i', t('txt'), '-f', 's16le', '-ar', String(HZ), '-ac', '2', '-i', t('pcm'),
        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-bsf:v', `setts=ts=round(N/(${FPS}*TB)):duration=round(1/(${FPS}*TB))`,
        '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', t('mp4')]);
      fs.renameSync(t('mp4'), archivo);
      const viejas = fs.readdirSync(dir).filter((f) => NOMBRE.test(f)).map((f) => [f, fs.statSync(path.join(dir, f)).mtimeMs]).sort((x, y) => y[1] - x[1]).slice(GUARDAR);
      for (const [f] of viejas) fs.rmSync(path.join(dir, f), {force: true});
      avance.pct = 100;
      return nombre;
    })().finally(() => { enCurso.delete(clave); for (const e of ['txt', 'pcm', 'mp4']) fs.rmSync(t(e), {force: true}); });
    enCurso.set(clave, p); return p;
  }
  return {avance, liviana, cortar};
}
