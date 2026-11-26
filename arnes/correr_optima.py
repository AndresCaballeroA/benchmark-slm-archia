# -*- coding: utf-8 -*-
"""Configuracion optima (despues del S12): una sola corrida integrada con el mejor modelo local.

  modelo   qwen2.5:7b-instruct-q4_K_M (mejor calidad local del S12, juez J1)
  modo     descrito con reintento retro
  casos    casos_sin_T5.jsonl (21)
  T1/T3/T4 las llamadas del arnes (runner.py, sin cambios)
  T2       recuperacion real sobre el indice corregido (6 PDF, una ingesta, titulos correctos, recorte 2 x 2000):
           los fragmentos guardados por experimento_indice.py, con el mismo prompt (experimento_recorte.prompt_t2)
  tokens   salida maxima 2048, contexto 8192, temperatura 0, semilla 42

No toca runner.py ni prompts.py en disco: reemplaza en memoria solo la rama T2 de construir_llamadas
y deja constancia de la recuperacion en la columna config_recuperacion.

Uso:
  python correr_optima.py --rep 1 --salida-dir ~/paquete_S10/S14_optima/corrida5-optima-r1
  python correr_optima.py --rep 1 --recuperacion local ...   (indice con nomic-embed-text, indice_S10_local)
"""
import argparse
import csv
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import prompts  # noqa: E402
import runner  # noqa: E402
from experimento_recorte import prompt_t2  # noqa: E402

MODELO = "qwen2.5:7b-instruct-q4_K_M"
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos_sin_T5.jsonl"))
INDICES = {"guardada": ("indice_S10", "indice_corregido_2x2000_fragmentos_guardados_text-embedding-3-small"),
           "local": ("indice_S10_local", "indice_corregido_2x2000_nomic-embed-text_local")}
CONDICION = "corregido_2x2000"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rep", type=int, required=True)
    ap.add_argument("--salida-dir", required=True)
    ap.add_argument("--recuperacion", choices=list(INDICES), default="guardada")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--modelo", default=MODELO, help="S14: otro modelo local con la misma configuracion")
    ap.add_argument("--id-corrida", default="", help="por defecto corrida5-optima-r<rep>")
    a = ap.parse_args()

    carpeta, etiqueta = INDICES[a.recuperacion]
    idx = json.load(io.open(os.path.join(AQUI, "..", "resultados", carpeta, "indice.json"), encoding="utf-8"))
    recup = idx["recuperacion"][CONDICION]
    original = prompts.construir_llamadas

    def construir(caso, modo_formato, contexto_textos=None):
        if caso["tarea"] != "T2":
            return original(caso, modo_formato, contexto_textos)
        frags = recup[caso["id"]]["fragmentos"]
        return [{"etiqueta": "local_RAG_sintesis", "esquema": None, "validacion": "texto", "n_fragmentos": len(frags),
                 "mensajes": [{"role": "user", "content": prompt_t2(caso["pregunta"], frags)}]}]

    prompts.construir_llamadas = construir

    os.makedirs(a.salida_dir, exist_ok=True)
    id_corrida = a.id_corrida or f"corrida5-optima-r{a.rep}"
    salida = os.path.join(a.salida_dir, a.modelo.replace(":", "-") + "__descrito.csv")
    json.dump({"id_corrida": id_corrida, "modelo": a.modelo, "modo_formato": "descrito", "retro": True, "casos": CASOS,
               "max_tokens": 2048, "num_ctx": 8192, "temperatura": 0, "semilla": 42, "reintentos": 1,
               "t2_recuperacion": etiqueta, "t2_indice": f"resultados/{carpeta}/indice.json", "t2_condicion": CONDICION,
               "t2_embeddings": idx.get("embeddings"), "t2_prompt": "experimento_recorte.prompt_t2 (igual que indice_S12)"},
              io.open(os.path.join(a.salida_dir, "config_usada.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.argv = ["runner.py", "--casos", CASOS, "--backend", "openai", "--base-url", a.base_url, "--modelo", a.modelo,
                "--modo-formato", "descrito", "--retro", "--salida", salida, "--id-corrida", id_corrida,
                "--num-ctx", "8192", "--reintentos", "1", "--max-tokens", "2048"]
    runner.main()

    # la columna config_recuperacion del runner dice "oraculo" para toda llamada de texto: se corrige para T2
    filas = list(csv.DictReader(io.open(salida, encoding="utf-8")))
    for f in filas:
        if f["prueba"] == "tarea" and f["id_tarea"] == "T2":
            f["config_recuperacion"] = etiqueta
    with io.open(salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=runner.COLUMNAS)
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
