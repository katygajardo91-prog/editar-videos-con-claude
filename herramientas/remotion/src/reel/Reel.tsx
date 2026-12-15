// Video vertical. Todo el contenido viene de `plan` (tiempos en segundos) y el look de `plan.estilo` (opcional).
// Los valores por defecto son neutros; el estilo de cada persona se guarda en las fichas de .claude/skills/editar-video/fichas/. Escenas animadas: Escenas.tsx.
import React from 'react';
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig, Easing,
} from 'remotion';
import {Plan, Palabra, DatoT, Estilo} from './tipos';
import {EscenaVista, FiltroGlitch, TemaCtx, intensidadGlitch, vivos} from './Escenas';

const W = 1080, H = 1920;
const SF = 'ReelSans, sans-serif';
const SERIF = 'ReelSerif, serif';
const SCRIPT = 'ReelScript, monospace'; // si falla se nota (monospace)
const PILL = 'ReelPill, ReelSans, sans-serif';
// Acento por video: el color que sobresale en la toma (ropa, objeto). plan.acento lo fija; si falta, amarillo suave.
let ACENTO = '#F2C14E';
let TEXTO = '#FFFFFF';
let EST: Estilo = {};
const CREMA = '#F3EDE4';
const SOMBRA = '0 2px 12px rgba(0,0,0,0.45)';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const enRango = (t: number, rs: [number, number][]) => rs.some(([a, b]) => t >= a && t < b);

// Carga las fuentes (nombres propios, sin choque con fuentes del sistema) antes de renderizar.
// Si alguna falla, el render se cae en vez de usar una fuente de respaldo sin avisar.
// Por defecto: Inter, Instrument Serif y Caveat Brush (licencia SIL OFL; las descarga herramientas/instalar.py).
// Con escenas, formato mitad o subtítulos en píldora se cargan además Anton (textos grandes) y Montserrat (píldoras).
const fuentesDe = (e: Estilo, extra: boolean): [string, string, FontFaceDescriptors][] => [
  ['ReelSans', 'fonts/' + (e.fuentes?.texto ?? 'Inter.ttf'), {weight: '100 900'}],
  ['ReelSerif', 'fonts/' + (e.fuentes?.titulos ?? 'InstrumentSerif-Regular.ttf'), {style: 'normal'}],
  ['ReelSerif', 'fonts/' + (e.fuentes?.titulosCursiva ?? 'InstrumentSerif-Italic.ttf'), {style: 'italic'}],
  ['ReelScript', 'fonts/' + (e.fuentes?.manuscrita ?? 'CaveatBrush-Regular.ttf'), {}],
  ...(extra ? [
    ['ReelDisplay', 'fonts/' + (e.fuentes?.display ?? 'Anton-Regular.ttf'), {}],
    ['ReelPill', 'fonts/' + (e.fuentes?.pildora ?? 'Montserrat.ttf'), {weight: '100 900'}],
  ] as [string, string, FontFaceDescriptors][] : []),
];

export const Fuentes: React.FC<{estilo?: Estilo; extra?: boolean}> = ({estilo, extra}) => {
  const [h] = React.useState(() => delayRender('fuentes'));
  React.useEffect(() => {
    Promise.all(fuentesDe(estilo ?? {}, !!extra).map(([fam, url, d]) => new FontFace(fam, `url(${staticFile(url)})`, d).load()
      .then((ff) => { document.fonts.add(ff); })
      .catch((e) => { throw new Error(`No cargó la fuente ${url}: ${e}`); })))
      .then(() => continueRender(h));
  }, [h]);
  return null;
};

// ---------- Video base con zooms ----------
const Base: React.FC<{plan: Plan}> = ({plan}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const k = Math.max(0, plan.tramos.findIndex((tr) => t >= tr.inicio && t < tr.inicio + tr.dur));
  const tr = plan.tramos[k] ?? plan.tramos[plan.tramos.length - 1];
  const prog = Math.min(1, Math.max(0, (t - tr.inicio) / tr.dur));
  let escala = tr.zoom * (1 + 0.03 * prog); // zoom lento continuo
  // punch-in en palabras de énfasis: llega a 1.30 total en 4 fotogramas, dura hasta el fin del tramo
  for (const p of plan.punches) {
    if (t >= p && t < tr.inicio + tr.dur && p >= tr.inicio) {
      const s = interpolate((t - p) * fps, [0, 4], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
      escala = Math.max(escala, escala + (1.3 - escala) * s);
    }
  }
  // desenfoque de salida antes de tarjetas
  let blur = 0;
  for (const b of plan.blurSalida) {
    blur = Math.max(blur, interpolate((t - b) * fps, [-4, 0], [0, 20], clamp) * (t < b + 0.05 ? 1 : 0));
  }
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
      <OffthreadVideo
        muted
        src={staticFile(plan.video)}
        style={{width: W, height: H, transform: `scale(${escala})`, transformOrigin: `50% ${Math.round((EST.zoomOrigen ?? 0.3) * 100)}%`,
          filter: blur > 0.1 ? `blur(${blur}px)` : undefined}}
      />
    </AbsoluteFill>
  );
};

// ---------- Subtítulos ----------
type Bloque = {ini: number; fin: number; normal: Palabra[]; enfasis?: Palabra};

const limpiar = (s: string) => s.replace(/[.,;:]+$/g, '').replace(/,/g, '');

export const armarBloques = (plan: Plan): Bloque[] => {
  const ws = plan.palabras.filter((w) => !enRango(w.i + 0.01, plan.ocultarSubs));
  const bloques: Bloque[] = [];
  let cur: Palabra[] = [];
  const cerrar = (enf?: Palabra) => {
    if (!cur.length && !enf) return;
    const todas = enf ? [...cur, enf] : cur;
    bloques.push({ini: todas[0].i, fin: todas[todas.length - 1].f, normal: cur, enfasis: enf});
    cur = [];
  };
  ws.forEach((w, n) => {
    const idx = plan.palabras.indexOf(w);
    const prev = ws[n - 1];
    if (prev && (w.i - prev.f > 0.35 || /[.?!,]$/.test(prev.p))) cerrar();
    if (plan.enfasis.includes(idx)) { cerrar(w); return; }
    const texto = [...cur, w].map((x) => x.p).join(' ');
    if (cur.length >= (EST.subtitulos?.palabras ?? 3) || texto.length > (EST.subtitulos?.caracteres ?? 16)) cerrar();
    cur.push(w);
  });
  cerrar();
  // cada bloque dura hasta que empieza el siguiente (máx. 0,5 s de cola)
  bloques.forEach((b, n) => {
    const sig = bloques[n + 1];
    b.fin = sig ? Math.min(sig.ini, b.fin + 0.5) : b.fin + 0.5;
  });
  return bloques;
};

const Subtitulos: React.FC<{plan: Plan}> = ({plan}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const bloques = React.useMemo(() => armarBloques(plan), [plan]);
  const b = bloques.find((x) => t >= x.ini && t < x.fin);
  if (!b) return null;
  const f0 = (t - b.ini) * fps;
  const sIn = interpolate(f0, [0, 3], [0.85, 1], clamp);
  const oIn = interpolate(f0, [0, 2], [0, 1], clamp);
  const textoN = b.normal.map((w) => limpiar(w.p)).join(' ');
  const enf = b.enfasis;
  const textoE = enf ? limpiar(enf.p) : '';
  const fe = enf ? (t - enf.i) * fps : -1;
  const S = EST.subtitulos ?? {};
  const tamE = Math.min(S.enfasisTam ?? 150, 900 / (0.62 * Math.max(1, textoE.length)));
  const sombra = S.sombra === false ? undefined : SOMBRA;
  const caja = S.caja ? {background: S.caja, padding: '6px 18px', borderRadius: 14} : {};
  const colorE = S.enfasisColor === 'acento' ? ACENTO : S.enfasisColor ?? TEXTO;
  const may = S.mayusculas ? 'uppercase' as const : undefined;
  if (S.pildora) {
    // píldora: texto en mayúsculas dentro de una cápsula; la palabra destacada va en su propia píldora color acento
    const pil = (fondo: string, color: string, tam: number, s: number, o: number) => ({fontFamily: PILL, fontWeight: S.peso ?? 800,
      fontSize: tam, color, background: fondo, padding: `${tam * 0.2}px ${tam * 0.5}px ${tam * 0.17}px`, borderRadius: 999,
      textTransform: S.mayusculas === false ? undefined : 'uppercase' as const, letterSpacing: '0.01em', lineHeight: 1.05,
      boxShadow: '0 10px 30px rgba(0,0,0,0.35)', transform: `scale(${s})`, opacity: o, whiteSpace: 'nowrap' as const});
    const tamP = S.tam ?? 58;
    const tamEP = Math.min(S.enfasisTam ?? tamP * 1.3, 860 / (0.72 * Math.max(1, textoE.length)));
    return (
      <div style={{position: 'absolute', left: 40, right: 40, top: H * (S.alto ?? 0.5), transform: 'translateY(-50%)',
        display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12}}>
        {textoN && <div style={pil(S.caja ?? '#FFFFFF', S.colorTexto ?? '#111111', tamP, sIn, oIn)}>{textoN}</div>}
        {enf && fe >= 0 && <div style={{...pil(`linear-gradient(100deg, ${vivos(ACENTO, EST)[1]}, ${vivos(ACENTO, EST)[0]})`, '#FFFFFF', tamEP,
          interpolate(fe, [0, 4], [1.25, 1], {...clamp, easing: Easing.out(Easing.cubic)}), interpolate(fe, [0, 2], [0, 1], clamp)),
          boxShadow: `0 10px 34px ${vivos(ACENTO, EST)[0]}99`, textShadow: '0 2px 8px rgba(0,0,0,0.2)'}}>{textoE}</div>}
      </div>
    );
  }
  return (
    <div style={{position: 'absolute', left: 90, right: 90, top: H * (S.alto ?? 0.68), transform: 'translateY(-50%)',
      display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center'}}>
      {textoN && (
        <div style={{fontFamily: SF, fontWeight: S.peso ?? 600, fontSize: S.tam ?? 64, color: TEXTO, letterSpacing: '-0.02em',
          textShadow: sombra, transform: `scale(${sIn})`, opacity: oIn, lineHeight: 1.05, textTransform: may, ...caja}}>{textoN}</div>
      )}
      {enf && fe >= 0 && (
        <div style={{fontFamily: SF, fontWeight: 800, fontSize: tamE, color: colorE, letterSpacing: '-0.03em',
          textShadow: sombra, lineHeight: 1.0, marginTop: textoN ? 4 : 0, textTransform: may, ...caja,
          transform: `scale(${interpolate(fe, [0, 4], [1.3, 1], {...clamp, easing: Easing.out(Easing.cubic)})})`,
          opacity: interpolate(fe, [0, 2], [0, 1], clamp)}}>{textoE}</div>
      )}
    </div>
  );
};

// ---------- Gancho: texto grande que se arma palabra por palabra ----------
const Gancho: React.FC<{plan: Plan}> = ({plan}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const g = plan.gancho;
  if (!g) return null;
  const pantalla = g.pantallas.find((p) => t >= p.desde && t < p.hasta);
  if (!pantalla) return null;
  return (
    <div style={{position: 'absolute', left: 80, right: 80, top: H * (EST.alturas?.gancho ?? 0.6), display: 'flex', flexDirection: 'column',
      alignItems: 'center', textAlign: 'center', gap: 0}}>
      {pantalla.lineas.map((l, n) => {
        const visibles = l.palabras.filter((w) => t >= w.i);
        if (!visibles.length) return null;
        const f0 = (t - visibles[visibles.length - 1].i) * fps;
        const pop = l.grande ? spring({frame: (t - l.palabras[0].i) * fps, fps, config: {damping: 11, stiffness: 180}}) : 1;
        return (
          <div key={n} style={{
            fontFamily: l.grande ? SCRIPT : SF, fontWeight: l.grande ? 400 : 700,
            fontSize: l.grande ? l.tam ?? 190 : 62, color: TEXTO, letterSpacing: l.grande ? 0 : '-0.02em',
            lineHeight: l.grande ? 1.0 : 1.12, textShadow: l.grande ? '0 8px 0 rgba(0,0,0,0.35), 0 4px 24px rgba(0,0,0,0.5)' : SOMBRA,
            transform: `scale(${l.grande ? 0.6 + 0.4 * pop : interpolate(f0, [0, 3], [0.92, 1], clamp)}) rotate(${l.grande ? -4 : 0}deg)`,
            marginTop: l.grande ? -10 : 0, marginBottom: l.grande ? 10 : 0,
          }}>
            {visibles.map((w) => limpiar(w.p)).join(' ')}
          </div>
        );
      })}
    </div>
  );
};

// ---------- Íconos al costado: fichas tipo sticker con la cosa real (logo, pictograma, captura) ----------
// Ficha 190 px con borde blanco, sombra e inclinación leve, al costado a la altura de los hombros (centro 44 %),
// pegada al borde (56 px). Revisar siempre en el cuadro que no toque la cara.
const Icono: React.FC<{ic: Plan['iconos'][number]}> = ({ic}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {lado, dur} = ic;
  const s = spring({frame, fps, config: {damping: 9, stiffness: 200}});
  const salida = interpolate(frame, [dur * fps - 5, dur * fps], [1, 0], clamp);
  const reposo = lado === 'izq' ? -4 : 4;
  const rot = interpolate(s, [0, 1], [lado === 'izq' ? -14 : 14, reposo]);
  const tam = ic.tam ?? 190;
  const centro = ic.centro ?? 0.44;
  return (
    <div style={{position: 'absolute', top: H * centro - tam / 2, [lado === 'izq' ? 'left' : 'right']: 56, width: tam, height: tam,
      borderRadius: tam * 0.2, background: ic.fondo ?? '#fff', border: '6px solid #fff', boxShadow: '0 10px 30px rgba(0,0,0,0.35)',
      overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: tam * 0.6,
      transform: `scale(${s * salida}) rotate(${rot}deg)`}}>
      {ic.imagen
        ? <Img src={staticFile(ic.imagen)} style={ic.cubrir
            ? {width: '100%', height: '100%', objectFit: 'cover'}
            : {width: '72%', height: '72%', objectFit: 'contain'}} />
        : <span style={{lineHeight: 1}}>{ic.emoji}</span>}
    </div>
  );
};

// ---------- Panel de vidrio ----------
const vidrio: React.CSSProperties = {
  background: 'rgba(255,255,255,0.12)', backdropFilter: 'blur(30px)', WebkitBackdropFilter: 'blur(30px)',
  border: '1px solid rgba(255,255,255,0.25)', borderRadius: 28, boxShadow: '0 20px 60px rgba(0,0,0,0.25)',
};
const etiqueta: React.CSSProperties = {
  fontFamily: SF, fontWeight: 600, fontSize: 28, letterSpacing: '0.2em', textTransform: 'uppercase',
  color: 'rgba(255,255,255,0.75)',
};

const entrada = (frame: number, fps: number, desde = 0) => {
  const s = spring({frame: frame - desde, fps, config: {damping: 14, stiffness: 160}});
  return {transform: `scale(${0.8 + 0.2 * s}) translateY(${(1 - s) * 30}px)`, opacity: Math.min(1, s * 1.4)};
};

// ---------- Dato al costado (vidrio, serif, cálculos animados) ----------
// Cada parte aparece cuando se dice; "op" (+ = ≠ → ×) se dibuja antes de la parte en color acento.
// "numero" cuenta desde 0 hasta el valor (solo cifras dichas en el video).
const fmt = (v: number, dec: number) => v.toLocaleString('es', {minimumFractionDigits: dec, maximumFractionDigits: dec});

const DatoLateral: React.FC<{d: DatoT}> = ({d}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const total = d.dur * fps;
  const salida = interpolate(frame, [total - 6, total], [0, 1], clamp);
  const sIn = spring({frame, fps, config: {damping: 15, stiffness: 170}});
  const linea = interpolate(frame, [4, 16], [0, 100], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position: 'absolute', top: H * (d.arriba ?? 0.74), [d.lado === 'izq' ? 'left' : 'right']: 56, maxWidth: 500,
      padding: '24px 30px 26px', ...vidrio, background: 'rgba(22,20,26,0.40)', borderRadius: 26,
      transform: `translateY(${(1 - sIn) * 24 - salida * 16}px) scale(${0.92 + 0.08 * sIn})`,
      opacity: Math.min(1, sIn * 1.5) * (1 - salida), filter: `blur(${(1 - sIn) * 6}px)`,
      textAlign: d.lado === 'izq' ? 'left' : 'right'}}>
      {d.logo && <Img src={staticFile(d.logo)} style={{height: d.logoAlto ?? 56, display: 'block', marginBottom: 12,
        marginLeft: d.lado === 'izq' ? 0 : 'auto', filter: 'drop-shadow(0 2px 8px rgba(0,0,0,0.35))'}} />}
      {d.etiqueta && <div style={{...etiqueta, fontSize: 22, marginBottom: 8}}>{d.etiqueta}</div>}
      {d.partes.map((p, n) => {
        const f0 = (p.t - d.t) * fps;
        if (frame < f0 - 1) return null;
        const s = spring({frame: frame - f0, fps, config: {damping: 14, stiffness: 180}});
        return (
          <div key={n} style={{display: 'flex', alignItems: 'baseline', gap: 12,
            justifyContent: d.lado === 'izq' ? 'flex-start' : 'flex-end',
            opacity: Math.min(1, s * 1.5), transform: `translateY(${(1 - s) * 14}px)`, filter: `blur(${(1 - s) * 5}px)`}}>
            {p.op && <span style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 50, color: ACENTO}}>{p.op}</span>}
            <span style={{fontFamily: SERIF, fontStyle: n === d.partes.length - 1 && d.partes.length > 1 ? 'italic' : 'normal',
              fontSize: 54, color: TEXTO, lineHeight: 1.12, letterSpacing: '-0.01em'}}>{p.texto}</span>
          </div>
        );
      })}
      {d.numero && (() => {
        const f0 = (d.numero.t - d.t) * fps;
        const k = interpolate(frame, [f0, f0 + 14], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
        return frame >= f0 ? (
          <div style={{fontFamily: SERIF, fontSize: 96, color: TEXTO, lineHeight: 1}}>
            {d.numero.prefijo}{fmt(d.numero.valor * k, d.numero.decimales ?? 0)}
            <span style={{fontSize: 40, color: 'rgba(255,255,255,0.7)'}}>{d.numero.sufijo}</span>
          </div>
        ) : null;
      })()}
      <div style={{height: 2, width: `${linea}%`, background: ACENTO, marginTop: 14, opacity: 0.8,
        marginLeft: d.lado === 'izq' ? 0 : 'auto'}} />
    </div>
  );
};
// Lista: título + ítems que aparecen sincronizados con la voz, cada uno con una ✕
const PanelLista: React.FC<{titulo: string; items: {texto: string; t: number}[]; inicio: number}> = ({titulo, items, inicio}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: H * (EST.alturas?.paneles ?? 0.62), padding: '44px 48px', ...vidrio,
      background: 'rgba(20,18,24,0.35)', ...entrada(frame, fps)}}>
      <div style={{...etiqueta, marginBottom: 6}}>a</div>
      <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 92, color: TEXTO, lineHeight: 1, marginBottom: 26}}>{titulo}</div>
      {items.map((it, n) => {
        const d = (it.t - inicio) * fps;
        if (frame < d) return null;
        const st = entrada(frame, fps, d);
        return (
          <div key={n} style={{display: 'flex', alignItems: 'center', gap: 22, padding: '16px 0',
            borderTop: '1px solid rgba(255,255,255,0.18)', ...st}}>
            <div style={{width: 54, height: 54, borderRadius: 27, background: ACENTO, color: '#1a1410', flex: 'none',
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: SF, fontWeight: 800, fontSize: 30}}>✕</div>
            <div style={{fontFamily: SF, fontWeight: 600, fontSize: 52, color: TEXTO, letterSpacing: '-0.02em', lineHeight: 1.1}}>{it.texto}</div>
          </div>
        );
      })}
    </div>
  );
};

// Comparación A o B (dos columnas con divisor)
const PanelComparacion: React.FC<{a: {texto: string; t: number}; o: {texto: string; t: number}; b: {texto: string; t: number}; inicio: number}> = ({a, o, b, inicio}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fa = (a.t - inicio) * fps, fo = (o.t - inicio) * fps, fb = (b.t - inicio) * fps;
  const atenuar = interpolate(frame, [fb, fb + 8], [1, 0.45], clamp);
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: H * (EST.alturas?.paneles ?? 0.62), ...vidrio, background: 'rgba(20,18,24,0.35)',
      display: 'flex', alignItems: 'stretch', padding: '40px 30px', ...entrada(frame, fps)}}>
      <div style={{flex: 1, textAlign: 'center', opacity: frame >= fa ? atenuar : 0, ...(frame >= fa ? {} : {})}}>
        <div style={{...etiqueta, marginBottom: 16}}>¿quieres</div>
        <div style={{fontFamily: SERIF, fontSize: 60, color: TEXTO, lineHeight: 1.08, ...entrada(frame, fps, fa)}}>{a.texto}</div>
      </div>
      <div style={{width: 1, background: 'rgba(255,255,255,0.3)', margin: '0 26px', position: 'relative'}}>
        {frame >= fo && (
          <div style={{position: 'absolute', top: '50%', left: '50%', transform: `translate(-50%,-50%) scale(${spring({frame: frame - fo, fps, config: {damping: 10}})})`,
            width: 76, height: 76, borderRadius: 38, background: CREMA, display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontFamily: SERIF, fontStyle: 'italic', fontSize: 44, color: '#1a1410'}}>{o.texto}</div>
        )}
      </div>
      <div style={{flex: 1, textAlign: 'center', opacity: frame >= fb ? 1 : 0}}>
        <div style={{...etiqueta, marginBottom: 16}}>quieres</div>
        <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 84, color: ACENTO, lineHeight: 1.0, ...entrada(frame, fps, fb)}}>{b.texto}</div>
      </div>
    </div>
  );
};

// Llamado a la acción (panel superpuesto): pregunta chica + texto grande (+ emoji opcional), con las palabras exactas
const PanelCTA: React.FC<{pregunta?: {texto: string; t: number}; texto: {texto: string; t: number}; emoji: string; inicio: number}> = ({pregunta, texto, emoji, inicio}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fp = pregunta ? (pregunta.t - inicio) * fps : 0, ft = (texto.t - inicio) * fps;
  const se = spring({frame: frame - ft - 4, fps, config: {damping: 9, stiffness: 200}});
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: H * (EST.alturas?.paneles ?? 0.62), padding: '40px 44px', ...vidrio,
      background: 'rgba(20,18,24,0.35)', textAlign: 'center', ...entrada(frame, fps)}}>
      {pregunta && frame >= fp && (
        <div style={{fontFamily: SF, fontWeight: 600, fontSize: 50, color: TEXTO, letterSpacing: '-0.02em', lineHeight: 1.12,
          marginBottom: 18, ...entrada(frame, fps, fp)}}>{pregunta.texto}</div>
      )}
      {frame >= ft && (
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22, ...entrada(frame, fps, ft)}}>
          <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 78, color: ACENTO, lineHeight: 1.0}}>{texto.texto}</div>
          <div style={{fontSize: 80, lineHeight: 1, transform: `scale(${se}) rotate(${(1 - se) * -12}deg)`}}>{emoji}</div>
        </div>
      )}
    </div>
  );
};

// ---------- Tarjetas a pantalla completa ----------
// Tarjeta de pantalla completa: fondo oscuro degradado, etiqueta + palabra grande + tarjeta de vidrio animada
const TarjetaGrande: React.FC<{etiquetaTxt: string; grande: string; emoji: string; dur: number}> = ({etiquetaTxt, grande, emoji, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const salida = interpolate(frame, [dur * fps - 4, dur * fps], [1, 0], clamp);
  const s1 = spring({frame, fps, config: {damping: 13, stiffness: 170}});
  const s2 = spring({frame: frame - 5, fps, config: {damping: 13, stiffness: 170}});
  const s3 = spring({frame: frame - 9, fps, config: {damping: 12, stiffness: 150}});
  const brillo = interpolate(frame, [0, dur * fps], [-30, 130]);
  return (
    <AbsoluteFill style={{background: 'radial-gradient(120% 70% at 50% 30%, #2a2633 0%, #15141b 55%, #0e0f14 100%)',
      alignItems: 'center', justifyContent: 'center', opacity: salida}}>
      <div style={{...etiqueta, fontSize: 34, color: ACENTO, opacity: s1, transform: `translateY(${(1 - s1) * 20}px)`}}>{etiquetaTxt}</div>
      <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 150, color: TEXTO, lineHeight: 1.05, marginTop: 10,
        transform: `scale(${0.8 + 0.2 * s2})`, opacity: Math.min(1, s2 * 1.5), whiteSpace: 'nowrap',
        textShadow: `0 0 ${20 + 30 * Math.max(0, 1 - Math.abs(brillo - 50) / 50)}px ${ACENTO}73`}}>{grande}</div>
      <div style={{marginTop: 70, width: 560, height: 360, ...vidrio, display: 'flex', alignItems: 'center', justifyContent: 'center',
        transform: `scale(${0.7 + 0.3 * s3}) rotate(${(1 - s3) * -6}deg)`, opacity: Math.min(1, s3 * 1.5), fontSize: 210,
        position: 'relative', overflow: 'hidden'}}>
        {/* barrido de brillo sobre el vidrio */}
        <div style={{position: 'absolute', top: 0, bottom: 0, width: 160, left: `${brillo}%`, transform: 'skewX(-20deg)',
          background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.25), transparent)'}} />
        <span style={{lineHeight: 1, position: 'relative'}}>{emoji}</span>
      </div>
    </AbsoluteFill>
  );
};

// Tarjeta de sección: papel texturizado, texto chico + palabra en pincel con barrido
const TarjetaSeccion: React.FC<{chico: {texto: string; t: number}; grande: {texto: string; t: number}; inicio: number; dur: number}> = ({chico, grande, inicio, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fc = Math.max(0, (chico.t - inicio) * fps - 2);
  const fg = (grande.t - inicio) * fps - 2;
  const sc = spring({frame: frame - fc, fps, config: {damping: 11, stiffness: 190}});
  const pg = interpolate(frame, [fg, fg + 7], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const salida = interpolate(frame, [dur * fps - 3, dur * fps], [1, 0], clamp);
  return (
    <AbsoluteFill style={{background: '#EEEBE1', alignItems: 'center', justifyContent: 'center', opacity: salida}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0, opacity: 0.55}}>
        <filter id="papel"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.04" numOctaves={4} seed={3} />
          <feColorMatrix values="0 0 0 0 0.55  0 0 0 0 0.54  0 0 0 0 0.5  0 0 0 0.55 0" /></filter>
        <rect width={W} height={H} filter="url(#papel)" />
      </svg>
      <div style={{fontFamily: SF, fontWeight: 800, fontSize: 70, color: TEXTO, letterSpacing: '-0.01em',
        textShadow: '0 6px 0 rgba(0,0,0,0.85), 0 0 18px rgba(0,0,0,0.35)', transform: `scale(${0.6 + 0.4 * sc})`, opacity: Math.min(1, sc * 2)}}>{chico.texto}</div>
      {frame >= fg && (
        <div style={{position: 'relative', marginTop: -10}}>
          {/* estela de movimiento (barrido horizontal) */}
          <div style={{position: 'absolute', inset: 0, fontFamily: SCRIPT, fontSize: 320, color: 'rgba(0,0,0,0.25)',
            transform: `translateX(${(1 - pg) * 260 + 30}px) scaleX(${1 + (1 - pg) * 0.6})`, filter: `blur(${(1 - pg) * 14 + 2}px)`,
            opacity: 1 - pg * 0.9, whiteSpace: 'nowrap'}}>{grande.texto}</div>
          <div style={{position: 'relative', fontFamily: SCRIPT, fontSize: 320, color: TEXTO, lineHeight: 1.1, whiteSpace: 'nowrap',
            textShadow: '0 10px 0 rgba(0,0,0,0.85), 0 0 30px rgba(0,0,0,0.3)', transform: `translateX(${(1 - pg) * 140}px) rotate(-4deg)`,
            filter: `blur(${(1 - pg) * 8}px)`, opacity: pg}}>{grande.texto}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

const Destello: React.FC = () => {
  const frame = useCurrentFrame();
  return <AbsoluteFill style={{background: '#fff', opacity: interpolate(frame, [0, 1, 3], [0.95, 0.9, 0], clamp)}} />;
};

// ---------- Composición ----------
export const Reel: React.FC<{plan: Plan}> = ({plan}) => {
  const {fps} = useVideoConfig();
  ACENTO = plan.acento ?? '#F2C14E';
  EST = plan.estilo ?? {};
  TEXTO = EST.colorTexto ?? '#FFFFFF';
  const F = (s: number) => Math.round(s * fps);
  const frame = useCurrentFrame();
  const escenas = plan.escenas ?? [];
  const extra = escenas.length > 0 || plan.formato === 'mitad' || !!EST.subtitulos?.pildora;
  const glitches = [...(plan.glitches ?? []), ...escenas.filter((e) => e.entrada === 'glitch').map((e) => e.desde)];
  const kGlitch = glitches.length ? intensidadGlitch(frame / fps, glitches, fps) : 0;
  return (
    <TemaCtx.Provider value={{acento: vivos(ACENTO, EST)[0], acento2: vivos(ACENTO, EST)[1], texto: TEXTO, est: EST}}>
    <AbsoluteFill style={{background: '#000'}}>
      <Fuentes estilo={plan.estilo} extra={extra} />
      <Audio src={staticFile(plan.audio)} />
      {plan.sfx.map((s, n) => (
        <Sequence key={'s' + n} from={Math.max(0, F(s.t))} layout="none">
          <Audio src={staticFile(`sfx/${s.nombre}.wav`)} volume={s.vol} />
        </Sequence>
      ))}
      {kGlitch > 0 && <FiltroGlitch id={`glitch${frame}`} k={kGlitch} semilla={frame % 97} />}
      <AbsoluteFill style={kGlitch > 0 ? {filter: `url(#glitch${frame})`} : undefined}>
      <Base plan={plan} />
      {plan.iconos.map((ic, n) => (
        <Sequence key={'i' + n} from={F(ic.t)} durationInFrames={F(ic.dur)} layout="none">
          <Icono ic={ic} />
        </Sequence>
      ))}
      {(plan.datos ?? []).map((d, n) => (
        <Sequence key={'dl' + n} from={F(d.t)} durationInFrames={F(d.dur)} layout="none">
          <DatoLateral d={d} />
        </Sequence>
      ))}
      {escenas.map((e, n) => (
        <Sequence key={'e' + n} from={F(e.desde)} durationInFrames={Math.max(1, F(e.hasta) - F(e.desde))} layout="none">
          <EscenaVista e={e} />
        </Sequence>
      ))}
      <Subtitulos plan={plan} />
      <Gancho plan={plan} />
      {plan.listas.map((l, n) => (
        <Sequence key={'l' + n} from={F(l.desde)} durationInFrames={F(l.hasta - l.desde)} layout="none">
          <PanelLista titulo={l.titulo} items={l.items} inicio={l.desde} />
        </Sequence>
      ))}
      {plan.comparaciones.map((c, n) => (
        <Sequence key={'c' + n} from={F(c.desde)} durationInFrames={F(c.hasta - c.desde)} layout="none">
          <PanelComparacion a={c.a} o={c.o} b={c.b} inicio={c.desde} />
        </Sequence>
      ))}
      {plan.tarjetasGrandes.map((c, n) => (
        <Sequence key={'tg' + n} from={F(c.desde)} durationInFrames={F(c.hasta - c.desde)}>
          <TarjetaGrande etiquetaTxt={c.etiqueta} grande={c.grande} emoji={c.emoji} dur={c.hasta - c.desde} />
        </Sequence>
      ))}
      {plan.tarjetasSeccion.map((c, n) => (
        <Sequence key={'ts' + n} from={F(c.desde)} durationInFrames={F(c.hasta - c.desde)}>
          <TarjetaSeccion chico={c.chico} grande={c.grande} inicio={c.desde} dur={c.hasta - c.desde} />
        </Sequence>
      ))}
      {(plan.cta ?? []).map((c, n) => (
        <Sequence key={'cta' + n} from={F(c.desde)} durationInFrames={F(c.hasta - c.desde)} layout="none">
          <PanelCTA pregunta={c.pregunta} texto={c.texto} emoji={c.emoji} inicio={c.desde} />
        </Sequence>
      ))}
      {plan.destellos.map((d, n) => (
        <Sequence key={'d' + n} from={F(d)} durationInFrames={4}><Destello /></Sequence>
      ))}
      </AbsoluteFill>
    </AbsoluteFill>
    </TemaCtx.Provider>
  );
};
