# -*- coding: utf-8 -*-
"""S17, C1: diagnóstico de T1 a partir de lo ya calificado (sin correr ni calificar nada nuevo).
1. Causas de la nota baja: clasificación por reglas de palabras clave sobre las justificaciones de los evaluadores
   (multietiqueta; se publican las reglas). Se reporta por grupo: test S16, test S14, dev; y por configuración.
2. Longitud: correlación de Spearman entre palabras de la respuesta y cada eje, dentro de cada hoja, con y sin las
   respuestas que se niegan (media 0 por rechazo). También por campo del investigatorSchema.
3. Recuperación en T1: páginas que llegan con L1 (contextos_L1 del dev y del test) frente a las páginas fuente del caso.
Salida: resultados/S17_estudios/c1_diagnostico/c1_cifras.json
Uso: ~/venv_slm/bin/python c1_diagnostico_s17.py
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")
D = os.path.join(RES, "S17_estudios", "c1_diagnostico")
EJES = ["correccion", "viabilidad", "alineacion"]

REGLAS = {
    "rechazo_o_sin_contenido": r"no lo cubre|se niega|niega a responder|no est[aá] en el (material|contexto)|sin contenido evaluable|no aporta (ningún )?contenido|no responde",
    "error_conceptual_o_fuera_de_tema": r"fuera de tema|confunde|incorrect|equivocad|error conceptual|niega que|impreciso|imprecisi[oó]n",
    "sin_compromisos_ni_costos": r"compromis|costo|trade-?off|desventaja|beneficios? o costos|cu[aá]ndo no|caso donde .* no convenga|no explicita beneficios",
    "ejemplo_no_concreto_o_ausente": r"sin (un )?ejemplo|sin un caso concreto|ejemplo (es |son )?(gen[eé]ric|vago|confus|d[eé]bil|superficial|poco)|ejemplos? (gen[eé]ricos|superficiales|confusos)|ejemplo [^;,.]*(sin|no tiene|carece)[^;,.]*(medi|cuantitativ|escenario)|no da [^;,.]*ejemplo|ni da [^;,.]*ejemplo|ejemplo solo repite",
    "definicion_incompleta_o_superficial": r"escuet|superficial|vag[ao]|incomplet|d[eé]bil|gen[eé]ric[ao]s? pero|apenas|queda (solo )?(insinuad|impl[ií]cit)",
    "respuesta_corta": r"breve|escuet|corta\b",
    "omite_punto_clave_especifico": r"no relaciona|no explica|omite|no menciona|falta|no distingue|no ubica|no contrasta|no identifica|no enumera|no presenta",
}


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 4 or x.std() == 0 or y.std() == 0:
        return None
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    return round(float(np.corrcoef(rx, ry)[0, 1]), 3)


def boot_r(x, y, B=2000, seed=7):
    rng = np.random.default_rng(seed)
    x, y = np.asarray(x, float), np.asarray(y, float)
    rs = []
    for _ in range(B):
        i = rng.integers(0, len(x), len(x))
        r = spearman(x[i], y[i])
        if r is not None:
            rs.append(r)
    return [round(float(np.percentile(rs, 2.5)), 3), round(float(np.percentile(rs, 97.5)), 3)] if rs else None


def main():
    it = [json.loads(l) for l in io.open(os.path.join(D, "t1_items.jsonl"), encoding="utf-8")]
    for x in it:
        txt = " ".join(x["justificaciones"]).lower()
        x["causas"] = [k for k, p in REGLAS.items() if re.search(p, txt)]
        x["grupo"] = x["hoja"] if x["conjunto"] == "test" else "dev"
    out = {"generado_con": "arnes/c1_diagnostico_s17.py", "reglas_causas": REGLAS, "n_items": len(it)}

    # 1. causas
    causas = {}
    for g in ["test_S16", "test_S14", "dev", "todos"]:
        sub = [x for x in it if g == "todos" or x["grupo"] == g]
        bajos = [x for x in sub if x["media"] < 4]
        c = Counter(k for x in bajos for k in x["causas"])
        causas[g] = {"n": len(sub), "n_bajo_4": len(bajos),
                     "frecuencia_en_bajos": {k: [c[k], round(c[k] / len(bajos), 3) if bajos else None] for k in REGLAS},
                     "media_ejes": {e: round(float(np.mean([x[e] for x in sub])), 3) for e in EJES}}
    porcfg = {}
    for x in it:
        if x["hoja"] == "test_S16":
            porcfg.setdefault(x["config"], []).append(x)
    causas["test_S16_por_config"] = {
        k: {"media": round(float(np.mean([x["media"] for x in v])), 3),
            **{e: round(float(np.mean([x[e] for x in v])), 3) for e in EJES},
            "media_sin_T1_01": round(float(np.mean([x["media"] for x in v if x["id_caso"] != "T1-01"])), 3),
            "causas": dict(Counter(k2 for x in v for k2 in x["causas"]))} for k, v in porcfg.items()}
    out["causas"] = causas

    # 2. longitud
    lon = {}
    por_hoja = defaultdict(list)
    for x in it:
        por_hoja[x["hoja"]].append(x)
    for h, v in por_hoja.items():
        sin_rech = [x for x in v if "rechazo_o_sin_contenido" not in x["causas"]]
        lon[h] = {"n": len(v), "palabras_mediana": float(np.median([x["palabras"] for x in v])),
                  "todos": {e: spearman([x["palabras"] for x in v], [x[e] for x in v]) for e in EJES + ["media"]},
                  "sin_rechazos": {"n": len(sin_rech), **{e: spearman([x["palabras"] for x in sin_rech], [x[e] for x in sin_rech]) for e in EJES + ["media"]}}}
    todos = [x for x in it if "rechazo_o_sin_contenido" not in x["causas"]]
    lon["agregado_sin_rechazos"] = {"n": len(todos), **{e: {"rho": spearman([x["palabras"] for x in todos], [x[e] for x in todos]),
                                                            "ic95": boot_r([x["palabras"] for x in todos], [x[e] for x in todos])} for e in EJES + ["media"]}}
    # por tramos de longitud (sin rechazos)
    q = np.percentile([x["palabras"] for x in todos], [33.3, 66.7])
    tramos = {"corta": [x for x in todos if x["palabras"] <= q[0]], "media": [x for x in todos if q[0] < x["palabras"] <= q[1]],
              "larga": [x for x in todos if x["palabras"] > q[1]]}
    lon["tramos_sin_rechazos"] = {"cortes_palabras": [round(float(v), 1) for v in q],
                                  **{k: {"n": len(v), **{e: round(float(np.mean([x[e] for x in v])), 3) for e in EJES + ["media"]}} for k, v in tramos.items()}}
    # por campo
    con_campos = [x for x in todos if x.get("campos")]
    lon["por_campo_sin_rechazos"] = {f: {e: spearman([x["campos"][f] for x in con_campos], [x[e] for x in con_campos]) for e in EJES}
                                     for f in ("definition", "useCases", "examples")}
    lon["granite"] = {}
    for h, cfgs in [("test_S16", ["granite_rec"]), ("dev_finalistas_S16", ["gr_s16", "gr_l2c"])]:
        v = [x for x in it if x["hoja"] == h and x["config"] in cfgs]
        lon["granite"][h] = {"n": len(v), "palabras": [x["palabras"] for x in v],
                             "palabras_mediana": float(np.median([x["palabras"] for x in v])),
                             "campos_mediana": {f: float(np.median([x["campos"][f] for x in v if x.get("campos")])) for f in ("definition", "useCases", "examples")}}
    v = [x for x in it if x["hoja"] == "test_S16" and x["config"] == "gpt-5-mini"]
    lon["gpt5mini_test_palabras_mediana"] = float(np.median([x["palabras"] for x in v]))
    v = [x for x in it if x["hoja"] == "test_S16" and x["config"] == "q38_27b_techo"]
    lon["q38_test_palabras_mediana"] = float(np.median([x["palabras"] for x in v]))
    out["longitud"] = lon

    # 3. recuperación en T1
    rec = {}
    for conj, casos_p, ctx_p in [("test", os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl"), os.path.join(RES, "S14_mejora", "test_final", "contextos_L1_test.json")),
                                 ("dev", os.path.join(RES, "S14_mejora", "dev", "dev.jsonl"), os.path.join(RES, "S14_mejora", "dev", "contextos_L1.json"))]:
        ctx = json.load(io.open(ctx_p, encoding="utf-8"))
        filas = []
        for l in io.open(casos_p, encoding="utf-8"):
            c = json.loads(l)
            if c["tarea"] != "T1":
                continue
            oro = {(f["libro"], p) for f in c["fuentes"] for p in f["paginas"]}
            pag = [(p[0], p[1]) for p in ctx.get(c["id"], {}).get("paginas", [])]
            filas.append({"id": c["id"], "cobertura": c["cobertura"], "n_paginas_recuperadas": len(pag),
                          "paginas_oro": len(oro), "aciertos": len(oro & set(pag)),
                          "alguna_pagina_oro": bool(oro & set(pag)) if oro else None})
        dentro = [f for f in filas if f["cobertura"] != "fuera_de_corpus"]
        rec[conj] = {"casos": filas, "n": len(filas), "fuera_de_corpus": sum(f["cobertura"] == "fuera_de_corpus" for f in filas),
                     "dentro_con_alguna_pagina_oro": sum(bool(f["alguna_pagina_oro"]) for f in dentro), "dentro": len(dentro),
                     "dentro_sin_contexto": sum(f["n_paginas_recuperadas"] == 0 for f in dentro),
                     "fuera_con_contexto": sum(f["n_paginas_recuperadas"] > 0 for f in filas if f["cobertura"] == "fuera_de_corpus")}
    out["recuperacion_T1"] = rec
    json.dump(out, io.open(os.path.join(D, "c1_cifras.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out["causas"][k] for k in ["test_S16", "dev"]}, ensure_ascii=False, indent=0)[:2500])
    print(json.dumps(out["causas"]["test_S16_por_config"], ensure_ascii=False)[:1500])
    print(json.dumps(out["longitud"]["agregado_sin_rechazos"], ensure_ascii=False))
    print(json.dumps(out["longitud"]["tramos_sin_rechazos"], ensure_ascii=False))
    print(json.dumps(out["longitud"]["por_campo_sin_rechazos"], ensure_ascii=False))
    print({k: v["palabras_mediana"] for k, v in out["longitud"]["granite"].items()}, out["longitud"]["gpt5mini_test_palabras_mediana"], out["longitud"]["q38_test_palabras_mediana"])
    print({k: {kk: vv for kk, vv in v.items() if kk != "casos"} for k, v in rec.items()})


if __name__ == "__main__":
    main()
