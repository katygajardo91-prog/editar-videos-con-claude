// Lee el plan de un video: un .json (lo normal) o un .ts antiguo (src/reel/plan_X.ts), que convierte a JSON, usando el esbuild que ya trae Remotion.
// Uso: node herramientas/editor/montaje/plan_a_json.mjs herramientas/remotion/src/reel/plan_X.ts salida.json
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const REMOTION = path.resolve(AQUI, '..', '..', 'remotion');
const esbuild = createRequire(path.join(REMOTION, 'package.json'))('esbuild');

export async function planAJson(archivo) {
  if (archivo.toLowerCase().endsWith('.json')) { const j = JSON.parse(fs.readFileSync(archivo, 'utf8')); return j.plan ?? j; }
  const r = await esbuild.build({entryPoints: [path.resolve(archivo)], bundle: true, format: 'esm', platform: 'node', write: false, logLevel: 'error'});
  const tmp = path.join(os.tmpdir(), `plan_${process.pid}_${Date.now()}.mjs`);
  fs.writeFileSync(tmp, r.outputFiles[0].text);
  try { const m = await import(pathToFileURL(tmp).href); return JSON.parse(JSON.stringify(m.plan)); } finally { fs.rmSync(tmp, {force: true}); }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const plan = await planAJson(process.argv[2]);
  fs.writeFileSync(process.argv[3], JSON.stringify(plan, null, 1));
  console.log('ok', process.argv[3], 'duración', plan.duracion);
}
