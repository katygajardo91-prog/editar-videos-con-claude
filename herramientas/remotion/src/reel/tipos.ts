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
  // íconos al costado: fichas con `imagen` (logo de <carpeta de estilo>/logos, pictograma de <carpeta de estilo>/iconos o captura, copiada a public/).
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
  estilo?: Estilo; // look de la persona (ver las fichas en .claude/skills/editar-video/fichas/); todo es opcional
  sfx: {t: number; nombre: Sonido; vol: number}[];
  // ---- formatos nuevos (todo opcional: sin esto, el video se ve igual que siempre) ----
  formato?: 'completo' | 'mitad'; // 'mitad' = persona abajo (fuente hecha con recortar_persona.py) y animaciones arriba
  carpetaEstilo?: string; // «estilo 1» o «estilo 2»: de dónde salen logos, íconos, fuentes y color (lo usan render.py y el editor)
  escenas?: Escena[]; // animaciones a pantalla completa (voz en off) o en la mitad de arriba (formato mitad)
  glitches?: number[]; // segundos con transición glitch (6 cuadros)
};

export type Sonido = 'whoosh' | 'pop' | 'tick' | 'impact' | 'clic' | 'glitch' | 'nivel' | 'notificacion';

// Escena animada (componentes en Escenas.tsx). Tiempos absolutos del video cortado, como todo el plan.
// Los textos son palabras que dijo la persona; los datos de las interfaces de ejemplo son genéricos e inventados.
export type Escena = {
  desde: number; hasta: number;
  zona?: 'completa' | 'arriba'; // por defecto 'completa' (tapa el cuadro); 'arriba' solo en formato mitad
  tipo: 'texto' | 'niveles' | 'diagrama' | 'perfil' | 'mensajes' | 'boton' | 'iconos'
    // estilo tutorial (EscenasTutorial.tsx): explicar un proceso paso a paso
    | 'carpetas' | 'reels' | 'archivos' | 'pedido' | 'conversacion' | 'checklist' | 'tarjetas' | 'versiones' | 'documento'
    | 'comentario' | 'tomas';
  entrada?: 'subir' | 'fundido' | 'corte' | 'glitch'; // 'glitch' agrega una transición glitch en `desde`
  fondo?: string; // fondo CSS de una escena completa (por defecto, el degradado oscuro del estilo)
  titulo?: Marca; // título chico arriba
  lineas?: {texto: string; t: number; acento?: boolean}[]; // texto: líneas grandes que aparecen cuando se dicen
  niveles?: {texto: string; t: number}[]; forma?: 'piramide' | 'escalera'; // niveles: el primero es el de abajo
  nodos?: {texto: string; t: number; icono?: string}[]; // diagrama: pasos unidos con flechas (icono = 'iconos/x.svg')
  perfil?: {nombre: string; usuario: string; bio?: string; iniciales?: string; foto?: string;
    stats?: {valor: string; etiqueta: string; t?: number}[]; boton?: string; botonHecho?: string; tBoton?: number};
  chat?: {titulo: string; mensajes: {texto: string; t: number; de: 'yo' | 'otro'}[]};
  boton?: {texto: string; t: number; sub?: string}; // t = momento del toque
  iconos?: {imagen: string; t: number; texto?: string}[];
  // cursor: x, y en fracción de la zona (0..1), u `objetivo` ('boton' de perfil, mensajes o botón; 'centro') para llegar solo
  cursor?: {t: number; x?: number; y?: number; objetivo?: 'boton' | 'centro'; toque?: boolean}[];
  acercamientos?: {t: number; hasta?: number; escala: number; x: number; y: number}[];
  // ---- estilo tutorial (EscenasTutorial.tsx). Todos los tiempos son `t`, `desde` o `hasta` (así el editor los mueve solos)
  encabezado?: {chico?: string; grande: string; t: number}; // frase de arriba: etiqueta chica + frase grande en cursiva
  ventana?: string; // título de la ventana de app
  logo?: string; // imagen de la app de la que se habla (ej. 'logos/claude.png'), solo si la persona la nombra
  fila?: {texto: string; t: number; activo?: boolean; tacha?: {t: number}; antes?: string}[]; // píldoras abajo
  carpetas?: {texto: string; t: number}[];
  reels?: {t: number; texto?: string; marca?: {t: number}}[]; nota?: {texto: string; t: number};
  archivos?: {texto: string; t: number; ext?: string}[];
  pedido?: {texto: string; t: number; hasta: number; etiqueta?: string}; // se escribe entre t y hasta, y se envía
  conversacion?: {texto: string; t: number; de: 'app' | 'yo'}[];
  checklist?: {titulo?: string; items: {texto: string; t: number; icono?: string}[]; barra?: {texto?: string; t: number; hasta: number}};
  tarjetas?: {titulo: string; t: number; sub?: string; chico?: string; imagen?: string; destacada?: boolean; tacha?: {t: number}}[];
  versiones?: {texto: string; t: number}[]; favorita?: {n: number; t: number};
  documento?: {titulo: string; sub?: string; t: number};
  comentario?: {texto: string; t: number; enviado?: {t: number}; placeholder?: string; boton?: string; listo?: string};
  regalo?: {chico?: string; grande: string; sub?: string; t: number};
  tomas?: {cantidad?: number; t: number; juntar?: {t: number}; sinSilencios?: {t: number}; sinRepeticiones?: {t: number}};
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
  fuentes?: {texto?: string; titulos?: string; titulosCursiva?: string; manuscrita?: string; display?: string; pildora?: string};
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
    pildora?: boolean; // subtítulo dentro de una píldora redondeada (fondo `caja`, por defecto blanco), fuente `fuentes.pildora`
    colorTexto?: string; // color del texto del subtítulo (por defecto el de colorTexto; en píldora, casi negro)
  };
  mitad?: {division?: number; fondo?: [string, string]};
  // animaciones (escenas, píldora destacada): colores vivos; por defecto, el acento con más saturación y luz
  animaciones?: {colores?: string[]}; // formato mitad: línea entre animación y persona (0,5) y colores del degradado
  zoomOrigen?: number; // punto vertical del zoom (fracción del alto, por defecto 0,30: la cara)
  alturas?: {gancho?: number; paneles?: number}; // borde superior del gancho (0,60) y de listas, comparaciones y cierre (0,62); bajarlos si tapan la cara
};
