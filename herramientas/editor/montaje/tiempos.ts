// Línea de tiempo del editor de montaje.
// Todo el plan se guarda en tiempo del VIDEO FUENTE (el video con color, sin cortar). Cada vez que se cortan,
// dividen, recortan o alargan trozos, se recalcula el plan en tiempo de la línea de tiempo nueva.
// Así ningún cambio de cortes "corre" los subtítulos, íconos, gráficos ni sonidos: quedan pegados a lo que dices.
// Reel.tsx no se toca: recibe un plan normal, igual que siempre.

export const FPS = 30;
export type Seg = {a: number; b: number; zoom: number; id: string};
export type Tramo = Seg & {ini: number; dur: number};

const CAMPOS_INI = new Set(['t', 'i', 'desde', 'tBoton']);
const CAMPOS_FIN = new Set(['f', 'hasta']);
const LISTAS_INI = new Set(['punches', 'blurSalida', 'destellos', 'glitches']);
// `estilo` es el look (tamaños, alturas, «palabras por subtítulo»…): no tiene tiempos, nunca se convierte.
const NO_TOCAR = new Set(['tramos', 'duracion', 'dur', 'vol', 'tam', 'zoom', 'palabras', 'enfasis', 'video', 'audio', 'tramo', 'estilo']);
// Una lista de palabras del video ([{p, i, f}]); `palabras` también puede ser otra cosa (un número en el estilo).
const esListaPalabras = (v: any) => Array.isArray(v) && v.every((w) => w && typeof w === 'object' && typeof w.i === 'number');

// Campos que Reel.tsx y el editor usan siempre. Un plan puede venir sin ellos (render.py también los completa).
const LISTAS = ['tramos', 'palabras', 'enfasis', 'punches', 'blurSalida', 'ocultarSubs', 'iconos', 'datos', 'listas',
  'comparaciones', 'tarjetasGrandes', 'tarjetasSeccion', 'destellos', 'cta', 'sfx'];
export function completar(plan: any, duracion?: number): any {
  const p = {...plan};
  for (const k of LISTAS) if (!Array.isArray(p[k])) p[k] = [];
  if (typeof p.duracion !== 'number' && duracion) p.duracion = duracion;
  if (p.gancho && !Array.isArray(p.gancho.pantallas)) delete p.gancho;
  return p;
}

export const nuevoId = () => Math.random().toString(36).slice(2, 9);

// Igual que cortar.py: cada trozo se ajusta a fotogramas enteros.
export function armar(segs: Seg[]): Tramo[] {
  let t = 0;
  return segs.map((s) => {
    const n = Math.round((s.b - s.a) * FPS); const dur = n / FPS;
    const tr = {...s, b: s.a + dur, ini: t, dur}; t += dur; return tr;
  });
}
export const total = (tr: Tramo[]) => (tr.length ? tr[tr.length - 1].ini + tr[tr.length - 1].dur : 0);

// línea de tiempo -> fuente
export function tl2src(tr: Tramo[], t: number, fin = false): number {
  if (!tr.length) return 0;
  for (let k = 0; k < tr.length; k++) {
    const x = tr[k];
    if (fin ? t > x.ini && t <= x.ini + x.dur + 1e-6 : t >= x.ini && t < x.ini + x.dur) return x.a + (t - x.ini);
  }
  return t <= 0 ? tr[0].a : tr[tr.length - 1].b;
}
// fuente -> línea de tiempo. Si ese momento fue cortado: inicio del trozo siguiente (o fin del anterior si es un "hasta")
export function src2tl(tr: Tramo[], s: number, fin = false): {t: number; dentro: boolean} {
  for (const x of tr) if (fin ? s > x.a - 1e-6 && s <= x.b + 1e-6 : s >= x.a - 1e-6 && s < x.b) return {t: x.ini + Math.min(Math.max(s - x.a, 0), x.dur), dentro: true};
  if (fin) { let mejor = 0; for (const x of tr) if (x.b <= s) mejor = Math.max(mejor, x.ini + x.dur); return {t: mejor, dentro: false}; }
  let mejor = total(tr); for (const x of tr) if (x.a >= s) mejor = Math.min(mejor, x.ini); return {t: mejor, dentro: false};
}

const clon = <T,>(o: T): T => JSON.parse(JSON.stringify(o));

// Plan original (línea de tiempo vieja) -> plan en tiempo de fuente
export function planAFuente(plan: any, tramosViejos: Tramo[]): any {
  const p = clon(plan);
  const totalViejo = plan.duracion;
  const conv = (v: number, fin: boolean) => (fin && v >= totalViejo - 0.02 ? Infinity : tl2src(tramosViejos, v, fin));
  const caminar = (o: any, clave?: string) => {
    if (Array.isArray(o)) {
      if (clave && LISTAS_INI.has(clave)) return o.map((v) => (typeof v === 'number' ? conv(v, false) : v));
      if (clave === 'ocultarSubs') return o.map(([a, b]: number[]) => [conv(a, false), conv(b, true)]);
      return o.map((v) => caminar(v));
    }
    if (o && typeof o === 'object') {
      for (const k of Object.keys(o)) {
        if (NO_TOCAR.has(k) && k !== 'palabras') continue;
        if (typeof o[k] === 'number' && CAMPOS_INI.has(k)) o[k] = conv(o[k], false);
        else if (typeof o[k] === 'number' && CAMPOS_FIN.has(k)) o[k] = conv(o[k], true);
        else if (k === 'palabras') { if (esListaPalabras(o[k])) o[k] = o[k].map((w: any) => ({...w, i: conv(w.i, false), f: conv(w.f, true)})); }
        else o[k] = caminar(o[k], k);
      }
    }
    return o;
  };
  return caminar(p);
}

// Plan en fuente + trozos actuales -> plan para Reel.tsx (línea de tiempo nueva)
export function planALinea(pf: any, segs: Seg[], video: string, audio: string): any {
  const tr = armar(segs); const T = total(tr);
  const p = clon(pf);
  // palabras: se queda la que tiene su centro dentro de un trozo (como remapear_palabras.py)
  const nuevoIdx: number[] = []; const palabras: any[] = [];
  const mapaPalabra = (w: any) => {
    // mismo criterio que remapear_palabras.py: el trozo con más solapamiento, si es de al menos 60 ms
    const f = w.f === null || w.f === Infinity ? 1e9 : w.f;
    let mejor = Math.min(0.06, 0.6 * (f - w.i)), k = -1;
    tr.forEach((x, j) => { const sol = Math.min(f, x.b) - Math.max(w.i, x.a); if (sol >= mejor - 1e-9) { mejor = sol; k = j; } });
    if (k < 0) return null;
    const x = tr[k];
    return {...w, i: x.ini + Math.max(w.i, x.a) - x.a, f: x.ini + Math.min(f, x.b) - x.a, tramo: k};
  };
  pf.palabras.forEach((w: any, idx: number) => { const n = mapaPalabra(w); nuevoIdx[idx] = n ? palabras.length : -1; if (n) palabras.push(n); });
  p.palabras = palabras;
  p.enfasis = (pf.enfasis || []).map((i: number) => nuevoIdx[i]).filter((i: number) => i >= 0);
  const conv = (v: number, fin: boolean) => (v === Infinity || v === null ? T : src2tl(tr, v, fin).t);
  const caminar = (o: any, clave?: string): any => {
    if (Array.isArray(o)) {
      if (clave && LISTAS_INI.has(clave)) return o.filter((v) => typeof v !== 'number' || src2tl(tr, v).dentro).map((v) => (typeof v === 'number' ? conv(v, false) : v));
      if (clave === 'ocultarSubs') return o.map(([a, b]: number[]) => [conv(a, false), conv(b, true)]).filter(([a, b]: number[]) => b > a);
      if (clave === 'palabras' && esListaPalabras(o)) return o.map(mapaPalabra).filter(Boolean);
      return o.map((v) => caminar(v));
    }
    if (o && typeof o === 'object') {
      for (const k of Object.keys(o)) {
        if (NO_TOCAR.has(k) && k !== 'palabras') continue;
        if (typeof o[k] === 'number' && CAMPOS_INI.has(k)) o[k] = conv(o[k], false);
        else if ((typeof o[k] === 'number' || o[k] === null) && CAMPOS_FIN.has(k)) o[k] = conv(o[k], true);
        else if (k !== 'palabras') o[k] = caminar(o[k], k);
        else if (o !== p) o[k] = caminar(o[k], k);       // palabras dentro del gancho
      }
    }
    return o;
  };
  for (const k of Object.keys(p)) if (!['palabras', 'enfasis', 'tramos', 'duracion', 'video', 'audio'].includes(k)) p[k] = caminar(p[k], k);
  // íconos y sonidos de un momento que se cortó: si está a menos de 0,5 s de un trozo, se pega al corte; si no, se va
  const vivo = (s: number) => src2tl(tr, s).dentro || tr.some((x) => Math.abs(x.a - s) < 0.5 || Math.abs(x.b - s) < 0.5);
  p.iconos = (pf.iconos || []).filter((ic: any) => vivo(ic.t)).map((ic: any) => ({...ic, t: conv(ic.t, false)}));
  p.sfx = (pf.sfx || []).filter((s: any) => vivo(s.t)).map((s: any) => ({...s, t: conv(s.t, false)}));
  // elementos con desde/hasta que quedaron sin duración: se quitan
  for (const k of ['listas', 'comparaciones', 'tarjetasGrandes', 'tarjetasSeccion', 'escenas']) if (Array.isArray(p[k])) p[k] = p[k].filter((e: any) => e.hasta - e.desde > 0.05);
  if (p.gancho?.pantallas) {
    p.gancho.pantallas = p.gancho.pantallas
      .map((pa: any) => ({...pa, lineas: pa.lineas.filter((l: any) => l.palabras.length)}))
      .filter((pa: any) => pa.hasta - pa.desde > 0.05 && pa.lineas.length);
  }
  p.tramos = tr.map((x) => ({inicio: x.ini, dur: x.dur, zoom: x.zoom}));
  p.duracion = T; p.video = video; p.audio = audio;
  return p;
}

// Zoom alternado en cada corte (regla de estilo: no repetir el mismo encuadre dos cortes seguidos)
export function alternarZoom(segs: Seg[], valores: number[]): Seg[] {
  const v = valores.length >= 2 ? valores : [1.0, 1.18];
  return segs.map((s, k) => ({...s, zoom: v[k % v.length]}));
}
