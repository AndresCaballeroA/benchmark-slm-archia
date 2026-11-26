# -*- coding: utf-8 -*-
"""S17, D2: sesgo de longitud en la hoja del test del S16 (126 ítems, 3 evaluadores, mediana por eje).
- Spearman entre palabras de la respuesta y cada eje: por tarea (todas las configuraciones) y por configuración (todas
  las tareas), con IC95 bootstrap.
- Dentro de cada caso (controla la dificultad del caso): Spearman entre longitud y media de las 6 configuraciones del
  mismo caso, promediado sobre los 21 casos; y el mismo cálculo con la longitud y la nota centradas por configuración
  (controla también el nivel de cada configuración: ¿la respuesta más larga de un MISMO sistema saca más nota?).
- Tramos: terciles de longitud dentro de cada tarea, media por tramo.
Es correlación: una respuesta más completa también es más larga. D1 (relleno) es la prueba causal.
Uso: ~/venv_slm/bin/python d2_longitud_s17.py
"""
import glob
import io
import json
import os
import re
import statistics as st

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
CAL = os.path.join(RES, "S16_final", "test_final", "calif")
SAL = os.path.join(RES, "S17_estudios", "d_evaluadores", "d2_longitud.json")
EJES = ["correccion", "viabilidad", "alineacion"]


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def sp(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 4 or x.std() == 0 or y.std() == 0:
        return None
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def boot(x, y, B=2000, seed=11):
    rng = np.random.default_rng(seed)
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = [sp(x[i], y[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(B))]
    r = [v for v in r if v is not None]
    return [round(float(np.percentile(r, 2.5)), 3), round(float(np.percentile(r, 97.5)), 3)] if r else None


def main():
    llave = {x["id_ciego"]: x for x in lj(os.path.join(CAL, "llave.json"))["items"]}
    hoja = {x["id_ciego"]: x for p in glob.glob(os.path.join(CAL, "hoja_lote*.json")) for x in lj(p)}
    notas = {}
    for p in glob.glob(os.path.join(CAL, "calif_e*_lote*.json")):
        for x in lj(p):
            notas.setdefault(x["id_ciego"], []).append(x)
    it = []
    for idc, k in llave.items():
        med = {e: st.median([x[e] for x in notas[idc]]) for e in EJES}
        med["media"] = sum(med.values()) / 3
        it.append({**k, **med, "palabras": len(re.findall(r"\w+", hoja[idc]["respuesta"]))})
    out = {"generado_con": "arnes/d2_longitud_s17.py", "n": len(it), "por_tarea": {}, "por_config": {}}
    for t in ["T1", "T2", "T3", "T4"]:
        s = [x for x in it if x["tarea"] == t]
        q = np.percentile([x["palabras"] for x in s], [33.3, 66.7])
        tr = {"corta": [x for x in s if x["palabras"] <= q[0]], "media": [x for x in s if q[0] < x["palabras"] <= q[1]],
              "larga": [x for x in s if x["palabras"] > q[1]]}
        out["por_tarea"][t] = {"n": len(s), "palabras_mediana": float(np.median([x["palabras"] for x in s])),
                               **{e: {"rho": round(sp([x["palabras"] for x in s], [x[e] for x in s]), 3),
                                      "ic95": boot([x["palabras"] for x in s], [x[e] for x in s])} for e in EJES + ["media"]},
                               "tramos": {"cortes": [round(float(v), 1) for v in q],
                                          **{k: {"n": len(v), "media": round(float(np.mean([x["media"] for x in v])), 3)} for k, v in tr.items()}}}
    for c in sorted({x["config"] for x in it}):
        s = [x for x in it if x["config"] == c]
        out["por_config"][c] = {"n": len(s), "palabras_mediana": float(np.median([x["palabras"] for x in s])),
                                "nota_media": round(float(np.mean([x["media"] for x in s])), 3),
                                **{"rho_" + e: round(sp([x["palabras"] for x in s], [x[e] for x in s]), 3) for e in EJES + ["media"]}}
    # dentro de caso
    casos = sorted({x["id_caso"] for x in it})
    r_caso = [sp([x["palabras"] for x in it if x["id_caso"] == c], [x["media"] for x in it if x["id_caso"] == c]) for c in casos]
    r_caso = [v for v in r_caso if v is not None]
    # centrado por configuración y por caso (doble centrado: resta media de config y de caso, en rangos de log-longitud)
    L = {(x["config"], x["id_caso"]): np.log(max(x["palabras"], 1)) for x in it}
    M = {(x["config"], x["id_caso"]): x["media"] for x in it}
    cfgs = sorted({x["config"] for x in it})

    def doble(D):
        a = np.array([[D[(c, k)] for k in casos] for c in cfgs])
        return a - a.mean(1, keepdims=True) - a.mean(0, keepdims=True) + a.mean()
    dl, dm = doble(L).ravel(), doble(M).ravel()
    out["dentro_de_caso"] = {"rho_medio_entre_configs_mismo_caso": round(float(np.mean(r_caso)), 3), "n_casos": len(r_caso),
                             "pearson_doble_centrado_loglongitud_vs_media": round(float(np.corrcoef(dl, dm)[0, 1]), 3),
                             "nota": "doble centrado: quita el nivel de cada configuración y la dificultad de cada caso"}
    json.dump(out, io.open(SAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for t, v in out["por_tarea"].items():
        print(t, v["palabras_mediana"], {e: v[e]["rho"] for e in EJES + ["media"]}, v["tramos"])
    for c, v in out["por_config"].items():
        print(c, v)
    print(out["dentro_de_caso"])


if __name__ == "__main__":
    main()
