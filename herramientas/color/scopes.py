"""Monitores técnicos de un fotograma (PNG 8/16 bits): forma de onda, parade RGB, vectorscopio e histograma, con ffmpeg.
Uso: python herramientas/color/scopes.py <entrada.png> <salida.jpg>
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import FFMPEG as FF

def scopes(entrada, salida):
    fc = ("[0:v]scale=540:960,format=rgb24,split=5[img][a][b][c][d];"
          "[a]format=yuv444p,waveform=m=column:d=overlay:g=green:fl=numbers:s=ire,scale=540:330[w];"
          "[b]format=gbrp,waveform=m=column:d=parade:c=7:g=green:fl=numbers:s=ire,scale=540:330[p];"
          "[c]format=yuv444p,vectorscope=m=color3:g=color:b=0.3:i=0.05,scale=300:300[v];"
          "[d]format=yuv444p,histogram=display_mode=overlay:level_height=120,scale=240:300[h];"
          "[v][h]hstack[vh];[w][p][vh]vstack=inputs=3[sc];[img]pad=540:960[im];[im][sc]hstack")
    subprocess.run([FF, '-v', 'error', '-y', '-i', entrada, '-filter_complex', fc, '-frames:v', '1', salida], check=True)

if __name__ == '__main__':
    scopes(sys.argv[1], sys.argv[2])
