# -*- coding: utf-8 -*-
"""Acuerdo del evaluador de otra familia (gpt-5, evaluador_gpt_s16.py) con los 3 evaluadores Claude del test del S16, y
si las conclusiones del test se sostienen con sus notas.

- Kappa ponderada cuadrática por eje: gpt-5 frente a cada evaluador Claude y frente a la mediana de los tres.
- Acuerdo exacto, diferencia absoluta media y sesgo medio (gpt-5 menos mediana Claude) por eje.
- Medias por configuración con las notas de gpt-5, orden de las configuraciones (Spearman con el orden Claude) y
  diferencias pareadas con IC95 bootstrap (las mismas del test).
- Sesgo por configuración (gpt-5 menos mediana Claude), para ver si gpt-5 favorece a gpt-5-mini (misma familia).

Escribe resultados/S16_final/test_final/analisis_gpt_s16.json.
"""
import glob
import io
import json
import os
import statistics as st

import numpy as np

from comparar_s14 import EJES, boot
from final_s14 import kappa_cuadratica

AQUI = os.path.dirname(os.path.abspath(__file__))
TF = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S16_final", "test_final"))
PARES = [("optima_r1", "granite_rec"), ("final_s14", "granite_rec"), ("gpt-5-mini", "granite_rec"),
         ("q35_4b_alt", "granite_rec"), ("q38_27b_techo", "granite_rec"), ("optima_r1", "gpt-5-mini")]


def leer(p):
    return json.load(io.open(p, encoding="utf-8"))


def spearman(x, y):
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    return round(float(np.corrcoef(rx, ry)[0, 1]), 3)


def main():
    llave = {x["id_ciego"]: x for x in leer(os.path.join(TF, "calif", "llave.json"))["items"]}
    cl = {}
    for ev in "ABC":
        for p in glob.glob(os.path.join(TF, "calif", f"calif_e{ev}_lote*.json")):
            for x in leer(p):
                cl.setdefault(ev, {})[x["id_ciego"]] = x
    gp = {x["id_ciego"]: x for p in glob.glob(os.path.join(TF, "calif_gpt", "calif_gpt5_lote*.json")) for x in leer(p)}
    ids = sorted(set(llave) & set(gp) & set(cl["A"]) & set(cl["B"]) & set(cl["C"]))
    med = {i: {e: int(st.median(cl[ev][i][e] for ev in "ABC")) for e in EJES} for i in ids}
    acuerdo = {}
    for e in EJES:
        g = [gp[i][e] for i in ids]
        m = [med[i][e] for i in ids]
        acuerdo[e] = {"kappa_frente_a_mediana_claude": kappa_cuadratica(g, m),
                      "kappa_frente_a_cada_claude": {ev: kappa_cuadratica(g, [cl[ev][i][e] for i in ids]) for ev in "ABC"},
                      "acuerdo_exacto": round(float(np.mean([a == b for a, b in zip(g, m)])), 3),
                      "dif_absoluta_media": round(float(np.mean([abs(a - b) for a, b in zip(g, m)])), 3),
                      "sesgo_gpt_menos_claude": round(float(np.mean([a - b for a, b in zip(g, m)])), 3)}
    # medias por configuración
    configs = sorted({llave[i]["config"] for i in ids})
    por = lambda fuente, c: [st.mean(fuente[i][e] for e in EJES) for i in ids if llave[i]["config"] == c]
    calidad = {}
    for c in configs:
        fil = [i for i in ids if llave[i]["config"] == c]
        calidad[c] = {"gpt5": {**{e: round(st.mean(gp[i][e] for i in fil), 3) for e in EJES},
                               "media": round(st.mean(por(gp, c)), 3)},
                      "claude_mediana": {"media": round(st.mean(por(med, c)), 3)},
                      "sesgo_gpt_menos_claude": round(st.mean(por(gp, c)) - st.mean(por(med, c)), 3), "n": len(fil)}
        calidad[c]["gpt5"]["cumple_calidad_S6"] = calidad[c]["gpt5"]["media"] >= 3.5 and all(calidad[c]["gpt5"][e] >= 3.0 for e in EJES)
    orden = {"spearman_medias_por_config": spearman([calidad[c]["gpt5"]["media"] for c in configs],
                                                    [calidad[c]["claude_mediana"]["media"] for c in configs]),
             "orden_gpt5": sorted(configs, key=lambda c: -calidad[c]["gpt5"]["media"]),
             "orden_claude": sorted(configs, key=lambda c: -calidad[c]["claude_mediana"]["media"])}
    # pareadas con las notas de gpt-5
    caso = {(llave[i]["config"], llave[i]["id_caso"]): st.mean(gp[i][e] for e in EJES) for i in ids}
    pareadas = {}
    for b, c in PARES:
        cs = sorted({k for (x, k) in caso if x == b} & {k for (x, k) in caso if x == c})
        d = [caso[(c, k)] - caso[(b, k)] for k in cs]
        pareadas[f"{c}_menos_{b}"] = {"diferencia": round(float(np.mean(d)), 3), "ic95": boot(d), "n": len(d)}
    reg = [json.loads(l) for l in io.open(os.path.join(TF, "calif_gpt", "registro_llamadas.jsonl"), encoding="utf-8")]
    out = {"evaluador": "gpt-5 (gpt-5-2025-08-07), reasoning_effort low, json_schema estricto, una llamada por ítem",
           "items": len(ids), "acuerdo_por_eje": acuerdo, "calidad_por_config": calidad, "orden": orden,
           "pareadas_gpt5": pareadas,
           "llamadas": len(reg), "usd": round(sum(x.get("usd", 0) for x in reg), 4),
           "nota": "Mediana Claude = mediana entera de los 3 evaluadores Claude por eje. Kappa ponderada cuadrática (0 a 5). "
                   "IC95 bootstrap percentil, 10000 remuestreos por caso. gpt-5 es de la misma familia que gpt-5-mini."}
    json.dump(out, io.open(os.path.join(TF, "analisis_gpt_s16.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"acuerdo": {e: {k: v for k, v in acuerdo[e].items() if k != "kappa_frente_a_cada_claude"} for e in EJES},
                      "kappa_cada": {e: acuerdo[e]["kappa_frente_a_cada_claude"] for e in EJES},
                      "medias": {c: (v["gpt5"]["media"], v["claude_mediana"]["media"], v["sesgo_gpt_menos_claude"], v["gpt5"]["cumple_calidad_S6"]) for c, v in calidad.items()},
                      "orden": orden, "pareadas": pareadas, "usd": out["usd"], "llamadas": out["llamadas"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
