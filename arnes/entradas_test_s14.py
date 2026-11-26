# -*- coding: utf-8 -*-
"""Entradas del test final del S14 para la hoja ciega (mismo formato que runner.py, un .respuestas.jsonl por carpeta).

  optima_r1   : ~/paquete_S10/S14_optima/corrida5-optima-r1 (linea base optima, r1), tal cual.
  gpt-5-mini  : corrida3-S10-r1, modo descrito, T1, T3 y T4; T2 del indice corregido (indice_S10/gpt-5-mini__t2,
                condicion corregido_2x2000, r1). Solo los 21 casos de casos_sin_T5.jsonl.

Uso: python entradas_test_s14.py --salida ../resultados/S14_mejora/test_final/entradas
"""
import argparse
import io
import json
import os
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")


def leer(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    ids = {c["id"] for c in leer(os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl"))}
    d = os.path.join(a.salida, "optima_r1")
    os.makedirs(d, exist_ok=True)
    src = os.path.expanduser("~/paquete_S10/S14_optima/corrida5-optima-r1")
    for f in os.listdir(src):
        shutil.copy(os.path.join(src, f), d)
    d = os.path.join(a.salida, "gpt-5-mini")
    os.makedirs(d, exist_ok=True)
    g = [r for r in leer(os.path.join(RES, "corrida3-S10-r1", "gpt-5-mini__descrito.respuestas.jsonl"))
         if r["id_caso"] in ids and r["id_tarea"] != "T2"]
    t2 = [r for r in leer(os.path.join(RES, "indice_S10", "gpt-5-mini__t2.respuestas.jsonl"))
          if r["id_corrida"] == "indice-S10-r1" and r["modo_formato"] == "corregido_2x2000" and r["id_caso"] in ids]
    assert len(t2) == 6, len(t2)
    with io.open(os.path.join(d, "gpt-5-mini__descrito.respuestas.jsonl"), "w", encoding="utf-8") as fh:
        for r in g + t2:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump({"optima_r1": src, "gpt-5-mini": ["corrida3-S10-r1/gpt-5-mini__descrito (T1, T3, T4)",
                                                 "indice_S10/gpt-5-mini__t2 (corregido_2x2000, r1)"],
               "n_gpt": len(g) + len(t2)}, io.open(os.path.join(a.salida, "procedencia.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("ok", len(g) + len(t2))


if __name__ == "__main__":
    main()
