// Editor de montaje (estilo CapCut). Vista previa en vivo con Remotion Player y el MISMO Reel.tsx del proyecto
// (no se modifica: solo se le pasa un plan distinto). Ver servidor.mjs y tiempos.ts.
import React, {useEffect, useMemo, useRef, useState, useCallback} from 'react';
import {createRoot} from 'react-dom/client';
import {Player, PlayerRef} from '@remotion/player';
import {Reel} from '../../remotion/src/reel/Reel';
import {armar, total, tl2src, planAFuente, planALinea, completar, alternarZoom, nuevoId, Seg, FPS} from './tiempos';

declare const crearColorGL: any;
type Sel = {tipo: 'trozo' | 'icono' | 'sfx'; i: number} | null;

const CERO: Record<string, number> = {brillo:0,contraste:0,saturacion:0,intensidad:0,temperatura:0,tono:0,blancos:0,luces:0,sombras:0,negros:0,nitidez:0,
  vineta:0,vineta_tamano:50,vineta_suavidad:50,piel:0,imperfecciones:0,ojeras:0,arrugas:0};
const COLOR: [string, [string, string, number?, number?][]][] = [
  ['Luz', [['brillo','Brillo'],['contraste','Contraste'],['blancos','Blancos'],['luces','Luces'],['sombras','Sombras'],['negros','Negros']]],
  ['Color', [['saturacion','Saturación'],['intensidad','Intensidad'],['temperatura','Temperatura (− frío · + cálido)'],['tono','Tono (− verde · + magenta)']]],
  ['Detalle y viñeta', [['nitidez','Nitidez',0,100],['vineta','Viñeta (− bordes oscuros · + claros)'],['vineta_tamano','Tamaño viñeta',0,100],['vineta_suavidad','Suavidad viñeta',0,100]]],
  ['Retoque de cara', [['piel','Suavizar piel',0,100],['imperfecciones','Imperfecciones',0,100],['ojeras','Ojeras',0,100],['arrugas','Arrugas',0,100]]],
];
const SONIDOS = ['pop', 'whoosh', 'tick', 'impact', 'clic', 'glitch', 'nivel', 'notificacion'];
// Íconos: fichas con logos o pictogramas de public/iconos/.
const clave = (x: any) => x.imagen ?? x.emoji;
const Ficha: React.FC<{ic: any; alto?: number}> = ({ic, alto = 22}) => ic.imagen
  ? <img src={'/' + ic.imagen} style={{height: alto, width: alto, objectFit: 'contain', background: '#fff', borderRadius: alto * 0.2, verticalAlign: 'middle'}} />
  : <span className="emoji">{ic.emoji}</span>;
const GRAF_NO = new Set(['palabras','gancho','iconos','sfx','tramos','enfasis','punches','blurSalida','ocultarSubs','destellos','video','audio','duracion']);
const fmt = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toFixed(2).padStart(5, '0')}`;
const clon = <T,>(o: T): T => JSON.parse(JSON.stringify(o));
// Pide algo al servidor del editor; si falla, lanza el motivo (antes se perdía y la página quedaba «cargando»).
async function pedir(url: string, datos?: any): Promise<any> {
  let r: Response;
  try { r = await fetch(url, datos ? {method: 'POST', body: JSON.stringify(datos)} : undefined); }
  catch { throw new Error('El editor se cerró en tu computador. Vuelve a abrirlo con «Abrir editor» y recarga esta página.'); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || `Error ${r.status} en ${url}`);
  return j;
}
const fallar = (e: any) => (window as any).editorFallo?.(String(e?.stack || e?.message || e));

function App() {
  const [est, setEst] = useState<any>(null);
  const [segs, setSegs] = useState<Seg[]>([]);
  const [pf, setPf] = useState<any>(null);
  const [aj, setAj] = useState<Record<string, number>>({...CERO});
  const [hist, setHist] = useState<{pasado: any[]; futuro: any[]}>({pasado: [], futuro: []});
  const [vistaSegs, setVistaSegs] = useState<Seg[] | null>(null);
  const [vistaUrl, setVistaUrl] = useState<string>('');
  const [cargando, setCargando] = useState(false);
  const [avance, setAvance] = useState<{paso: string; pct: number} | null>(null);
  const [falloVista, setFalloVista] = useState<string | null>(null);
  const [intento, setIntento] = useState(0);
  const [t, setT] = useState(0);
  const [jugando, setJugando] = useState(false);
  const [pest, setPest] = useState('montaje');
  const [sel, setSel] = useState<Sel>(null);
  const [zoomT, setZoomT] = useState(1);
  const [aviso, setAviso] = useState<any>(null);
  const [sucio, setSucio] = useState(false);
  const [antes, setAntes] = useState(false);
  const player = useRef<PlayerRef>(null);
  const vidColor = useRef<HTMLVideoElement>(null);
  const lienzo = useRef<HTMLCanvasElement>(null);
  const gl = useRef<any>(null);
  const [sinColor, setSinColor] = useState(false);
  const pistas = useRef<HTMLDivElement>(null);
  const lienzoT = useRef<HTMLDivElement>(null);
  const [anchoPistas, setAnchoPistas] = useState(1000);
  const modoColor = pest === 'color';

  // ---------------------------------------------------------------- carga
  useEffect(() => { (async () => {
    const e = await pedir('/api/estado');
    if (!Array.isArray(e.segs) || !e.segs.length) throw new Error('Este reel no tiene cortes guardados. Pídele a Claude Code: «prepara de nuevo el editor de este reel».');
    const segs0: Seg[] = e.segs.map((s: any) => ({...s, id: nuevoId()}));
    e.plan = completar(e.plan || {}, total(armar(segs0)));
    const pf0 = planAFuente(e.plan, armar(segs0));
    setEst(e);
    setSegs(e.edicion?.segs ?? segs0);
    setPf(completar(e.edicion?.pf ?? JSON.parse(JSON.stringify(pf0))));
    setAj({...CERO, ...(e.edicion?.ajustes || {})});
  })().catch(fallar); }, []);
  useEffect(() => { if (est && pf) (window as any).editorListo = true; }, [est, pf]);
  useEffect(() => {
    const ro = new ResizeObserver(() => pistas.current && setAnchoPistas(pistas.current.clientWidth));
    if (pistas.current) ro.observe(pistas.current); return () => ro.disconnect();
  }, [est]);

  // ---------------------------------------------------------------- vista previa (video cortado) — se regenera al cambiar cortes
  useEffect(() => {
    if (!segs.length) return;
    let vivo = true; setCargando(true); setFalloVista(null);
    const mirar = setInterval(() => { pedir('/api/avance').then((a) => vivo && setAvance(a)).catch(() => {}); }, 400);
    const h = setTimeout(async () => {
      try {
        const r = await pedir('/api/vista', {segs});
        if (!vivo) return; setVistaUrl(r.video); setVistaSegs(segs);
      } catch (e: any) { if (vivo) setFalloVista(String(e?.message || e)); }
      finally { if (vivo) { setCargando(false); setAvance(null); } clearInterval(mirar); }
    }, vistaUrl ? 350 : 0);
    return () => { vivo = false; clearTimeout(h); clearInterval(mirar); };
  }, [JSON.stringify(segs.map((s) => [s.a, s.b])), intento]);

  const valores = useMemo(() => (est ? [...new Set<number>(est.segs.map((s: any) => s.zoom))] : [1, 1.18]), [est]);
  const tramos = useMemo(() => armar(segs), [segs]);
  const T = total(tramos);
  const planActual = useMemo(() => (pf && segs.length ? planALinea(pf, segs, vistaUrl, vistaUrl) : null), [pf, segs, vistaUrl]);
  const planVista = useMemo(() => (pf && vistaSegs && vistaUrl ? planALinea(pf, vistaSegs.map((v) => ({...v, zoom: segs.find((s) => s.id === v.id)?.zoom ?? v.zoom})), vistaUrl, vistaUrl) : null), [pf, vistaSegs, vistaUrl, segs]);
  const durVista = planVista ? Math.max(1, Math.round(planVista.duracion * FPS)) : 1;

  // ---------------------------------------------------------------- cambios con deshacer
  const cambiar = useCallback((nSegs: Seg[] | null, nPf: any | null) => {
    setHist((h) => ({pasado: [...h.pasado.slice(-60), {segs, pf}], futuro: []}));
    if (nSegs) setSegs(nSegs); if (nPf) setPf(nPf); setSucio(true);
  }, [segs, pf]);
  const deshacer = () => setHist((h) => { if (!h.pasado.length) return h; const u = h.pasado[h.pasado.length - 1];
    const ahora = {segs, pf}; setSegs(u.segs); setPf(u.pf); return {pasado: h.pasado.slice(0, -1), futuro: [ahora, ...h.futuro]}; });
  const rehacer = () => setHist((h) => { if (!h.futuro.length) return h; const u = h.futuro[0];
    const ahora = {segs, pf}; setSegs(u.segs); setPf(u.pf); return {pasado: [...h.pasado, ahora], futuro: h.futuro.slice(1)}; });

  // ---------------------------------------------------------------- reproducción
  useEffect(() => {
    const p = player.current; if (!p) return;
    const f = (e: any) => { if (!modoColor) setT(e.detail.frame / FPS); };
    const pl = () => setJugando(true), pa = () => setJugando(false);
    p.addEventListener('frameupdate', f); p.addEventListener('play', pl); p.addEventListener('pause', pa);
    return () => { p.removeEventListener('frameupdate', f); p.removeEventListener('play', pl); p.removeEventListener('pause', pa); };
  }, [planVista, modoColor]);
  const ir = (s: number) => {
    const x = Math.max(0, Math.min(s, T - 1 / FPS)); setT(x);
    if (modoColor) { if (vidColor.current) vidColor.current.currentTime = x + 0.001; } else player.current?.seekTo(Math.round(x * FPS));
  };
  useEffect(() => { // si se borró el final, el cursor no puede quedar fuera del video
    if (tramos.length && t > T - 1 / FPS) ir(T);
  }, [T, durVista]);
  const alternar = () => {
    if (modoColor) { const v = vidColor.current!; if (v.paused) v.play(); else v.pause(); }
    else player.current?.toggle();
  };
  useEffect(() => { // al cambiar de modo, mantener el momento
    if (modoColor) { player.current?.pause(); if (vidColor.current) vidColor.current.currentTime = t + 0.001; }
    else { vidColor.current?.pause(); player.current?.seekTo(Math.round(t * FPS)); }
  }, [modoColor]);

  // ---------------------------------------------------------------- color (WebGL sobre el video sin textos)
  const dibujar = useCallback(() => {
    const v = vidColor.current; if (!v || !lienzo.current) return;
    if (gl.current === false) return;                       // este navegador no puede mostrar el color en vivo: el resto del editor sigue
    if (!gl.current) { try { gl.current = crearColorGL(lienzo.current); } catch (e) { console.error(e); gl.current = false; setSinColor(true); return; } }
    if (!gl.current.subir(v)) return;
    const tr = armar(vistaSegs || segs);
    gl.current.dibujar(aj, est?.cara, tl2src(tr, v.currentTime), antes);   // la cara se sigue en tiempo de la fuente
  }, [aj, est, antes, vistaSegs, segs]);
  useEffect(() => { dibujar(); }, [dibujar]);
  useEffect(() => {
    const v = vidColor.current; if (!v || !modoColor) return;
    let corre = true;
    const bucle = () => { if (!corre) return; dibujar(); setT(v.currentTime); if (!v.paused) (v as any).requestVideoFrameCallback ? (v as any).requestVideoFrameCallback(bucle) : requestAnimationFrame(bucle); };
    const on = () => { setJugando(true); bucle(); }, off = () => setJugando(false), sk = () => { dibujar(); setT(v.currentTime); };
    v.addEventListener('play', on); v.addEventListener('pause', off); v.addEventListener('seeked', sk); v.addEventListener('loadeddata', sk);
    return () => { corre = false; v.removeEventListener('play', on); v.removeEventListener('pause', off); v.removeEventListener('seeked', sk); v.removeEventListener('loadeddata', sk); };
  }, [modoColor, dibujar]);

  // ---------------------------------------------------------------- acciones de corte
  const trozoEn = (x: number) => tramos.findIndex((tr) => x >= tr.ini && x < tr.ini + tr.dur);
  const dividir = () => {
    const k = trozoEn(t); if (k < 0) return; const tr = tramos[k]; const s = tr.a + (t - tr.ini);
    if (s - tr.a < 2 / FPS || tr.b - s < 2 / FPS) return;
    const n = [...segs]; n.splice(k, 1, {...segs[k], b: s}, {...segs[k], a: s, id: nuevoId()});
    cambiar(alternarZoom(n, valores), null); setSel({tipo: 'trozo', i: k + 1});
  };
  const eliminar = () => {
    if (!sel) return;
    if (sel.tipo === 'trozo') { if (segs.length < 2) return; const n = segs.filter((_, i) => i !== sel.i); cambiar(alternarZoom(n, valores), null); setSel(null); }
    if (sel.tipo === 'icono') { const p = clon(pf); p.iconos.splice(sel.i, 1); cambiar(null, p); setSel(null); }
    if (sel.tipo === 'sfx') { const p = clon(pf); p.sfx.splice(sel.i, 1); cambiar(null, p); setSel(null); }
  };
  const mover = (i: number, borde: 'a' | 'b', d: number, registrar = true) => {
    const n = segs.map((s) => ({...s})); const s = n[i];
    if (borde === 'a') s.a = Math.min(Math.max(0, s.a + d), s.b - 0.1); else s.b = Math.max(Math.min(est.duracion_fuente, s.b + d), s.a + 0.1);
    if (registrar) cambiar(n, null); else setSegs(n);
  };
  const alargarFinal = (d: number) => mover(segs.length - 1, 'b', d);

  // arrastre de los tiradores
  const arrastre = useRef<any>(null);
  const empezarArrastre = (e: React.MouseEvent, i: number, borde: 'a' | 'b') => {
    e.stopPropagation(); e.preventDefault();
    setHist((h) => ({pasado: [...h.pasado.slice(-60), {segs, pf}], futuro: []}));
    arrastre.current = {x: e.clientX, i, borde, orig: segs.map((s) => ({...s}))};
  };
  useEffect(() => {
    const mv = (e: MouseEvent) => {
      const a = arrastre.current; if (!a) return;
      const d = (e.clientX - a.x) / escala; const n = a.orig.map((s: Seg) => ({...s})); const s = n[a.i];
      if (a.borde === 'a') s.a = Math.min(Math.max(0, a.orig[a.i].a + d), s.b - 0.1); else s.b = Math.max(Math.min(est.duracion_fuente, a.orig[a.i].b + d), s.a + 0.1);
      setSegs(n); setSucio(true);
    };
    const up = () => { arrastre.current = null; };
    window.addEventListener('mousemove', mv); window.addEventListener('mouseup', up);
    return () => { window.removeEventListener('mousemove', mv); window.removeEventListener('mouseup', up); };
  });

  // ---------------------------------------------------------------- íconos, sonidos, textos
  const srcAhora = () => tl2src(tramos, t);
  const editarPf = (f: (p: any) => void) => { const p = clon(pf); f(p); cambiar(null, p); };
  const [fichas, setFichas] = useState<string[]>([]);
  useEffect(() => { pedir('/api/iconos').then(setFichas).catch(() => {}); }, []);
  const agregarIcono = () => editarPf((p) => { p.iconos.push({t: srcAhora(), dur: 2, imagen: fichas.find((f) => f.includes('lightbulb')) ?? fichas[0], lado: p.iconos.length % 2 ? 'der' : 'izq'}); });
  const agregarSonido = () => editarPf((p) => { p.sfx.push({t: srcAhora(), nombre: 'pop', vol: 0.1}); });
  const cambiarPalabra = (i: number, txt: string) => editarPf((p) => {
    const w = p.palabras[i]; const viejo = {i: w.i, f: w.f}; w.p = txt;
    // el gancho usa copias de las mismas palabras: se corrigen también
    for (const pa of p.gancho?.pantallas || []) for (const l of pa.lineas) for (const x of l.palabras) if (x.i === viejo.i && x.f === viejo.f) x.p = txt;
  });

  // ---------------------------------------------------------------- guardar / exportar
  const noSePudo = (titulo: string, e: any) => setAviso({titulo, texto: 'Copia este mensaje y pásaselo a Claude Code:', log: String(e?.message || e)});
  const guardar = async () => { try { await pedir('/api/guardar', {segs, pf, ajustes: aj}); setSucio(false); } catch (e) { noSePudo('No se pudo guardar', e); } };
  const exportar = async () => {
    player.current?.pause(); vidColor.current?.pause();
    const plan = planALinea(pf, segs, 'base.mp4', 'voz.wav');
    try { await pedir('/api/exportar', {segs, pf, ajustes: aj, plan}); } catch (e) { return noSePudo('No se pudo exportar', e); }
    setSucio(false);
    setAviso({titulo: 'Exportando…', texto: 'Lo hace tu computador, sin usar Claude. Puede tardar unos minutos.', log: ''});
    const h = setInterval(async () => {
      let s: any; try { s = await pedir('/api/tarea'); } catch (e) { clearInterval(h); return noSePudo('Se cortó la exportación', e); }
      if (s.estado === 'listo') { clearInterval(h); setAviso({titulo: 'Nueva versión lista', texto: `Quedó en ${s.version}.`, log: s.log.split('\n').slice(-5).join('\n'), ver: true}); }
      else if (s.estado === 'error') { clearInterval(h); setAviso({titulo: 'No se pudo exportar', texto: 'Copia este mensaje y pásaselo a Claude Code:', log: s.log.slice(-2000)}); }
      else setAviso((a: any) => a && {...a, log: s.log.split('\n').slice(-10).join('\n')});
    }, 1500);
  };
  useEffect(() => { const f = (e: BeforeUnloadEvent) => { if (sucio) { e.preventDefault(); e.returnValue = ''; } }; window.addEventListener('beforeunload', f); return () => window.removeEventListener('beforeunload', f); }, [sucio]);

  // ---------------------------------------------------------------- teclado
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement).tagName; if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
      if (e.code === 'Space') { e.preventDefault(); alternar(); }
      else if (e.key === 's' || e.key === 'S') dividir();
      else if (e.key === 'Delete' || e.key === 'Backspace') eliminar();
      else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? rehacer() : deshacer(); }
      else if (e.key === 'ArrowRight') ir(t + (e.shiftKey ? 1 : 1 / FPS));
      else if (e.key === 'ArrowLeft') ir(t - (e.shiftKey ? 1 : 1 / FPS));
      else if (e.key === 'b' || e.key === 'B') setAntes(true);
    };
    const ku = (e: KeyboardEvent) => { if (e.key === 'b' || e.key === 'B') setAntes(false); };
    window.addEventListener('keydown', k); window.addEventListener('keyup', ku);
    return () => { window.removeEventListener('keydown', k); window.removeEventListener('keyup', ku); };
  });

  if (!est || !pf || !planActual) return <div style={{padding: 30}}>Cargando el editor…</div>;
  const escala = Math.max(20, (anchoPistas - 40) / Math.max(T, 1)) * zoomT;
  const X = (s: number) => 20 + s * escala;
  const marcas = []; const paso = escala > 120 ? 0.5 : escala > 50 ? 1 : escala > 25 ? 2 : 5;
  for (let s = 0; s <= T; s += paso) marcas.push(s);
  const clicLinea = (e: React.MouseEvent) => { const r = lienzoT.current!.getBoundingClientRect(); ir((e.clientX - r.left - 20) / escala); };
  // Remotion no deja cambiar este número con el reproductor abierto: va de 16 en 16 y, si sube, se abre uno nuevo (key).
  const pistasAudio = Math.ceil(((planVista?.sfx?.length || 0) + 6) / 16) * 16;
  const graficos = Object.keys(pf).filter((k) => !GRAF_NO.has(k) && Array.isArray(pf[k]) && pf[k].length && typeof pf[k][0] === 'object');
  const iconosTl = planActual.iconos as any[];

  return (
    <div className="app">
      <header>
        <span className="logo">Editor</span><span className="sub">{est.nombre} · montaje final</span>
        <span className="esp" />
        <button onClick={deshacer} disabled={!hist.pasado.length} title="Cmd+Z">↶ Deshacer</button>
        <button onClick={rehacer} disabled={!hist.futuro.length} title="Cmd+Shift+Z">↷ Rehacer</button>
        <button onClick={guardar}>{sucio ? 'Guardar' : 'Guardado'}</button>
        <button className="primario" onClick={exportar}>Exportar nueva versión</button>
      </header>

      <div className="vista">
        <div className="marco">
          {!modoColor && planVista && (
            <Player key={pistasAudio} ref={player} initialFrame={Math.min(durVista - 1, Math.round(t * FPS))} component={Reel as any} inputProps={{plan: planVista}} durationInFrames={durVista} fps={FPS}
              compositionWidth={1080} compositionHeight={1920} style={{width: '100%', height: '100%'}} controls={false} clickToPlay={false} numberOfSharedAudioTags={pistasAudio}
              errorFallback={({error}) => <div style={{padding: 40, fontSize: 34, color: '#fff'}}>No se pudo dibujar la vista previa: {error.message}</div>}
              {...({acknowledgeRemotionLicense: true} as any)} />
          )}
          <canvas ref={lienzo} style={{display: modoColor ? 'block' : 'none'}} />
          <video ref={vidColor} src={vistaUrl ? '/' + vistaUrl : undefined} style={{display: 'none'}} playsInline preload="auto" />
          {modoColor && <div className="pildora">{sinColor ? 'Tu navegador no puede mostrar el color en vivo (prueba con Chrome)' : antes ? 'ANTES (sin tus ajustes)' : 'Color: se muestra el video sin textos'}</div>}
          {cargando && <div className="velo"><div className="caja">{avance?.pct !== undefined && avance.pct < 100 && avance.paso ? avance.paso : 'Actualizando la vista previa'}…
            <progress max={100} value={avance && avance.paso && avance.pct < 99 ? avance.pct : undefined} />{avance && avance.paso && avance.pct < 99 ? `${avance.pct} %` : ''}</div></div>}
          {!cargando && falloVista && <div className="velo"><div className="caja">No se pudo crear la vista previa<pre>{falloVista}</pre><button onClick={() => setIntento((n) => n + 1)}>Intentar de nuevo</button></div></div>}
        </div>
      </div>

      <aside>
        <div className="pestanas">
          {[['montaje', 'Cortes'], ['iconos', 'Íconos'], ['sonidos', 'Sonidos'], ['textos', 'Textos'], ['color', 'Color y retoque']].map(([k, n]) => (
            <button key={k} className={pest === k ? 'on' : ''} onClick={() => setPest(k)}>{n}</button>
          ))}
        </div>
        <div className="cuerpo">
          {pest === 'montaje' && (<>
            <p className="nota">Mueve el cursor blanco y aprieta <b>Dividir</b> (tecla <kbd>S</kbd>) para picar el clip, como la navaja de CapCut. Selecciona un trozo y aprieta <b>Eliminar</b> (<kbd>Supr</kbd>) para sacarlo. Arrastra los bordes blancos del trozo seleccionado para recortarlo o alargarlo.</p>
            <div className="botones">
              <button onClick={dividir}>✂ Dividir en el cursor</button>
              <button className="peligro" onClick={eliminar} disabled={sel?.tipo !== 'trozo'}>🗑 Eliminar trozo</button>
            </div>
            {sel?.tipo === 'trozo' && segs[sel.i] && (<>
              <h4>Trozo {sel.i + 1} de {segs.length}</h4>
              <p className="nota">Dura {(tramos[sel.i].dur).toFixed(2)} s · del segundo {segs[sel.i].a.toFixed(2)} al {segs[sel.i].b.toFixed(2)} de la grabación.</p>
              <div className="botones">
                <span className="nota" style={{width: 52}}>Inicio</span>
                <button className="chico" onClick={() => mover(sel.i, 'a', -0.05)}>−0,05 s</button><button className="chico" onClick={() => mover(sel.i, 'a', 0.05)}>+0,05 s</button>
              </div>
              <div className="botones">
                <span className="nota" style={{width: 52}}>Final</span>
                <button className="chico" onClick={() => mover(sel.i, 'b', -0.05)}>−0,05 s</button><button className="chico" onClick={() => mover(sel.i, 'b', 0.05)}>+0,05 s</button>
              </div>
            </>)}
            <h4>Final del video</h4>
            <p className="nota">Si el final queda muy cortado, alárgalo (usa lo que sigue de la grabación).</p>
            <div className="botones">
              <button onClick={() => alargarFinal(0.25)}>+0,25 s</button><button onClick={() => alargarFinal(0.5)}>+0,5 s</button>
              <button onClick={() => alargarFinal(-0.25)}>−0,25 s</button>
            </div>
            <p className="nota">Duración total: {T.toFixed(2)} s · {segs.length} trozos. Los subtítulos, íconos, gráficos y sonidos siguen pegados a lo que dices.</p>
          </>)}

          {pest === 'iconos' && (<>
            <p className="nota">Los íconos que aparecen al costado. Clic en el tiempo para ir a ese momento.</p>
            <div className="botones"><button onClick={agregarIcono} disabled={!fichas.length}>＋ Agregar ícono en el cursor</button></div>
            {!fichas.length && <p className="nota">Todavía no tienes íconos. Pídele a Claude, por ejemplo: «agrega los íconos idea, reloj y teléfono a mi estilo 1», o copia tus propios PNG o SVG en la carpeta «estilo 1/iconos». Después recarga esta página.</p>}
            {pf.iconos.map((ic: any, i: number) => {
              const tl = (planActual.iconos as any[]).find((x) => clave(x) === clave(ic) && Math.abs(tl2src(tramos, x.t) - ic.t) < 0.02);
              const esSel = sel?.tipo === 'icono' && sel.i === i;
              return (<div key={i} className={'item' + (esSel ? ' sel' : '')} onClick={() => setSel({tipo: 'icono', i})}>
                <span className="t" onClick={() => tl && ir(tl.t + 0.3)}>{tl ? fmt(tl.t) : 'cortado'}</span>
                <Ficha ic={ic} />
                <select value={ic.lado} onChange={(e) => editarPf((p) => { p.iconos[i].lado = e.target.value; })}><option value="izq">izquierda</option><option value="der">derecha</option></select>
                <button className="chico" title="Mover al cursor" onClick={() => editarPf((p) => { p.iconos[i].t = srcAhora(); })}>⇤ cursor</button>
                <button className="chico peligro" onClick={(e) => { e.stopPropagation(); editarPf((p) => { p.iconos.splice(i, 1); }); setSel(null); }}>Quitar</button>
              </div>);
            })}
            {sel?.tipo === 'icono' && pf.iconos[sel.i] && (<>
              <h4>Cambiar el ícono seleccionado</h4>
              <div className="paleta">{fichas.map((f) => <button key={f} title={f.replace('iconos/', '').replace(/\.\w+$/, '')}
                onClick={() => editarPf((p) => { p.iconos[sel.i].imagen = f; delete p.iconos[sel.i].emoji; delete p.iconos[sel.i].cubrir; })}><Ficha ic={{imagen: f}} alto={30} /></button>)}</div>
              <p className="nota">Logos y dibujos de tu biblioteca (logos/ e iconos/ de tus carpetas «estilo 1» y «estilo 2»).</p>
              <div className="fila"><label>Duración en pantalla</label><span className="num">{pf.iconos[sel.i].dur.toFixed(1)} s</span>
                <input type="range" min={0.5} max={3} step={0.1} value={pf.iconos[sel.i].dur} onChange={(e) => editarPf((p) => { p.iconos[sel.i].dur = +e.target.value; })} /></div>
            </>)}
          </>)}

          {pest === 'sonidos' && (<>
            <p className="nota">Efectos de sonido. El volumen se mantiene muy por debajo de tu voz.</p>
            <div className="botones"><button onClick={agregarSonido}>＋ Agregar sonido en el cursor</button></div>
            {pf.sfx.map((s: any, i: number) => {
              const tl = (planActual.sfx as any[]).find((x) => x.nombre === s.nombre && Math.abs(tl2src(tramos, x.t) - s.t) < 0.02);
              return (<div key={i} className={'item' + (sel?.tipo === 'sfx' && sel.i === i ? ' sel' : '')} onClick={() => setSel({tipo: 'sfx', i})}>
                <span className="t" onClick={() => tl && ir(Math.max(0, tl.t - 0.5))}>{tl ? fmt(tl.t) : 'cortado'}</span>
                <select value={s.nombre} onChange={(e) => editarPf((p) => { p.sfx[i].nombre = e.target.value; })}>{SONIDOS.map((n) => <option key={n}>{n}</option>)}</select>
                <input type="range" min={0.02} max={0.3} step={0.01} value={s.vol} title="volumen" style={{flex: 1, accentColor: 'var(--acento)'}} onChange={(e) => editarPf((p) => { p.sfx[i].vol = +e.target.value; })} />
                <button className="chico" title="Mover al cursor" onClick={() => editarPf((p) => { p.sfx[i].t = srcAhora(); })}>⇤</button>
                <button className="chico peligro" onClick={(e) => { e.stopPropagation(); editarPf((p) => { p.sfx.splice(i, 1); }); setSel(null); }}>Quitar</button>
              </div>);
            })}
          </>)}

          {pest === 'textos' && (<>
            <h4>Subtítulos</h4>
            <p className="nota">Corrige el texto de una palabra. Clic en una palabra para ir a ese momento.</p>
            <div className="palabras">
              {pf.palabras.map((w: any, i: number) => {
                const tl = planActual.palabras.find((x: any) => Math.abs(tl2src(tramos, x.i) - w.i) < 0.02 && x.p === w.p);
                const orig = est.plan.palabras[i]?.p;
                return <input key={i} size={Math.max(2, w.p.length)} value={w.p} className={(w.p !== orig ? 'mod ' : '') + (tl && t >= tl.i && t < tl.f + 0.05 ? 'ahora' : '')}
                  style={{opacity: tl ? 1 : 0.35}} title={tl ? '' : 'Esta palabra quedó cortada'} onFocus={() => tl && ir(tl.i + 0.01)} onChange={(e) => cambiarPalabra(i, e.target.value)} />;
              })}
            </div>
            {graficos.map((k) => (
              <div key={k}>
                <h4>{({listas: 'Listas', comparaciones: 'Comparaciones', tarjetasGrandes: 'Tarjetas', tarjetasSeccion: 'Tarjetas de sección'} as any)[k] || k}</h4>
                {pf[k].map((el: any, j: number) => <CamposTexto key={j} el={el} onCambio={(ruta, v) => editarPf((p) => { let o = p[k][j]; for (const r of ruta.slice(0, -1)) o = o[r]; o[ruta[ruta.length - 1]] = v; })}
                  onIr={() => { const x = (planActual[k] as any[])[j]; const s = x?.desde ?? x?.t; if (s !== undefined) ir(s + 0.3); }} />)}
              </div>
            ))}
          </>)}

          {modoColor && (<>
            <p className="nota">0 en todo = como lo dejó Claude. Doble clic en una barra la vuelve a 0. Mantén la tecla <kbd>B</kbd> para ver el antes. Al exportar, textos, gráficos e íconos no se colorean.</p>
            {COLOR.map(([g, filas]) => (
              <div key={g}>
                <h4><span>{g}</span><a onClick={() => { const n = {...aj}; for (const f of filas) n[f[0]] = CERO[f[0]]; setAj(n); setSucio(true); }}>Restablecer</a></h4>
                {filas.map(([k, n, mn = -100, mx = 100]) => (
                  <div key={k} className={'fila' + (aj[k] !== CERO[k] ? ' cambiada' : '')}>
                    <label onDoubleClick={() => { setAj({...aj, [k]: CERO[k]}); setSucio(true); }}>{n}</label><span className="num">{aj[k]}</span>
                    <input type="range" min={mn} max={mx} value={aj[k]} onDoubleClick={() => { setAj({...aj, [k]: CERO[k]}); setSucio(true); }} onChange={(e) => { setAj({...aj, [k]: +e.target.value}); setSucio(true); }} />
                  </div>
                ))}
              </div>
            ))}
          </>)}
        </div>
      </aside>

      <div className="linea">
        <div className="barra">
          <button className="play" onClick={alternar}>{jugando ? '❚❚' : '▶'}</button>
          <span className="tiempo">{fmt(t)} / {fmt(T)}</span>
          <button onClick={dividir} title="S">✂ Dividir</button>
          <button className="peligro" onClick={eliminar} disabled={!sel} title="Supr">🗑 Eliminar</button>
          <span style={{flex: 1}} />
          <span className="nota" style={{margin: 0}}>Zoom</span>
          <input type="range" min={1} max={8} step={0.25} value={zoomT} onChange={(e) => setZoomT(+e.target.value)} style={{width: 120, accentColor: 'var(--acento)'}} />
        </div>
        <div className="pistas" ref={pistas}>
          <div className="lienzoT" ref={lienzoT} style={{width: X(T) + 40}}>
            <div className="regla" onMouseDown={clicLinea}>{marcas.map((s) => <span key={s} style={{left: X(s)}}>{fmt(s).replace(/\.\d+$/, '')}</span>)}</div>
            <div className="pista video" onMouseDown={clicLinea}>
              {tramos.map((tr, i) => (
                <div key={tr.id} className={'trozo' + (sel?.tipo === 'trozo' && sel.i === i ? ' sel' : '')} style={{left: X(tr.ini), width: Math.max(4, tr.dur * escala - 2)}}
                  onMouseDown={(e) => { e.stopPropagation(); setSel({tipo: 'trozo', i}); clicLinea(e as any); }}>
                  {tr.dur * escala > 50 ? `${tr.dur.toFixed(1)} s` : ''}
                  {sel?.tipo === 'trozo' && sel.i === i && (<>
                    <div className="tirador izq" onMouseDown={(e) => empezarArrastre(e, i, 'a')} title="Arrastra para recortar el inicio" />
                    <div className="tirador der" onMouseDown={(e) => empezarArrastre(e, i, 'b')} title="Arrastra para recortar o alargar el final" />
                  </>)}
                </div>
              ))}
            </div>
            <div className="pista" onMouseDown={clicLinea}>
              {planActual.palabras.map((w: any, i: number) => (
                <div key={i} className={'ficha' + (planActual.enfasis.includes(i) ? ' enf' : '')} style={{left: X(w.i), width: Math.max(3, (w.f - w.i) * escala - 1)}}>{w.p}</div>
              ))}
            </div>
            <div className="pista" onMouseDown={clicLinea}>
              {iconosTl.map((ic, i) => {
                const idx = pf.iconos.findIndex((x: any) => clave(x) === clave(ic) && Math.abs(x.t - tl2src(tramos, ic.t)) < 0.02);
                return <span key={i} className={'marca' + (sel?.tipo === 'icono' && sel.i === idx ? ' sel' : '')} style={{left: X(ic.t)}} title="ícono"
                  onMouseDown={(e) => { e.stopPropagation(); setSel({tipo: 'icono', i: idx}); setPest('iconos'); ir(ic.t + 0.3); }}><Ficha ic={ic} alto={16} /></span>;
              })}
              {(planActual.sfx as any[]).map((s, i) => {
                const idx = pf.sfx.findIndex((x: any) => x.nombre === s.nombre && Math.abs(x.t - tl2src(tramos, s.t)) < 0.02);
                return <span key={'s' + i} className={'marca' + (sel?.tipo === 'sfx' && sel.i === idx ? ' sel' : '')} style={{left: X(s.t), top: 14, fontSize: 11}} title={'sonido: ' + s.nombre}
                  onMouseDown={(e) => { e.stopPropagation(); setSel({tipo: 'sfx', i: idx}); setPest('sonidos'); ir(Math.max(0, s.t - 0.5)); }}>🔊</span>;
              })}
            </div>
            <div className="pista" onMouseDown={clicLinea}>
              {graficos.flatMap((k) => (planActual[k] as any[]).map((g, j) => (
                <div key={k + j} className="bloque" style={{left: X(g.desde ?? g.t ?? 0), width: Math.max(4, ((g.hasta ?? (g.t ?? 0) + (g.dur ?? 1)) - (g.desde ?? g.t ?? 0)) * escala - 1)}}>{k === 'comparaciones' ? 'comparación' : [g.titulo, g.titulo?.texto, g.grande?.texto, g.grande, k].find((x) => typeof x === 'string')}</div>
              )))}
              {(planActual.gancho?.pantallas || []).map((g: any, j: number) => <div key={'g' + j} className="bloque" style={{left: X(g.desde), width: Math.max(4, (g.hasta - g.desde) * escala - 1), background: '#4d3a20', borderColor: '#8a6a32'}}>gancho</div>)}
            </div>
            <div className="cabezal" style={{left: X(t)}} />
          </div>
        </div>
      </div>

      {aviso && (
        <div id="aviso"><div className="caja">
          <h3>{aviso.titulo}</h3><p>{aviso.texto}</p>
          {aviso.log !== undefined && <pre>{aviso.log || '…'}</pre>}
          <div className="botones">
            {aviso.ver && <button className="primario" onClick={() => window.open('/resultado', '_blank')}>Ver la nueva versión</button>}
            <button onClick={() => setAviso(null)}>{aviso.titulo === 'Exportando…' ? 'Seguir editando mientras tanto' : 'Cerrar'}</button>
          </div>
        </div></div>
      )}
    </div>
  );
}

// Ajustes internos de los gráficos (no son textos del video): no se muestran para editar.
const NO_TEXTO = new Set(['lado', 'nombre', 'tipo', 'zona', 'entrada', 'forma', 'imagen', 'icono', 'logo', 'foto', 'fondo', 'color', 'de', 'objetivo', 'op', 'antes', 'ext', 'emoji', 'archivo', 'video']);

function CamposTexto({el, onCambio, onIr}: {el: any; onCambio: (ruta: (string | number)[], v: string) => void; onIr: () => void}) {
  const campos: [(string | number)[], string][] = [];
  const caminar = (o: any, ruta: (string | number)[]) => {
    for (const k of Object.keys(o)) {
      if (NO_TEXTO.has(k)) continue;
      if (typeof o[k] === 'string') campos.push([[...ruta, k], o[k]]);
      else if (o[k] && typeof o[k] === 'object') caminar(o[k], [...ruta, Array.isArray(o) ? +k : k]);
    }
  };
  caminar(el, []);
  return (<div className="item" style={{flexDirection: 'column', alignItems: 'stretch'}}>
    <a className="nota" style={{margin: 0, cursor: 'pointer'}} onClick={onIr}>Ir a este gráfico →</a>
    {campos.map(([ruta, v]) => <input key={ruta.join('.')} className="campo" value={v} onChange={(e) => onCambio(ruta, e.target.value)} />)}
  </div>);
}

// Si la pantalla falla mientras se edita, se muestra el motivo (nunca una pantalla negra).
class Red extends React.Component<{children: React.ReactNode}, {e: any}> {
  state = {e: null as any};
  static getDerivedStateFromError(e: any) { return {e}; }
  render() {
    if (!this.state.e) return this.props.children;
    return (<div className="fallo"><h3>El editor tuvo un problema</h3>
      <p>Recarga la página: lo último que guardaste sigue ahí. Si vuelve a pasar, copia este mensaje y pégaselo a Claude Code:</p>
      <pre>{String(this.state.e?.stack || this.state.e)}</pre><button onClick={() => location.reload()}>Recargar</button></div>);
  }
}
createRoot(document.getElementById('raiz')!).render(<Red><App /></Red>);
