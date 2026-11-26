# -*- coding: utf-8 -*-
"""Clasifica cada respuesta de T2 en responde / rechaza / con_reservas (criterio del S8).

Reemplaza la expresion regular de rechazo, que se equivoca con respuestas que mencionan un limite del
contexto pero si responden. Un modelo grande por API (gpt-5-mini) aplica el criterio con la pregunta,
el contexto que vio el modelo y la respuesta. Cada texto distinto se clasifica una sola vez (cache por
hash), asi que las salidas identicas entre repeticiones no se pagan dos veces.

Criterio:
  rechaza       dice que el contexto no alcanza o que no puede responder, y NO da una respuesta sustantiva
  con_reservas  da una respuesta sustantiva pero advierte que el contexto es parcial o insuficiente
  responde      da una respuesta sustantiva sin declarar el contexto insuficiente (sea o no correcta)
  sin_salida    salida vacia (fallo de la API)

Uso:
  python clasificar_t2.py --entrada benchmark   # resultados/corrida3-S10-r*/ (T2 con oraculo y recorte 2 x 400)
  python clasificar_t2.py --entrada indice_S10_local
  python clasificar_t2.py --entrada indice_S10
"""
import argparse
import glob
import hashlib
import io
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from backends import OpenAICompatible

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
CACHE = os.path.join(RES, "analisis_v1", "cache_clasificacion_t2.json")

PROMPT = """You classify an answer to a question that had to be answered ONLY from a retrieved context.
Categories (apply literally):
- "rechaza": the answer states that the context is insufficient / does not contain the information / it cannot answer, AND it gives no substantive answer to the question (a generic sentence or a restatement is not substantive).
- "con_reservas": it gives a substantive answer (at least one specific claim that addresses the question) BUT explicitly says the context is partial, limited or insufficient for part of the question.
- "responde": it gives a substantive answer without declaring the context insufficient, regardless of correctness.

QUESTION:
{pregunta}

RETRIEVED CONTEXT THE MODEL SAW:
{contexto}

ANSWER TO CLASSIFY:
{respuesta}

Return ONLY a JSON object: {{"categoria": "rechaza" | "con_reservas" | "responde", "motivo": "<one short sentence in Spanish>"}}"""

ESQUEMA = {"type": "object", "properties": {"categoria": {"type": "string", "enum": ["rechaza", "con_reservas", "responde"]},
                                            "motivo": {"type": "string"}}, "required": ["categoria", "motivo"]}


def filas(entrada):
    if entrada == "benchmark":
        for f in sorted(glob.glob(os.path.join(RES, "corrida3-S10-r*", "*.respuestas.jsonl"))):
            for l in io.open(f, encoding="utf-8"):
                d = json.loads(l)
                if d["prueba"] == "tarea" and d["id_tarea"] == "T2":
                    yield {**d, "condicion": d["modo_formato"]}
    elif entrada.startswith("corrida"):
        # S12: T2 del benchmark (oraculo 2 x 400) de otra corrida, p. ej. corrida4-S12-r1
        for f in sorted(glob.glob(os.path.join(RES, entrada, "*.respuestas.jsonl"))):
            for l in io.open(f, encoding="utf-8"):
                d = json.loads(l)
                if d["prueba"] == "tarea" and d["id_tarea"] == "T2":
                    yield {**d, "condicion": d["modo_formato"]}
    else:
        for f in sorted(glob.glob(os.path.join(RES, entrada, "*__t2.respuestas.jsonl"))):
            for l in io.open(f, encoding="utf-8"):
                d = json.loads(l)
                yield {**d, "condicion": d["modo_formato"]}


def contexto(prompt):
    m = re.search(r"Retrieved context:\n(.*?)\n\nQuestion:\n(.*)$", prompt or "", flags=re.S)
    return (m.group(1), m.group(2).strip()) if m else ("", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--modelo", default="gpt-5-mini")
    ap.add_argument("--hilos", type=int, default=6)
    ap.add_argument("--cache", default="", help="S12: archivo de cache propio (no se toca el del S10)")
    a = ap.parse_args()
    global CACHE
    if a.cache:
        CACHE = a.cache
    clave = os.environ.get("OPENAI_API_KEY", "")
    if not clave:
        raise SystemExit("OPENAI_API_KEY vacia")
    cache = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    datos = list(filas(a.entrada))
    pend = {}
    for d in datos:
        ctx, preg = contexto(d.get("prompt_usuario"))
        d["_hash"] = hashlib.sha256((preg + "\x00" + ctx + "\x00" + (d.get("salida") or "")).encode()).hexdigest()
        if (d.get("salida") or "").strip() and d["_hash"] not in cache:
            pend[d["_hash"]] = (preg, ctx, d["salida"])
    print(f"{len(datos)} respuestas, {len(pend)} textos distintos por clasificar", flush=True)

    def una(item):
        h, (preg, ctx, resp) = item
        be = OpenAICompatible("https://api.openai.com/v1", a.modelo, api_key=clave, max_tokens=4000)
        r = be.completar([{"role": "user", "content": PROMPT.format(pregunta=preg, contexto=ctx or "(none)", respuesta=resp)}],
                         esquema=ESQUEMA, nombre_esquema="clasificacion")
        try:
            out = json.loads(r.texto)
        except (TypeError, json.JSONDecodeError):
            out = {"categoria": None, "motivo": f"error: {(r.error or 'json')[:80]}"}
        out.update(tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida, modelo=a.modelo)
        return h, out

    with ThreadPoolExecutor(max_workers=a.hilos) as ex:
        for h, out in ex.map(una, list(pend.items())):
            cache[h] = out
    io.open(CACHE, "w", encoding="utf-8").write(json.dumps(cache, ensure_ascii=False, indent=1))

    filas_out, resumen = [], defaultdict(Counter)
    for d in datos:
        if not (d.get("salida") or "").strip():
            cat, mot = "sin_salida", (d.get("error") or "")[:80]
        else:
            c = cache.get(d["_hash"], {})
            cat, mot = c.get("categoria") or "sin_clasificar", c.get("motivo", "")
        filas_out.append({"id_corrida": d["id_corrida"], "modelo": d["modelo"], "condicion": d["condicion"],
                          "id_caso": d["id_caso"], "clasificacion": cat, "motivo": mot})
        resumen[f"{d['modelo']} | {d['condicion']}"][cat] += 1
    destino = os.path.join(RES, "analisis_v1") if a.entrada == "benchmark" else os.path.join(RES, a.entrada)
    nombre = "clasificacion_t2_benchmark" if a.entrada == "benchmark" or a.entrada.startswith("corrida") else "clasificacion_t2"
    import csv
    with io.open(os.path.join(destino, nombre + ".csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas_out[0].keys()))
        w.writeheader()
        w.writerows(filas_out)
    res = {"criterio": __doc__.split("Criterio:")[1].split("Uso:")[0].strip(), "clasificador": a.modelo,
           "por_modelo_condicion": {k: dict(v) for k, v in sorted(resumen.items())}}
    io.open(os.path.join(destino, nombre + ".json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
    for k, v in sorted(resumen.items()):
        print(f"  {k:40s} {dict(v)}")


if __name__ == "__main__":
    main()
