# -*- coding: utf-8 -*-
"""Hoja ciega del S14: mezcla en un mismo archivo las respuestas de varias configuraciones, sin nombre y en orden
aleatorio, con la llave aparte. La califica un evaluador independiente (subagente) con conjunto_evaluacion/rubrica.md.

Cada item: id_ciego, tarea, idioma, pregunta, respuesta_referencia, puntos_clave, contexto (solo T2) y respuesta.
T4 se califica como UN item por caso: las tres salidas del evaluador de ArchIA (theory, viability, needs) juntas,
que es lo que recibe el usuario. Las respuestas JSON se pasan tal cual (la rubrica no penaliza el formato).

Uso:
  python hoja_ciega_s14.py --casos dev.jsonl --entrada A=dir1 --entrada B=dir2 --salida-dir <dir> --lotes 3
"""
import argparse
import glob
import io
import json
import os
import random
import re

PARTES = {"theory_tool": "THEORY", "viability_tool": "VIABILITY", "needs_tool": "NEEDS"}


def leer(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


def contexto_t2(prompt):
    m = re.search(r"Retrieved context:\n(.*?)\n\n(Question|---):?", prompt or "", re.S)
    return m.group(1).strip() if m else ""


def respuestas(carpeta):
    rs = [r for p in glob.glob(os.path.join(carpeta, "*.respuestas.jsonl")) for r in leer(p) if r["prueba"] == "tarea"]
    por = {}
    for r in rs:
        por.setdefault(r["id_caso"], []).append(r)
    out = {}
    for cid, lst in por.items():
        if lst[0]["id_tarea"] == "T4":
            txt = "\n\n".join(f"[{PARTES.get(r['etiqueta_llamada'], r['etiqueta_llamada'])}]\n{r['salida']}" for r in lst)
            out[cid] = {"respuesta": txt, "contexto": ""}
        else:
            r = lst[-1]
            out[cid] = {"respuesta": r["salida"], "contexto": contexto_t2(r.get("prompt_usuario")) if r["id_tarea"] == "T2" else ""}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", required=True)
    ap.add_argument("--entrada", action="append", required=True, help="etiqueta=carpeta o etiqueta@T2+T3=carpeta")
    ap.add_argument("--salida-dir", required=True)
    ap.add_argument("--semilla", type=int, default=20261030)
    ap.add_argument("--lotes", type=int, default=1)
    a = ap.parse_args()
    casos = {c["id"]: c for c in leer(a.casos)}
    items = []
    for e in a.entrada:
        etq, carpeta = e.split("=", 1)
        etq, _, solo = etq.partition("@")  # "L1@T2=dir": solo esas tareas
        for cid, r in respuestas(carpeta).items():
            if not solo or casos[cid]["tarea"] in solo.split("+"):
                items.append((etq, cid, r))
    rnd = random.Random(a.semilla)
    rnd.shuffle(items)
    hoja, llave = [], []
    for n, (etq, cid, r) in enumerate(items, 1):
        c = casos[cid]
        iid = f"X{n:03d}"
        it = {"id_ciego": iid, "tarea": c["tarea"], "idioma": c["idioma"], "pregunta": c["pregunta"],
              "respuesta_referencia": c["respuesta_referencia"], "puntos_clave": c["puntos_clave"]}
        if c["tarea"] == "T2":
            it["contexto"] = r["contexto"]
        it["respuesta"] = r["respuesta"]
        hoja.append(it)
        llave.append({"id_ciego": iid, "config": etq, "id_caso": cid, "tarea": c["tarea"]})
    os.makedirs(a.salida_dir, exist_ok=True)
    tam = -(-len(hoja) // a.lotes)
    for k in range(a.lotes):
        io.open(os.path.join(a.salida_dir, f"hoja_lote{k + 1}.json"), "w", encoding="utf-8").write(
            json.dumps(hoja[k * tam:(k + 1) * tam], ensure_ascii=False, indent=1))
    io.open(os.path.join(a.salida_dir, "llave.json"), "w", encoding="utf-8").write(
        json.dumps({"semilla": a.semilla, "entradas": a.entrada, "items": llave}, ensure_ascii=False, indent=1))
    print(len(hoja), "items en", a.lotes, "lotes ->", a.salida_dir)


if __name__ == "__main__":
    main()
