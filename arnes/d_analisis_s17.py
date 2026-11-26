# -*- coding: utf-8 -*-
"""S17, D1 y D3 sobre la hoja d_evaluadores/calif (1 evaluador por ítem).
D1: para cada perturbación, cambio por eje respecto del original r1 del mismo caso (perturbada menos original), media
    sobre los 20 casos con IC95 bootstrap, y proporción de casos que bajan, quedan igual o suben.
D3: media y ejes de r1, r2 y r3 de Granite recomendada en el test (21 casos cada una, misma hoja); desviación estándar
    de la media entre corridas; diferencia media absoluta por caso entre corridas.
Uso: ~/venv_slm/bin/python d_analisis_s17.py
"""
import glob
import io
import itertools
import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
D = os.path.join(RES, "S17_estudios", "d_evaluadores")
EJES = ["correccion", "viabilidad", "alineacion"]
B = 10000


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def ic(d, rng):
    m = rng.choice(np.asarray(d, float), size=(B, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    rng = np.random.default_rng(20261125)
    C = os.path.join(D, "calif")
    llave = {x["id_ciego"]: x for x in lj(os.path.join(C, "llave.json"))["items"]}
    notas = {x["id_ciego"]: x for p in sorted(glob.glob(os.path.join(C, "calif_lote*.json"))) for x in lj(p)}
    v = {}
    for idc, k in llave.items():
        if idc in notas:
            n = {e: notas[idc][e] for e in EJES}
            n["media"] = sum(n.values()) / 3
            v[(k["config"], k["id_caso"])] = n
    out = {"generado_con": "arnes/d_analisis_s17.py", "faltan": sorted(set(llave) - set(notas)), "D1": {}, "D3": {}}
    casos20 = [x["id_caso"] for x in lj(os.path.join(D, "originales_para_perturbar.json"))["items"]]
    out["D1"]["original_r1"] = {e: round(float(np.mean([v[("r1", c)][e] for c in casos20])), 3) for e in EJES + ["media"]}
    for p in ["pert_error", "pert_sin_compromisos", "pert_relleno", "pert_fuera_de_tema", "pert_truncada"]:
        r = {}
        for e in EJES + ["media"]:
            d = [v[(p, c)][e] - v[("r1", c)][e] for c in casos20 if (p, c) in v]
            r[e] = {"cambio_medio": round(float(np.mean(d)), 3), "ic95": ic(d, rng),
                    "baja": sum(x < 0 for x in d), "igual": sum(x == 0 for x in d), "sube": sum(x > 0 for x in d), "n": len(d)}
        out["D1"][p] = r
    for rr in ["r1", "r2", "r3"]:
        cs = sorted(c for (cf, c) in v if cf == rr)
        out["D3"][rr] = {"n": len(cs), **{e: round(float(np.mean([v[(rr, c)][e] for c in cs])), 3) for e in EJES + ["media"]},
                         "por_tarea": {t: round(float(np.mean([v[(rr, c)]["media"] for c in cs if c.startswith(t)])), 3) for t in ["T1", "T2", "T3", "T4"]}}
    medias = [out["D3"][r]["media"] for r in ["r1", "r2", "r3"]]
    comunes = sorted(set.intersection(*[{c for (cf, c) in v if cf == r} for r in ["r1", "r2", "r3"]]))
    out["D3"]["resumen"] = {"medias": medias, "desviacion_estandar_entre_corridas": round(float(np.std(medias, ddof=1)), 3),
                            "rango": round(float(max(medias) - min(medias)), 3),
                            "diferencia_media_absoluta_por_caso": {f"{a}_{b}": round(float(np.mean([abs(v[(a, c)]['media'] - v[(b, c)]['media']) for c in comunes])), 3)
                                                                   for a, b in itertools.combinations(["r1", "r2", "r3"], 2)},
                            "ejes_desviacion": {e: round(float(np.std([out["D3"][r][e] for r in ["r1", "r2", "r3"]], ddof=1)), 3) for e in EJES},
                            "cumple_S6_por_corrida": {r: out["D3"][r]["media"] >= 3.5 and min(out["D3"][r][e] for e in EJES) >= 3.0 for r in ["r1", "r2", "r3"]}}
    json.dump(out, io.open(os.path.join(D, "analisis_D1_D3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False)[:3500])


if __name__ == "__main__":
    main()
