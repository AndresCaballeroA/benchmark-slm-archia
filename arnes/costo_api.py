# -*- coding: utf-8 -*-
"""Gasto de API de una o varias corridas: referencia (CSV del runner) y juez (calificaciones.csv).

Lee los tokens que reporta la API (usage) y los multiplica por el precio por millon de tokens.
Los tokens de salida de los modelos de razonamiento ya incluyen los tokens de razonamiento.

Dos cifras:
  - registrado: lo que quedo en los archivos.
  - cota_superior: el runner guarda solo los tokens del intento final; si una llamada tuvo un
    reintento, el primer intento no queda registrado. La cota suma esa llamada dos veces.

Uso:
  python costo_api.py --dirs ../resultados/corrida3-S10-r1 ../resultados/corrida3-S10-r2 --tope-usd 25
"""
import argparse
import glob
import io
import json
import os

import pandas as pd

# USD por millon de tokens (entrada, salida). Precio publico de OpenAI para la API estandar.
PRECIOS = {
    "gpt-5-mini": (0.25, 2.00),
    "gpt-5": (1.25, 10.00),
}


def costo(modelo, t_in, t_out):
    p_in, p_out = PRECIOS[modelo]
    return t_in / 1e6 * p_in + t_out / 1e6 * p_out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--tope-usd", type=float, default=25.0)
    ap.add_argument("--salida", default="")
    a = ap.parse_args()

    filas = []
    for d in a.dirs:
        for f in glob.glob(os.path.join(d, "*__*.csv")):
            df = pd.read_csv(f, dtype=str, keep_default_na=False)
            if df.empty or df["modelo"].iloc[0] not in PRECIOS:
                continue
            m = df["modelo"].iloc[0]
            ti = pd.to_numeric(df["tokens_entrada"], errors="coerce").fillna(0)
            to = pd.to_numeric(df["tokens_salida"], errors="coerce").fillna(0)
            reint = pd.to_numeric(df["reintentos"], errors="coerce").fillna(0)
            filas.append({"rol": "referencia", "corrida": os.path.basename(d), "archivo": os.path.basename(f),
                          "modelo": m, "llamadas": int(len(df) + reint.sum()),
                          "tokens_entrada": int(ti.sum()), "tokens_salida": int(to.sum()),
                          "usd_registrado": costo(m, ti.sum(), to.sum()),
                          "usd_cota_superior": costo(m, (ti * (1 + reint)).sum(), (to * (1 + reint)).sum())})
        cal = os.path.join(d, "calificaciones.csv")
        if os.path.exists(cal):
            dc = pd.read_csv(cal, dtype=str, keep_default_na=False)
            for m, g in dc.groupby("juez_modelo"):
                if m not in PRECIOS or "juez_tokens_entrada" not in g:
                    continue
                ti = pd.to_numeric(g["juez_tokens_entrada"], errors="coerce").fillna(0)
                to = pd.to_numeric(g["juez_tokens_salida"], errors="coerce").fillna(0)
                filas.append({"rol": "juez", "corrida": os.path.basename(d), "archivo": "calificaciones.csv",
                              "modelo": m, "llamadas": int(len(g)), "tokens_entrada": int(ti.sum()),
                              "tokens_salida": int(to.sum()), "usd_registrado": costo(m, ti.sum(), to.sum()),
                              "usd_cota_superior": costo(m, ti.sum(), to.sum())})
    df = pd.DataFrame(filas)
    if df.empty:
        print("Sin llamadas de API registradas")
        return
    tot = df[["llamadas", "tokens_entrada", "tokens_salida", "usd_registrado", "usd_cota_superior"]].sum()
    por_rol = df.groupby(["rol", "modelo"])[["llamadas", "tokens_entrada", "tokens_salida", "usd_registrado",
                                            "usd_cota_superior"]].sum()
    print(por_rol.round(4).to_string())
    print(f"\nTOTAL: {int(tot['llamadas'])} llamadas, {int(tot['tokens_entrada'])} tokens de entrada, "
          f"{int(tot['tokens_salida'])} de salida; USD registrado {tot['usd_registrado']:.2f}, "
          f"cota superior {tot['usd_cota_superior']:.2f}; tope {a.tope_usd:.2f}")
    if a.salida:
        res = {"precios_usd_por_millon": PRECIOS, "por_archivo": df.round(5).to_dict(orient="records"),
               "total": {k: (float(v) if "usd" in k else int(v)) for k, v in tot.items()}, "tope_usd": a.tope_usd}
        io.open(a.salida, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
