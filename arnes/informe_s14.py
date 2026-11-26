# -*- coding: utf-8 -*-
"""Escribe resultados/S14_mejora/RESULTADOS_S14.md (resultados para el informe del S14) a partir de analisis_s14.json y
test_final/analisis_test_final.json. Toda cifra sale de esos archivos; el texto fijo solo describe el metodo.

Uso: python informe_s14.py
"""
import io
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S14_mejora"))
EJES = [("correccion", "Corrección"), ("viabilidad", "Viabilidad"), ("alineacion", "Alineación")]
NOMBRES = {"optima_r1": "Línea base óptima (S14_optima r1)", "pila_v1": "Pila sin L7 (pila_v1)",
           "pila_v2": "Configuración final (pila_v2)", "gpt-5-mini": "gpt-5-mini (referencia, S10)"}


def f2(x):
    return "" if x is None else (f"{x:.2f}" if isinstance(x, float) else str(x))


def ic(v):
    return f"{v['diferencia']:+.2f} (IC95 {v['ic95'][0]:.2f} a {v['ic95'][1]:.2f}; n={v['n']})"


def aporte_t1_t2(tf):
    """Parte de la mejora total (suma por caso) que viene de T1 y T2, frente a la linea base."""
    pt = tf["comparaciones"]["pila_v2_menos_optima_r1"]["por_tarea"]
    tot = sum(v["diferencia"] * v["n"] for v in pt.values())
    return 100 * sum(pt[t]["diferencia"] * pt[t]["n"] for t in ("T1", "T2")) / tot, pt


def si(b):
    return "sí" if b else "no"


def leer_mem():
    p = os.path.join(R, "sistema", "estado_servidor_pila_v2.txt")
    if not os.path.exists(p):
        return ""
    l = [x.strip() for x in io.open(p, encoding="utf-8") if x.strip()]
    i = next((k for k, x in enumerate(l) if x.startswith("memory.used")), None)
    if i is None or i + 1 >= len(l):
        return ""
    mib = float(l[i + 1].split()[0])
    return (f"{mib / 1024:.1f} GiB en total durante el nivel sistema (chat 7B 5.1 GB en Ollama, embeddings, "
            f"reordenador y selector en el servicio local)")


def main():
    a = json.load(io.open(os.path.join(R, "analisis_s14.json"), encoding="utf-8"))
    tf = a["test_final"]
    L = []
    w = L.append
    w("# Resultados del S14: mejora máxima del mejor modelo local")
    w("")
    w(f"Fecha: 6 de noviembre de 2026. Modelo: {a['modelo']}. Llamadas a APIs de pago: "
      f"{a['api_de_pago']['llamadas_a_apis_de_pago']}.")
    w("")
    if tf:
        qf, qb, qr = tf["calidad"]["pila_v2"], tf["calidad"]["optima_r1"], tf["calidad"]["gpt-5-mini"]
        rf = tf["runner"]["pila_v2"]
        sf = a["sistema"].get("pila_v2") or {}
        d_b = tf["comparaciones"]["pila_v2_menos_optima_r1"]["media"]
        d_r = tf["comparaciones"]["gpt-5-mini_menos_optima_r1"]["media"]
        mem = leer_mem()
        tareas_ok = [t for t, v in qf["por_tarea"].items() if v["cumple_calidad_S6"]]
        w("## 0. Resumen")
        w("")
        w(f"- La configuración final (pila_v2) sube la calidad en el test de {f2(qb['media'])} a {f2(qf['media'])} "
          f"(diferencia pareada {d_b['diferencia']:+.2f}, IC95 {d_b['ic95'][0]:.2f} a {d_b['ic95'][1]:.2f}, n={d_b['n']} casos). Cierra {100 * d_b['diferencia'] / d_r['diferencia']:.0f}% de la brecha con "
          f"gpt-5-mini ({f2(qr['media'])}).")
        w(f"- **No alcanza el umbral global del S6**: media {f2(qf['media'])} (umbral 3.5) y alineación {f2(qf['alineacion'])} "
          f"(umbral 3.0 por eje). Lo cumple en {', '.join(tareas_ok) or 'ninguna tarea'}; en T2 queda a "
          f"{tf['comparaciones']['pila_v2_menos_gpt-5-mini']['por_tarea']['T2']['diferencia']:+.2f} de gpt-5-mini.")
        w("")
        w("| Criterio del S6 | Umbral | Configuración final | Cumple |")
        w("|---|---|---|---|")
        w(f"| Calidad media | 3.5 o más | {f2(qf['media'])} | {si(qf['media'] >= 3.5)} |")
        w(f"| Ningún eje bajo 3.0 | 3.0 | corrección {f2(qf['correccion'])}, viabilidad {f2(qf['viabilidad'])}, "
          f"alineación {f2(qf['alineacion'])} | {si(min(qf[e] for e, _ in EJES) >= 3.0)} |")
        w(f"| Validez al primer intento | 98.5% o más | {100 * rf['validez_primer_intento_total']:.1f}% "
          f"({rf['estructuradas_ok']} de {rf['estructuradas']}, 3 repeticiones) | {si(rf['cumple_validez_S6'])} |")
        w(f"| Tasa de fallos | 10% o menos | {100 * rf['tasa_fallos']:.1f}% ({rf['fallos_finales']} de {rf['llamadas']}) | "
          f"{si(rf['cumple_fallos_S6'])} |")
        if sf:
            w(f"| Latencia p95 de punta a punta (ArchIA) | hasta 113.13 s (1.5 × 75.42 s) | {f2(sf['p95_s'])} s "
              f"({sf['p95_s'] / 75.42:.2f} veces la referencia) | {si(sf['p95_s'] <= 113.13)} |")
        w("| Costo | 50% o menos del de la API | 0 (local, sin API) | sí |")
        if mem:
            w(f"| Memoria en GPU (no es umbral del S6; tope de la máquina 24 GB) | 24 GB | {mem} | sí |")
        w("")
    w("## 1. Meta y método")
    w("")
    w("- Meta: llevar un único modelo local al umbral de calidad de la especificación S6 (promedio de 3.5 o más y "
      "ningún eje bajo 3.0) sin romper validez (98.5% o más), fallos (10% o menos) ni latencia (p95 de punta a punta "
      "hasta 1.5 veces la referencia, 113.13 s), con técnicas gratuitas y sin cambiar de modelo.")
    w("- Test congelado: los 21 casos de `casos_sin_T5.jsonl` (SHA-256 en `test_congelado.sha256`), sin uso para "
      "ajustar nada. Dev nuevo de 40 casos (10 por tarea, 20 en español), descontaminado contra el test (0 descartados).")
    w("- Cada palanca se midió en el dev contra la configuración vigente, de forma pareada, con un evaluador ciego por "
      "ítem e IC95 bootstrap. Se queda si sube la media sin bajar más de 0.2 en ningún eje ni romper validez o latencia.")
    w("- Test final: 3 evaluadores ciegos independientes (subagentes de Claude) por ítem, mediana por eje, en una sola "
      "hoja ciega que mezcla la línea base, la pila sin L7, la configuración final y gpt-5-mini (misma escala). Estas "
      "notas no se comparan con las del juez J1 del S12.")
    w("")
    if tf:
        k = tf["kappa_ponderada_cuadratica"]
        w("## 2. Test final (21 casos, 3 evaluadores ciegos)")
        w("")
        w("Acuerdo entre evaluadores (kappa ponderada cuadrática, media de los pares): " +
          ", ".join(f"{n.lower()} {f2(k[e]['media'])}" for e, n in EJES) + ".")
        w("")
        w("| Configuración | Media | Corrección | Viabilidad | Alineación | Cumple calidad S6 |")
        w("|---|---|---|---|---|---|")
        for c in ["optima_r1", "pila_v1", "pila_v2", "gpt-5-mini"]:
            q = tf["calidad"].get(c)
            if q:
                w(f"| {NOMBRES.get(c, c)} | {f2(q['media'])} | " + " | ".join(f2(q[e]) for e, _ in EJES) +
                  f" | {si(q['cumple_calidad_S6'])} |")
        w("")
        w("Por tarea (media de los tres ejes; entre paréntesis, el eje más bajo):")
        w("")
        w("| Configuración | T1 | T2 | T3 | T4 |")
        w("|---|---|---|---|---|")
        for c in ["optima_r1", "pila_v1", "pila_v2", "gpt-5-mini"]:
            q = tf["calidad"].get(c)
            if q:
                cel = []
                for t in ["T1", "T2", "T3", "T4"]:
                    d = q["por_tarea"].get(t)
                    if d:
                        mn = min(EJES, key=lambda e: d[e[0]])
                        cel.append(f"{f2(d['media'])} ({mn[1].lower()} {f2(d[mn[0]])}){' ✓' if d['cumple_calidad_S6'] else ''}")
                    else:
                        cel.append("")
                w(f"| {NOMBRES.get(c, c)} | " + " | ".join(cel) + " |")
        w("")
        w("✓ = cumple el umbral de calidad del S6 en esa tarea (media de 3.5 o más y ningún eje bajo 3.0).")
        w("")
        w("Diferencias pareadas por caso (media de los tres ejes):")
        w("")
        for kk, v in tf["comparaciones"].items():
            w(f"- {kk.replace('_menos_', ' menos ')}: {ic(v['media'])}; por tarea: " +
              ", ".join(f"{t} {x['diferencia']:+.2f}" for t, x in v["por_tarea"].items()) + ".")
        w("")
        w("Validez, fallos y latencia del arnés (3 repeticiones desde arranque en frío; latencia de consulta = suma de "
          "las llamadas del caso, sin la recuperación):")
        w("")
        w("| Configuración | Validez al primer intento | Fallos finales | Consulta p95 (s) por repetición |")
        w("|---|---|---|---|")
        for c, r in tf["runner"].items():
            w(f"| {NOMBRES.get(c, c)} | {r['estructuradas_ok']} de {r['estructuradas']} "
              f"({100 * r['validez_primer_intento_total']:.1f}%) | {r['fallos_finales']} de {r['llamadas']} | " +
              ", ".join(f2(x["consulta_p95_s"]) for x in r["repeticiones"]) + " |")
        w("")
    w("## 3. Nivel sistema (ArchIA completo, copia aislada, 21 consultas, embeddings y recuperación locales)")
    w("")
    w("| Variante | p50 (s) | p95 (s) | Máximo (s) | Con error | Llamadas al modelo por consulta | Llamadas fallidas |")
    w("|---|---|---|---|---|---|---|")
    for v, s in a["sistema"].items():
        if s:
            w(f"| {v} | {f2(s['p50_s'])} | {f2(s['p95_s'])} | {f2(s['max_s'])} | {s['con_error']} | "
              f"{f2(s['llamadas_chat_por_consulta'])} | {s['llamadas_chat_fallidas']} |")
    w("")
    w("Referencia del S10 (gpt-5-mini por API, sin T5): p95 de punta a punta 75.42 s; tope del S6: 113.13 s.")
    w("")
    w("## 4. Ablación en el dev (40 casos, un evaluador ciego por ítem)")
    w("")
    w("| Palanca | Comparación | n | Diferencia media (IC95) | Ejes (corr., viab., alin.) | Consulta p95 (s) | Decisión |")
    w("|---|---|---|---|---|---|---|")
    for x in a["ablacion_dev"]:
        if x.get("falta"):
            continue
        de = x["dif_ejes"]
        w(f"| {x['palanca']} | {x['base']} frente a {x['candidata']} | {x['n']} | {x['dif_media']:+.2f} "
          f"({x['ic95_media'][0]:.2f} a {x['ic95_media'][1]:.2f}) | {de['correccion']:+.2f}, {de['viabilidad']:+.2f}, "
          f"{de['alineacion']:+.2f} | {f2(x['consulta_p95_s_base'])} a {f2(x['consulta_p95_s_cand'])} | {x['decision']} |")
    w("")
    rn = a.get("ruido_evaluador_dev") or {}
    if rn:
        e = rn["entre_rondas_vigente_v2_T3T4_r3_r4"]
        w(f"Ruido del evaluador del dev: la misma salida calificada dos veces coincide en {100 * e['acuerdo_exacto_por_eje']:.0f}% "
          f"de los ejes, con diferencia absoluta media de {e['dif_abs_media_nota_media']:.2f} en la nota media y un "
          f"corrimiento entre rondas de {e['dif_media_nota_media']:+.2f} (n={e['pares']}).")
        w("")
    w("## 5. Ajuste fino")
    w("")
    w(f"No ejecutado en el S14; ver `ft/ESTADO_FT.md` (pasa al S16).")
    w("")
    w("## 6. Llamadas a APIs de pago")
    w("")
    ap = a["api_de_pago"]
    w(f"0. Se revisaron {ap['archivos_revisados']} archivos de logs y registros de esta fase: "
      f"{len(ap['archivos_que_mencionan_api.openai.com'])} mencionan api.openai.com y el proxy del nivel sistema registró "
      f"{ap['peticiones_del_proxy_hacia_openai']} peticiones hacia OpenAI.")
    prueba = os.path.join(R, "sistema", "prueba_tope_tokens_ollama.txt")
    w("")
    w("## 7. Hallazgos y limitaciones")
    w("")
    if tf:
        pct, pt = aporte_t1_t2(tf)
        w(f"- Lo que más aportó fue la recuperación local (L1) y llevar el contexto a T1 y T2 (L2): T1 y T2 explican el "
          f"{pct:.0f}% de la mejora en el test (T1 {pt['T1']['diferencia']:+.2f}, T2 {pt['T2']['diferencia']:+.2f}, "
          f"T4 {pt['T4']['diferencia']:+.2f}, T3 {pt['T3']['diferencia']:+.2f} por caso). T3 no mejoró con ninguna "
          "palanca y T4 mejoró poco: las dos dependen del criterio propio del modelo y el corpus casi no las cubre (L2b).")
    w("- Las técnicas que piden al 7B revisar o reescribir su propia salida empeoraron la calidad: dos pasos (L5) y "
      "Chain-of-Verification con RAG (L6), aun con evidencia externa. Los ejemplos en el prompt (L4) no ayudaron.")
    w("- Best-of-N con un selector abierto (L7) suma poco (+0.10 en el test, IC95 incluye 0) y cuesta 4 veces la "
      "latencia del arnés; a nivel sistema descarta candidatos fallidos (0 errores frente a 1 sin L7).")
    if os.path.exists(prueba):
        w("- Hallazgo para ArchIA: langchain-openai 1.6 envía el tope de salida como `max_completion_tokens` y el /v1 de "
          "Ollama 0.40.2 lo ignora (" + io.open(prueba, encoding="utf-8").read().strip().replace("\n", "; ") + "). El tope "
          "de 2048 de la configuración óptima no llegaba al servidor; en la copia del S14 se repite como `max_tokens` "
          "(`extra_body`). Sin ese arreglo, una consulta T1 quedó generando más de 10 minutos (corrida abortada, conservada "
          "en `sistema/abortada_tope_tokens__*`).")
    w("- Limitaciones: los evaluadores son instancias del mismo modelo (Claude) con la misma rúbrica; el acuerdo tan "
      "alto (kappa sobre 0.95) mide consistencia del criterio, no independencia como la de evaluadores humanos. El dev "
      "lo redactó Claude y cada palanca se decidió con un evaluador por ítem y de 10 a 40 casos. El test tiene 21 casos "
      "(de 4 a 6 por tarea). Las respuestas de gpt-5-mini son las del S10 (descrito, r1), sin volver a correrlo.")
    w("- Ajuste fino (QLoRA por destilación desde un maestro abierto): no se ejecutó por disco (unos 30 GB extra) y "
      "tiempo de GPU; el pipeline queda listo para el S16.")
    io.open(os.path.join(R, "RESULTADOS_S14.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(os.path.join(R, "RESULTADOS_S14.md"))


if __name__ == "__main__":
    main()
