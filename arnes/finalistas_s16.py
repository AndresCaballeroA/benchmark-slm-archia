# -*- coding: utf-8 -*-
"""Paso 2 del cierre S16: resumen de la calificación de finalistas en el dev (una sola hoja ciega, 1 evaluador por ítem).

Corre comparar_s14.py para los pares del prerregistro y escribe calif_finalistas/calidad_finalistas.json con, por
configuración: media, ejes, por tarea, validez al primer intento, fallos finales, reintentos y latencia; y las diferencias
pareadas con IC95 bootstrap.

Pares:
  gr_l2c -> gr_s16   (regla de L9 y L10)
  gr_s16 -> q35_s16  (alternativa del catálogo estricto frente a Granite)
  gr_s16 -> q38_s16  (techo local frente a Granite, si se midió)
  gr_l2c -> q35_s16, gr_l2c -> q38_s16 (por si L9 y L10 se quitan)

Uso: python finalistas_s16.py
"""
import glob
import io
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
S16 = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S16_final"))
CF = os.path.join(S16, "calif_finalistas")
BAR = os.path.join(S16, "barrido")
DIRS = {"gr_s16": "granite4.2-8b-q4_K_M@sin+L2c+L9+L10", "gr_l2c": "granite4.2-8b-q4_K_M@sin+L2c+descrito",
        "q35_s16": "qwen3.5-4b-q4_K_M@pila_s16", "q38_s16": "qwen3.8-27b-q4_K_M@pila_s16"}
PARES = [("gr_l2c", "gr_s16"), ("gr_s16", "q35_s16"), ("gr_s16", "q38_s16"), ("gr_l2c", "q35_s16"), ("gr_l2c", "q38_s16")]


def main():
    llave = json.load(io.open(os.path.join(CF, "llave.json"), encoding="utf-8"))
    presentes = sorted({x["config"] for x in llave["items"]})
    calif = sorted(glob.glob(os.path.join(CF, "calif_lote*.json")))
    hojas = sorted(glob.glob(os.path.join(CF, "hoja_lote*.json")))
    n_hoja = sum(len(json.load(io.open(p, encoding="utf-8"))) for p in hojas)
    n_calif = sum(len(json.load(io.open(p, encoding="utf-8"))) for p in calif)
    if n_calif != n_hoja:
        sys.exit(f"faltan calificaciones: {n_calif} de {n_hoja}")
    out = {"hoja": "calif_finalistas/ (una sola hoja ciega, 1 evaluador por ítem, semilla %s)" % llave["semilla"],
           "items": n_hoja, "configuraciones": {k: f"barrido/{DIRS[k]}/dev-r1" for k in presentes},
           "calidad": {}, "runner": {}, "comparaciones": {}}
    for b, c in PARES:
        if b not in presentes or c not in presentes:
            continue
        sal = os.path.join(CF, f"comparacion_{b}_vs_{c}.json")
        subprocess.run([sys.executable, os.path.join(AQUI, "comparar_s14.py"), "--llave", os.path.join(CF, "llave.json"),
                        "--calif", *calif, "--base", b, "--cand", c,
                        "--csv", f"{b}={os.path.join(BAR, DIRS[b], 'dev-r1')}", "--csv", f"{c}={os.path.join(BAR, DIRS[c], 'dev-r1')}",
                        "--salida", sal], check=True, stdout=subprocess.DEVNULL)
        r = json.load(io.open(sal, encoding="utf-8"))
        out["calidad"].update(r["calidad"])
        out["runner"].update(r["runner"])
        out["comparaciones"][f"{c}_menos_{b}"] = {"media": r["pareada_cand_menos_base"]["media"],
                                                 "ejes": {e: r["pareada_cand_menos_base"][e] for e in ("correccion", "viabilidad", "alineacion")},
                                                 "por_tarea": r["pareada_por_tarea"], "archivo": os.path.basename(sal)}
    for k in presentes:
        v = os.path.join(BAR, DIRS[k], "dev-r1", "validaciones.jsonl")
        if os.path.exists(v):
            fallos = [json.loads(l) for l in io.open(v, encoding="utf-8") if l.strip()]
            fallos = [f for f in fallos if not f.get("valido", f.get("ok", True))]
            out["runner"].setdefault(k, {})["validaciones_fallidas"] = len(fallos)
            cats = {}
            for f in fallos:
                cats[f.get("categoria") or "sin_categoria"] = cats.get(f.get("categoria") or "sin_categoria", 0) + 1
            out["runner"][k]["fallos_por_categoria"] = cats
    json.dump(out, io.open(os.path.join(CF, "calidad_finalistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in presentes:
        q, r = out["calidad"].get(k, {}), out["runner"].get(k, {})
        print(f"{k:8s} media {q.get('media')}  ejes {q.get('correccion')} {q.get('viabilidad')} {q.get('alineacion')}  "
              f"por tarea {q.get('por_tarea')}  validez {r.get('validez_primer_intento')}  fallos {r.get('fallos_finales')}  "
              f"consulta p95 {r.get('consulta_p95_s')} s")
    for k, v in out["comparaciones"].items():
        print(k, v["media"], {e: v["ejes"][e]["diferencia"] for e in v["ejes"]})


if __name__ == "__main__":
    main()
