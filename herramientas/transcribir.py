"""Transcribe un video con faster-whisper y guarda timestamps por palabra en JSON.

Uso: python herramientas/transcribir.py <video> <salida.json> [modelo=medium] [idioma=es]
Extrae el audio a WAV 16 kHz mono con el ffmpeg del proyecto antes de transcribir.
"""
import json
import os
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FFMPEG


def main():
    video, salida = sys.argv[1], sys.argv[2]
    modelo = sys.argv[3] if len(sys.argv) > 3 else "medium"
    idioma = sys.argv[4] if len(sys.argv) > 4 else "es"
    # Audio a float32 16 kHz mono vía ffmpeg (evita depender de la versión de PyAV)
    raw = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-i", video, "-vn",
                          "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    if True:
        model = WhisperModel(modelo, device="cpu", compute_type="int8")
        segs, info = model.transcribe(audio, language=idioma, word_timestamps=True,
                                      vad_filter=False, beam_size=5,
                                      condition_on_previous_text=False)
        out = {"duracion": info.duration, "segmentos": []}
        for s in segs:
            out["segmentos"].append({
                "inicio": round(s.start, 3), "fin": round(s.end, 3), "texto": s.text.strip(),
                "palabras": [{"p": w.word.strip(), "i": round(w.start, 3), "f": round(w.end, 3),
                              "prob": round(w.probability, 3)} for w in s.words],
            })
    with open(salida, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for s in out["segmentos"]:
        print(f"[{s['inicio']:6.2f}-{s['fin']:6.2f}] {s['texto']}")


if __name__ == "__main__":
    main()
