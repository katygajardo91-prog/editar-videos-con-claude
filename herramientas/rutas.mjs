// Rutas compartidas por los programas en Node (funciona igual en Mac y en Windows).
import fs from 'node:fs';
import path from 'node:path';
import {exec} from 'node:child_process';
import {fileURLToPath} from 'node:url';

export const HERR = path.dirname(fileURLToPath(import.meta.url));
export const PROYECTO = path.resolve(HERR, '..');
const WIN = process.platform === 'win32';
const EXE = WIN ? '.exe' : '';

const oSistema = (ruta, nombre) => (fs.existsSync(ruta) ? ruta : nombre);
const arq = process.arch === 'arm64' ? 'arm64' : process.arch === 'ia32' ? 'ia32' : 'x64';
const so = process.platform === 'darwin' ? 'darwin' : WIN ? 'win32' : 'linux';

export const FFMPEG = oSistema(path.join(HERR, 'node_modules', 'ffmpeg-static', 'ffmpeg' + EXE), 'ffmpeg');
export const FFPROBE = oSistema(path.join(HERR, 'node_modules', 'ffprobe-static', 'bin', so, arq, 'ffprobe' + EXE), 'ffprobe');
export const PY = oSistema(WIN ? path.join(HERR, '.venv', 'Scripts', 'python.exe') : path.join(HERR, '.venv', 'bin', 'python'),
  WIN ? 'python' : 'python3');

// Abre una dirección en el navegador de la persona (Mac, Windows o Linux).
export function abrirNavegador(url) {
  if (process.argv.includes('--sin-abrir')) return;
  const cmd = process.platform === 'darwin' ? `open "${url}"` : WIN ? `start "" "${url}"` : `xdg-open "${url}"`;
  exec(cmd);
}

// Abre el servidor en el puerto pedido; si está ocupado (otro editor que quedó abierto), usa el siguiente libre.
export function escuchar(srv, puerto, alAbrir, intentos = 25) {
  const probar = (p, quedan) => {
    const mal = (e) => {
      if (e.code === 'EADDRINUSE' && quedan > 0) return probar(p + 1, quedan - 1);
      console.error(`No pude abrir el editor: ${e.message}`); process.exit(1);
    };
    srv.once('error', mal);
    srv.listen(p, '127.0.0.1', () => { srv.removeListener('error', mal); alAbrir(`http://localhost:${p}`, p); });
  };
  probar(puerto, intentos);
}
