# -*- coding: utf-8 -*-
"""Comparacion pareada de dos configuraciones del S14 (regla 5): calidad por eje y por tarea con IC95 bootstrap,
validez al primer intento y latencia, a partir de la llave ciega, las calificaciones y los CSV del runner.

Calificaciones: uno o varios JSON con [{id_ciego, correccion, viabilidad, alineacion, ...}]. Si un id_ciego tiene
varias calificaciones (test final, 3 evaluadores), se toma la mediana por eje.

Criterio para quedarse con la candidata: sube la calidad media en el dev, ningun eje baja mas de 0.2, validez al
primer intento >= 98.5% y latencia p95 de consulta dentro del tope (1.5 x 75.42 s = 113.13 s).

Uso:
  python comparar_s14.py --llave <dir>/llave.json --calif <dir>/calif_*.json --base A --cand B \
      --csv A=<dirA> --csv B=<dirB> --salida <dir>/comparacion.json
"""
import argparse
import glob
import io
import json
import os
import statistics as st

import numpy as np

EJES = ["correccion", "viabilidad", "alineacion"]
TOPE_P95_S = 1.5 * 75.42


def leer_csv(carpeta):
    import csv
    filas = []
    for p in glob.glob(os.path.join(carpeta, "*.csv")):
        filas += list(csv.DictReader(io.open(p, encoding="utf-8")))
    return filas


def metricas_runner(carpeta):
    f = leer_csv(carpeta)
    est = [x for x in f if x["exito_primer_intento"] in ("True", "False")]
    ok = sum(x["exito_primer_intento"] == "True" for x in est)
    tarea = [x for x in f if x["prueba"] == "tarea"]
    llam = [float(x["total_ms"]) / 1000 for x in f if x["total_ms"]]
    por_caso = {}
    for x in f:
        if x["total_ms"]:
            por_caso[x["id_caso"]] = por_caso.get(x["id_caso"], 0) + float(x["total_ms"]) / 1000
    cons = list(por_caso.values())
    p = lambda v, q: round(float(np.percentile(v, q)), 2) if v else None
    return {"validez_primer_intento": round(ok / len(est), 4) if est else None, "n_estructuradas": len(est),
            "fallos_finales": sum(x["exito_esquema"] == "False" for x in f),
            "llamadas": len(f), "reintentos": sum(int(x["reintentos"] or 0) for x in tarea),
            "llamada_p50_s": p(llam, 50), "llamada_p95_s": p(llam, 95),
            "consulta_p50_s": p(cons, 50), "consulta_p95_s": p(cons, 95),
            "ttft_p50_ms": p([float(x["ttft_ms"]) for x in f if x["ttft_ms"]], 50)}


def boot(d, n=10000, semilla=7):
    d = np.asarray(d, float)
    rng = np.random.default_rng(semilla)
    m = rng.choice(d, size=(n, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llave", required=True)
    ap.add_argument("--calif", nargs="+", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--csv", action="append", default=[])
    ap.add_argument("--salida", required=True)
    ap.add_argument("--excluir", default="", help="id_caso separados por coma (p. ej. los ejemplos de L4)")
    ap.add_argument("--tareas", default="", help="limita la comparacion a estas tareas (T3,T4)")
    a = ap.parse_args()
    excl = set(filter(None, a.excluir.split(",")))
    solo = set(filter(None, a.tareas.split(",")))
    llave = {x["id_ciego"]: x for x in json.load(io.open(a.llave, encoding="utf-8"))["items"]}
    notas = {}
    for p in a.calif:
        for x in json.load(io.open(p, encoding="utf-8")):
            notas.setdefault(x["id_ciego"], []).append(x)
    tabla = {}  # (config, id_caso) -> {eje: valor}
    for iid, lst in notas.items():
        k = llave[iid]
        if k["id_caso"] in excl or (solo and k["tarea"] not in solo):
            continue
        tabla[(k["config"], k["id_caso"])] = {"tarea": k["tarea"],
                                              **{e: st.median(float(x[e]) for x in lst) for e in EJES}}
    def resumen(cfg):
        filas = [v for (c, _), v in tabla.items() if c == cfg]
        out = {e: round(st.mean(v[e] for v in filas), 3) for e in EJES}
        out["media"] = round(st.mean(st.mean(v[e] for e in EJES) for v in filas), 3)
        out["por_tarea"] = {t: round(st.mean(st.mean(v[e] for e in EJES) for v in filas if v["tarea"] == t), 3)
                            for t in sorted({v["tarea"] for v in filas})}
        out["n"] = len(filas)
        return out
    casos = sorted({cid for (c, cid) in tabla if c == a.base} & {cid for (c, cid) in tabla if c == a.cand})
    dif = {e: [tabla[(a.cand, c)][e] - tabla[(a.base, c)][e] for c in casos] for e in EJES}
    dif["media"] = [st.mean(tabla[(a.cand, c)][e] for e in EJES) - st.mean(tabla[(a.base, c)][e] for e in EJES) for c in casos]
    pareada = {k: {"diferencia": round(float(np.mean(v)), 3), "ic95": boot(v), "n": len(v)} for k, v in dif.items()}
    por_tarea = {}
    for t in sorted({tabla[(a.base, c)]["tarea"] for c in casos}):
        v = [d for d, c in zip(dif["media"], casos) if tabla[(a.base, c)]["tarea"] == t]
        por_tarea[t] = {"diferencia": round(float(np.mean(v)), 3), "ic95": boot(v), "n": len(v)}
    run = {kv.split("=", 1)[0]: metricas_runner(kv.split("=", 1)[1]) for kv in a.csv}
    c_run = run.get(a.cand, {})
    criterio = {
        "sube_media": pareada["media"]["diferencia"] > 0,
        "ningun_eje_baja_mas_de_0.2": all(pareada[e]["diferencia"] >= -0.2 for e in EJES),
        "validez_ok": (c_run.get("validez_primer_intento") or 0) >= 0.985 if c_run else None,
        "latencia_ok": (c_run.get("consulta_p95_s") or 0) <= TOPE_P95_S if c_run else None,
    }
    criterio["se_queda"] = all(v for v in criterio.values() if v is not None)
    res = {"base": a.base, "candidata": a.cand, "excluidos": sorted(excl), "tareas": sorted(solo), "calidad": {a.base: resumen(a.base), a.cand: resumen(a.cand)},
           "pareada_cand_menos_base": pareada, "pareada_por_tarea": por_tarea, "runner": run, "criterio": criterio,
           "nota": "IC95 bootstrap percentil, 10000 remuestreos por caso; latencia de consulta = suma de llamadas del caso (sin recuperación)"}
    json.dump(res, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("calidad", "pareada_cand_menos_base", "criterio")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
