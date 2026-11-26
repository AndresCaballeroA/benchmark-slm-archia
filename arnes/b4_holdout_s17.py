# -*- coding: utf-8 -*-
"""S17, B4: evaluación en el holdout fresco (una sola hoja, 3 evaluadores, mediana por eje).
Configuraciones en la hoja: base, pila_v2, granite_rec, q35_4b y, si C2 eligió una variante, granite_T1var (solo los
casos de T1). "granite_T1" se compone así: T1 de granite_T1var y T2 a T4 de granite_rec (la variante solo cambia T1).
Reporta media, ejes y calidad por tarea con el umbral S6 (media >= 3.5 y ningún eje < 3.0); kappa ponderada cuadrática
entre evaluadores; diferencias pareadas por caso con IC95 bootstrap; y si el orden y los veredictos del test del S16 se
mantienen. No lee el contenido de los casos: solo llave y calificaciones.
Uso: ~/venv_slm/bin/python b4_holdout_s17.py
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
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
D = os.path.join(RES, "S17_estudios", "b4_holdout_eval")
EJES = ["correccion", "viabilidad", "alineacion"]
B = 10000
TEST = {"base": "optima_r1", "pila_v2": "final_s14", "granite_rec": "granite_rec", "q35_4b": "q35_4b_alt"}


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def ic(d, rng):
    m = rng.choice(np.asarray(d, float), size=(B, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def resumen(cs):
    v = list(cs.values())
    out = {e: round(float(np.mean([x[e] for x in v])), 3) for e in EJES + ["media"]}
    out["n"] = len(v)
    out["por_tarea"] = {}
    for t in ["T1", "T2", "T3", "T4"]:
        s = [x for x in v if x["tarea"] == t]
        if s:
            r = {e: round(float(np.mean([x[e] for x in s])), 3) for e in EJES + ["media"]}
            r["n"] = len(s)
            r["cumple_S6"] = r["media"] >= 3.5 and min(r[e] for e in EJES) >= 3.0
            out["por_tarea"][t] = r
    out["cumple_S6"] = out["media"] >= 3.5 and min(out[e] for e in EJES) >= 3.0
    return out


def main():
    rng = np.random.default_rng(20261126)
    C = os.path.join(D, "calif")
    llave = {x["id_ciego"]: x for x in lj(os.path.join(C, "llave.json"))["items"]}
    por_ev = {}
    for p in sorted(glob.glob(os.path.join(C, "calif_e*_lote*.json"))):
        ev = os.path.basename(p).split("_")[1]
        for x in lj(p):
            por_ev.setdefault(ev, {})[x["id_ciego"]] = x
    evs = sorted(por_ev)
    faltan = {ev: sorted(set(llave) - set(por_ev[ev])) for ev in evs}
    kappa = {}
    for e in EJES:
        ks = []
        for a, b in itertools.combinations(evs, 2):
            com = sorted(set(por_ev[a]) & set(por_ev[b]))
            ks.append(kappa_cuadratica([por_ev[a][i][e] for i in com], [por_ev[b][i][e] for i in com]))
        kappa[e] = {"pares": ks, "media": round(float(np.mean(ks)), 3)}
    por = {}
    for idc, k in llave.items():
        ns = [por_ev[ev][idc] for ev in evs if idc in por_ev[ev]]
        if len(ns) < len(evs):
            continue
        med = {e: st.median([x[e] for x in ns]) for e in EJES}
        med["media"] = sum(med[e] for e in EJES) / 3
        med["tarea"] = k["tarea"]
        por.setdefault(k["config"], {})[k["id_caso"]] = med
    if "granite_T1var" in por:
        por["granite_T1"] = {c: x for c, x in por["granite_rec"].items() if x["tarea"] != "T1"}
        por["granite_T1"].update(por["granite_T1var"])
    cfgs = [c for c in ["base", "pila_v2", "granite_rec", "q35_4b", "granite_T1"] if c in por]
    out = {"generado_con": "arnes/b4_holdout_s17.py", "evaluadores": evs, "faltantes": faltan, "kappa_ponderada_cuadratica": kappa,
           "calidad": {c: resumen(por[c]) for c in cfgs}, "comparaciones": {}}
    if "granite_T1var" in por:
        out["calidad"]["granite_T1var_solo_T1"] = resumen(por["granite_T1var"])
    pares = [("base", "granite_rec"), ("pila_v2", "granite_rec"), ("q35_4b", "granite_rec"), ("base", "pila_v2"), ("base", "q35_4b")]
    if "granite_T1" in por:
        pares += [("granite_rec", "granite_T1")]
    for a, b in pares:
        k = sorted(set(por[a]) & set(por[b]))
        r = {}
        for e in EJES + ["media"]:
            d = [por[b][x][e] - por[a][x][e] for x in k]
            r[e] = {"dif": round(float(np.mean(d)), 3), "ic95": ic(d, rng)}
        r["por_tarea_media"] = {t: round(float(np.mean([por[b][x]["media"] - por[a][x]["media"] for x in k if por[a][x]["tarea"] == t])), 3)
                                for t in ["T1", "T2", "T3", "T4"]}
        if a == "granite_rec" and b == "granite_T1":
            kt = [x for x in k if por[a][x]["tarea"] == "T1"]
            r["solo_T1"] = {e: {"dif": round(float(np.mean([por[b][x][e] - por[a][x][e] for x in kt])), 3),
                                "ic95": ic([por[b][x][e] - por[a][x][e] for x in kt], rng)} for e in EJES + ["media"]}
            r["solo_T1"]["n"] = len(kt)
        out["comparaciones"][f"{b}_menos_{a}"] = r
    # orden y veredictos frente al test del S16
    t16 = lj(os.path.join(RES, "S16_final", "test_final", "analisis_test_s16.json"))["calidad"]
    orden_h = sorted(TEST, key=lambda c: -out["calidad"][c]["media"])
    orden_t = sorted(TEST, key=lambda c: -t16[TEST[c]]["media"])
    out["frente_al_test"] = {"orden_holdout": orden_h, "orden_test": orden_t, "mismo_orden": orden_h == orden_t,
                             "por_config": {c: {"test_media": t16[TEST[c]]["media"], "holdout_media": out["calidad"][c]["media"],
                                                "test_cumple_S6": t16[TEST[c]]["cumple_calidad_S6"], "holdout_cumple_S6": out["calidad"][c]["cumple_S6"],
                                                "veredicto_igual": t16[TEST[c]]["cumple_calidad_S6"] == out["calidad"][c]["cumple_S6"],
                                                "por_tarea_veredicto": {t: [t16[TEST[c]]["por_tarea"][t]["cumple_calidad_S6"], out["calidad"][c]["por_tarea"][t]["cumple_S6"]]
                                                                        for t in ["T1", "T2", "T3", "T4"]}} for c in TEST}}
    json.dump(out, io.open(os.path.join(D, "analisis_b4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c in cfgs:
        q = out["calidad"][c]
        print(c, q["media"], q["correccion"], q["viabilidad"], q["alineacion"], q["cumple_S6"], {t: (v["media"], v["cumple_S6"]) for t, v in q["por_tarea"].items()})
    print(json.dumps(out["comparaciones"], ensure_ascii=False)[:2000])
    print(json.dumps(out["frente_al_test"]["orden_holdout"]), json.dumps(out["frente_al_test"]["orden_test"]), kappa)


if __name__ == "__main__":
    main()
