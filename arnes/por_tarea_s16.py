# -*- coding: utf-8 -*-
"""Métricas por tarea del test del S16 para las configuraciones locales del S16 (27B techo, Granite recomendada, 4B
alternativa): calidad por eje (mediana de los 3 evaluadores Claude, de analisis_test_s16.json), media con el evaluador
gpt-5 (calif_gpt/), validez al primer intento, fallos finales y latencia de consulta p50 y p95 (suma de las llamadas del
caso, sin la recuperación) sobre las 3 repeticiones del arnés.

Escribe resultados/S16_final/test_final/metricas_por_tarea_s16.json.
"""
import csv
import glob
import io
import json
import os
import statistics as st

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TF = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S16_final", "test_final"))
CONFIGS = ["q38_27b_techo", "granite_rec", "q35_4b_alt"]
EJES = ["correccion", "viabilidad", "alineacion"]


def leer(p):
    return json.load(io.open(p, encoding="utf-8"))


def main():
    tst = leer(os.path.join(TF, "analisis_test_s16.json"))
    llave = {x["id_ciego"]: x for x in leer(os.path.join(TF, "calif", "llave.json"))["items"]}
    gp = {x["id_ciego"]: x for p in glob.glob(os.path.join(TF, "calif_gpt", "calif_gpt5_lote*.json")) for x in leer(p)}
    out = {}
    for c in CONFIGS:
        q = tst["calidad"][c]["por_tarea"]
        filas = []
        for p in sorted(glob.glob(os.path.join(TF, f"{c}-r*", "*.csv"))):
            filas += list(csv.DictReader(io.open(p, encoding="utf-8")))
        res = {}
        for t in sorted(q):
            f = [x for x in filas if x["id_tarea"] == t]
            est = [x for x in f if x["exito_primer_intento"] in ("True", "False")]
            cons = {}
            for x in f:
                if x["total_ms"]:
                    k = (x["id_corrida"], x["id_caso"])
                    cons[k] = cons.get(k, 0) + float(x["total_ms"]) / 1000
            v = list(cons.values())
            g = [st.mean(gp[i][e] for e in EJES) for i in gp if llave[i]["config"] == c and llave[i]["id_caso"].split("-")[0] == t]
            res[t] = {**{e: q[t][e] for e in EJES}, "media": q[t]["media"], "cumple_calidad_S6": q[t]["cumple_calidad_S6"],
                      "n_casos": q[t]["n"], "media_gpt5": round(st.mean(g), 3) if g else None, "n_gpt5": len(g),
                      "estructuradas_ok": sum(x["exito_primer_intento"] == "True" for x in est), "estructuradas": len(est),
                      "fallos_finales": sum(x["exito_esquema"] == "False" for x in f),
                      "consulta_p50_s": round(float(np.percentile(v, 50)), 2), "consulta_p95_s": round(float(np.percentile(v, 95)), 2),
                      "n_consultas": len(v)}
        out[c] = res
    doc = {"configuraciones": out,
           "nota": "Calidad: mediana de los 3 evaluadores Claude por eje, una repetición por caso (r1), como en el test. "
                   "media_gpt5: media de los tres ejes con el evaluador gpt-5 (control). Validez, fallos y latencia: las 3 "
                   "repeticiones del arnés; la validez incluye el clasificador. Con 4 a 6 casos por tarea, las diferencias por "
                   "tarea entre configuraciones no tienen IC95 y se leen como tendencia."}
    json.dump(doc, io.open(os.path.join(TF, "metricas_por_tarea_s16.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c, r in out.items():
        print(c, {t: (v["media"], v["media_gpt5"], f"{v['estructuradas_ok']}/{v['estructuradas']}", v["consulta_p95_s"]) for t, v in r.items()})


if __name__ == "__main__":
    main()
