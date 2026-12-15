"""Genera los efectos de sonido del kit con ffmpeg (sintéticos: no usan material de nadie, puedes usarlos libremente).

Uso: python herramientas/generar_sfx.py
Crea en herramientas/sfx/ (48 kHz, mono):
  whoosh, pop, tick, impact           (los de siempre)
  clic, glitch, nivel, notificacion   (interfaz: toques, transición glitch, subir de nivel, mensaje que llega)
De dónde sale cada uno y su licencia: herramientas/SONIDOS.md.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG, HERR

OUT = os.path.join(HERR, "sfx")


def q(*args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    # whoosh: ruido rosa filtrado con envolvente suave
    q("-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.5:sample_rate=48000:amplitude=0.9",
      "-af", "lowpass=f=2600,highpass=f=250,afade=t=in:st=0:d=0.30:curve=exp,afade=t=out:st=0.30:d=0.20:curve=exp,"
             "aecho=0.6:0.4:18:0.3,volume=1.6", os.path.join(OUT, "whoosh.wav"))
    # pop: seno con caída de tono rápida
    q("-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*t*(950-2600*t))*exp(-t*30)':s=48000:d=0.13", os.path.join(OUT, "pop.wav"))
    # tick: clic agudo corto
    q("-f", "lavfi", "-i", "aevalsrc='0.7*sin(2*PI*2400*t)*exp(-t*140)+0.3*sin(2*PI*4800*t)*exp(-t*200)':s=48000:d=0.06",
      os.path.join(OUT, "tick.wav"))
    # impact: golpe grave + ráfaga de ruido
    q("-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*t*(95-70*t))*exp(-t*7)':s=48000:d=0.6",
      "-f", "lavfi", "-i", "anoisesrc=color=brown:duration=0.6:sample_rate=48000:amplitude=0.6",
      "-filter_complex", "[1]afade=t=out:st=0:d=0.25,lowpass=f=1200[n];[0][n]amix=inputs=2:normalize=0,alimiter=limit=0.9",
      os.path.join(OUT, "impact.wav"))
    # clic: toque de interfaz (dos transitorios muy cortos, como un mouse o un botón de pantalla)
    q("-f", "lavfi", "-i", "aevalsrc='(0.8*sin(2*PI*3300*t)*exp(-t*420)+0.5*sin(2*PI*1500*t)*exp(-t*260))"
      "+0.45*gte(t,0.018)*sin(2*PI*2700*(t-0.018))*exp(-(t-0.018)*500)':s=48000:d=0.05",
      "-af", "highpass=f=600", os.path.join(OUT, "clic.wav"))
    # glitch: tartamudeo digital (onda cuadrada que salta de tono en trozos de 25 ms, cortada y triturada)
    q("-f", "lavfi", "-i", "aevalsrc='0.55*sgn(sin(2*PI*t*(180+520*mod(floor(t*40)*7,5))))*lt(mod(t,0.025),0.017)*(1-t/0.36)':s=48000:d=0.36",
      "-f", "lavfi", "-i", "anoisesrc=color=white:duration=0.36:sample_rate=48000:amplitude=0.35",
      "-filter_complex", "[1]volume='lt(mod(t,0.05),0.012)':eval=frame,highpass=f=2000[n];[0][n]amix=inputs=2:normalize=0,"
                         "acrusher=bits=6:mix=0.6,lowpass=f=9000,afade=t=out:st=0.28:d=0.08,alimiter=limit=0.9",
      os.path.join(OUT, "glitch.wav"))
    # nivel: subir de nivel (arpegio que sube: do-mi-sol-do, con brillo)
    notas = [(0.00, 523.25), (0.07, 659.25), (0.14, 783.99), (0.21, 1046.5)]
    expr = "+".join(f"gte(t,{a})*(0.5*sin(2*PI*{f}*(t-{a}))+0.18*sin(2*PI*{2 * f}*(t-{a})))*exp(-(t-{a})*{7 if k == 3 else 14})"
                    for k, (a, f) in enumerate(notas))
    q("-f", "lavfi", "-i", f"aevalsrc='0.55*({expr})':s=48000:d=0.8",
      "-af", "aecho=0.9:0.9:60:0.25,volume=7dB,afade=t=out:st=0.6:d=0.2,alimiter=limit=0.9", os.path.join(OUT, "nivel.wav"))
    # notificacion: dos campanitas (mensaje que llega)
    q("-f", "lavfi", "-i", "aevalsrc='0.5*(sin(2*PI*880*t)+0.25*sin(2*PI*2428*t))*exp(-t*16)"
      "+gte(t,0.11)*0.5*(sin(2*PI*1318.5*(t-0.11))+0.25*sin(2*PI*3639*(t-0.11)))*exp(-(t-0.11)*11)':s=48000:d=0.55",
      "-af", "afade=t=out:st=0.45:d=0.1,alimiter=limit=0.9", os.path.join(OUT, "notificacion.wav"))
    print("sonidos listos en", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
