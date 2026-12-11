"""Mide el tono (F0 mediano) y el volumen de cada segmento de una transcripción.

Sirve para separar la voz de quien protagoniza el video de la de otra persona que habla en la toma
(por ejemplo alguien detrás de cámara): suelen tener tonos distintos. Con --hz se da el tono aproximado de la
voz principal (si no, se toma el tono más común del video).

Uso: python herramientas/tono_voz.py <video> <transcripcion.json> [salida.json] [--hz=210]
Imprime una línea por segmento: inicio-fin, F0 mediano, dB RMS, etiqueta (PRINCIPAL / OTRO / ?) y texto.
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG
SR = 16000


def audio(video):
    raw = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-i", video, "-vn",
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def f0_cuadros(x, fmin=80, fmax=400, win=0.04, hop=0.01):
    """F0 por autocorrelación normalizada (tipo YIN simplificado). Devuelve lista de (f0, rms)."""
    n, h = int(win * SR), int(hop * SR)
    lmin, lmax = int(SR / fmax), int(SR / fmin)
    out = []
    for s in range(0, len(x) - n - lmax, h):
        fr = x[s:s + n + lmax]
        a = fr[:n] - fr[:n].mean()
        rms = float(np.sqrt(np.mean(a ** 2)) + 1e-9)
        # diferencia acumulada normalizada (YIN)
        d = np.array([np.sum((a - fr[l:l + n] + fr[l:l + n].mean() * 0) ** 2) for l in range(lmin, lmax)])
        cum = np.cumsum(d) / np.arange(1, len(d) + 1)
        dn = d / (cum + 1e-12)
        idx = np.where(dn < 0.15)[0]
        if len(idx):
            i = idx[0]
            while i + 1 < len(dn) and dn[i + 1] < dn[i]:
                i += 1
            out.append((SR / (lmin + i), rms))
        else:
            out.append((0.0, rms))
    return out


def medir(x, i, f):
    seg = x[int(i * SR):int(f * SR)]
    if len(seg) < SR * 0.15:
        return 0.0, -99.0
    # submuestreo de cuadros para velocidad: hop 20 ms
    c = f0_cuadros(seg, hop=0.02)
    rms_all = np.sqrt(np.mean(seg ** 2)) + 1e-9
    voc = [f for f, r in c if f > 0 and r > rms_all * 0.5]
    f0 = float(np.median(voc)) if len(voc) >= 3 else 0.0
    return f0, float(20 * np.log10(rms_all))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--hz")]
    hz = next((float(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--hz=")), None)
    video, trans = args[0], args[1]
    salida = args[2] if len(args) > 2 else None
    x = audio(video)
    t = json.load(open(trans, encoding="utf-8"))
    medidas = [(s, *medir(x, s["inicio"], s["fin"])) for s in t["segmentos"]]
    if hz is None:  # tono más común entre los segmentos con voz, pesado por duración
        f0s = [(f0, s["fin"] - s["inicio"]) for s, f0, _ in medidas if f0 > 0]
        hz = float(np.median(np.repeat([f for f, _ in f0s], [max(1, int(d * 10)) for _, d in f0s]))) if f0s else 0
    print(f"tono de la voz principal: {hz:.0f} Hz (cambiar con --hz=NNN)")
    res = []
    for s, f0, db in medidas:
        dif = abs(f0 - hz) / hz if hz and f0 > 0 else 1
        et = "PRINCIPAL" if dif < 0.12 else ("OTRO" if f0 > 0 and dif > 0.18 else "?")
        res.append({"inicio": s["inicio"], "fin": s["fin"], "f0": round(f0, 1), "db": round(db, 1),
                    "voz": et, "texto": s["texto"]})
        print(f"[{s['inicio']:7.2f}-{s['fin']:7.2f}] {f0:6.1f} Hz {db:6.1f} dB {et:9s} {s['texto']}")
    if salida:
        json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
