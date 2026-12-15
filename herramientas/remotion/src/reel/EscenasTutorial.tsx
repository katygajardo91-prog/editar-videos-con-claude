// Escenas de estilo «tutorial» (las del video «Edición con Claude»): ventanas de app, carpetas, archivos, un pedido
// que se escribe solo, una conversación, una lista que se va marcando con barra de progreso, tarjetas, versiones,
// un documento, un comentario y una línea de tiempo que junta tomas. Sirven para explicar un PROCESO paso a paso
// mientras la persona habla en voz en off (zona 'completa') o en la mitad de arriba (formato mitad).
// Se registran en Escenas.tsx (TIPOS) y se usan igual que las otras escenas: `plan.escenas[].tipo`.
//
// Comunes a todas (opcionales). `tomas` en otra escena (ej. un pedido) dibuja las tiras chicas abajo.
// Comunes a todas (opcionales):
//   encabezado {chico?, grande, t}  frase de arriba (etiqueta chica + frase grande en cursiva)
//   ventana     título de la ventana de app (carpetas, reels, archivos, pedido, conversación)
//   logo        imagen de la app de la que habla (ej. 'logos/claude.png'), solo si la nombra; si no, ninguna
//   fila        píldoras abajo: [{texto, t, activo?, tacha?: {t}, antes?: 'o' | '→'}]
// Textos: solo palabras que dijo la persona (o el pedido exacto que muestra). Tiempos: segundos del video cortado.
import React from 'react';
import {Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Escena} from './tipos';
import {TemaCtx} from './Escenas';

const W = 1080;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const SF = 'ReelSans, sans-serif';
const SERIF = 'ReelSerif, serif';
const CREMA = '#F3EDE4';
const TINTA = '#16151B';
const ROJO = '#E5484D';

type Props = {e: Escena; alto: number};

const useT = (desde: number) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return {fps, t: desde + frame / fps};
};
const sp = (t: number, desde: number, fps: number, damping = 14, stiffness = 170) =>
  t < desde ? 0 : spring({frame: (t - desde) * fps, fps, config: {damping, stiffness}});
const aparece = (t: number, desde: number, fps: number, dy = 30): React.CSSProperties => {
  const s = sp(t, desde, fps);
  return {opacity: Math.min(1, s * 1.5), transform: `translateY(${(1 - s) * dy}px) scale(${0.9 + 0.1 * s})`,
    filter: `blur(${(1 - Math.min(1, s)) * 6}px)`};
};
const etiqueta: React.CSSProperties = {
  fontFamily: SF, fontWeight: 600, fontSize: 26, letterSpacing: '0.2em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.7)',
};
const vidrio: React.CSSProperties = {
  background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.22)', borderRadius: 28,
  boxShadow: '0 30px 80px rgba(0,0,0,0.45)',
};
const Tic: React.FC<{tam: number; trazo?: number}> = ({tam, trazo = 0}) => (
  <svg width={tam} height={tam} viewBox="0 0 24 24"><path d="M5 12.5 L10 17 L19 7" fill="none" stroke={TINTA} strokeWidth={3.4}
    strokeLinecap="round" strokeLinejoin="round" strokeDasharray={24} strokeDashoffset={trazo} /></svg>
);

// ---------------------------------------------------------------- piezas
// Ubicación de las partes dentro de la zona: encabezado arriba, panel al medio, fila abajo.
const partes = (e: Escena, alto: number) => {
  const arriba = e.encabezado ? 205 : 30;
  const abajo = e.fila?.length || (e.tomas && e.tipo !== 'tomas') ? 190 : 20;
  return {arriba, alto: Math.max(260, alto - arriba - abajo), fila: alto - 165};
};

const Encabezado: React.FC<{e: Escena}> = ({e}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const h = e.encabezado;
  if (!h || t < h.t) return null;
  const tam = h.grande.length <= 18 ? 96 : h.grande.length <= 26 ? 80 : 68; // frases largas: más chicas y en dos líneas
  return (
    <div style={{position: 'absolute', top: 10, left: 70, right: 70, textAlign: 'center'}}>
      {h.chico && <div style={{...etiqueta, color: acento, marginBottom: 12, ...aparece(t, h.t, fps)}}>{h.chico}</div>}
      <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: tam, color: '#fff', lineHeight: 1.05,
        ...aparece(t, h.t + 0.12, fps)}}>{h.grande}</div>
    </div>
  );
};

const Fila: React.FC<{e: Escena; top: number}> = ({e, top}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const items = e.fila ?? [];
  if (!items.length) return null;
  return (
    <div style={{position: 'absolute', left: 50, right: 50, top, height: 150, display: 'flex', alignItems: 'center',
      justifyContent: 'center', gap: 26, flexWrap: 'wrap'}}>
      {items.map((it, k) => {
        if (t < it.t) return null;
        const s = sp(t, it.t, fps, 11, 200);
        const tacha = it.tacha ? interpolate(t, [it.tacha.t, it.tacha.t + 0.3], [0, 1], clamp) : 0;
        return (
          <React.Fragment key={k}>
            {it.antes && <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 54, color: 'rgba(255,255,255,0.75)',
              opacity: Math.min(1, s * 1.5)}}>{it.antes}</div>}
            <div style={{position: 'relative', display: 'inline-flex', alignItems: 'center', padding: '16px 34px', borderRadius: 999,
              fontFamily: SF, fontWeight: 650, fontSize: 42, color: it.activo ? TINTA : '#fff',
              background: it.activo ? acento : 'rgba(255,255,255,0.08)', border: `1px solid ${it.activo ? acento : 'rgba(255,255,255,0.22)'}`,
              transform: `scale(${s})`, opacity: Math.min(1, s * 1.5) * (1 - 0.4 * tacha)}}>
              {it.texto}
              {tacha > 0 && <div style={{position: 'absolute', left: 18, right: 18, top: '50%', height: 6, borderRadius: 3, background: ROJO,
                transform: `rotate(-4deg) scaleX(${tacha})`, transformOrigin: 'left'}} />}
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
};

const Ventana: React.FC<{titulo?: string; top: number; alto: number; children?: React.ReactNode; borde?: string}> =
  ({titulo, top, alto, children, borde}) => (
    <div style={{position: 'absolute', left: 70, top, width: W - 140, height: alto, borderRadius: 26, overflow: 'hidden',
      background: 'rgba(28,27,34,0.94)', border: `1.5px solid ${borde ?? 'rgba(255,255,255,0.16)'}`, boxShadow: '0 40px 90px rgba(0,0,0,0.55)'}}>
      <div style={{height: 58, display: 'flex', alignItems: 'center', gap: 12, padding: '0 24px',
        borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)'}}>
        {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 18, height: 18, borderRadius: 9, background: c}} />)}
        {titulo && <div style={{flex: 1, textAlign: 'center', marginRight: 66, fontFamily: SF, fontWeight: 600, fontSize: 24,
          color: 'rgba(255,255,255,0.6)'}}>{titulo}</div>}
      </div>
      <div style={{position: 'relative', height: alto - 58}}>{children}</div>
    </div>
  );

const Logo: React.FC<{src?: string; tam: number; estilo?: React.CSSProperties}> = ({src, tam, estilo}) =>
  src ? <Img src={staticFile(src)} style={{width: tam, height: tam, objectFit: 'contain', flex: 'none', ...estilo}} /> : null;

const Tipeo: React.FC<{t: number; desde: number; hasta: number; texto: string}> = ({t, desde, hasta, texto}) => {
  const n = Math.round(interpolate(t, [desde, hasta], [0, texto.length], clamp));
  if (t < desde - 0.05) return null;
  const parpadeo = Math.floor(t * 2.2) % 2 === 0;
  return (
    <span>{texto.slice(0, n)}{(n < texto.length || parpadeo) && <span style={{display: 'inline-block', width: '0.5em', height: '1.05em',
      verticalAlign: '-0.15em', marginLeft: 2, background: 'currentColor', opacity: 0.7}} />}</span>
  );
};

// ficha de reel abstracta (no muestra contenido de nadie): degradado + play + líneas
const TONOS = ['#3a2f45', '#2b3a44', '#45352b', '#2f4436', '#44303a', '#353a4f'];
const ReelMini: React.FC<{w: number; tono: number; texto?: string; estilo?: React.CSSProperties}> = ({w, tono, texto, estilo}) => (
  <div style={{width: w, height: w * 16 / 9, borderRadius: w * 0.14, position: 'relative', overflow: 'hidden', flex: 'none',
    background: `linear-gradient(160deg, ${TONOS[tono % 6]} 0%, #15141b 100%)`, border: '1px solid rgba(255,255,255,0.18)',
    boxShadow: '0 16px 40px rgba(0,0,0,0.4)', ...estilo}}>
    <div style={{position: 'absolute', left: '50%', top: '38%', width: w * 0.34, height: w * 0.34, marginLeft: -w * 0.17, borderRadius: '50%',
      background: 'rgba(255,255,255,0.18)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <svg width={w * 0.14} height={w * 0.14} viewBox="0 0 10 10"><path d="M2 1 L9 5 L2 9 Z" fill="#fff" /></svg>
    </div>
    {[0.74, 0.81].map((y, k) => <div key={k} style={{position: 'absolute', left: '14%', width: k ? '44%' : '66%', top: `${y * 100}%`,
      height: w * 0.045, borderRadius: 4, background: 'rgba(255,255,255,0.35)'}} />)}
    {texto && <div style={{position: 'absolute', top: w * 0.08, left: w * 0.1, fontFamily: SF, fontWeight: 700, fontSize: w * 0.15, color: '#fff'}}>{texto}</div>}
  </div>
);

const Marca: React.FC<{t: number; desde: number; fps: number; tam: number; contenido?: React.ReactNode}> = ({t, desde, fps, tam, contenido}) => {
  const {acento} = React.useContext(TemaCtx);
  if (t < desde) return null;
  return (
    <div style={{position: 'absolute', right: -tam * 0.3, top: -tam * 0.3, width: tam, height: tam, borderRadius: tam / 2, background: acento,
      display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${sp(t, desde, fps, 9, 220)})`,
      fontFamily: SF, fontWeight: 800, fontSize: tam * 0.55, color: TINTA}}>{contenido ?? <Tic tam={tam * 0.55} />}</div>
  );
};

const Carpeta: React.FC<{tam: number; color: string}> = ({tam, color}) => (
  <svg width={tam} height={tam * 0.8} viewBox="0 0 100 80">
    <path d="M4 14 Q4 6 12 6 L38 6 L46 15 L88 15 Q96 15 96 23 L96 70 Q96 78 88 78 L12 78 Q4 78 4 70 Z" fill={color} opacity={0.55} />
    <path d="M4 26 Q4 20 12 20 L88 20 Q96 20 96 28 L96 70 Q96 78 88 78 L12 78 Q4 78 4 70 Z" fill={color} />
  </svg>
);

const Archivo: React.FC<{tam: number; ext?: string; color: string}> = ({tam, ext, color}) => (
  <div style={{position: 'relative', width: tam * 0.8, height: tam, flex: 'none'}}>
    <svg width={tam * 0.8} height={tam} viewBox="0 0 80 100">
      <path d="M8 4 L54 4 L76 26 L76 92 Q76 96 72 96 L8 96 Q4 96 4 92 L4 8 Q4 4 8 4 Z" fill={color} opacity={0.95} />
      <path d="M54 4 L54 26 L76 26 Z" fill="rgba(0,0,0,0.18)" />
    </svg>
    {ext && <div style={{position: 'absolute', left: 0, right: 0, bottom: tam * 0.16, textAlign: 'center', fontFamily: SF, fontWeight: 800,
      fontSize: tam * 0.2, color: TINTA}}>{ext}</div>}
  </div>
);

const Ficha: React.FC<{imagen?: string; tam: number}> = ({imagen, tam}) => (
  <div style={{width: tam, height: tam, borderRadius: tam * 0.24, background: '#fff', flex: 'none', display: 'flex', alignItems: 'center',
    justifyContent: 'center', boxShadow: '0 10px 30px rgba(0,0,0,0.35)'}}>
    {imagen && <Img src={staticFile(imagen)} style={{width: '62%', height: '62%', objectFit: 'contain'}} />}
  </div>
);

// Marco común: encabezado + cuerpo + fila
const Marco: React.FC<{e: Escena; alto: number; children: (top: number, alto: number) => React.ReactNode}> = ({e, alto, children}) => {
  const p = partes(e, alto);
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <Encabezado e={e} />
      {children(p.arriba, p.alto)}
      <Fila e={e} top={p.fila} />
      {e.tipo !== 'tomas' && e.tomas && <Tiras e={e} top={p.fila} h={150} mini />}
    </div>
  );
};

// ---------------------------------------------------------------- carpetas
const Carpetas: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const cs = e.carpetas ?? [];
  const tam = cs.length <= 3 ? 190 : 140;
  return (
    <Marco e={e} alto={alto}>{(top, h) => (
      <Ventana titulo={e.ventana} top={top} alto={h}>
        <div style={{position: 'absolute', inset: 0, display: 'flex', justifyContent: 'space-around', alignItems: 'center', flexWrap: 'wrap', padding: '0 20px'}}>
          {cs.map((c, k) => t >= c.t ? (
            <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16, width: 280, ...aparece(t, c.t, fps, 40)}}>
              <Carpeta tam={tam} color={acento} />
              <div style={{fontFamily: SF, fontWeight: 650, fontSize: 36, color: '#fff', textAlign: 'center', lineHeight: 1.1}}>{c.texto}</div>
            </div>
          ) : <div key={k} style={{width: 280}} />)}
        </div>
      </Ventana>
    )}</Marco>
  );
};

// ---------------------------------------------------------------- reels (fichas de video abstractas)
const Reels: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const rs = e.reels ?? [];
  const n = Math.max(1, rs.length);
  const conVentana = !!e.ventana;
  return (
    <Marco e={e} alto={alto}>{(top, h) => {
      const w = Math.min(230, (W - 200 - 22 * (n - 1)) / n, (h - (conVentana ? 150 : 60)) * 9 / 16);
      const fila = (
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22, paddingTop: conVentana ? 30 : 0}}>
          {rs.map((r, k) => {
            if (t < r.t) return <div key={k} style={{width: w}} />;
            const s = sp(t, r.t, fps, 11, 190);
            return (
              <div key={k} style={{position: 'relative', transform: `translateY(${(1 - s) * -140}px) rotate(${(k - (n - 1) / 2) * 3}deg)`,
                opacity: Math.min(1, s * 2)}}>
                <ReelMini w={w} tono={k} texto={r.texto} />
                {r.marca && <Marca t={t} desde={r.marca.t} fps={fps} tam={Math.max(44, w * 0.38)} />}
              </div>
            );
          })}
          {e.nota && t >= e.nota.t && (
            <div style={{position: 'absolute', right: 30, top: 18, fontFamily: SERIF, fontStyle: 'italic', fontSize: 46, color: acento,
              ...aparece(t, e.nota.t, fps)}}>{e.nota.texto}</div>
          )}
        </div>
      );
      return conVentana ? <Ventana titulo={e.ventana} top={top} alto={h}>{fila}</Ventana>
        : <div style={{position: 'absolute', left: 0, right: 0, top, height: h}}>{fila}</div>;
    }}</Marco>
  );
};

// ---------------------------------------------------------------- archivos (lista de grabaciones)
const Archivos: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const as = e.archivos ?? [];
  return (
    <Marco e={e} alto={alto}>{(top, h) => (
      <Ventana titulo={e.ventana} top={top} alto={h}>
        <div style={{position: 'absolute', inset: '30px 50px', display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
          {as.map((a, k) => {
            if (t < a.t) return null;
            const m = a.texto.match(/^(.*?)(\d+)$/);
            return (
              <div key={k} style={{display: 'flex', alignItems: 'center', gap: 28, padding: '18px 10px',
                borderBottom: '1px solid rgba(255,255,255,0.1)', ...aparece(t, a.t, fps, 30)}}>
                <Archivo tam={Math.min(86, (h - 120) / Math.max(3, as.length) - 30)} ext={a.ext ?? 'MOV'} color={k === as.length - 1 ? acento : CREMA} />
                <div style={{fontFamily: SF, fontWeight: 600, fontSize: 46, color: '#fff'}}>
                  {m ? <>{m[1]}<span style={{color: acento, fontWeight: 800}}>{m[2]}</span></> : a.texto}</div>
              </div>
            );
          })}
        </div>
      </Ventana>
    )}</Marco>
  );
};

// ---------------------------------------------------------------- pedido que se escribe solo y se envía
const Pedido: React.FC<Props> = ({e, alto}) => {
  const {t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const p = e.pedido;
  if (!p) return null;
  const enviado = t > p.hasta + 0.15;
  const tam = p.texto.length > 90 ? 40 : 48;
  return (
    <Marco e={e} alto={alto}>{(top, h) => (
      <Ventana titulo={e.ventana} top={top} alto={h}>
        <div style={{position: 'absolute', left: 34, top: 26, display: 'flex', alignItems: 'center', gap: 14}}>
          <Logo src={e.logo} tam={40} />
          <div style={{...etiqueta, fontSize: 22}}>{p.etiqueta ?? 'tu pedido'}</div>
        </div>
        <div style={{position: 'absolute', left: 34, right: 34, top: 88, bottom: 34, borderRadius: 22, padding: '26px 30px',
          background: 'rgba(255,255,255,0.05)', border: `1.5px solid ${enviado ? acento : 'rgba(255,255,255,0.16)'}`}}>
          <div style={{fontFamily: SF, fontSize: tam, lineHeight: 1.32, color: '#fff', letterSpacing: '-0.01em'}}>
            <Tipeo t={t} desde={p.t} hasta={p.hasta} texto={p.texto} />
          </div>
          <div style={{position: 'absolute', right: 22, bottom: 22, width: 64, height: 64, borderRadius: 32, display: 'flex',
            alignItems: 'center', justifyContent: 'center', background: enviado ? acento : 'rgba(255,255,255,0.12)',
            transform: `scale(${enviado ? 1 + 0.25 * Math.max(0, 1 - (t - p.hasta - 0.15) * 4) : 1})`}}>
            <svg width={30} height={30} viewBox="0 0 24 24"><path d="M12 19 L12 5 M5 12 L12 5 L19 12" stroke={enviado ? TINTA : '#fff'}
              strokeWidth={3} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          </div>
        </div>
      </Ventana>
    )}</Marco>
  );
};

// ---------------------------------------------------------------- conversación (pregunta de la app y respuestas)
const Conversacion: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const ms = e.conversacion ?? [];
  return (
    <Marco e={e} alto={alto}>{(top, h) => (
      <Ventana titulo={e.ventana} top={top} alto={h}>
        <div style={{position: 'absolute', inset: '30px 30px 0 30px', display: 'flex', flexDirection: 'column', justifyContent: 'flex-start'}}>
          {ms.map((m, k) => {
            if (t < m.t) return null;
            const s = sp(t, m.t, fps, 15, 190);
            const yo = m.de === 'yo';
            return (
              <div key={k} style={{display: 'flex', justifyContent: yo ? 'flex-end' : 'flex-start', gap: 16, alignItems: 'flex-start', marginBottom: 20,
                opacity: Math.min(1, s * 1.5), transform: `translateY(${(1 - s) * 26}px) scale(${0.94 + 0.06 * s})`,
                transformOrigin: yo ? 'right bottom' : 'left bottom'}}>
                {!yo && <Logo src={e.logo} tam={46} estilo={{marginTop: 8}} />}
                <div style={{maxWidth: yo ? 640 : 720, padding: '20px 26px', borderRadius: 24, fontFamily: SF, fontSize: 36, lineHeight: 1.3,
                  color: yo ? TINTA : 'rgba(255,255,255,0.92)', background: yo ? CREMA : 'rgba(255,255,255,0.06)',
                  border: yo ? 'none' : '1px solid rgba(255,255,255,0.1)', borderBottomRightRadius: yo ? 6 : 24}}>{m.texto}</div>
              </div>
            );
          })}
        </div>
      </Ventana>
    )}</Marco>
  );
};

// ---------------------------------------------------------------- lista que se va marcando (+ barra de progreso)
const Checklist: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const c = e.checklist;
  if (!c) return null;
  const n = Math.max(1, c.items.length);
  return (
    <Marco e={e} alto={alto}>{(top, h) => {
      const hBarra = c.barra ? 110 : 0;
      const tamTxt = Math.min(44, (h - hBarra - 150) / n / 1.9);
      const p = c.barra ? interpolate(t, [c.barra.t, c.barra.hasta], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)}) : 0;
      return (
        <div style={{position: 'absolute', left: 70, right: 70, top, height: h}}>
          <div style={{...vidrio, padding: '28px 44px 18px', ...aparece(t, e.desde, fps)}}>
            {(c.titulo || e.logo) && (
              <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 8}}>
                <Logo src={e.logo} tam={60} />
                {c.titulo && <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 64, color: '#fff'}}>{c.titulo}</div>}
              </div>
            )}
            {c.items.map((it, k) => {
              if (t < it.t) return null;
              const s = sp(t, it.t, fps);
              const trazo = interpolate(t, [it.t + 0.1, it.t + 0.4], [24, 0], clamp);
              return (
                <div key={k} style={{display: 'flex', alignItems: 'center', gap: 22, padding: `${tamTxt * 0.32}px 0`,
                  borderTop: '1px solid rgba(255,255,255,0.12)', ...aparece(t, it.t, fps, 18)}}>
                  <div style={{width: tamTxt * 1.15, height: tamTxt * 1.15, borderRadius: '50%', background: acento, flex: 'none', display: 'flex',
                    alignItems: 'center', justifyContent: 'center', transform: `scale(${s})`}}><Tic tam={tamTxt * 0.7} trazo={trazo} /></div>
                  <div style={{flex: 1, fontFamily: SF, fontWeight: 600, fontSize: tamTxt, color: '#fff', lineHeight: 1.15}}>{it.texto}</div>
                  {it.icono && <Img src={staticFile(it.icono)} style={{width: tamTxt, height: tamTxt, filter: 'invert(1)', opacity: 0.55}} />}
                </div>
              );
            })}
          </div>
          {c.barra && t >= c.barra.t - 0.2 && (
            <div style={{position: 'absolute', left: 90, right: 90, bottom: 0, ...aparece(t, c.barra.t - 0.2, fps)}}>
              <div style={{...etiqueta, display: 'flex', justifyContent: 'space-between', marginBottom: 12}}>
                <span>{c.barra.texto ?? ''}</span><span style={{color: acento}}>{Math.round(p * 100)} %</span></div>
              <div style={{height: 16, borderRadius: 8, background: 'rgba(255,255,255,0.1)', overflow: 'hidden'}}>
                <div style={{height: '100%', width: `${p * 100}%`, borderRadius: 8, background: `linear-gradient(90deg, ${acento}, ${CREMA})`}} />
              </div>
            </div>
          )}
        </div>
      );
    }}</Marco>
  );
};

// ---------------------------------------------------------------- tarjetas (lo que necesitas, planes, opciones)
const Tarjetas: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const ts = e.tarjetas ?? [];
  const n = Math.max(1, ts.length);
  return (
    <Marco e={e} alto={alto}>{(top, h) => {
      const ancho = (W - 140 - 30 * (n - 1)) / n;
      const tamT = Math.min(86, ancho / 5.2);
      return (
        <div style={{position: 'absolute', left: 70, right: 70, top, height: h, display: 'flex', gap: 30, alignItems: 'center'}}>
          {ts.map((c, k) => {
            if (t < c.t) return <div key={k} style={{width: ancho}} />;
            const tacha = c.tacha ? interpolate(t, [c.tacha.t, c.tacha.t + 0.35], [0, 1], clamp) : 0;
            return (
              <div key={k} style={{width: ancho, height: Math.min(h, 600, ancho * 1.25 + 120), position: 'relative', borderRadius: 28, display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center', gap: 20, padding: 24, textAlign: 'center',
                background: c.destacada ? `${acento}26` : 'rgba(255,255,255,0.08)', border: c.destacada ? `2px solid ${acento}` : '1px solid rgba(255,255,255,0.22)',
                boxShadow: '0 30px 80px rgba(0,0,0,0.45)', opacity: 1 - 0.45 * tacha, ...aparece(t, c.t, fps, 50)}}>
                {c.imagen && <Ficha imagen={c.imagen} tam={Math.min(170, ancho * 0.38)} />}
                {c.chico && <div style={{...etiqueta, color: acento, fontSize: 22}}>{c.chico}</div>}
                <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: tamT, color: '#fff', lineHeight: 1.05}}>{c.titulo}</div>
                {c.sub && <div style={{...etiqueta, fontSize: 22, color: c.destacada ? '#fff' : acento}}>{c.sub}</div>}
                {tacha > 0 && <div style={{position: 'absolute', left: 24, top: '52%', height: 6, width: `${tacha * 86}%`, background: ROJO,
                  borderRadius: 3, transform: 'rotate(-5deg)'}} />}
              </div>
            );
          })}
        </div>
      );
    }}</Marco>
  );
};

// ---------------------------------------------------------------- versiones (v1, v2, v3… y la favorita)
const Versiones: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const vs = e.versiones ?? [];
  const n = Math.max(1, vs.length);
  return (
    <Marco e={e} alto={alto}>{(top, h) => {
      const w = Math.min(230, (W - 200 - 46 * (n - 1)) / n, (h - 40) * 9 / 16);
      return (
        <div style={{position: 'absolute', left: 0, right: 0, top, height: h, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 46}}>
          {vs.map((v, k) => {
            if (t < v.t) return <div key={k} style={{width: w}} />;
            const fav = e.favorita && e.favorita.n === k + 1;
            const apagar = e.favorita && !fav ? interpolate(t, [e.favorita.t, e.favorita.t + 0.3], [1, 0.4], clamp) : 1;
            return (
              <div key={k} style={{position: 'relative', opacity: apagar, ...aparece(t, v.t, fps, 40)}}>
                <ReelMini w={w} tono={k + 1} texto={v.texto} />
                {fav && <Marca t={t} desde={e.favorita!.t} fps={fps} tam={80} contenido={
                  <svg width={42} height={42} viewBox="0 0 24 24"><path d="M12 21 C5 15.5 2 12.5 2 8.6 C2 5.5 4.4 3.2 7.3 3.2 C9.2 3.2 10.9 4.2 12 5.8 C13.1 4.2 14.8 3.2 16.7 3.2 C19.6 3.2 22 5.5 22 8.6 C22 12.5 19 15.5 12 21 Z" fill={TINTA} /></svg>} />}
              </div>
            );
          })}
        </div>
      );
    }}</Marco>
  );
};

// ---------------------------------------------------------------- documento (el manual, la ficha, una guía)
const Documento: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const d = e.documento;
  if (!d) return null;
  return (
    <Marco e={e} alto={alto}>{(top, h) => {
      const hh = Math.min(560, h), ww = Math.min(580, hh * 1.04);
      return (
        <div style={{position: 'absolute', left: (W - ww) / 2, top: top + (h - hh) / 2, width: ww, height: hh, ...aparece(t, d.t, fps, 50)}}>
          <div style={{position: 'absolute', inset: 0, borderRadius: 26, background: CREMA, boxShadow: '0 40px 90px rgba(0,0,0,0.5)', padding: '40px 46px',
            transform: 'rotate(-3deg)', overflow: 'hidden'}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 16, marginBottom: 16}}>
              <Logo src={e.logo} tam={50} />
              <div style={{fontFamily: SERIF, fontSize: 56, color: TINTA}}>{d.titulo}</div>
            </div>
            {d.sub && <div style={{...etiqueta, color: '#7b7480', fontSize: 20, marginBottom: 22}}>{d.sub}</div>}
            {[0.92, 0.7, 0.84, 0.6, 0.88, 0.5, 0.76].map((w, k) => {
              const a = d.t + 0.2 + k * 0.22;
              const p = interpolate(t, [a, a + 0.35], [0, 1], clamp);
              return <div key={k} style={{height: 16, width: `${w * 100 * p}%`, borderRadius: 8, marginBottom: 20,
                background: k === 3 || k === 5 ? acento : 'rgba(22,21,27,0.18)'}} />;
            })}
          </div>
        </div>
      );
    }}</Marco>
  );
};

// ---------------------------------------------------------------- comentario (comenta «X» y te mando…)
const Comentario: React.FC<Props> = ({e, alto}) => {
  const {fps, t} = useT(e.desde);
  const {acento, acento2} = React.useContext(TemaCtx);
  const c = e.comentario;
  if (!c) return null;
  const tEnvio = c.enviado?.t ?? c.t + 0.6;
  const enviado = t > tEnvio;
  return (
    <Marco e={e} alto={alto}>{(top, h) => (
      <div style={{position: 'absolute', left: 70, right: 70, top, height: h}}>
        {t >= c.t - 0.4 && (
          <div style={{padding: '26px 30px', borderRadius: 30, background: 'rgba(255,255,255,0.95)', display: 'flex', alignItems: 'center', gap: 22,
            boxShadow: '0 30px 70px rgba(0,0,0,0.45)', ...aparece(t, c.t - 0.4, fps, 40)}}>
            <div style={{width: 74, height: 74, borderRadius: 37, background: `linear-gradient(135deg, ${acento}, ${acento2})`, flex: 'none'}} />
            <div style={{flex: 1, fontFamily: SF, fontSize: 46, color: TINTA}}>
              {t < c.t ? <span style={{color: '#9a96a0'}}>{c.placeholder ?? 'Agrega un comentario…'}</span>
                : <span style={{fontWeight: 700}}><Tipeo t={t} desde={c.t} hasta={c.t + 0.35} texto={c.texto} /></span>}
            </div>
            <div style={{fontFamily: SF, fontWeight: 700, fontSize: 38, color: enviado ? '#fff' : '#3797F0', padding: enviado ? '10px 22px' : 0,
              borderRadius: 16, background: enviado ? '#3797F0' : 'transparent'}}>{enviado ? (c.listo ?? 'Enviado') : (c.boton ?? 'Publicar')}</div>
          </div>
        )}
        {e.regalo && t >= e.regalo.t && (
          <div style={{marginTop: 60, padding: '38px 40px', ...vidrio, background: 'rgba(20,18,24,0.6)', textAlign: 'center', ...aparece(t, e.regalo.t, fps, 40)}}>
            {e.regalo.chico && <div style={{...etiqueta, color: acento, marginBottom: 12}}>{e.regalo.chico}</div>}
            <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 80, color: '#fff', lineHeight: 1.05}}>{e.regalo.grande}</div>
            {e.regalo.sub && <div style={{fontFamily: SF, fontWeight: 600, fontSize: 40, color: 'rgba(255,255,255,0.85)', marginTop: 18}}>{e.regalo.sub}</div>}
          </div>
        )}
      </div>
    )}</Marco>
  );
};

// ---------------------------------------------------------------- tomas: tiras de audio que se juntan
// Cada toma: bloques de voz (color), silencios (gris) y repeticiones (rayadas). Primero se juntan en una sola
// línea, después desaparecen los silencios y al final las repeticiones. Es un dibujo, no el audio real.
const Tiras: React.FC<{e: Escena; top: number; h: number; mini?: boolean}> = ({e, top, h, mini}) => {
  const {fps, t} = useT(e.desde);
  const {acento} = React.useContext(TemaCtx);
  const cfg = e.tomas;
  if (!cfg || t < cfg.t) return null;
  const una = (cfg.cantidad ?? 3) <= 1;
  const tomas: [string, number][][] = una ? [[['v', 3], ['s', 1], ['v', 2], ['s', 1.4], ['v', 3]]] : [
    [['v', 2], ['s', 1.2], ['r', 2], ['v', 1.5]], [['s', 0.8], ['v', 3], ['s', 1], ['r', 1.4]], [['v', 1.6], ['s', 1.3], ['v', 2.4], ['s', 0.6]],
  ];
  const ease = {...clamp, easing: Easing.inOut(Easing.cubic)};
  const juntar = una ? 1 : cfg.juntar ? interpolate(t, [cfg.juntar.t, cfg.juntar.t + 0.8], [0, 1], ease) : 0;
  const sinSil = cfg.sinSilencios ? interpolate(t, [cfg.sinSilencios.t, cfg.sinSilencios.t + 0.6], [0, 1], ease) : 0;
  const sinRep = cfg.sinRepeticiones ? interpolate(t, [cfg.sinRepeticiones.t, cfg.sinRepeticiones.t + 0.6], [0, 1], ease) : 0;
  const ANCHO = 900, ALTO = mini ? 40 : 64, SEP = mini ? 12 : 26;
  const piezas: {tipo: string; d: number; toma: number}[] = [];
  tomas.forEach((tm, k) => tm.forEach(([tipo, d]) => piezas.push({tipo, d, toma: k})));
  const largo = (p: {tipo: string; d: number}) => p.d * (p.tipo === 's' ? 1 - sinSil : p.tipo === 'r' ? 1 - sinRep : 1);
  const totalSep = Math.max(...tomas.map((tm) => tm.reduce((a, [, d]) => a + d, 0)));
  const totalLineal = piezas.reduce((a, p) => a + p.d, 0);
  const totalJunto = piezas.reduce((a, p) => a + largo(p), 0);
  const escala = ANCHO / Math.max(interpolate(juntar, [0, 1], [totalSep, totalLineal]), totalJunto * 0.6, 1);
  const acum = [0, 0, 0]; let lineal = 0;
  const pos = piezas.map((p) => {
    const xS = acum[p.toma] * (ANCHO / totalSep), yS = p.toma * (ALTO + SEP), xJ = lineal * escala, yJ = una ? 0 : ALTO + SEP;
    acum[p.toma] += p.d; lineal += largo(p);
    return {x: xS + (xJ - xS) * juntar, y: yS + (yJ - yS) * juntar};
  });
  const altoTotal = una ? ALTO : 3 * ALTO + 2 * SEP;
  return (
    <div style={{position: 'absolute', left: (W - ANCHO) / 2, top: top + (h - altoTotal) / 2, width: ANCHO, height: altoTotal, ...aparece(t, cfg.t, fps)}}>
      {piezas.map((p, k) => {
        const ancho = largo(p) * escala * juntar + p.d * (ANCHO / totalSep) * (1 - juntar);
        if (ancho < 1) return null;
        const fondo = p.tipo === 'v' ? `linear-gradient(180deg, ${acento}, ${acento}bb)` : p.tipo === 's' ? 'rgba(255,255,255,0.14)'
          : `repeating-linear-gradient(45deg, ${acento}66 0 10px, transparent 10px 20px)`;
        return <div key={k} style={{position: 'absolute', left: pos[k].x, top: pos[k].y, width: Math.max(0, ancho - 4), height: ALTO, borderRadius: mini ? 8 : 12,
          background: fondo, border: p.tipo === 'r' ? `2px solid ${acento}` : 'none',
          opacity: p.tipo === 'v' ? 1 : 1 - 0.5 * (p.tipo === 's' ? sinSil : sinRep)}} />;
      })}
    </div>
  );
};

const Tomas: React.FC<Props> = ({e, alto}) => <Marco e={e} alto={alto}>{(top, h) => <Tiras e={e} top={top} h={h} />}</Marco>;

export const TIPOS_TUTORIAL: Record<string, React.FC<Props>> = {
  carpetas: Carpetas, reels: Reels, archivos: Archivos, pedido: Pedido, conversacion: Conversacion, checklist: Checklist,
  tarjetas: Tarjetas, versiones: Versiones, documento: Documento, comentario: Comentario, tomas: Tomas,
};
