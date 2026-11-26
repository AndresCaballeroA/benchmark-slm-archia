# -*- coding: utf-8 -*-
"""S17, B2: encogimiento del dev al test.
Dev: UNA hoja nueva (b2_encogimiento/calif, 160 ítems, 1 evaluador) con base (S14_optima con recuperación local),
pila_v2 (final del S14), granite_rec (combinación del S16) y q35_4b (alternativa). Test: la hoja del S16
(test_final/calif, 3 evaluadores, mediana por eje) con optima_r1, final_s14, granite_rec y q35_4b_alt.
Ganancia de cada configuración sobre la base, pareada por caso (puntaje del caso = media de los tres ejes), con IC95
bootstrap sobre casos (10000 remuestreos). Encogimiento = ganancia en el dev menos ganancia en el test; su IC95 sale de
remuestrear dev y test por separado (muestras independientes). Cada ganancia se calcula dentro de una sola hoja.
Uso: ~/venv_slm/bin/python b2_encogimiento_s17.py
"""
import glob
import io
import json
import os
import statistics as st

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
EJES = ["correccion", "viabilidad", "alineacion"]
DEV = os.path.join(RES, "S17_estudios", "b2_encogimiento", "calif")
TEST = os.path.join(RES, "S16_final", "test_final", "calif")
MAPA = {"base": "optima_r1", "pila_v2": "final_s14", "granite_rec": "granite_rec", "q35_4b": "q35_4b_alt"}
B = 10000


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def hoja(d, patron):
    llave = {x["id_ciego"]: x for x in lj(os.path.join(d, "llave.json"))["items"]}
    n_hoja = sum(len(lj(p)) for p in glob.glob(os.path.join(d, "hoja_lote*.json")))
    notas = {}
    for p in sorted(glob.glob(os.path.join(d, patron))):
        for x in lj(p):
            notas.setdefault(x["id_ciego"], []).append(x)
    faltan = sorted(set(llave) - set(notas))
    por = {}  # config -> caso -> {ejes, media, tarea}
    for idc, k in llave.items():
        if idc not in notas:
            continue
        med = {e: st.median([x[e] for x in notas[idc]]) for e in EJES}
        med["media"] = sum(med[e] for e in EJES) / 3
        med["tarea"] = k["tarea"]
        por.setdefault(k["config"], {})[k["id_caso"]] = med
    return por, {"n_items_hoja": n_hoja, "n_calificados": len(notas), "faltan": faltan,
                 "evaluadores_por_item": sorted({len(v) for v in notas.values()})}


def resumen(cs):
    v = list(cs.values())
    out = {e: round(float(np.mean([x[e] for x in v])), 3) for e in EJES + ["media"]}
    out["n"] = len(v)
    out["por_tarea"] = {}
    for t in ["T1", "T2", "T3", "T4"]:
        s = [x for x in v if x["tarea"] == t]
        out["por_tarea"][t] = {e: round(float(np.mean([x[e] for x in s])), 3) for e in EJES + ["media"]}
        out["por_tarea"][t]["cumple_S6"] = out["por_tarea"][t]["media"] >= 3.5 and min(out["por_tarea"][t][e] for e in EJES) >= 3.0
    out["cumple_S6"] = out["media"] >= 3.5 and min(out[e] for e in EJES) >= 3.0
    return out


def difs(a, b, eje="media"):
    casos = sorted(set(a) & set(b))
    return np.array([b[c][eje] - a[c][eje] for c in casos])


def ic(d, rng):
    m = rng.choice(d, size=(B, len(d)), replace=True).mean(axis=1)
    return m, [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    rng = np.random.default_rng(20261124)
    dev, cdev = hoja(DEV, "calif_lote*.json")
    test, ctest = hoja(TEST, "calif_e*_lote*.json")
    out = {"generado_con": "arnes/b2_encogimiento_s17.py", "control_dev": cdev, "control_test": ctest,
           "nota": ("La base del dev es S14_optima con recuperación local (nomic, palancas/base/dev-r1); la del test es "
                    "optima_r1 (T2 con fragmentos guardados de text-embedding-3-small del S10). Dev: 1 evaluador por ítem; "
                    "test: mediana de 3 evaluadores."),
           "dev": {k: resumen(v) for k, v in dev.items()},
           "test": {k: resumen(test[MAPA[k]]) for k in MAPA}, "ganancias": {}}
    for k in ["pila_v2", "granite_rec", "q35_4b"]:
        g = {}
        for eje in EJES + ["media"]:
            dd = difs(dev["base"], dev[k], eje)
            dt = difs(test[MAPA["base"]], test[MAPA[k]], eje)
            md, icd = ic(dd, rng)
            mt, ict = ic(dt, rng)
            enc = md - mt
            g[eje] = {"dev": round(float(dd.mean()), 3), "dev_ic95": icd, "test": round(float(dt.mean()), 3), "test_ic95": ict,
                      "encogimiento_dev_menos_test": round(float(dd.mean() - dt.mean()), 3),
                      "encogimiento_ic95": [round(float(np.percentile(enc, 2.5)), 3), round(float(np.percentile(enc, 97.5)), 3)],
                      "retencion_test_sobre_dev": round(float(dt.mean() / dd.mean()), 3) if dd.mean() else None}
        g["por_tarea_media"] = {}
        for t in ["T1", "T2", "T3", "T4"]:
            sd = {c: v for c, v in dev[k].items() if v["tarea"] == t}
            bd = {c: v for c, v in dev["base"].items() if v["tarea"] == t}
            st_ = {c: v for c, v in test[MAPA[k]].items() if v["tarea"] == t}
            bt = {c: v for c, v in test[MAPA["base"]].items() if v["tarea"] == t}
            g["por_tarea_media"][t] = {"dev": round(float(difs(bd, sd).mean()), 3), "test": round(float(difs(bt, st_).mean()), 3)}
        out["ganancias"][k] = g
    # granite frente a las demás (mismo par en ambos conjuntos)
    out["granite_menos_otros"] = {}
    for k in ["pila_v2", "q35_4b"]:
        dd = difs(dev[k], dev["granite_rec"])
        dt = difs(test[MAPA[k]], test["granite_rec"])
        out["granite_menos_otros"][k] = {"dev": round(float(dd.mean()), 3), "dev_ic95": ic(dd, rng)[1],
                                         "test": round(float(dt.mean()), 3), "test_ic95": ic(dt, rng)[1]}
    # 4B: umbral 3.5
    d4 = np.array([v["media"] for v in dev["q35_4b"].values()])
    t4 = np.array([v["media"] for v in test["q35_4b_alt"].values()])
    out["q35_4b_umbral"] = {"dev_media": round(float(d4.mean()), 3), "dev_ic95": ic(d4, rng)[1],
                            "test_media": round(float(t4.mean()), 3), "test_ic95": ic(t4, rng)[1],
                            "dev_seleccion_S16": 3.517, "fuente_dev_seleccion": "S16_final/calif_finalistas/calidad_finalistas.json",
                            "prob_bootstrap_dev_mayor_3.5": round(float((ic(d4, rng)[0] >= 3.5).mean()), 3),
                            "prob_bootstrap_test_mayor_3.5": round(float((ic(t4, rng)[0] >= 3.5).mean()), 3)}
    # valores del dev en el momento de elegir (hojas distintas: solo referencia, no se comparan entre sí)
    out["dev_al_elegir_referencia"] = {
        "base": {"media": 2.71, "fuente": "CONTINUAR_AQUI S14 (base del dev, ronda 4)"},
        "granite_rec": {"media": 4.067, "fuente": "S16_final/calif_finalistas/calidad_finalistas.json (gr_s16)"},
        "q35_4b": {"media": 3.517, "fuente": "S16_final/calif_finalistas/calidad_finalistas.json (q35_s16)"}}
    sal = os.path.join(RES, "S17_estudios", "b2_encogimiento", "analisis_b2.json")
    json.dump(out, io.open(sal, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"control": [cdev, ctest], "dev": {k: [v["media"], v["correccion"], v["viabilidad"], v["alineacion"]] for k, v in out["dev"].items()},
                      "test": {k: v["media"] for k, v in out["test"].items()}}, ensure_ascii=False))
    for k, g in out["ganancias"].items():
        print(k, json.dumps(g["media"], ensure_ascii=False), g["por_tarea_media"])
    print(json.dumps(out["granite_menos_otros"], ensure_ascii=False))
    print(json.dumps(out["q35_4b_umbral"], ensure_ascii=False))


if __name__ == "__main__":
    main()
