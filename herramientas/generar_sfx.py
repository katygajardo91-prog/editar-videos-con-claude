"""Genera los efectos de sonido del kit con ffmpeg (sintéticos: no usan material de nadie, puedes usarlos libremente).

Uso: python herramientas/generar_sfx.py
Crea en herramientas/sfx/: whoosh.wav, pop.wav, tick.wav, impact.wav (48 kHz, mono).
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
    print("sonidos listos en", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
