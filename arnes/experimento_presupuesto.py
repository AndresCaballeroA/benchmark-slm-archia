# -*- coding: utf-8 -*-
"""Experimento: curva de presupuesto de contexto para local_RAG.

Continua el experimento del recorte. Alli se compararon los dos extremos con las mismas
paginas correctas: 2 fragmentos de 400 caracteres (lo que hace ArchIA hoy) y las paginas
completas. Aqui se agregan puntos intermedios cambiando SOLO el tope de caracteres por
fragmento, que en ArchIA es una constante (graph.py:1013-1022): 2 x 1000 y 2 x 2000.

Mismo prompt, mismos casos, mismos modelos y mismo limite de salida que experimento_recorte,
para que los cuatro puntos de la curva sean comparables.

Uso: python experimento_presupuesto.py --modelos qwen2.5:3b phi3.5 llama3.2:3b
"""
import argparse
import csv
import io
import json
import os
import re

import prompts
from backends import OpenAICompatible
from experimento_recorte import PATRONES_RECHAZO, prompt_t2
from runner import textos_citados

TOPES = (1000, 2000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", default="../conjunto_evaluacion/casos.jsonl")
    ap.add_argument("--corpus", default="../corpus")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--modelos", nargs="+", required=True)
    ap.add_argument("--salida", default="../resultados/experimento_presupuesto")
    a = ap.parse_args()

    casos = [json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()]
    casos = [c for c in casos if c["tarea"] == "T2" and c["cobertura"] in ("indexado", "no_indexado")]
    os.makedirs(a.salida, exist_ok=True)
    cols = ["modelo", "id_caso", "cobertura", "condicion", "tope_por_fragmento", "caracteres_contexto",
            "tokens_entrada", "tokens_salida", "total_ms", "rechaza", "cita_fragmento", "salida"]
    filas = []
    for modelo in a.modelos:
        be = OpenAICompatible(a.base_url, modelo, max_tokens=700)
        be.completar([{"role": "user", "content": "Reply with: ok"}])  # calentamiento
        for c in casos:
            textos = textos_citados(c, a.corpus)
            for tope in TOPES:
                frags = prompts.fragmentos_archia(textos, n=2, max_chars=tope)
                r = be.completar([{"role": "user", "content": prompt_t2(c["pregunta"], frags)}])
                txt = r.texto or ""
                filas.append({
                    "modelo": modelo, "id_caso": c["id"], "cobertura": c["cobertura"], "condicion": f"2x{tope}",
                    "tope_por_fragmento": tope, "caracteres_contexto": sum(len(f) for f in frags),
                    "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida, "total_ms": round(r.total_ms or 0),
                    "rechaza": bool(PATRONES_RECHAZO.search(txt[:400])),
                    "cita_fragmento": bool(re.search(r"\[\d+\]", txt)), "salida": txt.replace("\n", " "),
                })
                f = filas[-1]
                print(f"  {modelo:12s} {c['id']} {f['condicion']:7s} ctx={f['caracteres_contexto']:>5} "
                      f"rechaza={f['rechaza']!s:5s} cita={f['cita_fragmento']!s:5s}", flush=True)
    with io.open(os.path.join(a.salida, "presupuesto.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)
    print("OK", len(filas), "filas")


if __name__ == "__main__":
    main()
