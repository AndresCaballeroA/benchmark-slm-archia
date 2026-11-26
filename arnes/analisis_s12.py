# -*- coding: utf-8 -*-
"""Analisis consolidado del checkpoint S12: adaptacion (cuantizacion, tamano, recuperacion) y juez v2.

Alcance (cambio del 23-oct): T5 (diagramas) sale del benchmark. Toda metrica excluye T5: sus llamadas de
diagrama y las del clasificador de esos casos. Las cifras del S10 que se comparan aqui van "sin T5".

Entradas:
  corrida3-S10-r1 (4 bits de Qwen y Llama, Q4_0 de Phi, referencia), corrida4-S12-r1 (7 variantes nuevas),
  corrida4-S12-r2 (determinismo), memoria (Ollama /api/ps), indice_S10 e indice_S12 (T2 con recuperacion real),
  juez v2 (calificaciones_v2_<J>.csv), validacion de jueces y perturbaciones, gasto de API.
Salida: resultados/analisis_s12/analisis_s12.json (y ejemplos_s12.json).

Funciones de metrica tomadas de analisis_v1.py sin cambios (validez, latencia, fallos).
"""
import csv
import datetime as dt
import glob
import io
import json
import os
import random
import subprocess
import sys
from collections import Counter

import pandas as pd

import analisis_v1 as av1

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
SAL = os.path.join(RES, "analisis_s12")
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos.jsonl"))
S10, S12 = "corrida3-S10-r1", "corrida4-S12-r1"
EJES = ["correccion_teorica", "viabilidad", "alineacion"]
TAREAS = ["T1", "T2", "T3", "T4"]
MODOS = ["descrito", "json_schema"]
REF = "gpt-5-mini"

# etiqueta, modelo (tag de Ollama), corrida, familia, tamano, cuantizacion
VARIANTES = [
    ("Qwen2.5 3B Q4_K_M", "qwen2.5:3b", S10, "Qwen2.5", "3B", "Q4_K_M"),
    ("Qwen2.5 3B Q8_0", "qwen2.5:3b-instruct-q8_0", S12, "Qwen2.5", "3B", "Q8_0"),
    ("Qwen2.5 7B Q4_K_M", "qwen2.5:7b-instruct-q4_K_M", S12, "Qwen2.5", "7B", "Q4_K_M"),
    ("Llama 3.2 3B Q4_K_M", "llama3.2:3b", S10, "Llama", "3B", "Q4_K_M"),
    ("Llama 3.2 3B Q8_0", "llama3.2:3b-instruct-q8_0", S12, "Llama", "3B", "Q8_0"),
    ("Llama 3.1 8B Q4_K_M", "llama3.1:8b-instruct-q4_K_M", S12, "Llama", "8B", "Q4_K_M"),
    ("Phi-3.5 3.8B Q4_0", "phi3.5", S10, "Phi-3.5", "3.8B", "Q4_0"),
    ("Phi-3.5 3.8B Q4_K_M", "phi3.5:3.8b-mini-instruct-q4_K_M", S12, "Phi-3.5", "3.8B", "Q4_K_M"),
    ("Phi-3.5 3.8B Q8_0", "phi3.5:3.8b-mini-instruct-q8_0", S12, "Phi-3.5", "3.8B", "Q8_0"),
    ("Mistral 7B Q4_K_M", "mistral:7b-instruct-v0.3-q4_K_M", S12, "Mistral", "7B", "Q4_K_M"),
    ("Qwen2.5 3B FP16", "qwen2.5:3b-instruct-fp16", S12, "Qwen2.5", "3B", "FP16"),
    ("gpt-5-mini (referencia)", REF, S10, "gpt-5-mini", "no publicado", "API"),
]
ETQ = {v[1]: v[0] for v in VARIANTES}
COMPARA_CUANT = [("Qwen2.5 3B Q4_K_M", "Qwen2.5 3B Q8_0"), ("Llama 3.2 3B Q4_K_M", "Llama 3.2 3B Q8_0"),
                 ("Phi-3.5 3.8B Q4_K_M", "Phi-3.5 3.8B Q8_0"), ("Phi-3.5 3.8B Q4_0", "Phi-3.5 3.8B Q4_K_M"),
                 ("Qwen2.5 3B Q8_0", "Qwen2.5 3B FP16"), ("Qwen2.5 3B Q4_K_M", "Qwen2.5 3B FP16")]
COMPARA_TAM = [("Qwen2.5 3B Q4_K_M", "Qwen2.5 7B Q4_K_M"), ("Llama 3.2 3B Q4_K_M", "Llama 3.1 8B Q4_K_M")]


def nombre_archivo(m):
    return m.replace(":", "-").replace("/", "_")


def leer_json(r, d=None):
    return json.load(io.open(r, encoding="utf-8")) if os.path.exists(r) else d


def r4(x):
    return None if x is None or pd.isna(x) else round(float(x), 4)


def juez_elegido():
    v = leer_json(os.path.join(RES, "juez_v2_S12", "validacion_jueces.json"), {})
    return v.get("eleccion", {}).get("juez", "J1"), v


def cargar_config(modelo, corrida, modo):
    f = os.path.join(RES, corrida, f"{nombre_archivo(modelo)}__{modo}.csv")
    if not os.path.exists(f):
        return None
    df = pd.read_csv(f, dtype=str, keep_default_na=False)
    resp = [json.loads(l) for l in io.open(f[:-4] + ".respuestas.jsonl", encoding="utf-8") if l.strip()]
    if len(resp) != len(df):
        raise SystemExit(f"{f}: CSV y JSONL con distinto numero de filas")
    df["salida"] = [r["salida"] for r in resp]
    df["prompt_usuario"] = [r.get("prompt_usuario") or "" for r in resp]
    df["rep"] = corrida.split("-")[-1]
    completos = df["id_caso"].nunique()
    df = df[df["id_tarea"] != "T5"].copy()  # alcance S12
    df.attrs["casos_en_archivo"] = completos
    return df


def wilson(k, n, z=1.959964):
    if not n:
        return None
    ph = k / n
    c = (ph + z * z / (2 * n)) / (1 + z * z / n)
    m = z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return [r4(c - m), r4(min(1.0, c + m))]


def calificaciones(corrida_dir, cand):
    f = os.path.join(corrida_dir, f"calificaciones_v2_{cand}.csv")
    if not os.path.exists(f):
        return pd.DataFrame()
    c = pd.read_csv(f, dtype=str, keep_default_na=False)
    c = c[c["error"] == ""].drop_duplicates("clave", keep="last").copy()
    for e in EJES + ["puntaje"]:
        c[e] = pd.to_numeric(c[e], errors="coerce")
    return c[c["id_tarea"] != "T5"]


def calif_v1(corrida_dir):
    f = os.path.join(corrida_dir, "calificaciones.csv")
    c = pd.read_csv(f, dtype=str, keep_default_na=False)
    c = c[c["error"] == ""].drop_duplicates("clave", keep="last").copy()
    for e in EJES + ["puntaje"]:
        c[e] = pd.to_numeric(c[e], errors="coerce")
    return c[c["id_tarea"] != "T5"]


def resumen_calidad(c, n_esperado):
    if c is None or c.empty:
        return None
    out = {"n": int(len(c)), "n_esperado": n_esperado, "completa": int(len(c)) >= n_esperado}
    out.update({e: r4(c[e].mean()) for e in EJES + ["puntaje"]})
    out["por_tarea"] = {t: {"n": int(len(g)), **{e: r4(g[e].mean()) for e in EJES + ["puntaje"]}}
                        for t, g in c.groupby("id_tarea")}
    return out


def diferencia_pareada(ca, cb, n_boot=4000, semilla=0):
    """Diferencia media de puntaje (b - a) sobre las mismas respuestas (caso y llamada), con IC95 bootstrap.
    Con SLM deterministas, cada variante tiene UNA respuesta por llamada; el IC refleja la variacion entre casos
    (que incluye el ruido del juez por respuesta)."""
    if ca is None or cb is None or ca.empty or cb.empty:
        return None
    k = ["modo_formato", "id_caso", "etiqueta_llamada"]
    m = ca[k + EJES + ["puntaje"]].merge(cb[k + EJES + ["puntaje"]], on=k, suffixes=("_a", "_b"))
    if m.empty:
        return None
    d = (m["puntaje_b"] - m["puntaje_a"]).tolist()
    rng = random.Random(semilla)
    boots = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n_boot))
    out = {"n_pares": len(d), "dif_media_puntaje": r4(sum(d) / len(d)),
           "ic95": [r4(boots[int(0.025 * n_boot)]), r4(boots[int(0.975 * n_boot) - 1])]}
    out["ic95_incluye_0"] = out["ic95"][0] <= 0 <= out["ic95"][1]
    for e in EJES:
        out[f"dif_{e}"] = r4((m[f"{e}_b"] - m[f"{e}_a"]).mean())
    return out


def fallos_por_tarea(g, maxtok, casos):
    out = {}
    for t in TAREAS:
        s = g[g["id_tarea"] == t]
        if len(s):
            f = av1.fallos(s, maxtok, casos)
            out[t] = {"n_llamadas": f["n_llamadas"], "n_fallos": f["n_fallos_finales"], "tasa": f["tasa_fallos"]}
    return out


def main():
    os.makedirs(SAL, exist_ok=True)
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()}
    cand, valid = juez_elegido()
    av1.cargar_clasificacion_t2()
    f4 = os.path.join(RES, S12, "clasificacion_t2_benchmark.csv")
    if os.path.exists(f4):
        for _, r in pd.read_csv(f4, dtype=str, keep_default_na=False).iterrows():
            av1.CLASIF_T2[(r["id_corrida"], r["modelo"], r["condicion"], r["id_caso"])] = r["clasificacion"]
    mem = {**leer_json(os.path.join(RES, "corrida3-S10-memoria_modelos.json"), {}),
           **leer_json(os.path.join(RES, "corrida4-S12-memoria_modelos.json"), {}),
           **leer_json(os.path.join(RES, "corrida4-S12-memoria_fp16.json"), {})}
    show = leer_json(os.path.join(RES, "modelos_S12_api_show.json"), {})
    n_graded = {"descrito": None, "json_schema": None}

    configs, cal_por = {}, {}
    total_llamadas = 0
    for etq, modelo, corrida, fam, tam, cuant in VARIANTES:
        for modo in MODOS:
            g = cargar_config(modelo, corrida, modo)
            clave = f"{etq} | {modo}"
            if g is None or g.empty:
                configs[clave] = {"variante": etq, "modo": modo, "medida": False}
                continue
            total_llamadas += len(g)
            maxtok = 8000 if modelo == REF else 2048
            v = av1.validez(g)
            est = g[g["exito_primer_intento"].str.lower().isin(["true", "false"])]
            k1 = int(est["exito_primer_intento"].map(av1.b).sum())
            lat = av1.latencia(g)
            fa = av1.fallos(g, maxtok, casos)
            for kk in list(fa["taxonomia"]):
                if "Mermaid" in kk:
                    fa["taxonomia"].pop(kk)
            fa["taxonomia_contenido"] = {k: x for k, x in fa["taxonomia_contenido"].items() if "graph LR" not in k}
            c = calificaciones(os.path.join(RES, corrida), cand)
            c = c[(c["modelo"] == modelo) & (c["modo_formato"] == modo)] if not c.empty else c
            n_esp = int((g["prueba"] == "tarea").sum())
            cal_por[clave] = c
            q = resumen_calidad(c, n_esp)
            mm = mem.get(modelo)
            p1 = v["p_primer_intento"]
            configs[clave] = {
                "variante": etq, "modelo": modelo, "familia": fam, "tamano": tam, "cuantizacion": cuant, "modo": modo,
                "corrida": corrida, "medida": True, "casos_en_archivo": g.attrs.get("casos_en_archivo"),
                "casos_analizados": int(g["id_caso"].nunique()), "n_llamadas": int(len(g)),
                "n_validadas": v["n_validadas"], "n_tarea": n_esp,
                "validez": {**v, "exitos_primer_intento": k1, "wilson_ic95": wilson(k1, v["n_validadas"]),
                            "p7_proyectado": r4(p1 ** 7) if p1 is not None else None},
                "latencia": lat, "memoria": mm if modelo != REF else "no aplica, remoto",
                "digest": (show.get(modelo) or {}).get("digest"),
                "cuantizacion_api_show": (show.get(modelo) or {}).get("cuantizacion"),
                "fallos": fa, "fallos_por_tarea": fallos_por_tarea(g, maxtok, casos),
                "calidad": q, "calidad_juez": cand,
            }
    # juez v1 frente al elegido en las configuraciones del S10 (descrito y guiado, sin T5)
    v1 = calif_v1(os.path.join(RES, S10))
    cambio_juez = {}
    for etq, modelo, corrida, *_ in VARIANTES:
        if corrida != S10:
            continue
        for modo in MODOS:
            a = v1[(v1["modelo"] == modelo) & (v1["modo_formato"] == modo)]
            b_ = cal_por.get(f"{etq} | {modo}")
            cambio_juez[f"{etq} | {modo}"] = {
                "v1": {"n": int(len(a)), **{e: r4(a[e].mean()) for e in EJES + ["puntaje"]}},
                "elegido": None if b_ is None or b_.empty else {"n": int(len(b_)), **{e: r4(b_[e].mean()) for e in EJES + ["puntaje"]}}}

    def efecto(a, b, modo):
        ca, cb = configs.get(f"{a} | {modo}"), configs.get(f"{b} | {modo}")
        if not ca or not cb or not ca.get("medida") or not cb.get("medida"):
            return None
        def d(x, y):
            return None if x is None or y is None else r4(y - x)
        ma = ca["memoria"]["vram_gb"] if isinstance(ca["memoria"], dict) else None
        mb = cb["memoria"]["vram_gb"] if isinstance(cb["memoria"], dict) else None
        qa, qb = ca["calidad"], cb["calidad"]
        return {"a": a, "b": b, "modo": modo,
                "p1_a": ca["validez"]["p_primer_intento"], "p1_b": cb["validez"]["p_primer_intento"],
                "p_reint_a": ca["validez"]["p_tras_reintento"], "p_reint_b": cb["validez"]["p_tras_reintento"],
                "calidad_a": qa["puntaje"] if qa and qa["completa"] else None,
                "calidad_b": qb["puntaje"] if qb and qb["completa"] else None,
                "dif_pareada": diferencia_pareada(cal_por.get(f"{a} | {modo}"), cal_por.get(f"{b} | {modo}")),
                "llamada_p50_s_a": ca["latencia"]["llamada_p50_s"], "llamada_p50_s_b": cb["latencia"]["llamada_p50_s"],
                "consulta_p95_s_a": ca["latencia"]["consulta_p95_s"], "consulta_p95_s_b": cb["latencia"]["consulta_p95_s"],
                "ttft_p50_ms_a": ca["latencia"]["ttft_p50_ms"], "ttft_p50_ms_b": cb["latencia"]["ttft_p50_ms"],
                "tps_a": ca["latencia"]["tokens_por_s"], "tps_b": cb["latencia"]["tokens_por_s"],
                "vram_gb_a": ma, "vram_gb_b": mb, "dif_vram_gb": d(ma, mb),
                "fallos_a": ca["fallos"]["tasa_fallos"], "fallos_b": cb["fallos"]["tasa_fallos"]}

    cuant = {f"{a} -> {b} | {m}": efecto(a, b, m) for a, b in COMPARA_CUANT for m in MODOS}
    tam = {f"{a} -> {b} | {m}": efecto(a, b, m) for a, b in COMPARA_TAM for m in MODOS}
    tam.update({f"{x} -> gpt-5-mini (referencia) | {m}": efecto(x, "gpt-5-mini (referencia)", m)
                for x in ["Qwen2.5 7B Q4_K_M", "Llama 3.1 8B Q4_K_M", "Mistral 7B Q4_K_M"] for m in MODOS})

    # determinismo (r2 de un modelo nuevo)
    det = {}
    for modelo in ["qwen2.5:7b-instruct-q4_K_M"]:
        for modo in MODOS:
            a = cargar_config(modelo, S12, modo)
            b_ = cargar_config(modelo, "corrida4-S12-r2", modo)
            if a is None or b_ is None:
                continue
            k = ["prueba", "id_caso", "etiqueta_llamada"]
            m = a[k + ["salida", "total_ms"]].merge(b_[k + ["salida", "total_ms"]], on=k, suffixes=("_1", "_2"))
            det[f"{ETQ[modelo]} | {modo}"] = {"n": int(len(m)), "identicas": int((m["salida_1"] == m["salida_2"]).sum()),
                                              "llamada_p50_s_r1": r4(pd.to_numeric(m["total_ms_1"]).median() / 1000),
                                              "llamada_p50_s_r2": r4(pd.to_numeric(m["total_ms_2"]).median() / 1000)}

    # variabilidad de la latencia entre repeticiones (P1; los SLM repiten la salida, solo cambia el tiempo)
    var_lat = {}
    for etq, modelo, corrida, *_ in VARIANTES:
        if corrida != S12:
            continue
        for modo in MODOS:
            vals = {}
            for rep in ["corrida4-S12-r1", "corrida4-S12-r2", "corrida4-S12-r3"]:
                g = cargar_config(modelo, rep, modo)
                if g is not None and len(g) == 52:
                    l = av1.latencia(g)
                    vals[rep] = {"llamada_p50_s": l["llamada_p50_s"], "consulta_p95_s": l["consulta_p95_s"]}
            if len(vals) > 1:
                xs = [v["llamada_p50_s"] for v in vals.values()]
                m = sum(xs) / len(xs)
                var_lat[f"{etq} | {modo}"] = {"por_rep": vals, "n_rep": len(vals), "llamada_p50_media_s": r4(m),
                                              "llamada_p50_de_s": r4((sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5)}

    # variabilidad real de la referencia (temperatura 1): calidad por repeticion con el juez elegido, descrito
    var_ref = {}
    for rep in ["corrida3-S10-r1", "corrida3-S10-r2", "corrida3-S10-r3"]:
        c = calificaciones(os.path.join(RES, rep), cand)
        if not c.empty:
            c = c[(c["modelo"] == REF) & (c["modo_formato"] == "descrito")]
            if len(c):
                var_ref[rep] = {"n": int(len(c)), **{e: r4(c[e].mean()) for e in EJES + ["puntaje"]}}

    # T2 en tres condiciones
    idx = leer_json(os.path.join(RES, "indice_S10", "indice.json"), {})
    recup = {}
    for cond, rc in (idx.get("recuperacion") or {}).items():
        con = [r for r in rc.values() if r["acierto_top2"] is not None]
        recup[cond] = {"casos": len(rc), "casos_con_paginas_citadas": len(con),
                       "acierto_top2": sum(1 for r in con if r["acierto_top2"]),
                       "acierto_top8": sum(1 for r in con if r["acierto_top8"]),
                       "top2_mismo_fragmento": sum(1 for r in rc.values() if r["top2_mismo_fragmento"]),
                       "caracteres_contexto_medio": round(sum(r["caracteres_contexto"] for r in rc.values()) / max(1, len(rc)), 1)}
    t2 = {}
    clasif_idx = {}
    for carpeta in ["indice_S10", "indice_S12"]:
        f = os.path.join(RES, carpeta, "clasificacion_t2.csv")
        if os.path.exists(f):
            for _, r in pd.read_csv(f, dtype=str, keep_default_na=False).iterrows():
                clasif_idx[(r["id_corrida"], r["modelo"], r["condicion"], r["id_caso"])] = r["clasificacion"]
    for etq, modelo, corrida, *_ in VARIANTES:
        fila = {}
        g = cargar_config(modelo, corrida, "descrito")
        if g is not None:
            s = g[(g["prueba"] == "tarea") & (g["id_tarea"] == "T2")]
            cats = Counter(av1.CLASIF_T2.get((r["id_corrida"], modelo, "descrito", r["id_caso"]), "sin_clasificar")
                           for _, r in s.iterrows())
            c = cal_por.get(f"{etq} | descrito")
            c2 = c[c["id_tarea"] == "T2"] if c is not None and not c.empty else None
            fila["oraculo_2x400"] = {"n": int(len(s)), "clasificacion": dict(cats),
                                     "calidad": None if c2 is None or c2.empty else
                                     {"n": int(len(c2)), **{e: r4(c2[e].mean()) for e in EJES + ["puntaje"]}}}
        carpeta = "indice_S10" if corrida == S10 else "indice_S12"
        idc = "indice-S10-r1" if corrida == S10 else "indice-S12-r1"
        jf = os.path.join(RES, carpeta, f"{nombre_archivo(modelo)}__t2.respuestas.jsonl")
        if os.path.exists(jf):
            rs = [json.loads(l) for l in io.open(jf, encoding="utf-8") if l.strip()]
            rs = [r for r in rs if r["id_corrida"] == idc]
            cc = calificaciones(os.path.join(RES, carpeta), cand)
            for cond in ["hoy_2x400", "corregido_2x2000"]:
                sub = [r for r in rs if r["modo_formato"] == cond]
                cats = Counter(clasif_idx.get((idc, modelo, cond, r["id_caso"]), "sin_clasificar") for r in sub)
                q = None
                if not cc.empty:
                    x = cc[(cc["modelo"] == modelo) & (cc["modo_formato"] == cond) & (cc["id_corrida"] == idc)]
                    if len(x):
                        q = {"n": int(len(x)), **{e: r4(x[e].mean()) for e in EJES + ["puntaje"]}}
                fila[cond] = {"n": len(sub), "clasificacion": dict(cats), "calidad": q}
        t2[etq] = fila

    # nivel sistema (P1): ArchIA completo, sin T5; referencia del S10 recalculada sin T5
    def sistema(f):
        if not os.path.exists(f):
            return None
        x = pd.read_csv(f, dtype=str, keep_default_na=False)
        x = x[x["tarea"] != "T5"]
        ok = x[(x["http"] == "200") & (x["respuesta_vacia"].str.lower() != "true")]
        lat_ = pd.to_numeric(ok["latencia_s"], errors="coerce").dropna()
        return {"consultas": int(len(x)), "con_error_o_vacia": int(len(x) - len(ok)),
                "tasa_error": r4((len(x) - len(ok)) / len(x)) if len(x) else None,
                "latencia_p50_s": r4(lat_.quantile(.5)), "latencia_p95_s": r4(lat_.quantile(.95)),
                "latencia_max_s": r4(lat_.max())}
    sis = {"referencia_S10_sin_T5": sistema(os.path.join(RES, "sistema_S10", "gpt-5-mini__sistema-emb_openai_r1.csv"))}
    for etq, modelo, *_ in VARIANTES:
        r_ = sistema(os.path.join(RES, "sistema_S12", f"{nombre_archivo(modelo)}__sistema-emb_openai_r1.csv"))
        if r_:
            ref95 = (sis["referencia_S10_sin_T5"] or {}).get("latencia_p95_s")
            r_["p95_sobre_referencia"] = r4(r_["latencia_p95_s"] / ref95) if ref95 and r_["latencia_p95_s"] else None
            r_["cumple_latencia_1_5x"] = bool(r_["p95_sobre_referencia"] is not None and r_["p95_sobre_referencia"] <= 1.5)
            sis[etq] = r_

    # umbrales S6 por configuracion y tarea (solo modo con calidad calificada)
    U = {"validez": 0.985, "calidad": 3.5, "calidad_eje": 3.0, "memoria_gb": 24, "fallos": 0.10}
    umbrales = {}
    for clave, c in configs.items():
        if not c.get("medida") or c["modelo"] == REF:
            continue
        por_t = {}
        for t in TAREAS:
            # la calidad entra al umbral solo si la configuracion quedo calificada completa
            q = c["calidad"]["por_tarea"].get(t) if c["calidad"] and c["calidad"]["completa"] else None
            cal_ok = None if not q else bool(q["puntaje"] >= U["calidad"] and all(q[e] >= U["calidad_eje"] for e in EJES))
            pv = c["validez"].get(f"p_{t}")
            val_ok = None if t == "T2" or pv is None else bool(pv >= U["validez"])
            ft = c["fallos_por_tarea"].get(t)
            fal_ok = None if not ft else bool(ft["tasa"] <= U["fallos"])
            mem_ok = bool(c["memoria"]["vram_gb"] <= U["memoria_gb"]) if isinstance(c["memoria"], dict) else None
            medidos = [x for x in (cal_ok, val_ok, fal_ok, mem_ok) if x is not None]
            por_t[t] = {"calidad": q and q["puntaje"], "calidad_ok": cal_ok, "validez": pv, "validez_ok": val_ok,
                        "validez_nota": "no aplica: T2 es texto libre" if t == "T2" else "",
                        "fallos": ft and ft["tasa"], "fallos_ok": fal_ok, "memoria_ok": mem_ok,
                        "latencia_e2e": (sis[c["variante"]]["cumple_latencia_1_5x"] if c["variante"] in sis
                                         else "no medida en el S12 (nivel sistema pendiente)"),
                        "costo": "pendiente S14 (6-nov)",
                        "cumple_lo_medido": bool(medidos) and all(medidos),
                        "viable": False if (medidos and not all(medidos)) else None}
        umbrales[clave] = por_t
    # referencia por tarea, como techo
    techo = {}
    for modo in MODOS:
        c = configs.get(f"gpt-5-mini (referencia) | {modo}")
        if c and c.get("medida"):
            techo[modo] = {t: ((c["calidad"] or {}).get("por_tarea", {}).get(t) if c["calidad"] else None,
                               c["validez"].get(f"p_{t}")) for t in TAREAS}

    # gasto
    subprocess.run([sys.executable, os.path.join(AQUI, "costo_s12.py")], stdout=subprocess.DEVNULL)
    gasto = leer_json(os.path.join(SAL, "gasto_api_s12.json"), {})
    costo_cal = (valid.get("costo") or {}).get(cand, {}).get("usd_por_calificacion")
    n_resp_config = 31  # respuestas de tarea por configuracion sin T5: T1 6 + T2 6 + T3 4 + T4 15
    proy = None
    if costo_cal:
        n14 = 11 * 2 * n_resp_config + 11 * 3 * 6  # 11 variantes x 2 modos + T2 en 3 condiciones
        proy = {"juez": cand, "usd_por_calificacion": costo_cal,
                "s14_calificaciones_estimadas": n14,
                "s14_supuesto": "11 variantes x 2 modos x 31 respuestas de tarea + T2 en 3 condiciones x 6 casos x 11 variantes",
                "s14_usd": round(n14 * costo_cal, 2), "s14_usd_batch_api": round(n14 * costo_cal * 0.5, 2),
                "s16_calificaciones_estimadas": 300, "s16_usd": round(300 * costo_cal, 2),
                "presupuesto_total_usd": 49.73, "reparto_usd": {"S12": 10, "S14": 25, "S16": 10, "reserva": 5}}

    # llamadas ejecutadas esta noche (GPU local), con y sin T5
    noche = {"total": 0, "sin_t5": 0, "por_carpeta": {}}
    for f in glob.glob(os.path.join(RES, "corrida4-S12-r*", "*__*.csv")) + glob.glob(os.path.join(RES, "indice_S12", "*__t2.csv")):
        x = pd.read_csv(f, dtype=str, keep_default_na=False)
        k = os.path.basename(os.path.dirname(f))
        sin = len(x) if "id_tarea" not in x else int((x["id_tarea"] != "T5").sum())
        noche["total"] += len(x)
        noche["sin_t5"] += sin
        noche["por_carpeta"][k] = noche["por_carpeta"].get(k, 0) + len(x)
    n_cal = 0
    for f in glob.glob(os.path.join(RES, "**", "calificaciones_v2_*.csv"), recursive=True):
        n_cal += len(pd.read_csv(f, dtype=str, keep_default_na=False))

    res = {
        "generado_con": "arnes/analisis_s12.py", "fecha": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "alcance": {"tareas_incluidas": TAREAS, "tareas_excluidas": ["T5"],
                    "casos_incluidos": sorted(k for k, c in casos.items() if c["tarea"] != "T5"),
                    "n_casos": sum(1 for c in casos.values() if c["tarea"] != "T5"),
                    "archivo_casos": "conjunto_evaluacion/casos_sin_T5.jsonl",
                    "por_que": ("T5 no distingue entre modelos (en el S10 fue la tarea más baja para todos, incluida la "
                                "referencia) y su límite está en la canalización de diagramas de ArchIA (prompt que exige "
                                "graph LR y saneamiento que rompe diagramas válidos). Queda como recomendación para ArchIA "
                                "y trabajo futuro."),
                    "s10_sin_t5": "las cifras del S10 que aquí aparecen se recalcularon sin las llamadas de T5 ni las del clasificador de esos casos",
                    "llamadas_por_configuracion": 52, "llamadas_validadas_por_configuracion": 46,
                    "respuestas_de_tarea_por_configuracion": n_resp_config},
        "hardware": "NVIDIA L40-24C (24 GB), Ollama 0.40.2, contexto 8192, temperatura 0, semilla 42, salida máxima 2048",
        "juez": {"elegido": cand, "validacion": valid,
                 "perturbaciones": leer_json(os.path.join(RES, "juez_v2_S12", "perturbaciones", "resultado_perturbaciones.json"), {}),
                 "prompt_sha256": "31defe41e5196434853ac2e1fa4638455c9f61604feb30704a830e0425e9637a",
                 "cambio_v1_a_elegido_S10_sin_T5": cambio_juez},
        "configuraciones": configs, "efecto_cuantizacion": cuant, "efecto_tamano": tam, "determinismo": det, "nivel_sistema": sis, "variabilidad_referencia": var_ref, "variabilidad_latencia": var_lat,
        "t2": {"recuperacion": recup, "por_variante": t2}, "umbrales_S6": {"valores": U, "por_configuracion": umbrales,
                                                                            "referencia_techo": techo},
        "gasto_api_noche": gasto, "proyeccion_gasto": proy,
        "conteos": {"llamadas_analizadas_sin_t5": total_llamadas, "calificaciones_juez_v2_noche": n_cal,
                    "llamadas_ejecutadas_noche": noche},
    }
    io.open(os.path.join(SAL, "analisis_s12.json"), "w", encoding="utf-8").write(
        json.dumps(res, ensure_ascii=False, indent=2, default=str))

    # ejemplos: por caso T1 a T4, salida y notas de cada variante en descrito
    ej = {}
    for etq, modelo, corrida, *_ in VARIANTES:
        g = cargar_config(modelo, corrida, "descrito")
        if g is None:
            continue
        c = cal_por.get(f"{etq} | descrito")
        for _, r in g[g["prueba"] == "tarea"].iterrows():
            k = f"{r['id_caso']}|{r['etiqueta_llamada']}"
            nota = None
            if c is not None and not c.empty:
                x = c[(c["id_caso"] == r["id_caso"]) & (c["etiqueta_llamada"] == r["etiqueta_llamada"])]
                if len(x):
                    x = x.iloc[-1]
                    nota = {e: int(x[e]) for e in EJES}
                    nota["justificacion"] = {e: x[f"justificacion_{e.split('_')[0]}"] for e in EJES}
            ej.setdefault(k, {"pregunta": casos[r["id_caso"]]["pregunta"], "tarea": r["id_tarea"]})[etq] = {
                "salida": r["salida"], "nota": nota}
    io.open(os.path.join(SAL, "ejemplos_s12.json"), "w", encoding="utf-8").write(json.dumps(ej, ensure_ascii=False, indent=1))
    print("->", os.path.join(SAL, "analisis_s12.json"), "| juez", cand, "| llamadas", total_llamadas)
    for k, c in configs.items():
        if c.get("medida"):
            q = c["calidad"]
            print(f"  {k:42s} p1={c['validez']['p_primer_intento']} reint={c['validez']['p_tras_reintento']} "
                  f"cal={q and q['puntaje']} (n={q and q['n']}) lat50={c['latencia']['llamada_p50_s']} "
                  f"mem={c['memoria']['vram_gb'] if isinstance(c['memoria'], dict) else '-'} fallos={c['fallos']['tasa_fallos']}")


if __name__ == "__main__":
    main()
