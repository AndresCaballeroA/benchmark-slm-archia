# -*- coding: utf-8 -*-
"""Experimento: efecto del recorte de contexto de local_RAG con recuperacion perfecta.

Pregunta: si al modelo le llegan EXACTAMENTE las paginas que contienen la respuesta
(recuperacion oraculo), ¿el recorte de ArchIA a 2 fragmentos de 400 caracteres
(graph.py:1013-1022) le deja la informacion necesaria?

Dos condiciones con las mismas paginas y el mismo prompt:
  recorte_archia     2 fragmentos de 400 caracteres, como hace local_RAG hoy
  contexto_completo  las paginas citadas completas, hasta un tope que cabe en la ventana

Solo usa los casos T2 con cobertura indexado o no_indexado: los fuera_de_corpus no tienen
paginas que pasar. La deteccion de rechazo es heuristica y se deja la salida completa para
revisarla a mano.

Uso: python experimento_recorte.py --modelos qwen2.5:3b phi3.5 llama3.2:3b
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re

import prompts
from backends import OpenAICompatible
from runner import textos_citados

TOPE_CARACTERES = 12000  # cabe holgado en 8192 tokens junto con el prompt
PATRONES_RECHAZO = re.compile(
    r"(does not contain|doesn't contain|do not contain|not contain any|no (specific |relevant )?information|"
    r"cannot answer|can't answer|unable to answer|insufficient|not enough information|"
    r"no contiene|no proporciona|no puedo responder|no es posible responder|insuficiente|no hay informaci)",
    re.I)


def prompt_t2(pregunta, fragmentos):
    ctx = "\n\n".join(fragmentos) if fragmentos else "(no se recupero contexto)"
    return ("Answer the question using ONLY the retrieved context below. "
            "If the context is insufficient, say so. Cite the fragment numbers you used.\n\n"
            f"Retrieved context:\n{ctx}\n\nQuestion:\n{pregunta}")


def contexto_completo(textos):
    out, total = [], 0
    for i, t in enumerate(textos, 1):
        s = " ".join((t or "").split())
        if total + len(s) > TOPE_CARACTERES:
            s = s[:max(0, TOPE_CARACTERES - total)]
        if s:
            out.append(f"[{i}] {s}")
            total += len(s)
        if total >= TOPE_CARACTERES:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", default="../conjunto_evaluacion/casos.jsonl")
    ap.add_argument("--corpus", default="../corpus")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--modelos", nargs="+", required=True)
    ap.add_argument("--salida", default="../resultados/experimento_recorte")
    a = ap.parse_args()

    casos = [json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()]
    casos = [c for c in casos if c["tarea"] == "T2" and c["cobertura"] in ("indexado", "no_indexado")]
    os.makedirs(a.salida, exist_ok=True)
    ruta = os.path.join(a.salida, "recorte.csv")
    cols = ["modelo", "id_caso", "cobertura", "condicion", "caracteres_contexto", "tokens_entrada", "tokens_salida",
            "total_ms", "rechaza", "cita_fragmento", "salida"]
    filas = []
    for modelo in a.modelos:
        be = OpenAICompatible(a.base_url, modelo, max_tokens=700)
        be.completar([{"role": "user", "content": "Reply with: ok"}])  # calentamiento
        for c in casos:
            textos = textos_citados(c, a.corpus)
            for cond, frags in (("recorte_archia", prompts.fragmentos_archia(textos)),
                                ("contexto_completo", contexto_completo(textos))):
                r = be.completar([{"role": "user", "content": prompt_t2(c["pregunta"], frags)}])
                txt = r.texto or ""
                filas.append({
                    "modelo": modelo, "id_caso": c["id"], "cobertura": c["cobertura"], "condicion": cond,
                    "caracteres_contexto": sum(len(f) for f in frags), "tokens_entrada": r.tokens_entrada,
                    "tokens_salida": r.tokens_salida, "total_ms": round(r.total_ms or 0),
                    "rechaza": bool(PATRONES_RECHAZO.search(txt[:400])),
                    "cita_fragmento": bool(re.search(r"\[\d+\]", txt)), "salida": txt.replace("\n", " "),
                })
                print(f"  {modelo:12s} {c['id']} {cond:18s} ctx={filas[-1]['caracteres_contexto']:>6} "
                      f"rechaza={filas[-1]['rechaza']!s:5s} cita={filas[-1]['cita_fragmento']!s:5s}", flush=True)
    with io.open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)

    # resumen
    res = {}
    for f in filas:
        k = (f["modelo"], f["condicion"])
        d = res.setdefault(k, {"n": 0, "rechaza": 0, "cita": 0, "ctx": 0})
        d["n"] += 1
        d["rechaza"] += f["rechaza"]
        d["cita"] += f["cita_fragmento"]
        d["ctx"] += f["caracteres_contexto"]
    lineas = ["| Modelo | Condicion | Casos | Rechaza por falta de contexto | Responde | Cita fragmentos | Contexto medio (caracteres) |",
              "|---|---|---|---|---|---|---|"]
    resumen = []
    for (m, cond), d in res.items():
        lineas.append(f"| {m} | {cond} | {d['n']} | {d['rechaza']} | {d['n'] - d['rechaza']} | {d['cita']} | {d['ctx'] // max(1, d['n'])} |")
        resumen.append({"modelo": m, "condicion": cond, **d})
    io.open(os.path.join(a.salida, "resumen.md"), "w", encoding="utf-8").write(
        f"# Experimento de recorte de contexto ({dt.date.today()})\n\n" + "\n".join(lineas) + "\n")
    io.open(os.path.join(a.salida, "resumen.json"), "w", encoding="utf-8").write(json.dumps(resumen, ensure_ascii=False, indent=2))
    print("\n" + "\n".join(lineas))


if __name__ == "__main__":
    main()
