# -*- coding: utf-8 -*-
"""Consolidado del S14 (mejora maxima del mejor modelo local): ablacion de palancas en el dev, test final con 3
evaluadores, nivel sistema, memoria y verificacion de cero llamadas a APIs de pago. Toda cifra sale de un archivo.

Uso: python analisis_s14.py   (escribe resultados/S14_mejora/analisis_s14.json)
"""
import csv
import glob
import io
import json
import os
import re
import statistics as st

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S14_mejora"))
P = os.path.join(R, "palancas")


def leer(p):
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def fila_comparacion(palanca, ruta, decision):
    d = leer(os.path.join(R, ruta))
    if not d:
        return {"palanca": palanca, "evidencia": ruta, "decision": decision, "falta": True}
    pc = d["pareada_cand_menos_base"]
    rb, rc = d["runner"].get(d["base"], {}), d["runner"].get(d["candidata"], {})
    return {"palanca": palanca, "base": d["base"], "candidata": d["candidata"], "tareas": d.get("tareas") or "todas",
            "excluidos": d.get("excluidos") or [], "n": pc["media"]["n"],
            "dif_media": pc["media"]["diferencia"], "ic95_media": pc["media"]["ic95"],
            "dif_ejes": {e: pc[e]["diferencia"] for e in ("correccion", "viabilidad", "alineacion")},
            "por_tarea": {t: v["diferencia"] for t, v in d["pareada_por_tarea"].items()},
            "validez_cand": rc.get("validez_primer_intento"), "consulta_p95_s_base": rb.get("consulta_p95_s"),
            "consulta_p95_s_cand": rc.get("consulta_p95_s"), "decision": decision, "evidencia": ruta}


def sistema(csvp):
    """Resumen de una corrida de sistema_archia.py: latencia de punta a punta, errores y llamadas reales al modelo."""
    if not csvp or not os.path.exists(csvp):
        return None
    f = list(csv.DictReader(io.open(csvp, encoding="utf-8")))
    v = [float(x["latencia_s"]) for x in f if x.get("latencia_s")]
    pct = lambda q: round(float(np.percentile(v, q)), 2) if v else None
    num = lambda c: [float(x[c]) for x in f if x.get(c) not in (None, "")]
    return {"archivo": os.path.relpath(csvp, os.path.expanduser("~")), "consultas": len(f), "p50_s": pct(50),
            "p95_s": pct(95), "max_s": round(max(v), 2) if v else None,
            "con_error": sum(1 for x in f if x.get("error") or x.get("http") not in ("200", "200.0")),
            "llamadas_chat_por_consulta": round(st.mean(num("llamadas_chat")), 2) if num("llamadas_chat") else None,
            "llamadas_chat_fallidas": int(sum(num("llamadas_chat_fallidas"))),
            "respuestas_vacias": sum(1 for x in f if x.get("respuesta_vacia") in ("True", "1"))}


def main():
    dec = leer(os.path.join(P, "decisiones.json"))
    ablacion = [
        fila_comparacion("L1 (recuperación, solo T2)", "palancas/calif_ronda1/comparacion_base_vs_L1.json", "se queda"),
        fila_comparacion("L1 + L2 (contexto en todas las tareas)", "palancas/calif_ronda1/comparacion_base_vs_L1L2.json",
                         "L2 se queda en T1 y T2; se descarta en T3 y T4"),
        fila_comparacion("L3 (prompt por tarea)", "palancas/calif_ronda2/comparacion_vigente_v1_vs_L3.json", "se queda solo en T4"),
        fila_comparacion("L5 (dos pasos en T3 y T4)", "palancas/calif_ronda3/comparacion_vigente_v2_vs_L5.json", "se descarta"),
        fila_comparacion("L4 (un ejemplo del dev por llamada)", "palancas/calif_ronda4/comparacion_vigente_v2_vs_L4.json", "se descarta"),
        fila_comparacion("L2b (referencia en T3 y T4 sin umbral)", "palancas/calif_ronda4/comparacion_vigente_v2_vs_L2b.json", "se descarta"),
        fila_comparacion("L8 (rangos coherentes en T3)", "palancas/calif_ronda4/comparacion_vigente_v2_vs_L8.json", "se descarta"),
        fila_comparacion("L6 (Chain-of-Verification con RAG)", "palancas/calif_ronda5/comparacion_vigente_v2_vs_L6.json", "se descarta"),
        fila_comparacion("L7 (Best-of-N, N=4, selector abierto)", "palancas/calif_ronda6/comparacion_vigente_v2_vs_L7.json", None),
        fila_comparacion("L7a (muestreo de Qwen, una muestra)", "palancas/calif_ronda6/comparacion_vigente_v2_vs_L7a.json", None),
    ]
    for a in ablacion:
        if a.get("decision") is None:
            d = next((x for x in dec["palancas"] if x["palanca"] == a["palanca"].split(" ")[0]), None)
            a["decision"] = d["decision"] if d else "pendiente"
    tf = leer(os.path.join(R, "test_final", "analisis_test_final.json"))
    cfg = leer(os.path.join(R, "config_final.json"))
    sis = {"optima_S14 (sin la pila)": sistema(os.path.expanduser(
        "~/paquete_S10/S14_optima/sistema/qwen2.5-7b-instruct-q4_K_M__sistema-optima_emb_local_r1.csv"))}
    for p in sorted(glob.glob(os.path.join(R, "sistema", "qwen*__sistema-*_r1.csv"))):  # sin las abortadas
        sis[re.search(r"__sistema-(.*)_r1\.csv", p).group(1)] = sistema(p)
    # cero dinero: ninguna peticion a api.openai.com en los logs y registros de esta fase
    revisados, con_openai = 0, []
    for p in glob.glob(os.path.expanduser("~/logs/S14_mejora/*")) + glob.glob(os.path.join(R, "**", "*.jsonl"), recursive=True):
        if os.path.isfile(p):
            revisados += 1
            try:
                if "api.openai.com" in io.open(p, encoding="utf-8", errors="ignore").read():
                    con_openai.append(os.path.relpath(p, os.path.expanduser("~")))
            except OSError:
                pass
    proxy_openai = 0
    for p in glob.glob(os.path.join(R, "sistema", "proxy_*.jsonl")):
        for l in io.open(p, encoding="utf-8"):
            if '"openai"' in l.lower() and "destino" in l:
                d = json.loads(l)
                proxy_openai += str(d.get("destino", "")).lower().startswith("openai")
    out = {"fecha": "2026-11-06", "modelo": "qwen2.5:7b-instruct-q4_K_M (Qwen2.5-7B-Instruct, Apache-2.0)",
           "config_final": cfg, "ablacion_dev": ablacion, "ruido_evaluador_dev": leer(os.path.join(P, "ruido_evaluador_dev.json")),
           "test_final": tf, "sistema": sis,
           "ajuste_fino": "no ejecutado en el S14; ver ft/ESTADO_FT.md (pasa al S16)",
           "api_de_pago": {"archivos_revisados": revisados, "archivos_que_mencionan_api.openai.com": con_openai,
                           "peticiones_del_proxy_hacia_openai": proxy_openai,
                           "llamadas_a_apis_de_pago": 0 if not proxy_openai else "revisar"}}
    json.dump(out, io.open(os.path.join(R, "analisis_s14.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"ablacion": [(a["palanca"], a.get("dif_media"), a.get("ic95_media"), a["decision"]) for a in ablacion],
                      "sistema": sis, "api": out["api_de_pago"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
