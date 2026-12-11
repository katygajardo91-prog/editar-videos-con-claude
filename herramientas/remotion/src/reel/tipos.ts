export type Palabra = {p: string; i: number; f: number; tramo: number};
export type Marca = {texto: string; t: number};

export type Plan = {
  video: string;
  audio: string;
  duracion: number;
  tramos: {inicio: number; dur: number; zoom: number}[];
  palabras: Palabra[];
  enfasis: number[]; // índices de palabras destacadas
  punches: number[]; // tiempos de punch-in
  blurSalida: number[];
  ocultarSubs: [number, number][];
  gancho?: {pantallas: {desde: number; hasta: number; lineas: {palabras: Palabra[]; grande?: boolean; tam?: number}[]}[]};
  // íconos al costado: fichas con `imagen` (logo de estilo/logos, pictograma de estilo/iconos o captura, copiada a public/).
  // `emoji` es opcional (solo si el estilo de la persona los permite).
  iconos: {t: number; dur: number; lado: 'izq' | 'der'; imagen?: string; cubrir?: boolean; fondo?: string; tam?: number; centro?: number; emoji?: string}[];
  datos?: DatoT[]; // datos laterales: palabras o cifras dichas, en un panel al costado
  listas: {desde: number; hasta: number; titulo: string; items: Marca[]}[];
  comparaciones: {desde: number; hasta: number; a: Marca; o: Marca; b: Marca}[];
  tarjetasGrandes: {desde: number; hasta: number; etiqueta: string; grande: string; emoji: string}[];
  tarjetasSeccion: {desde: number; hasta: number; chico: Marca; grande: Marca}[];
  destellos: number[];
  // llamado a la acción: panel superpuesto con las palabras exactas de la persona (opcional)
  cta?: {desde: number; hasta: number; pregunta?: Marca; texto: Marca; emoji: string}[];
  acento?: string; // color de acento del video (lo mide herramientas/acento.py)
  estilo?: Estilo; // look de la persona (ver .claude/skills/editar-video/mi-estilo.md); todo es opcional
  sfx: {t: number; nombre: 'whoosh' | 'pop' | 'tick' | 'impact'; vol: number}[];
};


// Dato lateral: palabras o cifras dichas en el video, en un panel de vidrio, armado como cálculo
export type DatoT = {
  t: number; dur: number; lado: 'izq' | 'der';
  arriba?: number; // borde superior en fracción del alto; por defecto 0,74 (debajo de los subtítulos, nunca sobre la cara)
  logo?: string; logoAlto?: number; // logo de la marca nombrada (public/logos/…), arriba del texto
  etiqueta?: string; // texto chico en mayúsculas (palabras dichas)
  partes: {texto: string; t: number; op?: '+' | '=' | '≠' | '→' | '×'}[];
  numero?: {valor: number; t: number; prefijo?: string; sufijo?: string; decimales?: number}; // solo cifras dichas
};

// Look de la persona. Lo que falte usa el valor por defecto (neutro). Las fuentes son archivos en public/fonts/.
export type Estilo = {
  fuentes?: {texto?: string; titulos?: string; titulosCursiva?: string; manuscrita?: string};
  colorTexto?: string; // texto de subtítulos y paneles (por defecto blanco)
  subtitulos?: {
    alto?: number; // centro vertical, fracción del alto (por defecto 0,68: debajo de la cara)
    tam?: number; // px en lienzo 1080x1920 (por defecto 64)
    peso?: number; // 400–900 (por defecto 600)
    mayusculas?: boolean;
    caja?: string; // color de caja detrás del texto (ej. 'rgba(0,0,0,0.55)'); sin caja si no se da
    palabras?: number; // máx. palabras por bloque (por defecto 3)
    caracteres?: number; // máx. caracteres por bloque (por defecto 16)
    enfasisTam?: number; // tamaño de la palabra destacada (por defecto 150)
    enfasisColor?: string; // 'acento' o un color (por defecto blanco)
    sombra?: boolean; // sombra suave para leer sobre fondos claros (por defecto sí)
  };
  zoomOrigen?: number; // punto vertical del zoom (fracción del alto, por defecto 0,30: la cara)
  alturas?: {gancho?: number; paneles?: number}; // borde superior del gancho (0,60) y de listas, comparaciones y cierre (0,62); bajarlos si tapan la cara
};
