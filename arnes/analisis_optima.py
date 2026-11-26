# -*- coding: utf-8 -*-
"""Resumen de la configuracion optima (corrida5-optima-r1..r3) y hoja ciega para la calificacion del autor.

Sin API de pago: no hay juez. Lee solo archivos de resultados y escribe en ~/paquete_S10/S14_optima/:
  optima_resumen.json   validez, latencia, memoria, fallos y su taxonomia, determinismo y nivel sistema
  hoja_ciega_optima.json / llave_hoja_ciega_optima.json   los 31 items de tarea de r1, sin nombre de modelo

Uso: python analisis_optima.py
"""
import datetime as dt
import glob
import io
import json
import math
import os
import random
from collections import Counter

import pandas as pd

import analisis_v1 as av1
from experimento_recorte import PATRONES_RECHAZO

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
OPT = os.path.expanduser("~/paquete_S10/S14_optima")
MODELO = "qwen2.5:7b-instruct-q4_K_M"
ARCH = "qwen2.5-7b-instruct-q4_K_M"
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos_sin_T5.jsonl"))
MAXTOK = 2048


def leer_jsonl(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


def leer_json(p, d=None):
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else d


def r4(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


def wilson(k, n, z=1.959964):
    if not n:
        return None
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [r4(c - m), r4(c + m)]


def cargar(rep):
    d = os.path.join(OPT, f"corrida5-optima-r{rep}")
    f = os.path.join(d, f"{ARCH}__descrito.csv")
    if not os.path.exists(f):
        return None
    df = pd.read_csv(f, dtype=str, keep_default_na=False)
    resp = leer_jsonl(f[:-4] + ".respuestas.jsonl")
    if len(resp) != len(df):
        raise SystemExit(f"{f}: CSV y JSONL con distinto numero de filas")
    df["salida"] = [r["salida"] for r in resp]
    df["prompt_usuario"] = [r.get("prompt_usuario") or "" for r in resp]
    df["rep"] = f"r{rep}"
    return df


def media_sd(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return None
    m = sum(v) / len(v)
    sd = (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** .5 if len(v) > 1 else None
    return {"media": r4(m), "sd": r4(sd), "valores": v}


def comparar(a, b, clave):
    """Llamadas con salida identica entre dos listas de respuestas, emparejadas por clave."""
    B = {clave(r): r for r in b}
    pares = [(r, B.get(clave(r))) for r in a]
    dif = [list(clave(r)) for r, s in pares if s is None or r["salida"] != s["salida"]]
    return {"llamadas": len(pares), "identicas": len(pares) - len(dif), "difieren": dif}


def main():
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()}
    reps = {r: cargar(r) for r in (1, 2, 3)}
    reps = {r: g for r, g in reps.items() if g is not None}
    out = {"generado_con": "arnes/analisis_optima.py", "fecha": dt.datetime.now().isoformat(timespec="seconds"),
           "configuracion": leer_json(os.path.join(OPT, "corrida5-optima-r1", "config_usada.json")),
           "hardware": reps[1]["hardware"].iloc[0] if 1 in reps else None,
           "servidor": reps[1]["servidor_version"].iloc[0] if 1 in reps else None,
           "contexto_verificado_ollama_ps": [(m["name"], m.get("context_length")) for m in
                                             (leer_json(os.path.join(OPT, "ollama_ps_r1.json"), {}) or {}).get("models", [])],
           "sin_api_de_pago": "ninguna llamada a OpenAI; T2 usa fragmentos ya guardados; sin juez (califica el autor)"}

    # ---------------- validez, latencia, fallos por repeticion
    por_rep, vals = {}, {"p1": [], "lat_p95": [], "consulta_p95": []}
    for r, g in reps.items():
        v = av1.validez(g)
        est = g[g["exito_primer_intento"].str.lower().isin(["true", "false"])]
        k1, k2 = int(est["exito_primer_intento"].map(av1.b).sum()), int(est["exito_esquema"].map(av1.b).sum())
        lat = av1.latencia(g)
        fa = av1.fallos(g, MAXTOK, casos)
        t2 = g[(g["prueba"] == "tarea") & (g["id_tarea"] == "T2")]
        por_rep[f"r{r}"] = {
            "llamadas": int(len(g)), "casos": int(g["id_caso"].nunique()),
            "validez": {**v, "k_primer_intento": k1, "k_tras_reintento": k2, "n": int(len(est)),
                        "ic95_wilson_primer_intento": wilson(k1, len(est))},
            "latencia": lat, "fallos": fa,
            "fallos_por_tarea": {t: {"n_llamadas": x["n_llamadas"], "n_fallos": x["n_fallos_finales"]} for t, x in
                                 ((t, av1.fallos(g[g["id_tarea"] == t], MAXTOK, casos)) for t in ["T1", "T2", "T3", "T4"])},
            "t2": {"n": int(len(t2)),
                   "rechazos_expresion_regular": int(sum(bool(PATRONES_RECHAZO.search((s or "")[:400])) for s in t2["salida"])),
                   "cita_fragmento": int((t2["observacion"] == "cita_fragmento").sum()),
                   "rechazo_por_caso": {c: bool(PATRONES_RECHAZO.search((s or "")[:400])) for c, s in zip(t2["id_caso"], t2["salida"])}},
        }
        vals["p1"].append(v["p_primer_intento"])
        vals["lat_p95"].append(lat["llamada_p95_s"])
        vals["consulta_p95"].append(lat["consulta_p95_s"])
    out["por_repeticion"] = por_rep
    todas = pd.concat(reps.values(), ignore_index=True)
    est = todas[todas["exito_primer_intento"].str.lower().isin(["true", "false"])]
    k1 = int(est["exito_primer_intento"].map(av1.b).sum())
    out["agregado_3_reps"] = {
        "validez_primer_intento": {"k": k1, "n": int(len(est)), "p": r4(k1 / len(est)), "ic95_wilson": wilson(k1, len(est)),
                                   "entre_reps": media_sd(vals["p1"])},
        "validez_tras_reintento": {"k": int(est["exito_esquema"].map(av1.b).sum()), "n": int(len(est))},
        "proyeccion_p7_primer_intento": r4((k1 / len(est)) ** 7),
        "latencia_todas_las_llamadas": av1.latencia(todas.assign(id_caso=todas["rep"] + "|" + todas["id_caso"])),
        "llamada_p95_s_entre_reps": media_sd(vals["lat_p95"]),
        "consulta_p95_s_entre_reps": media_sd(vals["consulta_p95"]),
        "taxonomia_fallos": dict(sum((Counter(x["fallos"]["taxonomia"]) for x in por_rep.values()), Counter())),
        "fallos_finales": sum(x["fallos"]["n_fallos_finales"] for x in por_rep.values()),
        "llamadas": int(len(todas)),
        "t2_rechazos_expresion_regular": {k: x["t2"]["rechazos_expresion_regular"] for k, x in por_rep.items()},
        "nota_t2": "rechazos por expresion regular (la clasificacion con gpt-5-mini del S12 requiere API; queda para la hoja del autor)",
    }

    # ---------------- comparacion con la misma configuracion en el S12 (sin indice corregido en T2)
    s12 = leer_json(os.path.join(RES, "analisis_s12", "analisis_s12.json"), {})
    cfg12 = (s12.get("configuraciones") or {}).get("Qwen2.5 7B Q4_K_M | descrito")
    out["referencia_S12_misma_configuracion"] = {k: cfg12.get(k) for k in ("validez", "latencia", "memoria", "calidad")
                                                 if isinstance(cfg12, dict) and k in cfg12} if cfg12 else None

    # ---------------- memoria
    mem = leer_json(os.path.join(OPT, "corrida5-optima-memoria_modelos.json"), {})
    out["memoria"] = {"ollama_api_ps": mem.get(MODELO),
                      "pico_nvidia_smi_mb_por_rep": {k: x["latencia"]["vram_pico_mb"] for k, x in por_rep.items()},
                      "nota": "vram_gb es lo que Ollama asigna al modelo (contexto 8192); el pico de nvidia-smi es todo el dispositivo"}

    # ---------------- recuperacion de T2 (indice corregido, guardada)
    cfg = out["configuracion"] or {}
    idx = leer_json(os.path.join(AQUI, "..", cfg.get("t2_indice", "resultados/indice_S10/indice.json")), {})
    rc = (idx.get("recuperacion") or {}).get("corregido_2x2000", {})
    out["t2_recuperacion"] = {"origen": cfg.get("t2_recuperacion"), "embeddings": idx.get("embeddings"),
                              "casos": len(rc), "casos_con_paginas_citadas": sum(1 for x in rc.values() if x.get("acierto_top2") is not None),
                              "acierto_top2": sum(1 for x in rc.values() if x.get("acierto_top2")),
                              "acierto_top8": sum(1 for x in rc.values() if x.get("acierto_top8")),
                              "top2_mismo_fragmento": sum(1 for x in rc.values() if x.get("top2_mismo_fragmento")),
                              "caracteres_contexto_medio": r4(sum(x["caracteres_contexto"] for x in rc.values()) / len(rc)) if rc else None}

    # ---------------- determinismo
    n1 = leer_jsonl(os.path.join(OPT, "corrida5-optima-r1", f"{ARCH}__descrito.respuestas.jsonl"))
    s12r1 = leer_jsonl(os.path.join(RES, "corrida4-S12-r1", f"{ARCH}__descrito.respuestas.jsonl"))
    t2s12 = [r for r in leer_jsonl(os.path.join(RES, "indice_S12", f"{ARCH}__t2.respuestas.jsonl"))
             if r["modo_formato"] == "corregido_2x2000" and r["id_corrida"].endswith("-r1")]
    clave = lambda r: (r["prueba"], r["id_caso"], r["etiqueta_llamada"])
    no_t2 = [r for r in n1 if not (r["id_tarea"] == "T2" and r["prueba"] == "tarea")]
    si_t2 = [r for r in n1 if r["id_tarea"] == "T2" and r["prueba"] == "tarea"]
    det = {"r1_vs_S12_T1_T3_T4_y_clasificador": comparar(no_t2, s12r1, clave),
           "r1_vs_indice_S12_T2": comparar(si_t2, t2s12, clave),
           "prompt_T2_identico_al_S12": all(r["prompt_usuario"] == s["prompt_usuario"] for r in si_t2 for s in t2s12
                                            if s["id_caso"] == r["id_caso"])}
    rr = {r: leer_jsonl(os.path.join(OPT, f"corrida5-optima-r{r}", f"{ARCH}__descrito.respuestas.jsonl")) for r in reps}
    for a, b in ((1, 2), (1, 3), (2, 3)):
        if a in rr and b in rr:
            c = comparar(rr[a], rr[b], clave)
            det[f"r{a}_vs_r{b}"] = {"llamadas": c["llamadas"], "identicas": c["identicas"], "n_difieren": len(c["difieren"])}
    det["condiciones"] = {"r1": "modelo cargado en frio al empezar (igual que corrida4-S12-r1)",
                          "r2_r3": "modelo ya cargado por la repeticion anterior"}
    det["prueba_estado_servidor"] = leer_json(os.path.join(OPT, "determinismo_prueba_cache_t2.json"))
    out["determinismo"] = det

    # ---------------- nivel sistema
    fs = sorted(glob.glob(os.path.join(OPT, "sistema", "*__sistema-optima_emb_local_r*.csv")))
    sis = None
    if fs:
        g = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
        ok = g[(g["http"] == 200) & (g["error"].fillna("") == "")]
        lat = ok["latencia_s"]
        ref = ((s12.get("nivel_sistema") or {}).get("referencia_S10_sin_T5") or {})
        q12 = ((s12.get("nivel_sistema") or {}).get("Qwen2.5 7B Q4_K_M") or {})
        p95 = lat.quantile(.95) if len(lat) else None
        sis = {"archivos": [os.path.relpath(f, OPT) for f in fs], "consultas": int(len(g)),
               "con_error": int(len(g) - len(ok)), "respuesta_vacia": int(g["respuesta_vacia"].astype(str).eq("True").sum()),
               "latencia_p50_s": r4(lat.quantile(.5)), "latencia_p95_s": r4(p95), "latencia_max_s": r4(lat.max()),
               "llamadas_chat_por_consulta": {"media": r4(g["llamadas_chat"].mean()), "min": int(g["llamadas_chat"].min()),
                                              "max": int(g["llamadas_chat"].max())},
               "llamadas_chat_fallidas": int(g["llamadas_chat_fallidas"].sum()),
               "consultas_con_reintento": int((g["llamadas_chat_fallidas"] > 0).sum()),
               "embeddings_por_consulta_media": r4(g["llamadas_embeddings"].mean()),
               "tokens_salida_max_consulta": int(g["tokens_salida"].max()),
               "consultas_mas_de_60s": int((lat > 60).sum()),
               # una consulta sin embeddings no paso por la recuperacion (el grafo de ArchIA decide la ruta)
               "consultas_con_recuperacion_por_tarea": {t: f"{int((x['llamadas_embeddings'] > 0).sum())} de {len(x)}"
                                                        for t, x in g.groupby("tarea")},
               "por_tarea": {t: {"n": int(len(x)), "p50_s": r4(x["latencia_s"].quantile(.5)), "p95_s": r4(x["latencia_s"].quantile(.95))}
                             for t, x in ok.groupby("tarea")},
               "referencia_gpt5mini_S10_sin_T5_p95_s": ref.get("latencia_p95_s"),
               "p95_sobre_referencia": r4(p95 / ref["latencia_p95_s"]) if p95 and ref.get("latencia_p95_s") else None,
               "qwen7b_S12_sin_parches_p95_s": q12.get("latencia_p95_s"),
               "embeddings": "nomic-embed-text local por el proxy (sin API); la referencia y el S12 usaron text-embedding-3-small",
               "copia": "~/archia_optima (nunca produccion); parches en sistema/parches_archia_optima.diff",
               "ollama": "OLLAMA_MAX_LOADED_MODELS=2 durante el nivel sistema (chat y embeddings residentes); modelos precargados"}
    out["nivel_sistema"] = sis

    # ---------------- hoja ciega (r1, 31 items de tarea)
    items = [r for r in n1 if r["prueba"] == "tarea"]
    rnd = random.Random(20261023)
    ids = rnd.sample(range(100, 1000), len(items))
    orden = list(range(len(items)))
    rnd.shuffle(orden)
    rcmap = rc
    hoja, llave = [], []
    sub = {"theory_tool": "evaluación teórica", "viability_tool": "viabilidad", "needs_tool": "necesidades",
           "investigator_LLM": "", "local_RAG_sintesis": "", "tactics": ""}
    for j in orden:
        r = items[j]
        c = casos[r["id_caso"]]
        iid = f"Q{ids[j]}"
        hoja.append({"id_ciego": iid, "tarea": c["tarea"], "parte": sub.get(r["etiqueta_llamada"], ""), "idioma": c["idioma"],
                     "pregunta": c["pregunta"], "respuesta_referencia": c["respuesta_referencia"],
                     "puntos_clave": c["puntos_clave"],
                     "contexto_que_vio_el_modelo": (rcmap.get(r["id_caso"]) or {}).get("fragmentos") if c["tarea"] == "T2" else None,
                     "respuesta": r["salida"],
                     "calificacion": {"correccion_teorica_0a5": None, "alineacion_0a5": None, "completitud_0a5": None,
                                      "comentario": ""}})
        llave.append({"id_ciego": iid, "id_corrida": r["id_corrida"], "modelo": r["modelo"], "modo_formato": r["modo_formato"],
                      "id_caso": r["id_caso"], "etiqueta_llamada": r["etiqueta_llamada"], "exito_esquema": r.get("exito_esquema")})
    io.open(os.path.join(OPT, "hoja_ciega_optima.json"), "w", encoding="utf-8").write(json.dumps(
        {"instrucciones": "Califica cada respuesta de 0 a 5 en los tres ejes con la rúbrica de conjunto_evaluacion/rubrica.md. "
                          "No hay nombre de modelo; el orden es aleatorio. Devuelve este mismo archivo con los campos llenos.",
         "n_items": len(hoja), "items": hoja}, ensure_ascii=False, indent=2))
    io.open(os.path.join(OPT, "llave_hoja_ciega_optima.json"), "w", encoding="utf-8").write(json.dumps(
        {"semilla": 20261023, "n_items": len(llave), "llave": llave}, ensure_ascii=False, indent=2))
    out["hoja_ciega"] = {"archivo": "hoja_ciega_optima.json", "llave": "llave_hoja_ciega_optima.json", "items": len(hoja),
                         "por_tarea": dict(Counter(h["tarea"] for h in hoja)), "corrida": "corrida5-optima-r1"}

    io.open(os.path.join(OPT, "optima_resumen.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({"agregado": out["agregado_3_reps"]["validez_primer_intento"], "fallos": out["agregado_3_reps"]["fallos_finales"],
                      "taxonomia": out["agregado_3_reps"]["taxonomia_fallos"],
                      "determinismo": {k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "difieren"})
                                       for k, v in det.items() if k != "prueba_estado_servidor"},
                      "sistema": {k: sis[k] for k in ("consultas", "con_error", "latencia_p50_s", "latencia_p95_s",
                                                      "p95_sobre_referencia", "llamadas_chat_por_consulta")} if sis else None},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
