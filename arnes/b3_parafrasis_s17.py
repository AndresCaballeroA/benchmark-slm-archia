# -*- coding: utf-8 -*-
"""S17, B3: robustez a la redacción. UNA hoja (b3_parafrasis/calif, 1 evaluador) con originales y paráfrasis mezclados
de tres configuraciones: base (base local: originales y paráfrasis corridos juntos), granite (originales = test r1 del
S16; paráfrasis = granite_rec_par) y pila_v2 (originales = test r1 del S14; paráfrasis = pila_v2_par).
Por caso: caída = media de las dos paráfrasis menos el original (puntaje = media de los tres ejes). Media sobre los 21
casos con IC95 bootstrap; y diferencia de caídas entre configuraciones, pareada por caso.
Uso: ~/venv_slm/bin/python b3_parafrasis_s17.py
"""
import glob
import io
import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
D = os.path.join(RES, "S17_estudios", "b3_parafrasis")
EJES = ["correccion", "viabilidad", "alineacion"]
B = 10000


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def ic(d, rng):
    m = rng.choice(np.asarray(d, float), size=(B, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    rng = np.random.default_rng(20261124)
    C = os.path.join(D, "calif")
    llave = {x["id_ciego"]: x for x in lj(os.path.join(C, "llave.json"))["items"]}
    notas = {x["id_ciego"]: x for p in sorted(glob.glob(os.path.join(C, "calif_lote*.json"))) for x in lj(p)}
    faltan = sorted(set(llave) - set(notas))
    v = {}  # (config, caso_original, "orig"|"p1"|"p2") -> ejes
    for idc, k in llave.items():
        if idc not in notas:
            continue
        cid = k["id_caso"]
        base, _, p = cid.partition("-p")
        n = {e: notas[idc][e] for e in EJES}
        n["media"] = sum(n.values()) / 3
        v[(k["config"], base, "orig" if not p else "p" + p)] = n
    cfgs = sorted({k[0] for k in v})
    casos = sorted({k[1] for k in v})
    out = {"generado_con": "arnes/b3_parafrasis_s17.py", "faltan": faltan, "n_casos": len(casos), "por_config": {}, "diferencias_de_caida": {}}
    caidas = {}
    for c in cfgs:
        d = {e: [] for e in EJES + ["media"]}
        ok = [k for k in casos if all((c, k, x) in v for x in ("orig", "p1", "p2"))]
        for k in ok:
            for e in EJES + ["media"]:
                d[e].append((v[(c, k, "p1")][e] + v[(c, k, "p2")][e]) / 2 - v[(c, k, "orig")][e])
        caidas[c] = dict(zip(ok, d["media"]))
        out["por_config"][c] = {"n": len(ok), "media_original": round(float(np.mean([v[(c, k, 'orig')]['media'] for k in ok])), 3),
                                "media_parafrasis": round(float(np.mean([(v[(c, k, 'p1')]['media'] + v[(c, k, 'p2')]['media']) / 2 for k in ok])), 3),
                                **{f"caida_{e}": {"media": round(float(np.mean(d[e])), 3), "ic95": ic(d[e], rng)} for e in EJES + ["media"]},
                                "por_tarea_caida_media": {t: round(float(np.mean([x for k, x in zip(ok, d["media"]) if k.startswith(t)])), 3) for t in ["T1", "T2", "T3", "T4"]},
                                "acuerdo_p1_p2_media_abs": round(float(np.mean([abs(v[(c, k, 'p1')]['media'] - v[(c, k, 'p2')]['media']) for k in ok])), 3)}
    for a, b in [("granite", "base"), ("granite", "pila_v2"), ("pila_v2", "base")]:
        if a in caidas and b in caidas:
            k = sorted(set(caidas[a]) & set(caidas[b]))
            dd = [caidas[a][x] - caidas[b][x] for x in k]
            out["diferencias_de_caida"][f"{a}_menos_{b}"] = {"n": len(k), "media": round(float(np.mean(dd)), 3), "ic95": ic(dd, rng)}
    json.dump(out, io.open(os.path.join(D, "analisis_b3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=0)[:3000])


if __name__ == "__main__":
    main()
