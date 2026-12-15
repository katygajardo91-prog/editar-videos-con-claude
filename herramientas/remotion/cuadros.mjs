// Fotogramas sueltos del video (PNG), sin renderizar el video entero: para mirar y mostrar cómo queda antes de exportar.
// Lo llama herramientas/render.py --cuadros t1 t2 ... (prepara public/ y props igual que para el video).
// Uso directo: node cuadros.mjs <props.json> <public_dir> <carpeta_salida> t1 t2 ...   (t en segundos)
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const [props, pub, salida, ...tiempos] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(props, 'utf8'));
fs.mkdirSync(salida, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(AQUI, 'src', 'editor', 'Entrada.tsx'), publicDir: path.resolve(pub)});
const browserExecutable = process.env.EDITOR_CHROME || null;
const comp = await selectComposition({serveUrl, id: 'ReelEditado', inputProps, browserExecutable});
for (const t of tiempos) {
  const frame = Math.min(comp.durationInFrames - 1, Math.max(0, Math.round(Number(t) * 30)));
  const out = path.join(salida, `cuadro_${Number(t).toFixed(2)}s.png`);
  await renderStill({composition: comp, serveUrl, output: out, frame, inputProps, browserExecutable, imageFormat: 'png'});
  console.log('cuadro:', out);
}
