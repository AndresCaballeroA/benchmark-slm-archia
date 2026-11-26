# -*- coding: utf-8 -*-
"""Recuperacion de la LINEA BASE optima para cualquier archivo de casos (dev o test), sin API.

Es la variante `--recuperacion local` de correr_optima.py: indice corregido (6 PDF, una ingesta, 1342 fragmentos,
divisor 1200/200), embeddings nomic-embed-text de Ollama ya guardados en resultados/indice_S10_local, las consultas
de local_RAG (pregunta y sinonimos), k=6 por consulta, hasta 8 documentos, 2 al prompt recortados a 2000 caracteres.
Los fragmentos se reconstruyen con el mismo cargador y divisor de experimento_indice.py (se verifica el conteo).

Uso (venv_slm, Ollama arriba):
  python recuperar_base_s14.py --casos ../resultados/S14_mejora/dev/dev.jsonl --salida ../resultados/S14_mejora/dev/contextos_base.json
"""
import argparse
import io
import json
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import experimento_indice as ei  # noqa: E402

VEC = os.path.join(AQUI, "..", "resultados", "indice_S10_local", "embeddings_fragmentos.npy")
TOPE = 2000


def fragmentos_corregidos():
    unicos = []
    for archivo, (libro, _hoy, titulo_ok) in ei.LIBROS.items():
        for p in ei.dividir(ei.cargar_paginas(archivo), libro, titulo_ok):
            p["uid"] = len(unicos)
            unicos.append(p)
    return unicos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--tareas", default="T2")
    a = ap.parse_args()
    unicos = fragmentos_corregidos()
    V = np.load(VEC)
    assert V.shape[0] == len(unicos), (V.shape, len(unicos))
    casos = [json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()]
    out = {"_meta": {"generado_con": "arnes/recuperar_base_s14.py", "indice": "corregido 6 PDF, 1342 fragmentos",
                     "embeddings": "ollama:nomic-embed-text (vectores de indice_S10_local)",
                     "busqueda": "consultas de local_RAG, k=6, hasta 8, 2 al prompt x 2000 caracteres"}}
    for c in casos:
        if c["tarea"] not in a.tareas.split(","):
            continue
        qv, _ = ei.embeddings_ollama(ei.consultas_local_rag(c["pregunta"]), "nomic-embed-text")
        docs = ei.recuperar(qv, V, list(range(len(unicos))))
        eleg = [unicos[i] for i, _ in docs]
        frags = []
        for i, p in enumerate(eleg[:2], 1):
            s = (p["texto"] or "").replace("\n", " ").strip()
            frags.append(f"[{i}] " + ((s[:TOPE] + "…") if len(s) > TOPE else s))
        out[c["id"]] = {"fragmentos": frags,
                        "paginas_top8": [[p["libro"], p["pagina0"] + 1] for p in eleg],
                        "sims_top8": [round(s, 4) for _, s in docs]}
    json.dump(out, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(a.salida, len(out) - 1, "casos")


if __name__ == "__main__":
    main()
