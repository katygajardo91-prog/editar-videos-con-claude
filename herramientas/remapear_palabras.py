"""Pasa los timestamps por palabra del original a la línea de tiempo cortada.

Uso: python herramientas/remapear_palabras.py <transcripcion.json> <base.mp4.mapa.json> <salida.json>
Descarta palabras que quedaron fuera de los tramos. Imprime la lista con tiempos nuevos.
"""
import json
import sys


def main():
    tr = json.load(open(sys.argv[1]))
    mapa = json.load(open(sys.argv[2]))
    tramos = mapa["tramos"]
    out = []
    for s in tr["segmentos"]:
        for w in s["palabras"]:
            # whisper suele alargar el final (o adelantar el inicio) de palabras junto a pausas:
            # se asigna al tramo con mayor solapamiento, si es de al menos 60 ms
            mejor, k_mejor = min(0.06, 0.6 * (w["f"] - w["i"])), None
            for k, t in enumerate(tramos):
                sol = min(w["f"], t["src_fin"]) - max(w["i"], t["src_inicio"])
                if sol >= mejor:
                    mejor, k_mejor = sol, k
            if k_mejor is None:
                continue
            t = tramos[k_mejor]
            off = t["inicio"] - t["src_inicio"]
            i = max(t["inicio"], w["i"] + off)
            f = min(t["inicio"] + t["dur"], w["f"] + off)
            out.append({"p": w["p"], "i": round(i, 3), "f": round(f, 3), "tramo": k_mejor})
    json.dump({"duracion": mapa["duracion"], "palabras": out}, open(sys.argv[3], "w"),
              ensure_ascii=False, indent=1)
    for n, w in enumerate(out):
        print(f"{n:3d} {w['i']:6.2f}-{w['f']:6.2f} t{w['tramo']:<2d} {w['p']}")


if __name__ == "__main__":
    main()
