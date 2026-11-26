# -*- coding: utf-8 -*-
"""Analisis del test final del S14: calidad con 3 evaluadores ciegos (mediana por eje), acuerdo entre evaluadores
(kappa ponderada cuadratica por pares, por eje), diferencias pareadas con IC95 bootstrap, brecha con gpt-5-mini y
umbrales de la especificacion S6 por tarea, mas validez, fallos y latencia de las 3 repeticiones.

Calificaciones: calif_e<E>_lote<L>.json (E = evaluador A, B, C), cada una [{id_ciego, correccion, viabilidad, alineacion}].

Uso:
  python final_s14.py --dir ../resultados/S14_mejora/test_final/calif --base optima_r1 --final final \
      --ref gpt-5-mini --runs final=../resultados/S14_mejora/test_final/final-r{1,2,3} \
      --runs optima_r1=~/paquete_S10/S14_optima/corrida5-optima-r{1,2,3} --salida ../resultados/S14_mejora/test_final/analisis_test_final.json
"""
import argparse
import glob
import io
import itertools
import json
import os
import re
import statistics as st

import numpy as np

from comparar_s14 import EJES, TOPE_P95_S, boot, metricas_runner

UMBRAL_MEDIA, UMBRAL_EJE, UMBRAL_VALIDEZ, UMBRAL_FALLOS = 3.5, 3.0, 0.985, 0.10


def kappa_cuadratica(a, b, k=6):
    a, b = np.asarray(a, int), np.asarray(b, int)
    O = np.zeros((k, k))
    for x, y in zip(a, b):
        O[x, y] += 1
    W = np.array([[(i - j) ** 2 / (k - 1) ** 2 for j in range(k)] for i in range(k)])
    E = np.outer(O.sum(1), O.sum(0)) / O.sum()
    den = (W * E).sum()
    return round(float(1 - (W * O).sum() / den), 3) if den else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--final", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--extra", action="append", default=[], help="otras configuraciones de la hoja (p. ej. pila_v1)")
    ap.add_argument("--runs", action="append", default=[], help="config=dir1,dir2,dir3")
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    llave = {x["id_ciego"]: x for x in json.load(io.open(os.path.join(a.dir, "llave.json"), encoding="utf-8"))["items"]}
    por_ev = {}  # evaluador -> id_ciego -> notas
    for p in sorted(glob.glob(os.path.join(a.dir, "calif_e*_lote*.json"))):
        ev = re.search(r"calif_e([A-Z])_lote", p).group(1)
        for x in json.load(io.open(p, encoding="utf-8")):
            por_ev.setdefault(ev, {})[x["id_ciego"]] = x
    evs = sorted(por_ev)
    faltan = {ev: sorted(set(llave) - set(por_ev[ev])) for ev in evs}
    # acuerdo entre evaluadores
    kappa = {}
    for e in EJES:
        pares = {}
        for x, y in itertools.combinations(evs, 2):
            ids = sorted(set(por_ev[x]) & set(por_ev[y]))
            pares[f"{x}-{y}"] = kappa_cuadratica([por_ev[x][i][e] for i in ids], [por_ev[y][i][e] for i in ids])
        vals = [v for v in pares.values() if v is not None]
        kappa[e] = {"pares": pares, "media": round(st.mean(vals), 3) if vals else None}
    # mediana por eje
    tabla = {}
    for iid, k in llave.items():
        notas = [por_ev[ev][iid] for ev in evs if iid in por_ev[ev]]
        if notas:
            tabla[(k["config"], k["id_caso"])] = {"tarea": k["tarea"], "n_evaluadores": len(notas),
                                                  **{e: st.median(float(x[e]) for x in notas) for e in EJES}}
    configs = sorted({c for c, _ in tabla})

    def resumen(cfg):
        f = [v for (c, _), v in tabla.items() if c == cfg]
        out = {e: round(st.mean(v[e] for v in f), 3) for e in EJES}
        out["media"] = round(st.mean(st.mean(v[e] for e in EJES) for v in f), 3)
        out["n"] = len(f)
        out["por_tarea"] = {}
        for t in sorted({v["tarea"] for v in f}):
            ft = [v for v in f if v["tarea"] == t]
            d = {e: round(st.mean(v[e] for v in ft), 3) for e in EJES}
            d["media"] = round(st.mean(st.mean(v[e] for e in EJES) for v in ft), 3)
            d["n"] = len(ft)
            d["cumple_calidad_S6"] = d["media"] >= UMBRAL_MEDIA and all(d[e] >= UMBRAL_EJE for e in EJES)
            out["por_tarea"][t] = d
        out["cumple_calidad_S6"] = out["media"] >= UMBRAL_MEDIA and all(out[e] >= UMBRAL_EJE for e in EJES)
        return out

    calidad = {c: resumen(c) for c in configs}

    def pareada(x, y):
        casos = sorted({cid for (c, cid) in tabla if c == x} & {cid for (c, cid) in tabla if c == y})
        res = {}
        for e in EJES + ["media"]:
            if e == "media":
                d = [st.mean(tabla[(y, c)][k] for k in EJES) - st.mean(tabla[(x, c)][k] for k in EJES) for c in casos]
            else:
                d = [tabla[(y, c)][e] - tabla[(x, c)][e] for c in casos]
            res[e] = {"diferencia": round(float(np.mean(d)), 3), "ic95": boot(d), "n": len(d)}
        res["por_tarea"] = {}
        for t in sorted({tabla[(x, c)]["tarea"] for c in casos}):
            d = [st.mean(tabla[(y, c)][k] for k in EJES) - st.mean(tabla[(x, c)][k] for k in EJES)
                 for c in casos if tabla[(x, c)]["tarea"] == t]
            res["por_tarea"][t] = {"diferencia": round(float(np.mean(d)), 3), "ic95": boot(d), "n": len(d)}
        return res

    comparaciones = {f"{a.final}_menos_{a.base}": pareada(a.base, a.final),
                     f"{a.final}_menos_{a.ref}": pareada(a.ref, a.final),
                     f"{a.ref}_menos_{a.base}": pareada(a.base, a.ref)}
    for x in a.extra:
        comparaciones[f"{x}_menos_{a.base}"] = pareada(a.base, x)
        comparaciones[f"{a.final}_menos_{x}"] = pareada(x, a.final)
    # runner: validez, fallos y latencia por repeticion
    runs = {}
    for kv in a.runs:
        cfg, dirs = kv.split("=", 1)
        reps = [metricas_runner(os.path.expanduser(d)) for d in dirs.split(",")]
        tot_est = sum(r["n_estructuradas"] for r in reps)
        ok = sum(round(r["validez_primer_intento"] * r["n_estructuradas"]) for r in reps)
        fallos = sum(r["fallos_finales"] for r in reps)
        llam = sum(r["llamadas"] for r in reps)
        runs[cfg] = {"repeticiones": reps, "validez_primer_intento_total": round(ok / tot_est, 4),
                     "estructuradas_ok": ok, "estructuradas": tot_est, "fallos_finales": fallos, "llamadas": llam,
                     "tasa_fallos": round(fallos / llam, 4),
                     "consulta_p95_s_max": max(r["consulta_p95_s"] for r in reps),
                     "cumple_validez_S6": ok / tot_est >= UMBRAL_VALIDEZ,
                     "cumple_fallos_S6": fallos / llam <= UMBRAL_FALLOS}
    res = {"evaluadores": evs, "items_por_evaluador": {ev: len(por_ev[ev]) for ev in evs}, "faltantes": faltan,
           "kappa_ponderada_cuadratica": kappa, "calidad": calidad, "comparaciones": comparaciones, "runner": runs,
           "umbrales_S6": {"media": UMBRAL_MEDIA, "ningun_eje_bajo": UMBRAL_EJE, "validez": UMBRAL_VALIDEZ,
                           "tasa_fallos": UMBRAL_FALLOS, "p95_punta_a_punta_s": TOPE_P95_S},
           "nota": "Mediana de los evaluadores por eje y por item; T4 = un item con las tres salidas (theory, viability, "
                   "needs). IC95 bootstrap percentil, 10000 remuestreos por caso. Latencia del runner = suma de llamadas "
                   "del caso (la de punta a punta en ArchIA va en sistema/). Las notas no se comparan con las de J1."}
    json.dump(res, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"kappa": {e: kappa[e]["media"] for e in EJES},
                      "calidad": {c: {k: calidad[c][k] for k in EJES + ["media", "cumple_calidad_S6"]} for c in configs},
                      "pareada": {k: v["media"] for k, v in comparaciones.items()}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
