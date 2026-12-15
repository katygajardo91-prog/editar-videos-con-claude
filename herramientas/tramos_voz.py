"""Dónde cae cada parte de voz en off en el video ya cortado (para poner ahí las escenas a pantalla completa).

Uso: python herramientas/tramos_voz.py trabajo/<nombre>/<nombre>_color.mp4.partes.json trabajo/<nombre>/base.mp4.mapa.json
Imprime, por cada parte «voz» de armar_fuente.py, los segundos [desde, hasta] en la línea de tiempo cortada
(la de palabras.json y plan.json), y los deja en JSON en la última línea.
"""
import json
import sys


def main():
    partes = json.load(open(sys.argv[1], encoding="utf-8"))["partes"]
    tramos = json.load(open(sys.argv[2], encoding="utf-8"))["tramos"]
    salida = []
    for p in partes:
        if p["tipo"] != "voz":
            continue
        trozos = []
        for t in tramos:
            a, b = max(p["inicio"], t["src_inicio"]), min(p["fin"], t["src_fin"])
            if b - a > 1 / 30:
                ini = t["inicio"] + a - t["src_inicio"]
                fin = ini + (b - a)
                if trozos and abs(trozos[-1][1] - ini) < 0.02:
                    trozos[-1][1] = fin
                else:
                    trozos.append([ini, fin])
        for a, b in trozos:
            salida.append({"parte": p["parte"], "desde": round(a, 3), "hasta": round(b, 3)})
            print(f"voz en off (parte {p['parte']}): {a:.2f}–{b:.2f} s")
    print(json.dumps(salida))


if __name__ == "__main__":
    main()
