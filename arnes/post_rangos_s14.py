# -*- coding: utf-8 -*-
"""L8 del S14 sobre una corrida ya hecha: aplica a las salidas T3 (tactics) el mismo posproceso determinista de
correr_s14.reordenar_rangos (rank 1 = mayor success_probability) y escribe una carpeta nueva. Equivale a correr con
"post_rangos": true, porque el posproceso no cambia lo que el modelo genera; solo reordena los rangos.

Uso: python post_rangos_s14.py --entrada <dir_corrida> --salida <dir_nuevo>
"""
import argparse
import glob
import io
import json
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import runner  # noqa: E402
from correr_s14 import reordenar_rangos  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    for p in glob.glob(os.path.join(a.entrada, "*")):
        if not p.endswith(".respuestas.jsonl") and os.path.isfile(p):
            shutil.copy(p, a.salida)
    n = cambiados = 0
    for p in glob.glob(os.path.join(a.entrada, "*.respuestas.jsonl")):
        filas = []
        for l in io.open(p, encoding="utf-8"):
            r = json.loads(l)
            if r["prueba"] == "tarea" and r["etiqueta_llamada"] == "tactics" and r["salida"]:
                ok, _, _, _, dato = runner.evaluar_salida(r["salida"], "esquema", "TACTICS_ARRAY_SCHEMA", "descrito")
                if ok and isinstance(dato, list):
                    n += 1
                    nuevo = reordenar_rangos(dato)
                    if {d.get("name"): d.get("rank") for d in nuevo} != {d.get("name"): d.get("rank") for d in dato}:
                        cambiados += 1
                    r["salida"] = json.dumps(nuevo, ensure_ascii=False, indent=2)
            filas.append(r)
        with io.open(os.path.join(a.salida, os.path.basename(p)), "w", encoding="utf-8") as fh:
            for r in filas:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump({"entrada": a.entrada, "t3_validas": n, "t3_con_rangos_cambiados": cambiados},
              io.open(os.path.join(a.salida, "post_rangos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("T3 válidas", n, "con rangos cambiados", cambiados)


if __name__ == "__main__":
    main()
