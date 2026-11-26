# -*- coding: utf-8 -*-
"""Validacion de los candidatos a juez v2 (S12) y eleccion por la regla prerregistrada.

1. Acuerdo entre jueces: kappa ponderada cuadratica y Spearman por eje de cada candidato (y del juez v1)
   contra J3, sobre las 30 respuestas de la hoja. Mide consistencia, no validez frente a un humano.
2. Si existe hoja_experta_calificada.xlsx (calificacion humana ciega del autor): kappa y Spearman por eje
   de v1, J1, J2 y J3 contra el autor.
3. Perturbaciones: lee resultado_perturbaciones.json (perturbaciones.py evaluar).
4. Regla de seleccion (prerregistro.md). Costo real por calificacion de cada candidato.
Escribe resultados/juez_v2_S12/validacion_jueces.json.
"""
import csv
import io
import json
import os

import pandas as pd

from validacion_juez import kappa_ponderada, spearman, EJES

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
R1 = os.path.join(RES, "corrida3-S10-r1")
DJ = os.path.join(RES, "juez_v2_S12")
CANDIDATOS = ["J2", "J1", "J3"]  # de mas barato a mas caro (J4 no se ejecuto)
PRECIOS = {"gpt-5": (1.25, 0.125, 10.0), "gpt-5-mini": (0.25, 0.025, 2.0)}


def ultimas(ruta):
    out = {}
    for r in csv.DictReader(io.open(ruta, encoding="utf-8")):
        if not r["error"]:
            out[r["clave"]] = {e: int(r[e]) for e in EJES}
    return out


def acuerdo(a, b, claves):
    ks = [k for k in claves if k in a and k in b]
    res = {"n": len(ks)}
    for e in EJES:
        x, y = [a[k][e] for k in ks], [b[k][e] for k in ks]
        res[e] = {"kappa": kappa_ponderada(x, y), "spearman": spearman(x, y)}
    kap = [res[e]["kappa"] for e in EJES]
    res["kappa_min"] = min(k for k in kap if k is not None) if any(k is not None for k in kap) else None
    return res


def costo_por_calificacion(cand):
    d = pd.read_csv(os.path.join(R1, f"calificaciones_v2_{cand}.csv"), dtype=str, keep_default_na=False)
    m = d["juez_modelo"].iloc[0]
    n = lambda s: pd.to_numeric(s, errors="coerce").fillna(0)
    ti, tc, to = n(d["juez_tokens_entrada"]), n(d["juez_tokens_cache"]), n(d["juez_tokens_salida"])
    p = PRECIOS[m]
    usd = ((ti - tc) * p[0] + tc * p[1] + to * p[2]) / 1e6
    return {"modelo": m, "esfuerzo": d["juez_esfuerzo"].iloc[0], "n": len(d), "usd_total": round(float(usd.sum()), 4),
            "usd_por_calificacion": round(float(usd.mean()), 5),
            "tokens_entrada_media": round(float(ti.mean())), "tokens_cache_media": round(float(tc.mean())),
            "tokens_salida_media": round(float(to.mean())),
            "tokens_razonamiento_media": round(float(n(d["juez_tokens_razonamiento"]).mean())),
            "ms_mediana": round(float(n(d["juez_ms"]).median()))}


def hoja_autor():
    ruta = os.environ.get("HOJA_AUTOR") or os.path.join(R1, "hoja_experta_calificada.xlsx")
    if not os.path.exists(ruta):
        return None
    llave = {r["id_ciego"]: r["clave"] for r in csv.DictReader(io.open(os.path.join(R1, "hoja_experta_llave.csv"), encoding="utf-8"))}
    df = pd.read_excel(ruta, sheet_name=0)
    cols = {c.lower().strip(): c for c in df.columns}

    def col(e):  # la hoja usa "correccion_teorica_0a5"; se acepta también el nombre sin sufijo
        return cols.get(f"{e}_0a5") or cols.get(e)
    out = {}
    for _, r in df.iterrows():
        idc = str(r[cols.get("id_ciego", df.columns[0])]).strip()
        try:
            out[llave[idc]] = {e: int(r[col(e)]) for e in EJES}
        except (KeyError, ValueError, TypeError):
            continue
    return out


def main():
    todas = [r["clave"] for r in csv.DictReader(io.open(os.path.join(R1, "hoja_experta_llave.csv"), encoding="utf-8"))]
    # Cambio de alcance (23-oct): T5 sale del benchmark; la validacion usa solo T1 a T4
    claves = [k for k in todas if k.split("|")[3][:2] != "T5"]
    jueces = {c: ultimas(os.path.join(R1, f"calificaciones_v2_{c}.csv")) for c in CANDIDATOS}
    jueces["v1"] = ultimas(os.path.join(R1, "calificaciones.csv"))
    res = {"n_hoja_total": len(todas), "n_hoja": len(claves), "tareas_excluidas": ["T5"], "costo": {c: costo_por_calificacion(c) for c in CANDIDATOS},
           "acuerdo_contra_J3": {c: acuerdo(jueces[c], jueces["J3"], claves) for c in ["v1", "J1", "J2"]},
           "medias_30": {c: {e: round(sum(jueces[c][k][e] for k in claves if k in jueces[c]) /
                                    max(1, sum(1 for k in claves if k in jueces[c])), 2) for e in EJES}
                         for c in ["v1"] + CANDIDATOS}}
    autor = hoja_autor()
    res["hoja_autor_llego"] = autor is not None
    if autor is not None and not autor:
        res["hoja_autor_sin_filas_validas"] = True
        autor = None
        res["hoja_autor_llego"] = False
    if autor:
        res["n_autor"] = sum(1 for k in claves if k in autor)
        res["acuerdo_contra_autor"] = {c: acuerdo(jueces[c], autor, claves) for c in ["v1"] + CANDIDATOS}
        res["medias_30"]["autor"] = {e: round(sum(v[e] for v in autor.values()) / len(autor), 2) for e in EJES}
    pert_ruta = os.path.join(DJ, "perturbaciones", "resultado_perturbaciones.json")
    pert = json.load(io.open(pert_ruta, encoding="utf-8")) if os.path.exists(pert_ruta) else {}
    res["perturbaciones"] = pert

    def pasa_pert(c):
        return bool(pert.get(c, {}).get("pasa_todo"))

    eleccion, motivo, regla = None, "", ""
    if autor:
        ok = [c for c in CANDIDATOS if pasa_pert(c) and (res["acuerdo_contra_autor"][c]["kappa_min"] or -1) >= 0.6]
        if ok:
            eleccion, regla = ok[0], "autor"
            motivo = f"el más barato entre los que pasan perturbaciones y tienen kappa >= 0.6 contra el autor en los tres ejes ({', '.join(ok)})"
        else:
            res["juez_no_aceptado_contra_autor"] = True
    if eleccion is None:
        ok = [c for c in ["J2", "J1"] if pasa_pert(c) and (res["acuerdo_contra_J3"][c]["kappa_min"] or -1) >= 0.6]
        if ok:
            eleccion, regla = ok[0], "J3"
            motivo = f"el más barato entre los que pasan perturbaciones y tienen kappa >= 0.6 contra J3 en los tres ejes ({', '.join(ok)})"
        else:
            eleccion, regla, motivo = "J1", "respaldo", "ningún candidato pasa perturbaciones y kappa >= 0.6 contra J3: J1 por regla"
    res["eleccion"] = {"juez": eleccion, "regla": regla, "motivo": motivo,
                       "perturbaciones_disponibles": bool(pert)}
    io.open(os.path.join(DJ, "validacion_jueces.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
    print(json.dumps({k: res[k] for k in ("acuerdo_contra_J3", "medias_30", "eleccion")}, ensure_ascii=False, indent=1))
    if autor:
        print(json.dumps(res["acuerdo_contra_autor"], ensure_ascii=False))


if __name__ == "__main__":
    main()
