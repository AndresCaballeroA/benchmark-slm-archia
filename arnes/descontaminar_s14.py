# -*- coding: utf-8 -*-
"""Descontaminacion contra el TEST (regla 3 del S14): ningun item puede compartir un 13-grama de palabras con una
pregunta del test ni tener similitud coseno mayor que 0.85 con ella.

Se compara la PREGUNTA de cada item (y, con --con-respuesta, tambien su respuesta) contra las preguntas y respuestas
de referencia del test. Antes de comparar se quitan las instrucciones fijas de formato del arnes (sufijo de T3,
cierres de T4), que son texto del prompt y no contenido del caso; se registra.

Uso (venv ~/rag312):
  python descontaminar_s14.py --items ../resultados/S14_mejora/dev/dev.jsonl --salida ../resultados/S14_mejora/dev/descontaminacion.json
  python descontaminar_s14.py --items datos.jsonl --campo-pregunta pregunta --con-respuesta --contra test,dev ...
"""
import argparse
import io
import json
import os
import re

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TEST = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos_sin_T5.jsonl"))
DEV = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S14_mejora", "dev", "dev.jsonl"))
N = 13
UMBRAL_COS = 0.85
EMB = "Qwen/Qwen3-Embedding-0.6B"

# instrucciones fijas del arnes (no son contenido del caso)
FIJAS = [r"Return exactly three architectural tactics as a JSON array;.*$",
         r"Devuelve exactamente tres tácticas arquitectónicas como un arreglo JSON;.*$",
         r"Is this (proposal|architectural shift).*$", r"¿(La propuesta|Es una propuesta) .*$"]


def limpiar(t):
    for p in FIJAS:
        t = re.sub(p, "", t, flags=re.S)
    return t.strip()


def palabras(t):
    return re.findall(r"\w+", t.lower())


def ngramas(t, n=N):
    w = palabras(t)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def leer(ruta):
    return [json.loads(l) for l in io.open(ruta, encoding="utf-8") if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--campo-pregunta", default="pregunta")
    ap.add_argument("--campo-respuesta", default="respuesta_referencia")
    ap.add_argument("--con-respuesta", action="store_true", help="revisa tambien los 13-gramas de la respuesta")
    ap.add_argument("--contra", default="test", help="test o test,dev")
    ap.add_argument("--modelo-emb", default=EMB)
    ap.add_argument("--filtrados", default="", help="escribe aqui los items que pasan")
    a = ap.parse_args()

    ref = []
    for nombre in a.contra.split(","):
        # S17: además de "test" y "dev", acepta la ruta de cualquier .jsonl de casos (holdout fresco, dev ampliado)
        ruta = TEST if nombre == "test" else DEV if nombre == "dev" else nombre
        for c in leer(ruta):
            ref.append({"origen": nombre, "id": c["id"], "pregunta": limpiar(c["pregunta"]),
                        "respuesta": c.get("respuesta_referencia", "")})
    ng_ref = set()
    for r in ref:
        ng_ref |= ngramas(r["pregunta"]) | ngramas(r["respuesta"])

    items = leer(a.items)
    preg = [limpiar(it[a.campo_pregunta]) for it in items]

    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(a.modelo_emb, device="cuda")
    # simetrico: ambas preguntas como consultas, con la misma instruccion
    pr = "Instruct: Given a question, retrieve questions that ask the same thing\nQuery:"
    e_it = m.encode(preg, prompt=pr, normalize_embeddings=True, batch_size=32)
    e_ref = m.encode([r["pregunta"] for r in ref], prompt=pr, normalize_embeddings=True, batch_size=32)
    sim = e_it @ e_ref.T

    detalle, pasan = [], []
    for i, it in enumerate(items):
        comp = ngramas(preg[i]) | (ngramas(it.get(a.campo_respuesta, "")) if a.con_respuesta else set())
        inter = comp & ng_ref
        j = int(np.argmax(sim[i]))
        motivo = []
        if inter:
            motivo.append("13grama")
        if sim[i, j] > UMBRAL_COS:
            motivo.append("coseno")
        detalle.append({"id": it.get("id", i), "max_coseno": round(float(sim[i, j]), 4), "mas_parecido": ref[j]["id"],
                        "n_13gramas_compartidos": len(inter),
                        "ejemplo_13grama": " ".join(next(iter(inter))) if inter else "", "descartado": bool(motivo),
                        "motivo": motivo})
        if not motivo:
            pasan.append(it)
    res = {"items": a.items, "contra": a.contra, "n": len(items), "descartados": len(items) - len(pasan),
           "por_13grama": sum("13grama" in d["motivo"] for d in detalle),
           "por_coseno": sum("coseno" in d["motivo"] for d in detalle),
           "max_coseno_global": round(float(sim.max()), 4), "umbral_coseno": UMBRAL_COS, "n_grama": N,
           "modelo_embeddings": a.modelo_emb, "con_respuesta": a.con_respuesta,
           "nota": "Se quitan las instrucciones fijas de formato del arnes antes de comparar: " + " | ".join(FIJAS),
           "detalle": detalle}
    json.dump(res, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.filtrados:
        with io.open(a.filtrados, "w", encoding="utf-8") as fh:
            for it in pasan:
                fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "detalle"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
