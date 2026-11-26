# -*- coding: utf-8 -*-
"""L7a del S14 (parametros de muestreo de Qwen frente a temperatura 0) sin corrida extra: toma de candidatos_bon.jsonl
de la corrida L7 el candidato 1 (temperatura 0.7, top_p 0.8, semilla 43) de cada llamada con Best-of-N y escribe una
carpeta con el mismo formato del runner. El candidato 0 de L7 es la llamada voraz (temperatura 0), igual a vigente_v2.
En el CSV, el tiempo y la validez al primer intento de esas filas son los del candidato 1.

Uso: python l7a_desde_bon_s14.py --entrada ../resultados/S14_mejora/palancas/L7/dev-r1 --salida ../resultados/S14_mejora/palancas/L7a/dev-r1
"""
import argparse
import csv
import glob
import io
import json
import os
import shutil


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--candidato", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    cands = {}
    for l in io.open(os.path.join(a.entrada, "candidatos_bon.jsonl"), encoding="utf-8"):
        d = json.loads(l)
        cands[(d["id_caso"], d["etiqueta"])] = d["candidatos"][a.candidato]
    for p in glob.glob(os.path.join(a.entrada, "*")):
        if os.path.isfile(p) and not p.endswith((".respuestas.jsonl", ".csv", "candidatos_bon.jsonl")):
            shutil.copy(p, a.salida)
    for p in glob.glob(os.path.join(a.entrada, "*.respuestas.jsonl")):
        with io.open(os.path.join(a.salida, os.path.basename(p)), "w", encoding="utf-8") as fh:
            for l in io.open(p, encoding="utf-8"):
                r = json.loads(l)
                c = cands.get((r["id_caso"], r["etiqueta_llamada"]))
                if c and r["prueba"] == "tarea":
                    r["salida"] = c["texto"] or ""
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for p in glob.glob(os.path.join(a.entrada, "*.csv")):
        filas = list(csv.DictReader(io.open(p, encoding="utf-8")))
        for f in filas:
            c = cands.get((f["id_caso"], f.get("etiqueta_llamada") or f.get("etiqueta")))
            if c and f["prueba"] == "tarea":
                f["total_ms"] = c["total_ms"]
                f["exito_primer_intento"] = str(bool(c["primera"]))
                f["exito_esquema"] = str(bool(c["valido"]))
                f["reintentos"] = c["intentos"]
        with io.open(os.path.join(a.salida, os.path.basename(p)), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
    print("candidato", a.candidato, "en", len(cands), "llamadas ->", a.salida)


if __name__ == "__main__":
    main()
