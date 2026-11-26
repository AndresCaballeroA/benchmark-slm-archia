# -*- coding: utf-8 -*-
"""S17, C3: T1 del test congelado (tercer uso prerregistrado, solo los 6 casos de T1). UNA hoja nueva (c3_test_t1/calif),
3 evaluadores, mediana por eje. Configuraciones: var_T1_r1, var_T1_r2, var_T1_r3 (variante elegida en C2, 3 repeticiones
desde arranque en frío) y las salidas de T1 ya existentes de granite_rec (r1 del S16), gpt-5-mini (S10), optima_r1 (línea
base) y q38_27b_techo (r1 del S16).
Comparación primaria (prerregistrada): var_T1_r1 menos granite_rec en la media de T1, pareada por caso, IC95 bootstrap.
Secundaria: media de r1 a r3 de la variante (por caso) menos granite_rec. Además: cada configuración frente a granite_rec,
umbral S6 de T1 (media >= 3.5 y ningún eje < 3.0), kappa ponderada cuadrática entre evaluadores y el resultado sin T1-01
(identificado en C1 como caso que da 0 a todas; se reporta aparte, no reemplaza la primaria).
Uso: ~/venv_slm/bin/python c3_analisis_s17.py
"""
import glob
import io
import itertools
import json
import os
import statistics as st

import numpy as np

from final_s14 import kappa_cuadratica

AQUI = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S17_estudios", "c3_test_t1"))
EJES = ["correccion", "viabilidad", "alineacion"]
B = 10000


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def ic(d, rng):
    m = rng.choice(np.asarray(d, float), size=(B, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    rng = np.random.default_rng(20261127)
    C = os.path.join(D, "calif")
    llave = {x["id_ciego"]: x for x in lj(os.path.join(C, "llave.json"))["items"]}
    por_ev = {}
    for p in sorted(glob.glob(os.path.join(C, "calif_e*_lote*.json"))):
        ev = os.path.basename(p).split("_")[1]
        for x in lj(p):
            por_ev.setdefault(ev, {})[x["id_ciego"]] = x
    evs = sorted(por_ev)
    kappa = {}
    for e in EJES:
        ks = [kappa_cuadratica([por_ev[a][i][e] for i in sorted(set(por_ev[a]) & set(por_ev[b]))],
                               [por_ev[b][i][e] for i in sorted(set(por_ev[a]) & set(por_ev[b]))]) for a, b in itertools.combinations(evs, 2)]
        kappa[e] = {"pares": ks, "media": round(float(np.mean(ks)), 3)}
    v = {}
    for idc, k in llave.items():
        ns = [por_ev[ev][idc] for ev in evs if idc in por_ev[ev]]
        if len(ns) < len(evs):
            continue
        med = {e: st.median([x[e] for x in ns]) for e in EJES}
        med["media"] = sum(med[e] for e in EJES) / 3
        v.setdefault(k["config"], {})[k["id_caso"]] = med
    reps = [c for c in ["var_T1_r1", "var_T1_r2", "var_T1_r3"] if c in v]
    if reps:
        casos = sorted(set.intersection(*[set(v[c]) for c in reps]))
        v["var_T1_media_r1_r3"] = {k: {e: float(np.mean([v[c][k][e] for c in reps])) for e in EJES + ["media"]} for k in casos}

    def res(cs):
        r = {e: round(float(np.mean([x[e] for x in cs.values()])), 3) for e in EJES + ["media"]}
        r["n"] = len(cs)
        r["cumple_S6_T1"] = r["media"] >= 3.5 and min(r[e] for e in EJES) >= 3.0
        sin = {k: x for k, x in cs.items() if k != "T1-01"}
        r["media_sin_T1_01"] = round(float(np.mean([x["media"] for x in sin.values()])), 3)
        r["por_caso_media"] = {k: round(x["media"], 3) for k, x in sorted(cs.items())}
        return r

    out = {"generado_con": "arnes/c3_analisis_s17.py", "uso_del_test": "tercer uso prerregistrado (solo T1)", "evaluadores": evs,
           "faltantes": {ev: sorted(set(llave) - set(por_ev[ev])) for ev in evs}, "kappa_ponderada_cuadratica": kappa,
           "calidad_T1": {c: res(cs) for c, cs in v.items()}, "comparaciones": {}}
    for c in sorted(v):
        if c == "granite_rec":
            continue
        k = sorted(set(v[c]) & set(v["granite_rec"]))
        r = {}
        for e in EJES + ["media"]:
            d = [v[c][x][e] - v["granite_rec"][x][e] for x in k]
            r[e] = {"dif": round(float(np.mean(d)), 3), "ic95": ic(d, rng)}
        ks = [x for x in k if x != "T1-01"]
        d = [v[c][x]["media"] - v["granite_rec"][x]["media"] for x in ks]
        r["media_sin_T1_01"] = {"n": len(ks), "dif": round(float(np.mean(d)), 3), "ic95": ic(d, rng)}
        r["n"] = len(k)
        out["comparaciones"][f"{c}_menos_granite_rec"] = r
    out["primaria"] = out["comparaciones"].get("var_T1_r1_menos_granite_rec")
    out["secundaria"] = out["comparaciones"].get("var_T1_media_r1_r3_menos_granite_rec")
    if reps:
        mm = [out["calidad_T1"][c]["media"] for c in reps]
        out["variabilidad_repeticiones"] = {"medias": mm, "desviacion_estandar": round(float(np.std(mm, ddof=1)), 3) if len(mm) > 1 else None}
    json.dump(out, io.open(os.path.join(D, "analisis_c3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c, r in out["calidad_T1"].items():
        print(c, r["media"], r["correccion"], r["viabilidad"], r["alineacion"], r["cumple_S6_T1"], "sin T1-01:", r["media_sin_T1_01"])
    for c, r in out["comparaciones"].items():
        print(c, r["media"], {e: r[e]["dif"] for e in EJES}, "sin T1-01", r["media_sin_T1_01"])
    print("kappa", {e: kappa[e]["media"] for e in EJES})


if __name__ == "__main__":
    main()
