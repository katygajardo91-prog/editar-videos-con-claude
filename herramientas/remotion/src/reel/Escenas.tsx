// Escenas animadas reutilizables (las usa Reel.tsx a partir de `plan.escenas`).
// - zona 'completa': tapan todo el cuadro (partes con voz en off, o cuando el pedido dice que una parte va sin cámara).
// - zona 'arriba': ocupan la mitad de arriba en el formato «mitad y mitad» (la persona queda abajo).
// Tipos: texto grande, niveles o pirámide que se encienden, diagrama, perfil de una app, mensajes, botón e íconos.
// Encima de cualquier escena: cursor y toques simulados, y acercamientos.
// Las interfaces son GENÉRICAS: sin logos ni marcas reales. Sus datos de ejemplo (nombre, usuario, contadores) son
// inventados y decorativos; lo que transmite el mensaje (pasos, cifras, nombres) sale solo de lo que dijo la persona.
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Escena, Estilo} from './tipos';
import {TIPOS_TUTORIAL} from './EscenasTutorial';

const W = 1080, H = 1920;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const SF = 'ReelSans, sans-serif';
const DISPLAY = 'ReelDisplay, ReelSans, sans-serif';
const PILL = 'ReelPill, ReelSans, sans-serif';

// acento = color vivo de las animaciones; acento2 = su pareja para degradados (ver `vivos`)
export type Tema = {acento: string; acento2: string; texto: string; est: Estilo};
export const TemaCtx = React.createContext<Tema>({acento: '#FF4D6D', acento2: '#FF2E93', texto: '#FFFFFF', est: {}});

// Colores de las animaciones: llamativos y brillantes. Parte del acento de la persona (mismo tono) y le sube la
// saturación y la luz; el segundo color gira el tono un poco para un degradado con brillo. Si la ficha define
// `estilo.animaciones.colores`, se usan esos tal cual.
const hsl = (hex: string) => {
  const m = hex.replace('#', '');
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(m.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
  if (d === 0) return [0, 0, l];
  const s = d / (1 - Math.abs(2 * l - 1));
  const h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(h * 60 + 360) % 360, s, l];
};
const hex = (h: number, s: number, l: number) => {
  const f = (n: number) => {
    const k = (n + h / 30) % 12, a = s * Math.min(l, 1 - l);
    return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0');
  };
  return `#${f(0)}${f(8)}${f(4)}`;
};
export const vivos = (acento: string, est: Estilo): [string, string] => {
  const c = est.animaciones?.colores;
  if (c?.length) return [c[0], c[1] ?? c[0]];
  const [h, s] = hsl(/^#[0-9a-fA-F]{6}$/.test(acento) ? acento : '#FF4D6D');
  if (s < 0.12) return ['#FF4D6D', '#FF2E93'];                  // acento gris: un rosado vivo neutro
  return [hex(h, Math.max(s, 0.88), 0.6), hex((h + 340) % 360, Math.max(s, 0.9), 0.58)];
};

// Fondo oscuro en degradado (el mismo que usa herramientas/recortar_persona.py detrás de la persona)
export const fondoOscuro = (est: Estilo, acento: string) => {
  const [a, b] = est.mitad?.fondo ?? ['#1C1B23', '#08080B'];
  return `radial-gradient(90% 45% at 50% 30%, ${acento}22 0%, transparent 70%), linear-gradient(180deg, ${a} 0%, ${b} 100%)`;
};

// Zona de cada escena en el cuadro (px). 'completa' deja el contenido arriba del 62 % para no chocar con los subtítulos.
export const zonaDe = (e: Escena, est: Estilo) => {
  const div = est.mitad?.division ?? 0.5;
  if ((e.zona ?? 'completa') === 'arriba') {
    // de 70 px (bajo la barra de la app) hasta justo encima de la píldora de subtítulos, para no taparla
    const top = 70;
    const fin = Math.min(H * div, H * (est.subtitulos?.alto ?? 0.5) - 64);
    return {top, alto: Math.round(fin - top)};
  }
  return {top: Math.round(H * 0.07), alto: Math.round(H * 0.55)};
};

const useT = (desde: number) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return {frame, fps, t: desde + frame / fps};
};

// aparece con resorte a partir del segundo `t` (absoluto)
const resorte = (tAbs: number, t: number, fps: number, cfg = {damping: 14, stiffness: 170}) =>
  t < tAbs - 1 / fps ? 0 : spring({frame: (t - tAbs) * fps, fps, config: cfg});

// Tarjetas de interfaz (perfil, mensajes): tamaño fijo de diseño, se achican para caber en la zona.
const TARJETA = {ancho: 820, alto: 880};
const escalaTarjeta = (alto: number) => Math.min(1, (alto - 70) / TARJETA.alto);

// Puntos con nombre para el cursor (fracción de la zona): así el cursor llega justo al botón sin calcular a mano.
export const ancla = (e: Escena, nombre: string, alto: number): [number, number] | null => {
  const esc = escalaTarjeta(alto);
  const x0 = (W - TARJETA.ancho * esc) / 2, y0 = (alto - TARJETA.alto * esc) / 2;
  const enTarjeta = (x: number, y: number): [number, number] => [(x0 + x * esc) / W, (y0 + y * esc) / alto];
  if (nombre === 'centro') return [0.5, 0.5];
  if (e.tipo === 'perfil' && nombre === 'boton') return enTarjeta(TARJETA.ancho - 44 - 125, 150 - 78 + 156 - 10 - 41);
  if (e.tipo === 'mensajes' && nombre === 'boton') return enTarjeta(TARJETA.ancho / 2, TARJETA.alto - 30 - 40);
  if (e.tipo === 'boton' && nombre === 'boton') return [0.5, 0.5 - (e.boton?.sub ? 0.06 : 0)];
  return null;
};

// ---------------------------------------------------------------- texto grande
const TextoGrande: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, texto} = React.useContext(TemaCtx);
  const lineas = e.lineas ?? [];
  const tamBase = Math.min(210, (alto * 0.8) / Math.max(1, lineas.length) / 1.0);
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: 6}}>
      {lineas.map((l, n) => {
        const s = resorte(l.t, t, fps, {damping: 12, stiffness: 190});
        if (s <= 0) return <div key={n} style={{height: 0}} />;
        const tam = Math.min(tamBase, 1000 / (0.47 * Math.max(4, l.texto.length)));
        return (
          <div key={n} style={{fontFamily: DISPLAY, fontSize: tam, lineHeight: 1.02, color: l.acento ? acento : texto,
            textTransform: 'uppercase', letterSpacing: '0.005em', whiteSpace: 'nowrap',
            transform: `translateY(${(1 - s) * 60}px) scale(${0.85 + 0.15 * s})`, opacity: Math.min(1, s * 1.6),
            filter: `blur(${(1 - Math.min(1, s)) * 10}px)`, textShadow: '0 10px 40px rgba(0,0,0,0.45)'}}>{l.texto}</div>
        );
      })}
    </div>
  );
};

// ---------------------------------------------------------------- niveles / pirámide
const Niveles: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2, texto} = React.useContext(TemaCtx);
  const nv = e.niveles ?? [];
  const n = Math.max(1, nv.length);
  const piramide = (e.forma ?? 'piramide') === 'piramide';
  const hFila = Math.min(150, (alto * 0.78) / n - 14);
  return (
    <div style={{display: 'flex', flexDirection: 'column-reverse', alignItems: 'center', justifyContent: 'center', height: '100%', gap: 14}}>
      {nv.map((l, k) => {
        const s = resorte(l.t, t, fps, {damping: 13, stiffness: 160});
        const on = interpolate(t, [l.t, l.t + 0.25], [0, 1], clamp);
        const ancho = piramide ? 380 + (840 - 380) * ((n - 1 - k) / Math.max(1, n - 1)) : 820;
        const brillo = interpolate(t, [l.t, l.t + 0.15, l.t + 0.6], [0, 1, 0.35], clamp);
        return (
          <div key={k} style={{width: ancho, height: hFila, borderRadius: piramide ? 22 : 28, position: 'relative',
            display: 'flex', alignItems: 'center', justifyContent: piramide ? 'center' : 'flex-start', gap: 22,
            padding: piramide ? '0 24px' : '0 34px',
            background: on > 0
              ? `linear-gradient(180deg, rgba(255,255,255,0.28) 0%, rgba(255,255,255,0) 48%), linear-gradient(100deg, ${acento2}, ${acento})`
              : 'rgba(255,255,255,0.06)',
            border: `2px solid ${on > 0 ? 'rgba(255,255,255,0.45)' : acento + '55'}`,
            boxShadow: on > 0 ? `0 0 ${36 + 70 * brillo}px ${acento}${Math.round(90 + 110 * brillo).toString(16).padStart(2, '0')}, inset 0 2px 0 rgba(255,255,255,0.35)` : 'none',
            transform: `scale(${0.96 + 0.04 * Math.min(1, s) + 0.03 * brillo})`, opacity: 0.6 + 0.4 * on}}>
            {!piramide && (
              <div style={{width: hFila * 0.62, height: hFila * 0.62, borderRadius: '50%', flex: 'none',
                background: on > 0 ? 'rgba(255,255,255,0.26)' : 'rgba(255,255,255,0.08)', display: 'flex', alignItems: 'center',
                justifyContent: 'center', fontFamily: PILL, fontWeight: 800, fontSize: hFila * 0.32, color: texto}}>{k + 1}</div>
            )}
            <div style={{fontFamily: PILL, fontWeight: 800, fontSize: Math.min(hFila * 0.36, 1.7 * ancho / Math.max(8, l.texto.length)),
              textTransform: 'uppercase', letterSpacing: '0.02em', color: '#FFFFFF', whiteSpace: 'nowrap',
              textShadow: '0 2px 10px rgba(0,0,0,0.25)',
              opacity: on, transform: `translateX(${(1 - on) * -20}px)`}}>{l.texto}</div>
          </div>
        );
      })}
    </div>
  );
};

// ---------------------------------------------------------------- diagrama (pasos con flechas)
const Ficha: React.FC<{imagen?: string; tam: number}> = ({imagen, tam}) => (
  <div style={{width: tam, height: tam, borderRadius: tam * 0.26, background: '#fff', flex: 'none', display: 'flex',
    alignItems: 'center', justifyContent: 'center', boxShadow: '0 12px 30px rgba(0,0,0,0.35)'}}>
    {imagen && <Img src={staticFile(imagen)} style={{width: '62%', height: '62%', objectFit: 'contain'}} />}
  </div>
);

const Diagrama: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2, texto} = React.useContext(TemaCtx);
  const nodos = e.nodos ?? [];
  const n = nodos.length;
  const fila = n <= 3;
  const hNodo = fila ? 0 : Math.min(150, (alto * 0.82 - (n - 1) * 56) / n);
  const flecha = (k: number) => {
    const a = nodos[k].t, b = nodos[k + 1].t;
    const p = interpolate(t, [Math.max(a, b - 0.4), b], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
    return fila ? (
      <svg width={70} height={40} style={{flex: 'none'}}>{p > 0 && <line x1={4} y1={20} x2={4 + 52 * p} y2={20} stroke={acento} strokeWidth={6} strokeLinecap="round" />}
        {p > 0.9 && <path d="M48 8 L64 20 L48 32" fill="none" stroke={acento} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />}</svg>
    ) : (
      <svg width={40} height={56} style={{flex: 'none'}}>{p > 0 && <line x1={20} y1={4} x2={20} y2={4 + 34 * p} stroke={acento} strokeWidth={6} strokeLinecap="round" />}
        {p > 0.9 && <path d="M8 32 L20 48 L32 32" fill="none" stroke={acento} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />}</svg>
    );
  };
  return (
    <div style={{display: 'flex', flexDirection: fila ? 'row' : 'column', alignItems: 'center', justifyContent: 'center', height: '100%', padding: '0 40px'}}>
      {nodos.map((nd, k) => {
        const s = resorte(nd.t, t, fps);
        const activo = k === nodos.filter((x) => t >= x.t).length - 1;
        return (
          <React.Fragment key={k}>
            {k > 0 && flecha(k - 1)}
            <div style={{display: 'flex', flexDirection: fila ? 'column' : 'row', alignItems: 'center', gap: fila ? 18 : 26,
              width: fila ? 270 : 860, height: fila ? undefined : hNodo, padding: fila ? '28px 14px' : '0 30px',
              borderRadius: 30, background: activo ? `linear-gradient(140deg, ${acento2}, ${acento})` : 'rgba(255,255,255,0.08)',
              border: `2px solid ${activo ? 'rgba(255,255,255,0.45)' : acento + '66'}`,
              boxShadow: activo ? `0 14px 50px ${acento}88` : 'none',
              opacity: Math.min(1, s * 1.5), transform: `scale(${0.8 + 0.2 * Math.min(1, s)}) translateY(${(1 - Math.min(1, s)) * 20}px)`}}>
              {nd.icono && <Ficha imagen={nd.icono} tam={fila ? 120 : hNodo * 0.66} />}
              <div style={{fontFamily: SF, fontWeight: 700, fontSize: fila ? 40 : Math.min(52, hNodo * 0.36), color: texto,
                textAlign: fila ? 'center' : 'left', lineHeight: 1.1, letterSpacing: '-0.01em'}}>{nd.texto}</div>
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
};

// ---------------------------------------------------------------- perfil de una app (genérico)
const Perfil: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2} = React.useContext(TemaCtx);
  const p = e.perfil ?? {nombre: 'Tu marca', usuario: '@tu_cuenta'};
  const s = resorte(e.desde, t, fps, {damping: 15, stiffness: 150});
  const pres = p.tBoton !== undefined ? interpolate(t, [p.tBoton, p.tBoton + 0.08, p.tBoton + 0.22], [1, 0.9, 1], clamp) : 1;
  const hecho = p.tBoton !== undefined && t >= p.tBoton + 0.08;
  const esc = escalaTarjeta(alto);
  const ini = p.iniciales ?? p.nombre.split(/\s+/).map((x) => x[0]).join('').slice(0, 2).toUpperCase();
  return (
    <div style={{height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{width: TARJETA.ancho, height: TARJETA.alto, flex: 'none', borderRadius: 48, background: '#FFFFFF', overflow: 'hidden',
        boxShadow: '0 30px 80px rgba(0,0,0,0.5)', fontFamily: SF,
        transform: `scale(${esc * (0.9 + 0.1 * s)}) translateY(${(1 - s) * 80}px)`, opacity: Math.min(1, s * 1.5)}}>
        <div style={{height: 150, background: `linear-gradient(120deg, ${acento2}, ${acento})`}} />
        <div style={{padding: '0 44px 40px', marginTop: -78}}>
          <div style={{display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between'}}>
            <div style={{width: 156, height: 156, borderRadius: '50%', border: '7px solid #fff', background: '#2A2A33', overflow: 'hidden',
              display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontWeight: 800, fontSize: 58}}>
              {p.foto ? <Img src={staticFile(p.foto)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : ini}
            </div>
            {p.boton && (
              <div style={{width: 250, height: 82, borderRadius: 999, fontWeight: 700, fontSize: 34, transform: `scale(${pres})`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: hecho ? '#EDEDF0' : `linear-gradient(100deg, ${acento2}, ${acento})`, color: hecho ? '#222' : '#FFFFFF',
                boxShadow: hecho ? 'none' : `0 10px 28px ${acento}77`, marginBottom: 10}}>{hecho ? (p.botonHecho ?? '✓') : p.boton}</div>
            )}
          </div>
          <div style={{fontWeight: 800, fontSize: 48, color: '#16161B', marginTop: 18, letterSpacing: '-0.02em'}}>{p.nombre}</div>
          <div style={{fontWeight: 500, fontSize: 32, color: '#80808C', marginTop: 2}}>{p.usuario}</div>
          {p.bio && <div style={{fontWeight: 500, fontSize: 31, color: '#33333B', marginTop: 16, lineHeight: 1.3}}>{p.bio}</div>}
          {p.stats && (
            <div style={{display: 'flex', marginTop: 30, borderTop: '2px solid #EFEFF2', paddingTop: 26}}>
              {p.stats.map((st, k) => {
                const ss = resorte(st.t ?? e.desde + 0.25 + k * 0.12, t, fps);
                return (
                  <div key={k} style={{flex: 1, textAlign: 'center', opacity: Math.min(1, ss * 1.5), transform: `translateY(${(1 - Math.min(1, ss)) * 16}px)`}}>
                    <div style={{fontWeight: 800, fontSize: 46, color: '#16161B', letterSpacing: '-0.02em'}}>{st.valor}</div>
                    <div style={{fontWeight: 500, fontSize: 27, color: '#80808C'}}>{st.etiqueta}</div>
                  </div>
                );
              })}
            </div>
          )}
          <div style={{display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 10, marginTop: 30}}>
            {[0, 1, 2].map((k) => (
              <div key={k} style={{aspectRatio: '1', borderRadius: 16,
                background: `linear-gradient(${135 + k * 30}deg, ${[acento2, '#FFD36E', acento][k]}, ${[acento, acento2, '#7C5CFF'][k]})`}} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- mensajes (chat genérico)
const Puntos: React.FC<{t: number}> = ({t}) => (
  <div style={{display: 'flex', gap: 10, padding: '24px 30px', background: '#EDEDF1', borderRadius: 34, alignSelf: 'flex-start'}}>
    {[0, 1, 2].map((k) => <div key={k} style={{width: 16, height: 16, borderRadius: 8, background: '#8E8E98',
      opacity: 0.35 + 0.65 * Math.max(0, Math.sin(t * 9 - k * 0.9))}} />)}
  </div>
);

const Mensajes: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2} = React.useContext(TemaCtx);
  const chat = e.chat ?? {titulo: 'Chat', mensajes: []};
  const s = resorte(e.desde, t, fps, {damping: 15, stiffness: 150});
  const visibles = chat.mensajes.filter((m) => t >= m.t);
  const escribiendo = chat.mensajes.find((m) => m.de === 'otro' && t >= m.t - 0.7 && t < m.t);
  const ultimos = visibles.slice(-4);
  const esc = escalaTarjeta(alto);
  return (
    <div style={{height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{width: TARJETA.ancho, height: TARJETA.alto, flex: 'none', borderRadius: 48, background: '#FFFFFF', overflow: 'hidden', fontFamily: SF,
        boxShadow: '0 30px 80px rgba(0,0,0,0.5)', display: 'flex', flexDirection: 'column',
        transform: `scale(${esc * (0.9 + 0.1 * s)}) translateY(${(1 - s) * 80}px)`, opacity: Math.min(1, s * 1.5)}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22, padding: '30px 36px', borderBottom: '2px solid #F0F0F3'}}>
          <div style={{width: 76, height: 76, borderRadius: '50%', background: `linear-gradient(135deg, ${acento2}, ${acento})`}} />
          <div>
            <div style={{fontWeight: 800, fontSize: 36, color: '#16161B'}}>{chat.titulo}</div>
            <div style={{fontWeight: 500, fontSize: 26, color: escribiendo ? acento : '#8E8E98'}}>{escribiendo ? 'escribiendo…' : 'en línea'}</div>
          </div>
        </div>
        <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', gap: 18, padding: '26px 30px'}}>
          {ultimos.map((m, k) => {
            const ms = resorte(m.t, t, fps, {damping: 14, stiffness: 200});
            const yo = m.de === 'yo';
            return (
              <div key={chat.mensajes.indexOf(m)} style={{alignSelf: yo ? 'flex-end' : 'flex-start', maxWidth: '78%',
                padding: '22px 30px', borderRadius: 34, fontSize: 36, lineHeight: 1.25, fontWeight: 500,
                borderBottomRightRadius: yo ? 10 : 34, borderBottomLeftRadius: yo ? 34 : 10,
                background: yo ? `linear-gradient(120deg, ${acento2}, ${acento})` : '#EDEDF1', color: yo ? '#FFFFFF' : '#16161B',
                transform: `translateY(${(1 - Math.min(1, ms)) * 40}px) scale(${0.9 + 0.1 * Math.min(1, ms)})`,
                transformOrigin: yo ? '100% 100%' : '0% 100%', opacity: Math.min(1, ms * 1.6)}}>{m.texto}</div>
            );
          })}
          {escribiendo && <Puntos t={t} />}
        </div>
        <div style={{margin: '0 30px 30px', padding: '22px 30px', borderRadius: 999, background: '#F4F4F6', fontSize: 30, color: '#A0A0AA'}}>Escribe un mensaje…</div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- botón grande
const Boton: React.FC<{e: Escena; alto: number}> = ({e}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2} = React.useContext(TemaCtx);
  const b = e.boton ?? {texto: '', t: e.desde};
  const s = resorte(e.desde, t, fps, {damping: 12, stiffness: 170});
  const pres = interpolate(t, [b.t, b.t + 0.08, b.t + 0.25], [1, 0.88, 1.04], clamp);
  const onda = interpolate(t, [b.t, b.t + 0.6], [0, 1], clamp);
  return (
    <div style={{height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 34}}>
      <div style={{position: 'relative', transform: `scale(${(0.7 + 0.3 * s) * pres})`, opacity: Math.min(1, s * 1.5)}}>
        {t >= b.t && <div style={{position: 'absolute', inset: -10 - 70 * onda, borderRadius: 999, border: `6px solid ${acento}`, opacity: 1 - onda}} />}
        <div style={{padding: '44px 90px', borderRadius: 999, color: '#FFFFFF', fontFamily: PILL, fontWeight: 800,
          background: `linear-gradient(180deg, rgba(255,255,255,0.3) 0%, rgba(255,255,255,0) 50%), linear-gradient(100deg, ${acento2}, ${acento})`,
          border: '2px solid rgba(255,255,255,0.45)', textShadow: '0 2px 10px rgba(0,0,0,0.25)',
          fontSize: 68, textTransform: 'uppercase', letterSpacing: '0.02em', boxShadow: `0 20px 70px ${acento}AA`, whiteSpace: 'nowrap'}}>{b.texto}</div>
      </div>
      {b.sub && <div style={{fontFamily: SF, fontWeight: 600, fontSize: 40, color: 'rgba(255,255,255,0.75)', opacity: Math.min(1, s)}}>{b.sub}</div>}
    </div>
  );
};

// ---------------------------------------------------------------- íconos (fichas con nombre)
const Iconos: React.FC<{e: Escena; alto: number}> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {texto} = React.useContext(TemaCtx);
  const ics = e.iconos ?? [];
  const tam = ics.length <= 2 ? 260 : ics.length <= 4 ? 200 : 160;
  return (
    <div style={{height: '100%', display: 'flex', flexWrap: 'wrap', alignItems: 'center', alignContent: 'center',
      justifyContent: 'center', gap: '50px 60px', padding: '0 60px'}}>
      {ics.map((ic, k) => {
        const s = resorte(ic.t, t, fps, {damping: 9, stiffness: 200});
        return (
          <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 20,
            transform: `scale(${Math.min(1.2, s)}) rotate(${(1 - Math.min(1, s)) * (k % 2 ? 12 : -12)}deg)`, opacity: Math.min(1, s * 2)}}>
            <Ficha imagen={ic.imagen} tam={Math.min(tam, alto * 0.4)} />
            {ic.texto && <div style={{fontFamily: SF, fontWeight: 700, fontSize: 40, color: texto}}>{ic.texto}</div>}
          </div>
        );
      })}
    </div>
  );
};

// ---------------------------------------------------------------- cursor y toques simulados
// Puntos {t, x, y, toque} en fracción de la zona. El cursor viaja al punto siguiente en los 0,5 s antes de su `t`.
export const Cursor: React.FC<{e: Escena; ancho: number; alto: number}> = ({e, ancho, alto}) => {
  const {t} = useT(e.desde);
  const ps = (e.cursor ?? []).map((p) => {
    const a = p.objetivo ? ancla(e, p.objetivo, alto - (e.titulo ? 90 : 0)) : null;
    return a ? {...p, x: a[0], y: (a[1] * (alto - (e.titulo ? 90 : 0)) + (e.titulo ? 90 : 0)) / alto} : p;
  });
  if (!ps.length || t < ps[0].t - 0.3) return null;
  let x = ps[0].x, y = ps[0].y;
  for (let k = 1; k < ps.length; k++) {
    const a = ps[k - 1], b = ps[k];
    if (t >= b.t) { x = b.x; y = b.y; continue; }
    const p = interpolate(t, [Math.max(a.t, b.t - 0.5), b.t], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
    x = a.x + (b.x - a.x) * p; y = a.y + (b.y - a.y) * p; break;
  }
  const aparecer = interpolate(t, [ps[0].t - 0.3, ps[0].t], [0, 1], clamp);
  const toque = ps.filter((p) => p.toque && t >= p.t && t < p.t + 0.6).pop();
  const apretar = toque ? interpolate(t, [toque.t, toque.t + 0.07, toque.t + 0.2], [1, 0.8, 1], clamp) : 1;
  const onda = toque ? interpolate(t, [toque.t, toque.t + 0.6], [0, 1], clamp) : 0;
  const px = x * ancho, py = y * alto;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: ancho, height: alto, pointerEvents: 'none'}}>
      {toque && <div style={{position: 'absolute', left: toque.x * ancho - 90 * onda, top: toque.y * alto - 90 * onda,
        width: 180 * onda, height: 180 * onda, borderRadius: '50%', background: 'rgba(255,255,255,0.35)',
        border: '4px solid rgba(255,255,255,0.9)', opacity: 1 - onda}} />}
      <svg width={84} height={84} viewBox="0 0 24 24" style={{position: 'absolute', left: px - 10, top: py - 6, opacity: aparecer,
        transform: `scale(${apretar})`, transformOrigin: '12% 8%', filter: 'drop-shadow(0 6px 10px rgba(0,0,0,0.45))'}}>
        <path d="M4 2.5 L4 19.5 L8.6 15.3 L11.6 22 L14.6 20.7 L11.7 14.1 L18 14.1 Z" fill="#fff" stroke="#111" strokeWidth={1.3} strokeLinejoin="round" />
      </svg>
    </div>
  );
};

// ---------------------------------------------------------------- escena completa
const TIPOS: Record<string, React.FC<{e: Escena; alto: number}>> = {
  texto: TextoGrande, niveles: Niveles, diagrama: Diagrama, perfil: Perfil, mensajes: Mensajes, boton: Boton, iconos: Iconos,
  ...TIPOS_TUTORIAL, // estilo tutorial: EscenasTutorial.tsx
};

export const EscenaVista: React.FC<{e: Escena}> = ({e}) => {
  const {fps, t, frame} = useT(e.desde);
  const tema = React.useContext(TemaCtx);
  const z = zonaDe(e, tema.est);
  const completa = (e.zona ?? 'completa') === 'completa';
  const dur = e.hasta - e.desde;
  const Cuerpo = TIPOS[e.tipo] ?? TextoGrande;
  const entrada = e.entrada ?? 'subir';
  const sIn = entrada === 'corte' || entrada === 'glitch' ? 1 : spring({frame, fps, config: {damping: 16, stiffness: 160}});
  const salida = interpolate(frame, [dur * fps - 5, dur * fps], [1, 0], clamp);
  // acercamientos: llega a `escala` en 0,4 s alrededor de (x, y) y vuelve a 1 en `hasta` (si se da)
  let esc = 1, ox = 0.5, oy = 0.5;
  for (const a of e.acercamientos ?? []) {
    const ida = interpolate(t, [a.t, a.t + 0.4], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
    const vuelta = a.hasta !== undefined ? interpolate(t, [a.hasta, a.hasta + 0.35], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)}) : 0;
    const k = ida * (1 - vuelta);
    if (k > 0) { esc = 1 + (a.escala - 1) * k; ox = a.x; oy = a.y; }
  }
  const opac = (entrada === 'fundido' ? Math.min(1, frame / 6) : Math.min(1, sIn * 1.4)) * (completa ? 1 : salida);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {completa && <AbsoluteFill style={{background: e.fondo ?? fondoOscuro(tema.est, tema.acento), opacity: salida}} />}
      <div style={{position: 'absolute', left: 0, top: z.top, width: W, height: z.alto, overflow: 'hidden', opacity: opac * (completa ? salida : 1)}}>
        <div style={{position: 'absolute', inset: 0, transform: `scale(${esc}) translateY(${entrada === 'subir' ? (1 - sIn) * 50 : 0}px)`,
          transformOrigin: `${ox * 100}% ${oy * 100}%`}}>
          {e.titulo && t >= e.titulo.t && (
            <div style={{position: 'absolute', top: 36, left: 0, right: 0, textAlign: 'center', fontFamily: PILL, fontWeight: 800,
              fontSize: 40, letterSpacing: '0.14em', textTransform: 'uppercase', color: tema.acento,
              opacity: Math.min(1, (t - e.titulo.t) * 5)}}>{e.titulo.texto}</div>
          )}
          <div style={{position: 'absolute', left: 0, right: 0, top: e.titulo ? 90 : 0, bottom: 0}}>
            <Cuerpo e={e} alto={z.alto - (e.titulo ? 90 : 0)} />
          </div>
          <Cursor e={e} ancho={W} alto={z.alto} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- transición glitch
// Filtro SVG: bandas horizontales desplazadas + separación de colores (rojo / cian). `k` 0..1 = intensidad.
export const FiltroGlitch: React.FC<{id: string; k: number; semilla: number}> = ({id, k, semilla}) => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id={id} x="-5%" y="0%" width="110%" height="100%" colorInterpolationFilters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.0001 0.022" numOctaves={1} seed={semilla} result="ruido" />
      <feComponentTransfer in="ruido" result="bandas">
        <feFuncR type="discrete" tableValues="0.5 0.5 0.2 0.5 0.8 0.5 0.5 0.35 0.5 1 0.5" />
        <feFuncG type="discrete" tableValues="0.5" />
      </feComponentTransfer>
      <feDisplacementMap in="SourceGraphic" in2="bandas" scale={160 * k} xChannelSelector="R" yChannelSelector="G" result="d" />
      <feColorMatrix in="d" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r" />
      <feOffset in="r" dx={22 * k} result="r2" />
      <feColorMatrix in="d" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 1 0" result="gb" />
      <feOffset in="gb" dx={-22 * k} result="gb2" />
      <feBlend in="r2" in2="gb2" mode="screen" />
    </filter>
  </svg>
);

// intensidad del glitch en el segundo t: 6 cuadros por glitch, con dos golpes
export const intensidadGlitch = (t: number, glitches: number[], fps: number) => {
  let k = 0;
  for (const g of glitches) {
    const f = (t - g) * fps;
    if (f >= -1 && f < 7) k = Math.max(k, [0.6, 1, 0.45, 0.9, 0.3, 0.15, 0.05, 0][Math.max(0, Math.floor(f))] ?? 0);
  }
  return k;
};
