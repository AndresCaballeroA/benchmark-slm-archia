# -*- coding: utf-8 -*-
"""S14: resumen y hoja ciega de una corrida de la configuracion optima con otro modelo (sin API).

Mismo formato que hoja_ciega_optima.json (analisis_optima.py): los items de tarea de la corrida, sin nombre de modelo,
en orden aleatorio, con la llave en un archivo aparte. Rechazos de T2 por expresion regular.

Uso: python hoja_ciega_modelo.py --dir <carpeta de la corrida> --modelo <modelo> --semilla 20261024
"""
import argparse
import io
import json
import os
import random
from collections import Counter

import pandas as pd

import analisis_v1 as av1
from analisis_optima import wilson, r4
from experimento_recorte import PATRONES_RECHAZO

AQUI = os.path.dirname(os.path.abspath(__file__))
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos_sin_T5.jsonl"))
SUB = {"theory_tool": "evaluación teórica", "viability_tool": "viabilidad", "needs_tool": "necesidades"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--semilla", type=int, required=True)
    a = ap.parse_args()
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()}
    nombre = a.modelo.replace(":", "-").replace("/", "_")
    f = os.path.join(a.dir, f"{nombre}__descrito.csv")
    g = pd.read_csv(f, dtype=str, keep_default_na=False)
    resp = [json.loads(l) for l in io.open(f[:-4] + ".respuestas.jsonl", encoding="utf-8") if l.strip()]
    if len(resp) != len(g):
        raise SystemExit("CSV y JSONL con distinto numero de filas")
    g["salida"] = [r["salida"] for r in resp]
    cfg = json.load(io.open(os.path.join(a.dir, "config_usada.json"), encoding="utf-8"))
    idx = json.load(io.open(os.path.join(AQUI, "..", cfg["t2_indice"]), encoding="utf-8"))
    rc = idx["recuperacion"][cfg["t2_condicion"]]

    est = g[g["exito_primer_intento"].str.lower().isin(["true", "false"])]
    k1 = int(est["exito_primer_intento"].map(av1.b).sum())
    fa = av1.fallos(g, 2048, casos)
    t2 = g[(g["prueba"] == "tarea") & (g["id_tarea"] == "T2")]
    resumen = {"generado_con": "arnes/hoja_ciega_modelo.py", "modelo": a.modelo, "configuracion": cfg,
               "llamadas": int(len(g)), "casos": int(g["id_caso"].nunique()),
               "validez": {**av1.validez(g), "k_primer_intento": k1, "n": int(len(est)), "ic95_wilson": wilson(k1, len(est)),
                           "proyeccion_p7": r4((k1 / len(est)) ** 7) if len(est) else None},
               "latencia": av1.latencia(g), "fallos": fa,
               "t2_rechazos_expresion_regular": int(sum(bool(PATRONES_RECHAZO.search((s or "")[:400])) for s in t2["salida"])),
               "t2_n": int(len(t2)),
               "salidas_que_llegan_al_tope": int((pd.to_numeric(g["tokens_salida"], errors="coerce") >= 0.98 * 2048).sum())}

    items = [r for r in resp if r["prueba"] == "tarea"]
    rnd = random.Random(a.semilla)
    ids = rnd.sample(range(100, 1000), len(items))
    orden = list(range(len(items)))
    rnd.shuffle(orden)
    hoja, llave = [], []
    for j in orden:
        r = items[j]
        c = casos[r["id_caso"]]
        iid = f"Q{ids[j]}"
        hoja.append({"id_ciego": iid, "tarea": c["tarea"], "parte": SUB.get(r["etiqueta_llamada"], ""), "idioma": c["idioma"],
                     "pregunta": c["pregunta"], "respuesta_referencia": c["respuesta_referencia"], "puntos_clave": c["puntos_clave"],
                     "contexto_que_vio_el_modelo": rc[r["id_caso"]]["fragmentos"] if c["tarea"] == "T2" else None,
                     "respuesta": r["salida"],
                     "calificacion": {"correccion_teorica_0a5": None, "alineacion_0a5": None, "completitud_0a5": None, "comentario": ""}})
        llave.append({"id_ciego": iid, "id_corrida": r["id_corrida"], "modelo": r["modelo"], "modo_formato": r["modo_formato"],
                      "id_caso": r["id_caso"], "etiqueta_llamada": r["etiqueta_llamada"], "exito_esquema": r.get("exito_esquema")})
    io.open(os.path.join(a.dir, "hoja_ciega.json"), "w", encoding="utf-8").write(json.dumps(
        {"instrucciones": "Califica cada respuesta de 0 a 5 en los tres ejes con la rúbrica de conjunto_evaluacion/rubrica.md. "
                          "No hay nombre de modelo; el orden es aleatorio. Devuelve este mismo archivo con los campos llenos.",
         "n_items": len(hoja), "items": hoja}, ensure_ascii=False, indent=2))
    io.open(os.path.join(a.dir, "llave_hoja_ciega.json"), "w", encoding="utf-8").write(json.dumps(
        {"semilla": a.semilla, "n_items": len(llave), "llave": llave}, ensure_ascii=False, indent=2))
    resumen["hoja_ciega"] = {"items": len(hoja), "por_tarea": dict(Counter(h["tarea"] for h in hoja))}
    io.open(os.path.join(a.dir, "resumen.json"), "w", encoding="utf-8").write(json.dumps(resumen, ensure_ascii=False, indent=2))
    print(json.dumps({k: resumen[k] for k in ("modelo", "llamadas", "t2_rechazos_expresion_regular", "salidas_que_llegan_al_tope")},
                     ensure_ascii=False), resumen["validez"]["p_primer_intento"], resumen["hoja_ciega"])


if __name__ == "__main__":
    main()
