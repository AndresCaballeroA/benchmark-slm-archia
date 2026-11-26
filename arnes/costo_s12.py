# -*- coding: utf-8 -*-
"""Gasto de API de la noche del S12 (complementa costo_api.py, que no conoce los archivos nuevos).

Suma, con los tokens que reporta la API:
  - juez v2: todo calificaciones_v2_*.csv bajo resultados/ (entrada en cache al 10% del precio);
  - generacion de perturbaciones (generacion_uso.csv);
  - clasificacion de rechazos de T2 y embeddings de consultas del S12, si existen (uso_api_s12_*.csv);
  - la prueba minima de la clave (59 tokens de gpt-5-mini, registrada a mano abajo).
Escribe resultados/analisis_s12/gasto_api_s12.json.

Uso: python costo_s12.py [--tope-usd 10]
"""
import argparse
import glob
import io
import json
import os

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
# USD por millon: entrada, entrada en cache, salida
PRECIOS = {"gpt-5": (1.25, 0.125, 10.0), "gpt-5-mini": (0.25, 0.025, 2.0), "text-embedding-3-small": (0.02, 0.02, 0.0)}
PRUEBA_CLAVE = {"modelo": "gpt-5-mini", "tokens_entrada": 8, "tokens_salida": 51}


def usd(m, t_in, t_cache, t_out):
    p_in, p_c, p_out = PRECIOS[m]
    return (t_in - t_cache) / 1e6 * p_in + t_cache / 1e6 * p_c + t_out / 1e6 * p_out


def n(s):
    return pd.to_numeric(s, errors="coerce").fillna(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tope-usd", type=float, default=10.0)
    a = ap.parse_args()
    filas = []
    # incluye los lotes descartados (*.csv.txt): se pagaron aunque no se usen
    for f in glob.glob(os.path.join(RES, "**", "calificaciones_v2_*.csv"), recursive=True) + \
            glob.glob(os.path.join(RES, "**", "calificaciones_v2_*.csv.txt"), recursive=True):
        try:
            d = pd.read_csv(f, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError:
            continue
        if d.empty:
            continue
        rel = os.path.relpath(f, RES)
        for (cand, m), g in d.groupby(["candidato", "juez_modelo"]):
            ti, tc, to = n(g["juez_tokens_entrada"]).sum(), n(g["juez_tokens_cache"]).sum(), n(g["juez_tokens_salida"]).sum()
            filas.append({"concepto": "juez_v2", "archivo": rel, "candidato": cand, "modelo": m, "llamadas": len(g),
                          "validas": int((g["error"] == "").sum()), "tokens_entrada": int(ti), "tokens_cache": int(tc),
                          "tokens_salida": int(to), "usd": usd(m, ti, tc, to)})
    for f in glob.glob(os.path.join(RES, "**", "generacion_uso.csv"), recursive=True) + \
            glob.glob(os.path.join(RES, "**", "uso_api_s12_*.csv"), recursive=True):
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        if d.empty:
            continue
        for m, g in d.groupby("modelo"):
            ti, to = n(g["tokens_entrada"]).sum(), n(g["tokens_salida"]).sum()
            tc = n(g["tokens_cache"]).sum() if "tokens_cache" in g else 0
            filas.append({"concepto": os.path.basename(f).replace(".csv", ""), "archivo": os.path.relpath(f, RES),
                          "candidato": "", "modelo": m, "llamadas": len(g), "validas": len(g), "tokens_entrada": int(ti),
                          "tokens_cache": int(tc), "tokens_salida": int(to), "usd": usd(m, ti, tc, to)})
    cache = os.path.join(RES, "analisis_s12", "cache_clasificacion_t2_s12.json")
    if os.path.exists(cache):
        cc = json.load(io.open(cache, encoding="utf-8"))
        for m in {v.get("modelo", "gpt-5-mini") for v in cc.values()}:
            vs = [v for v in cc.values() if v.get("modelo", "gpt-5-mini") == m]
            ti = sum(v.get("tokens_entrada") or 0 for v in vs)
            to = sum(v.get("tokens_salida") or 0 for v in vs)
            filas.append({"concepto": "clasificacion_t2", "archivo": os.path.relpath(cache, RES), "candidato": "",
                          "modelo": m, "llamadas": len(vs), "validas": len(vs), "tokens_entrada": int(ti),
                          "tokens_cache": 0, "tokens_salida": int(to), "usd": usd(m, ti, 0, to)})
    p = PRUEBA_CLAVE
    filas.append({"concepto": "prueba_clave", "archivo": "", "candidato": "", "modelo": p["modelo"], "llamadas": 1,
                  "validas": 1, "tokens_entrada": p["tokens_entrada"], "tokens_cache": 0,
                  "tokens_salida": p["tokens_salida"], "usd": usd(p["modelo"], p["tokens_entrada"], 0, p["tokens_salida"])})
    df = pd.DataFrame(filas)
    total = float(df["usd"].sum())
    print(df.groupby(["concepto", "candidato", "modelo"])[["llamadas", "validas", "tokens_entrada", "tokens_cache",
                                                         "tokens_salida", "usd"]].sum().round(4).to_string())
    print(f"\nTOTAL S12: {total:.3f} USD de un tope de {a.tope_usd:.2f}")
    os.makedirs(os.path.join(RES, "analisis_s12"), exist_ok=True)
    io.open(os.path.join(RES, "analisis_s12", "gasto_api_s12.json"), "w", encoding="utf-8").write(json.dumps(
        {"precios_usd_por_millon_entrada_cache_salida": PRECIOS, "por_archivo": df.round(6).to_dict(orient="records"),
         "total_usd": round(total, 4), "tope_usd": a.tope_usd}, ensure_ascii=False, indent=2))
    if total >= a.tope_usd:
        print("TOPE_ALCANZADO")


if __name__ == "__main__":
    main()
