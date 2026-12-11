// Color, luz y retoque en WebGL2. MISMA matemática que herramientas/editor/ajustes.py (exportación):
// si cambias una fórmula aquí, cámbiala igual allá.
// Uso: const c = crearColorGL(canvas); c.subir(video); c.dibujar(ajustes, cara, tiempoCara, antes)
(function () {
const VS = `#version 300 es
in vec2 a; void main(){ gl_Position = vec4(a,0.,1.); }`;
const FS = `#version 300 es
precision highp float; precision highp int;
uniform sampler2D uT; uniform ivec2 uSize; uniform bool uBypass, uRet;
uniform float uBr,uCo,uSa,uIn,uTe,uTo,uBl,uLu,uSo,uNe,uNi,uVi,uVt,uVs,uPi,uIm,uOj,uAr;
uniform vec4 uCaja, uOjos; uniform vec3 uMu; uniform mat3 uInv; uniform float uPielY;
uniform ivec2 uTin[8], uTout[8], uTr2[8];
out vec4 o;
vec3 px(ivec2 p){ return texelFetch(uT, clamp(p, ivec2(0), uSize - 1), 0).rgb; }
float luma(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }
float fl(float t){ return t > .008856 ? pow(t, 1./3.) : 7.787*t + 16./116.; }
vec3 lab(vec3 s){
  vec3 c = mix(s/12.92, pow((s+.055)/1.055, vec3(2.4)), step(vec3(.04045), s));
  float X = (c.r*.4124 + c.g*.3576 + c.b*.1805)/.95047, Y = c.r*.2126 + c.g*.7152 + c.b*.0722, Z = (c.r*.0193 + c.g*.1192 + c.b*.9505)/1.08883;
  float fx = fl(X), fy = fl(Y), fz = fl(Z);
  return vec3(116.*fy - 16., 500.*(fx-fy), 200.*(fy-fz));
}
void main(){
  ivec2 p = ivec2(int(gl_FragCoord.x), uSize.y - 1 - int(gl_FragCoord.y));
  vec3 c0 = px(p);
  if (uBypass) { o = vec4(c0, 1.); return; }
  vec3 x = c0; float M = 0.;
  float W = float(uSize.x), H = float(uSize.y); vec2 q = vec2(p);
  if (uRet) {
    float fw = uCaja.z*W, fh = uCaja.w*H, cx = (uCaja.x + uCaja.z/2.)*W, cy = (uCaja.y + uCaja.w/2.)*H;
    float ex = (q.x-cx)/(.85*fw), ey = (q.y-(cy+.15*fh))/(1.05*fh);
    float R = 1. - smoothstep(.8, 1.15, sqrt(ex*ex + ey*ey));
    vec3 sIn = vec3(0.), sOut = vec3(0.), sw = vec3(0.); float wsum = 0.;
    for (int i = 0; i < 8; i++) {
      vec3 a = px(p + uTin[i]); vec3 b = px(p + uTout[i]);
      sIn += a; sOut += b;
      vec3 da = a - c0, db = b - c0;
      float wa = exp(-dot(da,da)/(2.*.06*.06)), wb = exp(-dot(db,db)/(2.*.06*.06));
      sw += wa*a + wb*b; wsum += wa + wb;
    }
    vec3 media = (c0 + sIn + sOut)/17., mediaIn = sIn/8.;
    vec3 suave = (c0 + sw)/(1. + wsum);
    vec3 d = lab(media) - uMu;
    float md = sqrt(max(dot(d, uInv*d), 0.));
    M = clamp((3. - md)/1.2, 0., 1.) * R;
    float Yc = luma(c0), Ym = luma(media);
    if (uPi > 0.) { float k = uPi*M*.85; x = x + k*(suave - x) + k*.3*(c0 - mediaIn); }
    vec3 dc = lab(c0) - uMu;
    float Mc = clamp((4. - sqrt(max(dot(dc, uInv*dc), 0.)))/1.2, 0., 1.);
    if (uIm > 0.) {
      float dd = Ym - Yc, corta = 1. - smoothstep(.06, .12, dd);
      float hueco = clamp(dd*8., 0., 1.)*corta;
      x = x + uIm*M*Mc*max(dd - .01, 0.)*corta;
      x = x + (media - x)*uIm*M*Mc*hueco*.7;
    }
    if (uAr > 0.) {
      vec3 m2 = vec3(0.); for (int i = 0; i < 8; i++) m2 += px(p + uTr2[i]); m2 /= 8.;
      float d2 = luma(m2) - Yc;
      x = x + uAr*M*Mc*max(d2, 0.)*(1. - smoothstep(.08, .16, d2))*.8;
    }
    if (uOj > 0.) {
      for (int e = 0; e < 2; e++) {
        vec2 ojo = e == 0 ? uOjos.xy : uOjos.zw;
        float dx = (q.x - ojo.x*W)/(.13*fw), dy = (q.y - (ojo.y*H + .13*fh))/(.06*fh);
        float E = 1. - smoothstep(.5, 1., sqrt(dx*dx + dy*dy));
        float dO = uPielY - Yc; float sube = uOj*E*max(dO, 0.)*(1. - smoothstep(.18, .30, dO))*.8;
        x += sube; x.r += sube*.1;
      }
    }
  }
  x.r += .05*uTe; x.b -= .05*uTe;
  x.g -= .04*uTo; x.r += .01*uTo; x.b += .01*uTo;
  x = clamp(x, 0., 1.);
  if (uBr != 0.) x = pow(x, vec3(exp(-.55*uBr)));
  x = (x - .5)*(1. + .5*uCo) + .5;
  float Y = luma(clamp(x, 0., 1.));
  float dY = .18*(uBl*smoothstep(.55, 1., Y) + uLu*exp(-pow((Y-.68)/.16, 2.)) + uSo*exp(-pow((Y-.30)/.16, 2.))) + .12*uNe*(1. - smoothstep(0., .3, Y));
  x += dY;
  Y = luma(x);
  x = Y + (x - Y)*(1. + uSa);
  float sat = max(x.r, max(x.g, x.b)) - min(x.r, min(x.g, x.b));
  float kv = 1. + uIn*clamp(1. - sat*2., .2, 1.)*(1. - .5*M);
  x = Y + (x - Y)*kv;
  if (uNi != 0.) {
    vec3 b4 = (px(p + ivec2(1,0)) + px(p + ivec2(-1,0)) + px(p + ivec2(0,1)) + px(p + ivec2(0,-1)))/4.;
    x = x + uNi*(c0 - b4);
  }
  if (uVi != 0.) {
    float d = sqrt(pow((q.x + .5)/W - .5, 2.) + pow((q.y + .5)/H - .5, 2.))*1.414;
    float inner = .25 + .6*uVt, outer = inner + .15 + .6*uVs;
    float wv = smoothstep(inner, outer, d);
    if (uVi < 0.) x = x*(1. - (-uVi)*.85*wv); else x = x + (1. - x)*uVi*.8*wv;
  }
  o = vec4(clamp(x, 0., 1.), 1.);
}`;

const MAPA = {brillo:'uBr',contraste:'uCo',saturacion:'uSa',intensidad:'uIn',temperatura:'uTe',tono:'uTo',blancos:'uBl',luces:'uLu',sombras:'uSo',
  negros:'uNe',nitidez:'uNi',vineta:'uVi',vineta_tamano:'uVt',vineta_suavidad:'uVs',piel:'uPi',imperfecciones:'uIm',ojeras:'uOj',arrugas:'uAr'};
// misma interpolación que ajustes.cara_en()
function caraEn(cara, t) {
  const ms = cara && cara.muestras; if (!ms || !ms.length) return null;
  if (t <= ms[0].t) return ms[0]; if (t >= ms[ms.length-1].t) return ms[ms.length-1];
  const i = ms.findIndex((m) => m.t >= t); const a = ms[i-1], b = ms[i], k = (t - a.t)/Math.max(b.t - a.t, 1e-6);
  return {caja: a.caja.map((v, j) => v + (b.caja[j]-v)*k), ojos: a.ojos.map((v, j) => v + (b.ojos[j]-v)*k)};
}
// mismos anillos que ajustes.anillo()
const anillo = (r, n = 8, fase = 0) => Array.from({length: n}, (_, k) => [Math.floor(r*Math.cos(2*Math.PI*k/n + fase) + .5), Math.floor(r*Math.sin(2*Math.PI*k/n + fase) + .5)]);

window.crearColorGL = function (lienzo) {
  const gl = lienzo.getContext('webgl2', {preserveDrawingBuffer: true, premultipliedAlpha: false});
  const compilar = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, compilar(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, compilar(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
  const la = gl.getAttribLocation(prog, 'a'); gl.enableVertexAttribArray(la); gl.vertexAttribPointer(la, 2, gl.FLOAT, false, 0, 0);
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  const U = (n) => gl.getUniformLocation(prog, n);
  let hay = false;
  return {
    subir(video) {
      if (video.readyState < 2) return false;
      if (lienzo.width !== video.videoWidth) { lienzo.width = video.videoWidth; lienzo.height = video.videoHeight; }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, video); hay = true; return true;
    },
    dibujar(A, cara, t, antes) {
      if (!hay) return;
      const W = lienzo.width, H = lienzo.height;
      gl.viewport(0, 0, W, H);
      gl.uniform2i(U('uSize'), W, H);
      gl.uniform1i(U('uBypass'), antes ? 1 : 0);
      for (const k in MAPA) gl.uniform1f(U(MAPA[k]), (A[k] || 0)/100);
      const f = caraEn(cara, t), piel = cara && cara.piel;
      const ret = !!(f && piel && (A.piel > 0 || A.imperfecciones > 0 || A.ojeras > 0 || A.arrugas > 0));
      gl.uniform1i(U('uRet'), ret ? 1 : 0);
      if (ret) {
        gl.uniform4fv(U('uCaja'), f.caja); gl.uniform4fv(U('uOjos'), f.ojos);
        gl.uniform3fv(U('uMu'), piel.media); gl.uniformMatrix3fv(U('uInv'), false, piel.inv_cov.flat()); gl.uniform1f(U('uPielY'), piel.luma);
        const fw = f.caja[2]*W, r1 = Math.max(2, Math.floor(.035*fw + .5)), r2 = Math.max(3, Math.floor(.08*fw + .5));
        gl.uniform2iv(U('uTin'), anillo(r1*.5, 8, .39).flat()); gl.uniform2iv(U('uTout'), anillo(r1, 8).flat()); gl.uniform2iv(U('uTr2'), anillo(r2, 8, .2).flat());
      }
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    },
  };
};
})();
