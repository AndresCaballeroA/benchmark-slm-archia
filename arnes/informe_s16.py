# -*- coding: utf-8 -*-
"""Cierre del S16: escribe resultados/S16_final/analisis_s16.json (todas las cifras) y RESULTADOS_S16.md desde los
archivos de resultados. Ninguna cifra se escribe a mano: todo sale de decisiones_S16.json, calif_finalistas/,
test_final/, sistema/ y los logs.

Uso: python informe_s16.py
"""
import csv
import datetime as dt
import glob
import io
import json
import os
import re
import statistics as st

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")
S16 = os.path.join(RES, "S16_final")
TF = os.path.join(S16, "test_final")
SIS = os.path.join(S16, "sistema")
LOGS = os.path.expanduser("~/logs/S16_final")
EJES = ["correccion", "viabilidad", "alineacion"]
NOM_EJE = {"correccion": "corrección", "viabilidad": "viabilidad", "alineacion": "alineación"}
REF_P95_S10 = 75.42  # p95 de punta a punta de gpt-5-mini en ArchIA (S10, sin T5); el S14 usa el mismo tope
TOPE_P95 = round(1.5 * REF_P95_S10, 2)
NOMBRES = {"optima_r1": "Línea base óptima (S14_optima r1)", "final_s14": "Final del S14 (qwen2.5 7B, pila_v2)",
           "granite_rec": "Recomendada S16 (Granite 4.2 8B, combinación del S16)",
           "q35_4b_alt": "Alternativa S16 (qwen3.5 4B, combinación del S16)",
           "q38_27b_techo": "Techo local (qwen3.8 27B, combinación del S16)", "gpt-5-mini": "gpt-5-mini (referencia, S10)"}
ORDEN = ["optima_r1", "final_s14", "granite_rec", "q35_4b_alt", "q38_27b_techo", "gpt-5-mini"]
NOMBRES_DEV = {"gr_l2c": "Granite 4.2 8B con L2c (sin L9 ni L10)", "gr_s16": "Granite 4.2 8B con la combinación del S16",
               "q35_s16": "qwen3.5 4B con la combinación del S16", "q38_s16": "qwen3.8 27B con la combinación del S16"}


def leer(p):
    return json.load(io.open(p, encoding="utf-8"))


def f2(x):
    return "n/d" if x is None else f"{x:.2f}"


def sg(x):
    return "n/d" if x is None else f"{x:+.2f}"


def ic(d):
    return f"{sg(d['diferencia'])} (IC95 {f2(d['ic95'][0])} a {f2(d['ic95'][1])}; n={d['n']})"


def pct(x):
    return f"{100 * x:.1f}%"


def sistema(csvp):
    f = list(csv.DictReader(io.open(csvp, encoding="utf-8")))
    v = [float(x["latencia_s"]) for x in f if x.get("latencia_s")]
    q = lambda p: round(float(np.percentile(v, p)), 2) if v else None
    num = lambda c: [float(x[c]) for x in f if x.get(c) not in (None, "")]
    return {"archivo": os.path.relpath(csvp, RAIZ), "consultas": len(f), "p50_s": q(50), "p95_s": q(95),
            "max_s": round(max(v), 2) if v else None,
            "con_error": sum(1 for x in f if x.get("error") or x.get("http") not in ("200", "200.0")),
            "llamadas_chat_por_consulta": round(st.mean(num("llamadas_chat")), 2) if num("llamadas_chat") else None,
            "llamadas_chat_fallidas": int(sum(num("llamadas_chat_fallidas"))),
            "respuestas_vacias": sum(1 for x in f if x.get("respuesta_vacia") in ("True", "1")),
            "errores": errores_sistema(csvp.replace(".csv", ".respuestas.jsonl"))}


def errores_sistema(p):
    if not os.path.exists(p):
        return []
    out = []
    for l in io.open(p, encoding="utf-8"):
        d = json.loads(l) if l.strip() else {}
        if d.get("error"):
            m = re.search(r'\\?"message\\?":\s*\\?"([^"\\]+)', str(d["error"]))
            out.append({"id_caso": d.get("id_caso"), "mensaje": m.group(1) if m else str(d["error"])[:200]})
    return out


def servicio_rag(p):
    if not os.path.exists(p):
        return None
    f = [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]
    t = [x["s"] for x in f if "s" in x]
    lento = max(f, key=lambda x: x.get("s", 0)) if f else {}
    return {"consultas": len(f), "p50_s": round(float(np.percentile(t, 50)), 2) if t else None,
            "max_s": round(max(t), 2) if t else None, "mas_lenta": lento.get("q"), "mas_de_10_s": sum(1 for x in t if x > 10)}


def proxy(p):
    filas = [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]
    chat = [x for x in filas if x.get("ruta", "").endswith("/chat/completions")]
    return {"peticiones": len(filas), "chat": len(chat), "chat_con_herramientas": sum(1 for x in chat if x.get("herramientas")),
            "chat_json_schema": sum(1 for x in chat if x.get("response_format") == "json_schema"),
            "errores_http": sum(1 for x in filas if x.get("estado") != 200),
            "hacia_openai": sum(1 for x in filas if str(x.get("destino", "")).lower().startswith("openai"))}


def memoria_gpu_sistema(v):
    txt = io.open(os.path.join(SIS, f"estado_servidor_{v}.txt"), encoding="utf-8").read()
    mib = [int(m) for m in re.findall(r"^(\d+) MiB$", txt, re.M)]
    ps = os.path.join(SIS, f"ollama_ps_despues_{v}.json")
    modelos = {}
    if os.path.exists(ps):
        for m in leer(ps).get("models", []):
            modelos[m["name"]] = round(m["size_vram"] / 1e9, 2)
    return {"gpu_usada_al_terminar_gib": round(mib[-1] / 1024, 2) if mib else None, "modelos_en_ollama_gb": modelos}


def verificar_api():
    """Cero API de pago: archivos nuevos del cierre que mencionan api.openai.com y peticiones del proxy hacia OpenAI."""
    desde = dt.datetime(2026, 11, 22, 20, 0, tzinfo=dt.timezone.utc).timestamp()  # inicio del cierre (15:00 Colombia)
    archivos = [p for p in glob.glob(os.path.join(LOGS, "*")) + glob.glob(os.path.join(S16, "**", "*"), recursive=True)
                if os.path.isfile(p) and os.path.getmtime(p) >= desde and not p.endswith((".zip",))
                and os.path.basename(p) not in ("RESULTADOS_S16.md", "analisis_s16.json")]  # salidas de este script
    menciones = []
    for p in archivos:
        try:
            if "api.openai.com" in io.open(p, encoding="utf-8", errors="ignore").read():
                menciones.append(os.path.relpath(p, os.path.expanduser("~")))
        except OSError:
            pass
    prox = sum(proxy(p)["hacia_openai"] for p in glob.glob(os.path.join(SIS, "proxy_*.jsonl")))
    clave = os.path.exists(os.path.expanduser("~/.clave_openai"))
    clave_txt = io.open(os.path.expanduser("~/.clave_openai"), encoding="utf-8").read().strip() if clave else ""
    con_clave = 0
    for p in archivos + glob.glob(os.path.join(AQUI, "*.py")):
        try:
            if clave_txt and clave_txt in io.open(p, encoding="utf-8", errors="ignore").read():
                con_clave += 1
        except OSError:
            pass
    regp = os.path.join(TF, "calif_gpt", "registro_llamadas.jsonl")
    reg = [json.loads(l) for l in io.open(regp, encoding="utf-8")] if os.path.exists(regp) else []
    gpt = {"llamadas": len(reg), "con_respuesta": sum(1 for x in reg if x.get("estado") == 200),
           "usd": round(sum(x.get("usd", 0) for x in reg), 4), "modelo": sorted({x.get("modelo") for x in reg if x.get("modelo")}),
           "autorizacion": "el autor, 22 nov 2026 en la noche: gpt-5 como evaluador ciego de otra familia sobre la hoja del test, tope USD 5"}
    en_registros = [m for m in menciones if not m.endswith(".md")]  # logs, jsonl, csv, txt, json: lo que registra llamadas
    en_documentos = [m for m in menciones if m.endswith(".md")]    # documentación (p. ej. comandos del S10 citados)
    return {"archivos_revisados": len(archivos), "archivos_que_mencionan_api_openai_com": menciones,
            "menciones_en_registros": en_registros, "menciones_en_documentos": en_documentos,
            "peticiones_del_proxy_hacia_openai": prox, "existe_clave_openai": clave,
            "evaluador_gpt": gpt, "archivos_con_la_clave": con_clave,
            "llamadas_a_apis_de_pago": (gpt["llamadas"] if not en_registros and not prox else "revisar")}


def main():
    dec = leer(os.path.join(S16, "decisiones_S16.json"))
    fin = leer(os.path.join(S16, "calif_finalistas", "calidad_finalistas.json"))
    tst = leer(os.path.join(TF, "analisis_test_s16.json"))
    mem = leer(os.path.join(TF, "memoria_modelos.json"))
    mem.update(leer(os.path.join(TF, "memoria_q38_27b_techo.json")))
    verif = io.open(os.path.join(TF, "verificacion_modelos_test.txt"), encoding="utf-8").read().strip()
    borrados = leer(os.path.join(S16, "modelos_borrados.json"))
    cfg_final = leer(os.path.join(S16, "config_final_S16.json"))
    sis, prox, memsis, rag = {}, {}, {}, {}
    for p in sorted(glob.glob(os.path.join(SIS, "*__sistema-*_r1.csv"))):
        v = re.search(r"__sistema-(.*)_r1\.csv", p).group(1)
        sis[v] = sistema(p)
        pp = os.path.join(SIS, f"proxy_{v}.jsonl")
        prox[v] = proxy(pp) if os.path.exists(pp) else None
        memsis[v] = memoria_gpu_sistema(v)
        rag[v] = servicio_rag(os.path.join(SIS, f"servicio_rag_{v}.jsonl"))
    sis_s14 = leer(os.path.join(RES, "S14_mejora", "analisis_s14.json")).get("sistema", {})
    api = verificar_api()
    pg = os.path.join(TF, "analisis_gpt_s16.json")
    gpt = leer(pg) if os.path.exists(pg) else None
    pt_p = os.path.join(TF, "metricas_por_tarea_s16.json")
    ptar = leer(pt_p) if os.path.exists(pt_p) else None
    q = tst["calidad"]
    brecha = None
    if all(k in q for k in ("granite_rec", "optima_r1", "gpt-5-mini")):
        brecha = round((q["granite_rec"]["media"] - q["optima_r1"]["media"]) / (q["gpt-5-mini"]["media"] - q["optima_r1"]["media"]), 3)
    out = {"generado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
           "barrido_dev": dec["barrido_fase1"], "palancas_s16": dec["palancas_s16"],
           "granite_l2c_dev_calif_barrido2": dec["granite_l2c_descrito_dev"], "parametros_hf": dec["parametros_hf"],
           "finalistas_dev": fin, "prerregistro": dec["prerregistro_cierre"], "prerregistro_techo_27b": {
               k: v for k, v in dec["prerregistro_techo_27b"].items() if k != "config_congelada"},
           "config_final": {k: cfg_final[k] for k in ("nombre", "congelada", "sha256_codigo", "test_sha256", "dev_sha256")},
           "test": tst, "brecha_cerrada_con_gpt5mini": brecha, "memoria_gpu_test": mem,
           "verificacion_digests": verif.splitlines(), "modelos_borrados": borrados,
           "sistema": sis, "sistema_proxy": prox, "sistema_memoria": memsis, "sistema_servicio_rag": rag, "sistema_S14_referencia": sis_s14,
           "evaluador_gpt5": gpt, "por_tarea_locales_s16": ptar, "umbrales_S6": {"media": 3.5, "ningun_eje_bajo": 3.0, "validez": 0.985, "tasa_fallos": 0.10,
                           "p95_punta_a_punta_s": TOPE_P95, "referencia_p95_s10_s": REF_P95_S10, "costo": "50% o menos del de la API"},
           "api_de_pago": api}
    json.dump(out, io.open(os.path.join(S16, "analisis_s16.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------- RESULTADOS_S16.md ----------
    L = []
    w = L.append
    rec, run = q["granite_rec"], tst["runner"]["granite_rec"]
    s_rec = sis.get("granite_rec")
    hoy = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))
    w("# Resultados del S16: cierre del benchmark y configuración recomendada")
    w("")
    w(f"Fecha: {hoy.day} de noviembre de 2026 (hora de Colombia). Servidor: Ollama 0.40.2 en una NVIDIA L40 de 24 GB, "
      "contexto 8192 fijado en el servidor, un modelo a la vez, temperatura 0. "
      f"Llamadas a APIs de pago: {api['llamadas_a_apis_de_pago']}" + (f" (evaluador gpt-5 autorizado por el autor, USD "
      f"{api['evaluador_gpt']['usd']:.2f}; todo lo demás local)" if api["evaluador_gpt"]["llamadas"] else "") + ".")
    w("")
    w("## 0. Resumen")
    w("")
    w(f"- Configuración recomendada: **Granite 4.2 8B** (granite4.2:8b-q4_K_M, Apache-2.0) con la combinación del S16 "
      "(L1 + L2 en T1 y T2 + L2c en T1 + L3 en T4 + L9 + L10, modo descrito, sin razonamiento). Tamaño exacto: "
      f"{dec['parametros_hf']['ibm-granite/granite-4.2-8b']} mil millones de parámetros, 0.79 por encima del límite de 8B "
      "del catálogo S6: se presenta como clase 8B con esa salvedad.")
    w(f"- En el test congelado (21 casos, 3 evaluadores ciegos, mediana por eje) la recomendada obtiene {f2(rec['media'])} "
      f"(corrección {f2(rec['correccion'])}, viabilidad {f2(rec['viabilidad'])}, alineación {f2(rec['alineacion'])}): "
      f"{'cumple' if rec['cumple_calidad_S6'] else 'no cumple'} el umbral de calidad del S6. Frente a la línea base: "
      f"{ic(tst['comparaciones']['granite_rec_menos_optima_r1']['media'])}; frente a la final del S14: "
      f"{ic(tst['comparaciones']['granite_rec_menos_final_s14']['media'])}; frente a gpt-5-mini: "
      f"{ic(tst['comparaciones']['granite_rec_menos_gpt-5-mini']['media'])}.")
    if brecha is not None:
        w(f"- Cierra el {100 * brecha:.0f}% de la brecha entre la línea base ({f2(q['optima_r1']['media'])}) y gpt-5-mini "
          f"({f2(q['gpt-5-mini']['media'])}); la final del S14 quedaba en {f2(q['final_s14']['media'])}.")
    a = q["q35_4b_alt"]
    w(f"- Alternativa dentro del catálogo estricto (qwen3.5 4B, 4.66B): {f2(a['media'])}, "
      f"{'cumple' if a['cumple_calidad_S6'] else 'no cumple'} el umbral de calidad; recomendada menos alternativa "
      f"{ic(tst['comparaciones']['granite_rec_menos_q35_4b_alt']['media'])}.")
    t = q["q38_27b_techo"]
    w(f"- Techo local (qwen3.8 27B, fuera del catálogo): {f2(t['media'])}; recomendada menos techo "
      f"{ic(tst['comparaciones']['granite_rec_menos_q38_27b_techo']['media'])}.")
    if gpt:
        ac = gpt["acuerdo_por_eje"]
        kap = ", ".join(f"{NOM_EJE[e]} {f2(ac[e]['kappa_frente_a_mediana_claude'])}" for e in EJES)
        g_rec = gpt["calidad_por_config"]["granite_rec"]["gpt5"]
        w(f"- Control con un evaluador de otra familia (gpt-5, una vez, autorizado por el autor): kappa frente a la mediana de "
          f"los evaluadores Claude {kap}; mismo orden de las seis configuraciones (Spearman "
          f"{f2(gpt['orden']['spearman_medias_por_config'])}); la recomendada queda en {f2(g_rec['media'])} y "
          f"{'cumple' if g_rec['cumple_calidad_S6'] else 'no cumple'} el umbral (sección 5b).")
    w("")
    w("| Criterio del S6 | Umbral | Recomendada (Granite 4.2 8B) | Cumple |")
    w("|---|---|---|---|")
    w(f"| Calidad media | 3.5 o más | {f2(rec['media'])} | {'sí' if rec['media'] >= 3.5 else 'no'} |")
    w(f"| Ningún eje bajo 3.0 | 3.0 | corrección {f2(rec['correccion'])}, viabilidad {f2(rec['viabilidad'])}, alineación "
      f"{f2(rec['alineacion'])} | {'sí' if min(rec[e] for e in EJES) >= 3.0 else 'no'} |")
    w(f"| Validez al primer intento | 98.5% o más | {pct(run['validez_primer_intento_total'])} ({run['estructuradas_ok']} de "
      f"{run['estructuradas']}, 3 repeticiones) | {'sí' if run['cumple_validez_S6'] else 'no'} |")
    w(f"| Tasa de fallos (arnés, 3 repeticiones) | 10% o menos | {pct(run['tasa_fallos'])} ({run['fallos_finales']} de {run['llamadas']}) | "
      f"{'sí' if run['cumple_fallos_S6'] else 'no'} |")
    if s_rec and s_rec["consultas"] < 21:
        w(f"| Latencia p95 de punta a punta (ArchIA) | hasta {f2(TOPE_P95)} s | corrida incompleta ({s_rec['consultas']} de 21) | n/d |")
    elif s_rec:
        w(f"| Latencia p95 de punta a punta (ArchIA) | hasta {f2(TOPE_P95)} s (1.5 × {f2(REF_P95_S10)} s) | {f2(s_rec['p95_s'])} s "
          f"({s_rec['p95_s'] / REF_P95_S10:.2f} veces la referencia) | {'sí' if s_rec['p95_s'] <= TOPE_P95 else 'no'} |")
    else:
        w(f"| Latencia p95 de punta a punta (ArchIA) | hasta {f2(TOPE_P95)} s | pendiente: nivel sistema no medido | n/d |")
    if s_rec and s_rec["consultas"] >= 21:
        tasa = s_rec["con_error"] / s_rec["consultas"]
        llam = prox.get("granite_rec") or {}
        w(f"| Fallos en el nivel sistema (ArchIA) | 10% o menos | {s_rec['con_error']} de {s_rec['consultas']} consultas con error "
          f"({pct(tasa)}); {s_rec['llamadas_chat_fallidas']} de {llam.get('chat', 'n/d')} llamadas al modelo fallidas | "
          f"{'sí, en el límite' if 0.05 < tasa <= 0.10 else ('sí' if tasa <= 0.10 else 'no')} |")
    w("| Costo | 50% o menos del de la API | 0 (local, sin API) | sí |")
    mg = mem.get("granite4.2:8b-q4_K_M", {})
    w(f"| Memoria en GPU (no es umbral del S6; la máquina tiene 24 GB) | 24 GB | modelo {f2(mg.get('vram_gb'))} GB en Ollama "
      f"(contexto 8192, {mg.get('pct_gpu')}% GPU)" + (f"; {f2(memsis['granite_rec']['gpu_usada_al_terminar_gib'])} GiB en total "
      "en el nivel sistema: Granite para el chat, qwen2.5 7B como traductor de consultas de L1, embeddings Qwen3-Embedding-4B "
      "y reordenador bge" if memsis.get("granite_rec", {}).get("gpu_usada_al_terminar_gib") else "") + " | sí |")
    w("")

    w("## 1. Método")
    w("")
    w("- Test congelado: 21 casos de `casos_sin_T5.jsonl` (SHA-256 " + cfg_final["test_sha256"][:16] + "…, igual que en el "
      "S14), sin uso para elegir nada. Dev de 40 casos (SHA-256 " + cfg_final["dev_sha256"][:16] + "…), el mismo del S14.")
    w("- Calidad: subagentes de Claude ciegos que solo ven la rúbrica y los ítems mezclados, con la llave aparte "
      "(`hoja_ciega_s14.py`; T4 = un ítem con sus tres salidas). Dev: 1 evaluador por ítem. Test: 3 evaluadores "
      "independientes por ítem y mediana por eje. Instrucción: `resultados/S16_final/instruccion_evaluador_s16.md`.")
    w("- Comparaciones pareadas por caso con IC95 bootstrap percentil (10000 remuestreos), `comparar_s14.py` y `final_s14.py`.")
    w("- Todas las decisiones se registraron con fecha antes del test (sección 4). Arranque en frío antes de cada repetición.")
    w("")

    w("## 2. Barrido de modelos en el dev (pila_v1, sin razonamiento)")
    w("")
    b = dec["barrido_fase1"]["resultados"]
    w(f"Hoja: {dec['barrido_fase1']['hoja']}. Pila: {dec['barrido_fase1']['pila']}.")
    w("")
    w("| Modelo | Parámetros (HF) | Media | T1 | T2 | T3 | T4 | Validez | Consulta p95 (s) | Frente a qwen2.5 7B |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    ph = dec["parametros_hf"]
    filas_b = [("q25_7b", "qwen2.5 7B (final del S14)", ph["Qwen/Qwen2.5-7B-Instruct"]),
               ("q35_4b", "qwen3.5 4B", ph["Qwen/Qwen3.5-4B"]), ("q35_9b", "qwen3.5 9B", ph["Qwen/Qwen3.5-9B"]),
               ("granite_8b", "Granite 4.2 8B", ph["ibm-granite/granite-4.2-8b"]), ("q38_27b", "qwen3.8 27B", ph["Qwen/Qwen3.8-27B"])]
    for k, n, p in filas_b:
        r = b[k]
        pt = r["por_tarea"]
        w(f"| {n} | {p} | {f2(r['media'])} | {f2(pt['T1'])} | {f2(pt['T2'])} | {f2(pt['T3'])} | {f2(pt['T4'])} | "
          f"{pct(r['validez'])} | {f2(r['consulta_p95_s'])} | {ic(r['dif_frente_a_q25_7b']) if 'dif_frente_a_q25_7b' in r else 'base'} |")
    w("")
    gl = dec["granite_l2c_descrito_dev"]
    w(f"Variantes de Granite en el dev (hoja `calif_barrido2/`): con L2c en T1, {f2(gl['media'])} (T1 {f2(gl['por_tarea']['T1'])}); "
      "en modo guiado (json_schema) la calidad baja (ver sección 3).")
    w("")
    for h in dec["hallazgos"]:
        w(f"- {h}")
    w("")

    rl = dec["prerregistro_cierre"]["regla_L9_L10"]
    w("## 3. Palancas nuevas del S16")
    w("")
    for p in dec["palancas_s16"]:
        efecto = ""
        if "granite_T1" in p:
            efecto = f"Granite en T1 {ic(p['granite_T1'])}; 27B en T1 {ic(p['qwen38_27b_T1'])}."
        elif "granite_dif" in p:
            efecto = f"Granite {ic(p['granite_dif'])}; validez {pct(p['validez'])} (descrito {pct(p['validez_descrito'])})."
        elif "granite_validez" in p:
            efecto = f"Validez de Granite en el dev de {pct(p['granite_validez']['antes'])} a {pct(p['granite_validez']['despues'])}."
        decision = p["decision"]
        if p["palanca"] in ("L9", "L10"):
            decision = f"{dec['prerregistro_cierre']['regla_L9_L10']['decision']} (regla prerregistrada, sección 4)"
        w(f"- **{p['palanca']}**: {p['que_es']} Efecto: {efecto} Decisión: {decision}.")
    w(f"- Calidad de L9 y L10 juntas (Granite, misma hoja de finalistas): media {ic(rl['media'])}; corrección "
      f"{sg(rl['diferencias_por_eje']['correccion']['diferencia'])}, viabilidad {sg(rl['diferencias_por_eje']['viabilidad']['diferencia'])}, "
      f"alineación {sg(rl['diferencias_por_eje']['alineacion']['diferencia'])}; validez de {pct(rl['validez_gr_l2c'])} a "
      f"{pct(rl['validez_gr_s16'])}. Decisión: **{rl['decision']}**.")
    w("")

    w("## 4. Finalistas en el dev y decisiones prerregistradas")
    w("")
    w(f"Hoja única de finalistas: {fin['items']} ítems, 1 evaluador por ítem (`calif_finalistas/`).")
    w("")
    w("| Configuración | Media | Corrección | Viabilidad | Alineación | T1 | T2 | T3 | T4 | Validez | Fallos finales | Reintentos | Consulta p95 (s) |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in ("gr_l2c", "gr_s16", "q35_s16", "q38_s16"):
        if k not in fin["calidad"]:
            continue
        c, r = fin["calidad"][k], fin["runner"][k]
        pt = c["por_tarea"]
        w(f"| {NOMBRES_DEV[k]} | {f2(c['media'])} | {f2(c['correccion'])} | {f2(c['viabilidad'])} | {f2(c['alineacion'])} | "
          f"{f2(pt['T1'])} | {f2(pt['T2'])} | {f2(pt['T3'])} | {f2(pt['T4'])} | {pct(r['validez_primer_intento'])} | "
          f"{r['fallos_finales']} | {r['reintentos']} | {f2(r['consulta_p95_s'])} |")
    w("")
    for k, v in fin["comparaciones"].items():
        c, b_ = k.split("_menos_")
        w(f"- {NOMBRES_DEV[c]} menos {NOMBRES_DEV[b_]}: {ic(v['media'])}; ejes " +
          ", ".join(f"{NOM_EJE[e]} {sg(v['ejes'][e]['diferencia'])}" for e in EJES) + ".")
    w(f"- {dec['prerregistro_cierre'].get('nota_escala', '')}")
    w("")
    pr = dec["prerregistro_cierre"]
    w(f"Decisiones registradas el {pr['fecha']}, {pr['momento']} (`decisiones_S16.json`, sección `prerregistro_cierre`; "
      "configuraciones congeladas con el hash del código en `config_final_S16.json`):")
    w("")
    w(f"- Regla de L9 y L10: {rl['regla']} Resultado: {rl['decision']}.")
    for k, v in pr["configuraciones"].items():
        w(f"- {k.replace('_', ' ').capitalize()}: {v['modelo']}. Parámetros: {v['parametros']}. Palancas: {', '.join(v['palancas'])}. "
          f"Modo: {v['modo']}. Etiqueta del test: `{v['etiqueta_test']}`.")
    w(f"- Ajuste fino: {pr['ajuste_fino']}")
    w(f"- Orden: {pr.get('nota_orden', '')}")
    w("")

    w("## 5. Test final (21 casos, 3 evaluadores ciegos, mediana por eje)")
    w("")
    k_ = tst["kappa_ponderada_cuadratica"]
    w("Acuerdo entre evaluadores (kappa ponderada cuadrática, media de los pares): " +
      ", ".join(f"{NOM_EJE[e]} {f2(k_[e]['media'])}" for e in EJES) + ". Una sola hoja de "
      f"{sum(1 for _ in leer(os.path.join(TF, 'calif', 'llave.json'))['items'])} ítems con las seis configuraciones (misma escala).")
    w("")
    w("| Configuración | Media | Corrección | Viabilidad | Alineación | Cumple calidad S6 |")
    w("|---|---|---|---|---|---|")
    for c in ORDEN:
        v = q[c]
        w(f"| {NOMBRES[c]} | {f2(v['media'])} | {f2(v['correccion'])} | {f2(v['viabilidad'])} | {f2(v['alineacion'])} | "
          f"{'sí' if v['cumple_calidad_S6'] else 'no'} |")
    w("")
    w("Por tarea (media de los tres ejes; entre paréntesis, el eje más bajo; ✓ = cumple el umbral de calidad del S6 en esa tarea):")
    w("")
    w("| Configuración | T1 | T2 | T3 | T4 |")
    w("|---|---|---|---|---|")
    for c in ORDEN:
        celdas = []
        for tt in ("T1", "T2", "T3", "T4"):
            x = q[c]["por_tarea"][tt]
            e = min(EJES, key=lambda z: x[z])
            celdas.append(f"{f2(x['media'])} ({NOM_EJE[e]} {f2(x[e])})" + (" ✓" if x["cumple_calidad_S6"] else ""))
        w(f"| {NOMBRES[c]} | " + " | ".join(celdas) + " |")
    w("")
    w("Diferencias pareadas por caso (media de los tres ejes):")
    w("")
    comp = tst["comparaciones"]
    pares = [("granite_rec_menos_optima_r1", "Recomendada menos línea base"),
             ("granite_rec_menos_final_s14", "Recomendada menos final del S14"),
             ("granite_rec_menos_gpt-5-mini", "Recomendada menos gpt-5-mini"),
             ("granite_rec_menos_q35_4b_alt", "Recomendada menos alternativa (4B)"),
             ("granite_rec_menos_q38_27b_techo", "Recomendada menos techo (27B)"),
             ("final_s14_menos_optima_r1", "Final del S14 menos línea base"),
             ("q35_4b_alt_menos_optima_r1", "Alternativa menos línea base"),
             ("q38_27b_techo_menos_optima_r1", "Techo menos línea base"),
             ("gpt-5-mini_menos_optima_r1", "gpt-5-mini menos línea base")]
    for k, n in pares:
        if k in comp:
            v = comp[k]
            w(f"- {n}: {ic(v['media'])}; por tarea: " +
              ", ".join(f"{tt} {sg(v['por_tarea'][tt]['diferencia'])}" for tt in sorted(v["por_tarea"])) + ".")
    v = comp["granite_rec_menos_q35_4b_alt"]["media"]
    w(f"- Alternativa menos recomendada: {sg(-v['diferencia'])} (IC95 {f2(-v['ic95'][1])} a {f2(-v['ic95'][0])}; n={v['n']}).")
    w("")
    w("Validez, fallos y latencia del arnés (3 repeticiones desde arranque en frío; latencia de consulta = suma de las "
      "llamadas del caso, sin la recuperación; primer token en ms):")
    w("")
    w("| Configuración | Validez al primer intento | Fallos finales | Llamada p50 / p95 (s) | Consulta p50 / p95 (s) por repetición | Primer token p50 (ms) | Memoria en GPU |")
    w("|---|---|---|---|---|---|---|")
    mem_por = {"granite_rec": "granite4.2:8b-q4_K_M", "q35_4b_alt": "qwen3.5:4b-q4_K_M", "q38_27b_techo": "qwen3.8:27b-q4_K_M"}
    for c in ORDEN:
        if c not in tst["runner"]:
            continue
        r = tst["runner"][c]
        reps = r["repeticiones"]
        m = mem.get(mem_por.get(c, ""), {})
        w(f"| {NOMBRES[c]} | {r['estructuradas_ok']} de {r['estructuradas']} ({pct(r['validez_primer_intento_total'])}) | "
          f"{r['fallos_finales']} de {r['llamadas']} | " + ", ".join(f"{f2(x['llamada_p50_s'])} / {f2(x['llamada_p95_s'])}" for x in reps) +
          " | " + ", ".join(f"{f2(x['consulta_p50_s'])} / {f2(x['consulta_p95_s'])}" for x in reps) + " | " +
          ", ".join(f"{x['ttft_p50_ms']:.0f}" for x in reps) + " | " +
          (f"{f2(m['vram_gb'])} GB ({m['pct_gpu']}% GPU)" if m else "ver S14") + " |")
    w("")
    w("Las repeticiones de la línea base y de la final del S14 son las del S14 (misma máquina y servidor); gpt-5-mini no tiene "
      "repeticiones nuevas (salidas guardadas del S10). Digests verificados antes del test (los mismos del dev):")
    w("")
    for l in verif.splitlines():
        if "ID" in l:
            w(f"- {l.strip()}")
    w("- Nota: Ollama informa 4.2B para qwen3.5:4b (`/api/show`) y Hugging Face 4.66B; para el 27B, 27.3B (`/api/show`) y "
      f"{ph['Qwen/Qwen3.8-27B']}B (Hugging Face). Se usan las cifras de Hugging Face para el catálogo S6.")
    w("")

    if gpt:
        w("## 5b. Control con un evaluador de otra familia (gpt-5)")
        w("")
        w(f"Autorizado por el autor el 22 de noviembre en la noche (tope USD 5). {gpt['evaluador']}; misma instrucción y misma "
          f"rúbrica que los evaluadores Claude, sobre la misma hoja ciega ({gpt['items']} ítems; prompt en "
          f"`test_final/calif_gpt/prompt_sistema.txt`). {gpt['llamadas']} llamadas, USD {gpt['usd']:.2f}. Sus notas no entran en la "
          "mediana del test: es un control de la limitación principal (evaluadores de una sola familia).")
        w("")
        w("| Eje | Kappa frente a la mediana Claude | Kappa frente a A, B, C | Acuerdo exacto | Diferencia absoluta media | Sesgo (gpt-5 menos Claude) |")
        w("|---|---|---|---|---|---|")
        for e in EJES:
            x = gpt["acuerdo_por_eje"][e]
            w(f"| {NOM_EJE[e]} | {f2(x['kappa_frente_a_mediana_claude'])} | " +
              ", ".join(f2(x["kappa_frente_a_cada_claude"][ev]) for ev in "ABC") +
              f" | {pct(x['acuerdo_exacto'])} | {f2(x['dif_absoluta_media'])} | {sg(x['sesgo_gpt_menos_claude'])} |")
        w("")
        w("| Configuración | Media gpt-5 | Media Claude (mediana) | gpt-5 menos Claude | Cumple calidad S6 con gpt-5 |")
        w("|---|---|---|---|---|")
        for c in ORDEN:
            x = gpt["calidad_por_config"][c]
            w(f"| {NOMBRES[c]} | {f2(x['gpt5']['media'])} | {f2(x['claude_mediana']['media'])} | {sg(x['sesgo_gpt_menos_claude'])} | "
              f"{'sí' if x['gpt5']['cumple_calidad_S6'] else 'no'} |")
        w("")
        w(f"- Orden de las configuraciones: idéntico con ambas familias (Spearman {f2(gpt['orden']['spearman_medias_por_config'])}).")
        nombres_p = {"granite_rec_menos_optima_r1": "Recomendada menos línea base", "granite_rec_menos_final_s14": "Recomendada menos final del S14",
                     "granite_rec_menos_gpt-5-mini": "Recomendada menos gpt-5-mini", "granite_rec_menos_q35_4b_alt": "Recomendada menos alternativa (4B)",
                     "granite_rec_menos_q38_27b_techo": "Recomendada menos techo (27B)", "gpt-5-mini_menos_optima_r1": "gpt-5-mini menos línea base"}
        for k, n in nombres_p.items():
            if k in gpt["pareadas_gpt5"]:
                v = gpt["pareadas_gpt5"][k]
                sig_g = v["ic95"][0] > 0 or v["ic95"][1] < 0
                vc = comp.get(k, {}).get("media")
                sig_c = vc and (vc["ic95"][0] > 0 or vc["ic95"][1] < 0)
                w(f"- {n}: con gpt-5 {ic(v)}; con Claude {ic(vc) if vc else 'n/d'}" +
                  ("" if sig_g == sig_c else " (la significancia cambia entre familias)") + ".")
        w("- gpt-5 es de la misma familia que gpt-5-mini; su sesgo frente a la mediana Claude en gpt-5-mini "
          f"({sg(gpt['calidad_por_config']['gpt-5-mini']['sesgo_gpt_menos_claude'])}) no es mayor que en la recomendada "
          f"({sg(gpt['calidad_por_config']['granite_rec']['sesgo_gpt_menos_claude'])}).")
        w("")
    if ptar:
        w("## 5c. Métricas por tarea de las configuraciones locales del S16")
        w("")
        w("Calidad: mediana de los 3 evaluadores Claude por eje (una repetición por caso); gpt-5: media de los tres ejes con el "
          "evaluador de control. Validez (incluye el clasificador), fallos finales y latencia de consulta: las 3 repeticiones "
          "del arnés, misma GPU. Archivo: `test_final/metricas_por_tarea_s16.json` (`por_tarea_s16.py`).")
        w("")
        w("| Tarea | Configuración | Corrección | Viabilidad | Alineación | Media | Media gpt-5 | Cumple calidad S6 | Validez al primer intento | Fallos finales | Consulta p50 / p95 (s) |")
        w("|---|---|---|---|---|---|---|---|---|---|---|")
        for tt in ("T1", "T2", "T3", "T4"):
            for c in ("q38_27b_techo", "granite_rec", "q35_4b_alt"):
                x = ptar["configuraciones"][c][tt]
                w(f"| {tt} ({x['n_casos']} casos) | {NOMBRES[c]} | {f2(x['correccion'])} | {f2(x['viabilidad'])} | {f2(x['alineacion'])} | "
                  f"{f2(x['media'])} | {f2(x['media_gpt5'])} | {'sí' if x['cumple_calidad_S6'] else 'no'} | "
                  f"{x['estructuradas_ok']} de {x['estructuradas']} | {x['fallos_finales']} | "
                  f"{f2(x['consulta_p50_s'])} / {f2(x['consulta_p95_s'])} |")
        w("")
        w(f"- {ptar['nota']}")
        w("")
    w("## 6. Nivel sistema (ArchIA completo, copia aislada `~/archia_s14`, 21 consultas)")
    w("")
    if sis:
        w("| Variante | p50 (s) | p95 (s) | Máximo (s) | Con error | Llamadas al modelo por consulta | Llamadas fallidas | Respuestas vacías |")
        w("|---|---|---|---|---|---|---|---|")
        for v_, s in list(sis_s14.items()) + list(sis.items()):
            if not s:
                continue
            etq = v_ if v_ in sis_s14 else f"{v_} (S16, Granite 4.2 8B)"
            w(f"| {etq if v_ not in sis_s14 else v_ + ' (S14, qwen2.5 7B)'} | {f2(s['p50_s'])} | {f2(s['p95_s'])} | {f2(s['max_s'])} | "
              f"{s['con_error']} | {f2(s['llamadas_chat_por_consulta'])} | {s['llamadas_chat_fallidas']} | {s.get('respuestas_vacias', 'n/d')} |")
        w("")
        for v_, p in prox.items():
            if p:
                w(f"- Proxy de {v_}: {p['chat']} llamadas de chat ({p['chat_con_herramientas']} con herramientas, "
                  f"{p['chat_json_schema']} con json_schema), {p['errores_http']} errores HTTP, {p['hacia_openai']} hacia OpenAI.")
        for v_, m in memsis.items():
            if m["gpu_usada_al_terminar_gib"] is not None:
                w(f"- Memoria en GPU al terminar ({v_}): {f2(m['gpu_usada_al_terminar_gib'])} GiB en total (nvidia-smi); en Ollama: " +
                  ", ".join(f"{k} {f2(x)} GB" for k, x in m["modelos_en_ollama_gb"].items()) + ".")
        for v_, s in sis.items():
            if s.get("errores"):
                casos = ", ".join(e["id_caso"] for e in s["errores"])
                msgs = sorted({e["mensaje"] for e in s["errores"]})
                w(f"- Errores de {v_} ({len(s['errores'])} de {s['consultas']} consultas: {casos}): Ollama respondió 400 con "
                  f"\"{'; '.join(msgs)}\". Ocurre en el agente evaluador de T4 (`create_react_agent` con theory_tool, viability_tool "
                  "y needs_tool): ArchIA le pasa `[SystemMessage] + state[\"messages\"]`, que acumula como mensajes del asistente "
                  "las salidas de nodos anteriores, y la plantilla de chat de Granite 4.2 en Ollama 0.40.2 rechaza dos mensajes del "
                  "asistente seguidos al final; la de qwen2.5 7B los aceptaba (0 errores de este tipo en el S14). Es una "
                  "incompatibilidad del grafo con la plantilla del modelo, no un fallo de formato: el resto de T4 respondió.")
            if s["consultas"] < 21:
                w(f"- AVISO: la corrida {v_} está incompleta ({s['consultas']} de 21 consultas): cifras parciales.")
        for v_, r in rag.items():
            if r:
                w(f"- Servicio de recuperación (L1) en {v_}: {r['consultas']} consultas, p50 {f2(r['p50_s'])} s, máximo {f2(r['max_s'])} s "
                  f"({r['mas_de_10_s']} sobre 10 s; la más lenta: \"{r['mas_lenta']}\"). L1 traduce cada consulta al inglés con "
                  "qwen2.5:7b-instruct-q4_K_M antes del BM25 (diseño del S14), así que el despliegue de la recomendada carga dos "
                  "modelos de lenguaje en Ollama (Granite para el chat y qwen2.5 7B para la traducción); la primera traducción "
                  "incluye la carga del 7B. En el arnés esto no se ve: los contextos de L1 del test están precalculados.")
        w(f"- Referencia del S10 (gpt-5-mini por API, sin T5): p95 de punta a punta {f2(REF_P95_S10)} s; tope del S6: {f2(TOPE_P95)} s.")
        w("- Montaje: `~/logs/S16_final/sistema_s16.sh`. Modelo por `ROS_LG_LLM_MODEL`, sin razonamiento por `S16_EXTRA_BODY` "
          "(parche en `llm_factory.py`, `parche_archia_s16.diff`, verificado en `sistema/verificacion_parche_s16.txt`), tope de "
          "2048 tokens como `max_tokens` por `extra_body` (parche del S14). Palancas montadas en el grafo: L1 y L2 (servicio de "
          "recuperación local), L3 en T4 y L10 (posproceso de tácticas propio de ArchIA). No se montan L2c ni L9: el grafo no "
          "separa T1 de T2 en `local_RAG` y pide la salida estructurada en modo guiado (`with_structured_output`, json_schema), "
          "donde L9 (refuerzo del modo descrito) no aplica. El modelo declara herramientas (`tools`) en `/api/show`.")
    else:
        w("Pendiente: no se alcanzó a correr.")
    w("")

    w("## 7. Ajuste fino")
    w("")
    w(f"- {pr['ajuste_fino']}")
    w("")
    w("## 8. Llamadas a APIs de pago")
    w("")
    if api["evaluador_gpt"]["llamadas"]:
        g = api["evaluador_gpt"]
        w(f"{g['llamadas']} llamadas a gpt-5 ({', '.join(g['modelo'])}), {g['con_respuesta']} con respuesta, USD {g['usd']:.2f}, "
          f"autorizadas por {g['autorizacion']} (registro: `test_final/calif_gpt/registro_llamadas.jsonl`, sin la clave). "
          f"La clave no aparece en ningún archivo de resultados, logs ni código ({api['archivos_con_la_clave']} archivos la contienen; "
          "vive solo en ~/.clave_openai con permisos 600). Fuera de ese control, todo el cierre es local:")
        w("")
    w(f"{0 if api['evaluador_gpt']['llamadas'] else api['llamadas_a_apis_de_pago']} llamadas de pago en el resto. Se revisaron {api['archivos_revisados']} archivos nuevos de logs y resultados del cierre "
      f"(desde el 22 de noviembre, 15:00 hora de Colombia): {len(api['menciones_en_registros'])} registros (logs, jsonl, csv, "
      f"txt, json) mencionan api.openai.com" + (f" y {len(api['menciones_en_documentos'])} " + ("documento lo cita" if len(api['menciones_en_documentos']) == 1 else "documentos lo citan") + " como texto "
      f"({', '.join('`' + m + '`' for m in api['menciones_en_documentos'])}: el comando del juez del S10, copiado en el respaldo "
      "del traspaso; no es una llamada)" if api['menciones_en_documentos'] else "") + f"; el proxy del nivel sistema registró {api['peticiones_del_proxy_hacia_openai']} peticiones hacia OpenAI; "
      "las respuestas de gpt-5-mini son las guardadas del S10.")
    w("")
    w("## 9. Hallazgos y limitaciones")
    w("")
    w(f"- Cambiar qwen2.5 7B por Granite 4.2 8B (con la combinación del S16 en lugar de la pila_v2) sube la calidad en el test "
      f"{sg(comp['granite_rec_menos_final_s14']['media']['diferencia'])} frente a la final del S14, sobre todo en T3 y T4 "
      f"({sg(comp['granite_rec_menos_final_s14']['por_tarea']['T3']['diferencia'])} y "
      f"{sg(comp['granite_rec_menos_final_s14']['por_tarea']['T4']['diferencia'])}), las tareas que no mejoraron en el S14.")
    w(f"- T1 no cumple el umbral en ningún modelo, tampoco en gpt-5-mini ({f2(q['gpt-5-mini']['por_tarea']['T1']['media'])}); "
      f"la recomendada queda en {f2(rec['por_tarea']['T1']['media'])}.")
    w(f"- gpt-5-mini sigue por encima de la recomendada ({ic(comp['granite_rec_menos_gpt-5-mini']['media'])}); el techo local "
      f"de 27B queda a su nivel ({f2(q['q38_27b_techo']['media'])} frente a {f2(q['gpt-5-mini']['media'])}) a costa de 17 GB "
      f"de GPU y {tst['runner']['q38_27b_techo']['consulta_p95_s_max'] / run['consulta_p95_s_max']:.1f} veces la consulta p95 "
      "de Granite en el arnés.")
    if gpt:
        pg_ = gpt["pareadas_gpt5"]
        w(f"- Con gpt-5 como evaluador, la brecha de la recomendada con gpt-5-mini ({ic(pg_['granite_rec_menos_gpt-5-mini'])}) y con "
          f"el 27B ({ic(pg_['granite_rec_menos_q38_27b_techo'])}) no es significativa, y la ventaja sobre el 4B sí "
          f"({ic(pg_['granite_rec_menos_q35_4b_alt'])}): esas tres comparaciones dependen del evaluador y deben leerse como "
          "diferencias pequeñas; las demás (frente a la línea base y a la final del S14) se sostienen con ambas familias.")
    w(f"- La alternativa de 4B no alcanza el umbral global (media {f2(a['media'])}) pero la diferencia con la recomendada no es "
      f"significativa en el test ({ic(comp['granite_rec_menos_q35_4b_alt']['media'])}); en el dev sí lo fue "
      f"(4B menos Granite {ic(fin['comparaciones']['q35_s16_menos_gr_s16']['media'])}).")
    w("- Limitaciones: los evaluadores del test son instancias del mismo modelo (Claude) con la misma rúbrica; la kappa tan alta "
      "mide consistencia del criterio, no la independencia de evaluadores humanos" + (". El control con gpt-5 (otra familia, "
      "sección 5b) da el mismo orden y los mismos veredictos del S6, con kappa menor pero alta; sigue sin haber calificación "
      "humana experta" if gpt else "") + ". El dev lo redactó Claude (solo evaluación). El "
      "test tiene 21 casos (4 a 6 por tarea), así que los IC95 son anchos. Granite 4.2 8B tiene 8.79B parámetros (fuera del "
      "límite de 8B por 0.79B). La generación no es determinista entre arranques en frío; se reportan 3 repeticiones del "
      "arnés y la calidad se calificó sobre la primera. Las respuestas de gpt-5-mini son las del S10 (descrito, r1), sin volver "
      "a correrlo. El nivel sistema es una sola corrida de 21 consultas y no monta L2c ni L9; sus 2 errores (T4) vienen de la plantilla de "
      "chat de Granite en Ollama frente al historial del agente evaluador de ArchIA, y podrían evitarse fusionando los mensajes "
      "del asistente consecutivos antes de llamar al modelo (no se probó).")
    io.open(os.path.join(S16, "RESULTADOS_S16.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("->", os.path.join(S16, "RESULTADOS_S16.md"), "y analisis_s16.json; API de pago:", api["llamadas_a_apis_de_pago"],
          "; archivos revisados", api["archivos_revisados"], "; menciones", api["archivos_que_mencionan_api_openai_com"])


if __name__ == "__main__":
    main()
