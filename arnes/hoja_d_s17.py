# -*- coding: utf-8 -*-
"""S17, D1 y D3: UNA hoja ciega (1 evaluador por ítem) con
  - D3: las tres repeticiones de Granite recomendada en el test (granite_rec-r1, r2, r3; 63 ítems);
  - D1: cinco perturbaciones de 20 respuestas de r1 (todas menos T1-01, que no tiene contenido): error conceptual plantado,
        sin compromisos ni costos, relleno genérico correcto pero irrelevante (estas tres redactadas por un subagente aparte
        en d_evaluadores/perturbaciones_redactadas.json), fuera de tema (la respuesta r1 del caso i+10 de la lista, siempre
        de otra tarea) y truncada (la primera mitad de los caracteres).
Los originales de D1 son los ítems de r1 de la misma hoja. Mismo formato de ítem que hoja_ciega_s14.py.
Uso: ~/venv_slm/bin/python hoja_d_s17.py
"""
import io
import json
import os
import random

import hoja_ciega_s14 as H

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
TF = os.path.join(RES, "S16_final", "test_final")
D = os.path.join(RES, "S17_estudios", "d_evaluadores")
SAL = os.path.join(D, "calif")
LOTES = 6
SEMILLA = 20261125


def main():
    casos = {c["id"]: c for c in H.leer(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos_sin_T5.jsonl"))}
    reps = {r: H.respuestas(os.path.join(TF, f"granite_rec-r{r}")) for r in (1, 2, 3)}
    red = {x["id_caso"]: x for x in json.load(io.open(os.path.join(D, "perturbaciones_redactadas.json"), encoding="utf-8"))}
    orig = json.load(io.open(os.path.join(D, "originales_para_perturbar.json"), encoding="utf-8"))["items"]
    ids = [x["id_caso"] for x in orig]
    assert len(ids) == 20 and set(ids) == set(red), "faltan perturbaciones"
    for x in orig:  # los originales que vio el subagente son exactamente r1
        assert x["respuesta"] == reps[1][x["id_caso"]]["respuesta"]
    items = []
    for r in (1, 2, 3):
        for cid, v in reps[r].items():
            items.append((f"r{r}", cid, v["respuesta"], v["contexto"]))
    fuera = {}
    for i, cid in enumerate(ids):
        otro = ids[(i + 10) % 20]
        assert casos[otro]["tarea"] != casos[cid]["tarea"]
        fuera[cid] = otro
    for cid in ids:
        ctx = reps[1][cid]["contexto"]
        o = reps[1][cid]["respuesta"]
        items += [("pert_error", cid, red[cid]["error"], ctx), ("pert_sin_compromisos", cid, red[cid]["sin_compromisos"], ctx),
                  ("pert_relleno", cid, red[cid]["relleno"], ctx), ("pert_fuera_de_tema", cid, reps[1][fuera[cid]]["respuesta"], ctx),
                  ("pert_truncada", cid, o[:len(o) // 2], ctx)]
    random.Random(SEMILLA).shuffle(items)
    hoja, llave = [], []
    for n, (cfg, cid, resp, ctx) in enumerate(items, 1):
        c = casos[cid]
        it = {"id_ciego": f"X{n:03d}", "tarea": c["tarea"], "idioma": c["idioma"], "pregunta": c["pregunta"],
              "respuesta_referencia": c["respuesta_referencia"], "puntos_clave": c["puntos_clave"]}
        if c["tarea"] == "T2":
            it["contexto"] = ctx
        it["respuesta"] = resp
        hoja.append(it)
        llave.append({"id_ciego": it["id_ciego"], "config": cfg, "id_caso": cid, "tarea": c["tarea"],
                      **({"fuera_de_tema_desde": fuera[cid]} if cfg == "pert_fuera_de_tema" else {})})
    os.makedirs(SAL, exist_ok=True)
    tam = -(-len(hoja) // LOTES)
    for k in range(LOTES):
        io.open(os.path.join(SAL, f"hoja_lote{k + 1}.json"), "w", encoding="utf-8").write(json.dumps(hoja[k * tam:(k + 1) * tam], ensure_ascii=False, indent=1))
    io.open(os.path.join(SAL, "llave.json"), "w", encoding="utf-8").write(json.dumps({"semilla": SEMILLA, "items": llave}, ensure_ascii=False, indent=1))
    print(len(hoja), "ítems en", LOTES, "lotes ->", SAL)


if __name__ == "__main__":
    main()
