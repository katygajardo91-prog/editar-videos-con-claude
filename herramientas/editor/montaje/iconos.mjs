// Biblioteca de íconos: copia logos/ e iconos/ de las carpetas de estilo a <public>/iconos/ (render y editor).
// Si dos carpetas tienen un archivo con el mismo nombre, gana la del estilo del video.
import fs from 'node:fs';
import path from 'node:path';
import {PROYECTO} from '../../rutas.mjs';

const ES_ICONO = /\.(png|svg)$/i;
export function copiarIconos(publico, estilo = 'estilo 1', {soloFaltan = false} = {}) {
  const destino = path.join(publico, 'iconos'); fs.mkdirSync(destino, {recursive: true});
  const yaEstaban = new Set(soloFaltan ? fs.readdirSync(destino) : []);
  for (const c of ['estilo', 'estilo 2', 'estilo 1'].filter((x) => x !== estilo).concat([estilo])) {
    for (const sub of ['logos', 'iconos']) {
      const d = path.join(PROYECTO, c, sub); if (!fs.existsSync(d)) continue;
      for (const f of fs.readdirSync(d)) {
        if (!ES_ICONO.test(f) || f.startsWith('.') || yaEstaban.has(f) || (sub === 'logos' && f.includes('_blanco'))) continue;
        fs.copyFileSync(path.join(d, f), path.join(destino, f));
      }
    }
  }
}
