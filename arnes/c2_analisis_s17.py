# -*- coding: utf-8 -*-
"""S17, C2: candidatas de T1 frente a la referencia (Granite recomendada) en el dev ampliado de T1, dentro de UNA hoja.
Aplica la regla prerregistrada (decisiones_S17.json, prerregistro_C2): adopta si la diferencia pareada de la media de T1
tiene IC95 con límite inferior > 0 y ningún eje baja más de 0.2. Agrega validez al primer intento, fallos y latencia
(consulta p50/p95, que en T1 es la llamada del investigador más la del clasificador) desde los CSV del runner, y la
latencia de la respuesta hipotética de L12 si existe. También por cobertura (dentro y fuera del corpus).
Uso: ~/venv_slm/bin/python c2_analisis_s17.py --hoja c2_palancas_t1/calif_r1 --ref ref --salida c2_palancas_t1/analisis_r1.json
"""
import argparse
import glob
import io
import json
import os

import numpy as np

from comparar_s14 import metricas_runner

AQUI = os.path.dirname(os.path.abspath(__file__))
S17 = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S17_estudios"))
C2 = os.path.join(S17, "c2_palancas_t1")
EJES = ["correccion", "viabilidad", "alineacion"]
B = 10000


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def ic(d, rng):
    m = rng.choice(np.asarray(d, float), size=(B, len(d)), replace=True).mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoja", required=True)
    ap.add_argument("--ref", default="ref")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--dirs", nargs="*", default=[], help="etiqueta=carpeta de corrida (por defecto c2_palancas_t1/<etiqueta>)")
    a = ap.parse_args()
    rng = np.random.default_rng(20261125)
    H = os.path.join(S17, a.hoja)
    llave = {x["id_ciego"]: x for x in lj(os.path.join(H, "llave.json"))["items"]}
    notas = {x["id_ciego"]: x for p in sorted(glob.glob(os.path.join(H, "calif_lote*.json"))) for x in lj(p)}
    cob = {c["id"]: c["cobertura"] for c in map(json.loads, io.open(os.path.join(C2, "dev_T1_ampliado.jsonl"), encoding="utf-8"))}
    v = {}
    for idc, k in llave.items():
        if idc in notas:
            n = {e: notas[idc][e] for e in EJES}
            n["media"] = sum(n.values()) / 3
            v.setdefault(k["config"], {})[k["id_caso"]] = n
    dirs = dict(x.split("=", 1) for x in a.dirs)
    out = {"generado_con": "arnes/c2_analisis_s17.py", "hoja": a.hoja, "faltan": sorted(set(llave) - set(notas)),
           "regla": lj(os.path.join(S17, "decisiones_S17.json"))["prerregistro_C2"]["regla_adopcion"], "configs": {}, "comparaciones": {}}
    for c, cs in v.items():
        r = {e: round(float(np.mean([x[e] for x in cs.values()])), 3) for e in EJES + ["media"]}
        r["n"] = len(cs)
        r["dentro_corpus_media"] = round(float(np.mean([x["media"] for k, x in cs.items() if cob[k] != "fuera_de_corpus"])), 3)
        r["fuera_corpus_media"] = round(float(np.mean([x["media"] for k, x in cs.items() if cob[k] == "fuera_de_corpus"])), 3)
        d = dirs.get(c, os.path.join(C2, c))
        if os.path.isdir(d):
            r["runner"] = metricas_runner(d)
        out["configs"][c] = r
    hy = os.path.join(C2, "hyde_devT1.json")
    if os.path.exists(hy):
        s = [x["s"] for x in lj(hy).values()]
        out["L12_respuesta_hipotetica_s"] = {"p50": round(float(np.percentile(s, 50)), 2), "p95": round(float(np.percentile(s, 95)), 2)}
    ref = v[a.ref]
    for c in sorted(v):
        if c == a.ref:
            continue
        k = sorted(set(ref) & set(v[c]))
        r = {}
        for e in EJES + ["media"]:
            d = [v[c][x][e] - ref[x][e] for x in k]
            r[e] = {"dif": round(float(np.mean(d)), 3), "ic95": ic(d, rng)}
        for nombre, filt in [("dentro_corpus", lambda x: cob[x] != "fuera_de_corpus"), ("fuera_corpus", lambda x: cob[x] == "fuera_de_corpus")]:
            kk = [x for x in k if filt(x)]
            d = [v[c][x]["media"] - ref[x]["media"] for x in kk]
            r[nombre] = {"n": len(kk), "dif": round(float(np.mean(d)), 3), "ic95": ic(d, rng)}
        r["n"] = len(k)
        r["cumple_regla"] = bool(r["media"]["ic95"][0] > 0 and all(r[e]["dif"] >= -0.2 for e in EJES))
        r["sube_puntual"] = r["media"]["dif"] > 0
        out["comparaciones"][f"{c}_menos_{a.ref}"] = r
    json.dump(out, io.open(os.path.join(S17, a.salida), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c, r in out["configs"].items():
        print(c, r["media"], r["correccion"], r["viabilidad"], r["alineacion"], "dentro", r["dentro_corpus_media"], "fuera", r["fuera_corpus_media"],
              (r.get("runner") or {}).get("validez_primer_intento"), (r.get("runner") or {}).get("consulta_p95_s"))
    for c, r in out["comparaciones"].items():
        print(c, r["media"], {e: r[e]["dif"] for e in EJES}, "dentro", r["dentro_corpus"]["dif"], "fuera", r["fuera_corpus"]["dif"], "REGLA:", r["cumple_regla"])


if __name__ == "__main__":
    main()
