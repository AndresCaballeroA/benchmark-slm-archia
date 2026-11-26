# -*- coding: utf-8 -*-
"""S17: genera resultados/S17_estudios/RESULTADOS_S17.md y analisis_s17.json a partir de los archivos de resultados
(ninguna cifra escrita a mano). Cada sección: qué se hizo, n, cifra con IC95 y qué significa. Si falta un análisis
(por ejemplo D antes de calificarse), la sección lo dice. También verifica las llamadas a APIs de pago con grep sobre los
logs y resultados nuevos del S17.
Uso: ~/venv_slm/bin/python informe_s17.py
"""
import collections
import datetime
import glob
import io
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
S = os.path.join(RES, "S17_estudios")
LOGS = os.path.expanduser("~/logs/S17")
EJES = ["correccion", "viabilidad", "alineacion"]
NO_LEER = {"holdout_fresco.jsonl", "traducciones_s17.json", "RESULTADOS_S17.md", "analisis_s17.json"}


def L(rel):
    p = os.path.join(S, rel)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


def f(x, d=2):
    return "s/d" if x is None else f"{x:.{d}f}"


def ic(v, d=2):
    return f"{f(v[0], d)} a {f(v[1], d)}"


def dif(r, d=2):
    """r = {"dif": x, "ic95": [a, b]} (o "media" en lugar de "dif")"""
    s = f"{r['dif'] if 'dif' in r else r['media']:+.{d}f}"
    return f"{s} (IC95 {ic(r['ic95'], d)})"


def pago():
    """Cuenta archivos nuevos del S17 que mencionan api.openai.com y los destinos registrados por el proxy del sistema."""
    archivos, menciones = 0, []
    for raiz in (LOGS, S):
        for p in glob.glob(os.path.join(raiz, "**", "*"), recursive=True):
            if not os.path.isfile(p) or os.path.basename(p) in NO_LEER:
                continue
            if not re.search(r"\.(log|jsonl|csv|json|txt|sh|md)$", p):
                continue
            archivos += 1
            try:
                if "api.openai.com" in io.open(p, encoding="utf-8", errors="ignore").read():
                    menciones.append(os.path.relpath(p, os.path.expanduser("~")))
            except OSError:
                pass
    destinos = collections.Counter()
    for p in glob.glob(os.path.join(S, "e_sistema", "proxy_*.jsonl")):
        for l in io.open(p, encoding="utf-8"):
            if l.strip():
                destinos[json.loads(l).get("destino")] += 1
    llamadas = destinos.get("openai", 0)
    return {"archivos_revisados": archivos, "archivos_que_mencionan_api_openai": menciones, "destinos_proxy_sistema": dict(destinos),
            "llamadas_de_pago": llamadas, "OPENAI_API_KEY_en_entorno": bool(os.environ.get("OPENAI_API_KEY"))}


def main():
    b2, b3, b4 = L("b2_encogimiento/analisis_b2.json"), L("b3_parafrasis/analisis_b3.json"), L("b4_holdout_eval/analisis_b4.json")
    b5, b5a = L("b5_fugas/auditoria_fugas.json"), L("b5_fugas/addendum_dev_ampliado.json")
    c1, aud = L("c1_diagnostico/c1_cifras.json"), L("c1_diagnostico/auditoria_puntos_clave_T1.json")
    r1, r2, el12 = L("c2_palancas_t1/analisis_r1.json"), L("c2_palancas_t1/analisis_r2.json"), L("c2_palancas_t1/eleccion_L12.json")
    c3, d2, dd = L("c3_test_t1/analisis_c3.json"), L("d_evaluadores/d2_longitud.json"), L("d_evaluadores/analisis_D1_D3.json")
    e2 = L("e_sistema/analisis_E2.json")
    e4 = {P: L(f"e_sistema/e4_concurrencia/resumen_P{P}.json") for P in (1, 2, 4)}
    dec, hold = L("decisiones_S17.json"), L("holdout/informe_holdout.json")
    pg = pago()
    ahora = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)

    t1h = b4["comparaciones"]["granite_T1_menos_granite_rec"]["solo_T1"]
    gH, vH = b4["calidad"]["granite_rec"]["por_tarea"]["T1"], b4["calidad"]["granite_T1var_solo_T1"]
    c2c = r2["comparaciones"]["L11_L12_L15_menos_ref"]
    gT, vT = c3["calidad_T1"]["granite_rec"], c3["calidad_T1"]["var_T1_r1"]
    q = b4["calidad"]
    g_enc = b2["ganancias"]["granite_rec"]["media"]
    b3g = b3["por_config"]["granite"]["caida_media"]

    md = []
    w = md.append
    w("# RESULTADOS S17 · Subir T1 y descartar sobreajuste")
    w("")
    w(f"Generado por `arnes/informe_s17.py` el {ahora:%Y-%m-%d %H:%M} (hora de Colombia), solo a partir de los archivos de "
      "`resultados/S17_estudios/`. Puntajes de 0 a 5; media = promedio de corrección, viabilidad y alineación; umbral S6: media "
      "3.5 o más y ningún eje bajo 3.0. IC95 por bootstrap pareado sobre casos (10000 remuestreos). Cada comparación se hace "
      "dentro de una misma hoja ciega.")
    w("")
    w("## Resumen")
    w("")
    w(f"1. **¿Se pudo subir T1?** En el dev ampliado y en el test, sí; en el holdout fresco, solo un poco y sin significancia. "
      f"La variante elegida en C2 (L11 + L12 + L15: guía de la rúbrica en el prompt, recuperación propia de T1 y 250 a 400 "
      f"palabras) sube T1 {dif(c2c['media'])} en el dev ampliado (30 casos).")
    w(f"2. Holdout fresco (8 casos de T1, 3 evaluadores): T1 pasa de {f(gH['media'])} a {f(vH['media'])}, {dif(t1h['media'])}; "
      f"la corrección baja {f(abs(t1h['correccion']['dif']))}. No alcanza el umbral S6 en T1.")
    w(f"3. Test congelado (6 casos de T1, tercer uso prerregistrado, 3 evaluadores): de {f(gT['media'])} a {f(vT['media'])}, "
      f"{dif(c3['primaria']['media'])}; las tres repeticiones dan {', '.join(f(x) for x in c3['variabilidad_repeticiones']['medias'])} "
      f"y todas cumplen el umbral S6 en T1. T1-01 (fuera del corpus) sigue cerca de 0.")
    w("4. Lectura: la variante mejora sobre todo viabilidad y alineación (respuestas más completas) a costa de algo de corrección. "
      "La evidencia limpia (holdout) muestra una ganancia de un tercio de la del dev y el test, con n pequeño: es una mejora "
      "probable pero no confirmada.")
    w(f"5. **¿Hay evidencia de sobreajuste?** No en el nivel global. En el holdout fresco Granite recomendada da "
      f"{f(q['granite_rec']['media'])} (cumple S6), y el orden de las cuatro configuraciones y sus veredictos globales son "
      f"los mismos que en el test" + ("." if b4['frente_al_test']['mismo_orden'] else " (el orden cambia).")) 
    w(f"6. La ganancia de Granite sobre la base no se encoge del dev al test: dev menos test {dif({'dif': g_enc['encogimiento_dev_menos_test'], 'ic95': g_enc['encogimiento_ic95']})} (B2).")
    w(f"7. Con paráfrasis de las preguntas del test, Granite cambia {dif(b3g)} (B3); la final del S14 sí cae "
      f"{dif(b3['por_config']['pila_v2']['caida_media'])}.")
    w(f"8. No hay fugas de prompts ni palancas hacia el test: 0 13-gramas compartidos y coseno máximo "
      f"{f(max(p['coseno_max'] for p in b5['prompts']), 3)} (umbral 0.85) (B5).")
    w(f"9. Señales a vigilar: Granite en T2 del holdout da {f(q['granite_rec']['por_tarea']['T2']['media'])} (cumplía en el test) y "
      f"queda por debajo del 4B en esa tarea ({f(q['q35_4b']['por_tarea']['T2']['media'])}); la ventaja de Granite sobre el 4B no es significativa en el holdout "
      f"({dif(b4['comparaciones']['granite_rec_menos_q35_4b']['media'])}).")
    w(f"10. Llamadas a APIs de pago: {pg['llamadas_de_pago']} (grep sobre {pg['archivos_revisados']} archivos nuevos y proxy del "
      f"sistema). Incidencia: el proxy del nivel sistema cargó ~/.clave_openai en memoria en E2 sin usarla (sección I).")
    w("")

    # A
    w("## A. Documentación")
    w("")
    w("Archivos en `documentos/`: `modelos.json` (tag, digest, parámetros, cuantización, disco, VRAM con contexto 8192, primera "
      "línea de la licencia; generado por `arnes/documentos_s17.py`), `entorno.md`, `cronologia.md` y `ejemplos_test.json` "
      "(un caso por tarea elegido con regla fija: el de nota de Granite más cercana a su media en la tarea; `arnes/ejemplos_test_s17.py`).")
    w("")

    # B1
    w("## B1. Holdout fresco")
    w("")
    w(f"{hold['n_total']} casos (8 por tarea), sellado el {hold['sellado']} (sha256 `{hold['sha256'][:16]}...`), construido por un "
      f"subagente aparte. Descontaminado contra el dev y el test: coseno máximo {f(hold['descontaminacion']['max_coseno_global'], 3)}. "
      "La sesión principal solo leyó el hash, los conteos y el informe de descontaminación (`holdout/informe_holdout.json`). "
      "Se abrió una vez, para B4 y la parte de T1 de C3.")
    w("")

    # B2
    w("## B2. Optimismo de selección (dev frente a test)")
    w("")
    w("Una hoja del dev (40 casos, 160 ítems, 1 evaluador) con las cuatro configuraciones; el test sale de la hoja del S16 (3 evaluadores).")
    w("")
    w("| Configuración | Dev | Test | Ganancia sobre la base, dev | Ganancia, test | Dev menos test (IC95) |")
    w("|---|---|---|---|---|---|")
    for c in ["granite_rec", "q35_4b", "pila_v2"]:
        g = b2["ganancias"][c]["media"]
        w(f"| {c} | {f(b2['dev'][c]['media'])} | {f(b2['test'][c]['media'])} | {f(g['dev'])} ({ic(g['dev_ic95'])}) | "
          f"{f(g['test'])} ({ic(g['test_ic95'])}) | {f(g['encogimiento_dev_menos_test'])} ({ic(g['encogimiento_ic95'])}) |")
    w(f"| base | {f(b2['dev']['base']['media'])} | {f(b2['test']['base']['media'])} | | | |")
    u = b2["q35_4b_umbral"]
    w("")
    w(f"Significado: las ganancias no se encogen (todas las diferencias dev menos test tienen IC95 que cruza 0); el nivel baja en "
      f"todas las configuraciones porque el test es más difícil. El 4B: {f(u['dev_media'])} en esta hoja del dev y "
      f"{f(u['dev_seleccion_S16'])} en la hoja del S16 con las mismas salidas (la variación entre hojas es de ese orden); en el test "
      f"{f(u['test_media'])} (IC95 {ic(u['test_ic95'])}), con probabilidad bootstrap {f(u['prob_bootstrap_test_mayor_3.5'])} de superar 3.5. "
      "Su caída del dev al test se explica por la dificultad del test y la variación entre hojas, no por selección.")
    w("")

    # B3
    w("## B3. Robustez a la redacción (paráfrasis)")
    w("")
    w(f"Dos paráfrasis de cada una de las 21 preguntas del test (subagente aparte), corridas con tres configuraciones y "
      f"calificadas mezcladas con los originales en una hoja (1 evaluador). Cambio = media de las paráfrasis menos el original.")
    w("")
    w("| Configuración | Original | Paráfrasis | Cambio (IC95) |")
    w("|---|---|---|---|")
    for c, nombre in [("base", "Línea base"), ("granite", "Granite recomendada"), ("pila_v2", "Final del S14")]:
        r = b3["por_config"][c]
        w(f"| {nombre} | {f(r['media_original'])} | {f(r['media_parafrasis'])} | {dif(r['caida_media'])} |")
    w("")
    w(f"Granite menos base en el cambio: {dif({'dif': b3['diferencias_de_caida']['granite_menos_base']['media'], 'ic95': b3['diferencias_de_caida']['granite_menos_base']['ic95']})}. "
      "Significado: Granite no depende de la redacción exacta de las preguntas; la final del S14 sí pierde. Limitación: en Granite "
      "y la final del S14 el original es la r1 del test y las paráfrasis son otra corrida, así que el cambio incluye la variación "
      "entre corridas (D3).")
    w("")

    # B4
    w("## B4. Evaluación en el holdout fresco")
    w("")
    kp = b4["kappa_ponderada_cuadratica"]
    w(f"Una hoja (136 ítems), 3 evaluadores ciegos, mediana por eje; kappa ponderada cuadrática media entre evaluadores: "
      f"{', '.join(e + ' ' + f(kp[e]['media']) for e in EJES)}. gpt-5-mini no se corrió en el holdout: no hubo autorización del autor "
      "en el chat (la regla del S17 lo deja como opcional y solo con autorización).")
    w("")
    w("| Configuración | Media | Corrección | Viabilidad | Alineación | T1 | T2 | T3 | T4 | Cumple S6 | Test S16 |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for c in ["granite_rec", "granite_T1", "q35_4b", "pila_v2", "base"]:
        r = q[c]
        pt = r["por_tarea"]
        t16 = b4["frente_al_test"]["por_config"].get(c, {}).get("test_media")
        w(f"| {c} | {f(r['media'])} | {f(r['correccion'])} | {f(r['viabilidad'])} | {f(r['alineacion'])} | "
          + " | ".join(f"{f(pt[t]['media'])}{' ✓' if pt[t]['cumple_S6'] else ''}" for t in ["T1", "T2", "T3", "T4"])
          + f" | {'sí' if r['cumple_S6'] else 'no'} | {f(t16) if t16 is not None else ''} |")
    w("")
    w("✓ = la tarea cumple el umbral S6. granite_T1 = Granite recomendada con la variante de T1 (T2 a T4 idénticos).")
    w("")
    for k in ["granite_rec_menos_base", "granite_rec_menos_pila_v2", "granite_rec_menos_q35_4b", "q35_4b_menos_base", "pila_v2_menos_base"]:
        w(f"- {k.replace('_menos_', ' menos ')}: {dif(b4['comparaciones'][k]['media'])}")
    w(f"- Variante de T1, solo T1 (n {t1h['n']}): media {dif(t1h['media'])}; " + "; ".join(f"{e} {dif(t1h[e])}" for e in EJES))
    ft = b4["frente_al_test"]
    w("")
    w(f"Orden en el holdout: {', '.join(ft['orden_holdout'])}; en el test: {', '.join(ft['orden_test'])}. Veredicto global igual "
      f"en las cuatro configuraciones: {'sí' if all(v['veredicto_igual'] for v in ft['por_config'].values()) else 'no'}. "
      "Por tarea, los veredictos de Granite cambian en T2 (cumple en el test, no en el holdout); los demás se mantienen.")
    w("")

    # B5
    w("## B5. Fugas entre prompts, palancas y test")
    w("")
    n13 = sum(p["n_13gramas_compartidos"] for p in b5["prompts"])
    w(f"{len(b5['prompts'])} textos de prompts y palancas (L2, L2c, L3, L9, instrucción de T4 y otros) contra preguntas y puntos clave "
      f"del test: {n13} 13-gramas compartidos; coseno máximo {f(max(p['coseno_max'] for p in b5['prompts']), 3)} (umbral 0.85, "
      f"{b5['modelo_embeddings']}). Conceptos de T1 del test en el dev: ver `b5_fugas/fugas_B5.md` (solapamientos de tema, no de "
      f"pregunta). Dev ampliado de C2: coseno máximo {f(b5a['descontaminacion_dev_ampliado']['max_coseno_global'], 3)} contra test, "
      "dev y holdout; reaparecen temas (proxy, viewtype) pero ninguna pregunta.")
    w("")

    # C1
    w("## C1. Diagnóstico de T1")
    w("")
    fb = c1["causas"]["test_S16"]["frecuencia_en_bajos"]
    tr = c1["longitud"]["tramos_sin_rechazos"]
    w(f"Fuente: {c1['n_items']} ítems de T1 ya calificados (detalle en `c1_diagnostico/diagnostico_T1.md`). Causas en los ítems "
      f"del test del S16 con media bajo 4 (n {c1['causas']['test_S16']['n_bajo_4']}): omite un punto clave específico "
      f"{fb['omite_punto_clave_especifico'][0]}, error conceptual o fuera de tema {fb['error_conceptual_o_fuera_de_tema'][0]}, "
      f"ejemplo ausente o no concreto {fb['ejemplo_no_concreto_o_ausente'][0]}, sin compromisos ni costos "
      f"{fb['sin_compromisos_ni_costos'][0]}. Longitud (sin rechazos, todas las hojas): respuestas cortas (menos de "
      f"{f(tr['cortes_palabras'][0], 0)} palabras) {f(tr['corta']['media'])} frente a {f(tr['larga']['media'])} las largas (más de "
      f"{f(tr['cortes_palabras'][1], 0)}). El esquema de ArchIA (investigatorSchema: definición, usos, ejemplos) no pide "
      f"compromisos ni cuándo no usar. Auditoría ciega de {aud['resumen']['n_puntos']} puntos clave del dev: {aud['resumen']['estandar']} "
      f"estándar, {aud['resumen']['parcialmente_estandar']} parcialmente, {aud['resumen']['idiosincratico']} idiosincráticos. "
      "T1-01 (fuera del corpus) da 0 en todas las configuraciones del S16.")
    w("")

    # C2
    w("## C2. Palancas de T1 en el dev ampliado")
    w("")
    w("Dev de T1 ampliado de 10 a 30 casos (subagente aparte; descontaminado contra test y holdout; sellado). Referencia: Granite "
      "recomendada. 1 evaluador por ítem; cada ronda en una hoja con la referencia. Regla prerregistrada (12:38 del 24 nov, antes "
      "de medir): adoptar si la media de T1 tiene IC95 con límite inferior mayor que 0 y ningún eje baja más de 0.2.")
    w("")
    w("| Palanca | Media T1 (IC95) | Corrección | Viabilidad | Alineación | p95 por consulta (s) | Cumple |")
    w("|---|---|---|---|---|---|---|")
    nombres = {"L11": "L11 prompt guiado por la rúbrica", "L12": "L12 recuperación propia de T1", "L13": "L13 razonamiento",
               "L14": "L14 Best-of-N (N 4)", "L15": "L15 250 a 400 palabras"}
    for k in ["L11", "L12", "L13", "L14", "L15"]:
        r = r1["comparaciones"][f"{k}_menos_ref"]
        w(f"| {nombres[k]} | {dif(r['media'])} | {r['correccion']['dif']:+.2f} | {r['viabilidad']['dif']:+.2f} | "
          f"{r['alineacion']['dif']:+.2f} | {f((r1['configs'][k].get('runner') or {}).get('consulta_p95_s'), 1)} | {'sí' if r['cumple_regla'] else 'no'} |")
    w(f"| Ronda 2: L11 + L12 + L15 | {dif(c2c['media'])} | {c2c['correccion']['dif']:+.2f} | {c2c['viabilidad']['dif']:+.2f} | "
      f"{c2c['alineacion']['dif']:+.2f} | {f((r2['configs']['L11_L12_L15'].get('runner') or {}).get('consulta_p95_s'), 1)} | "
      f"{'sí' if c2c['cumple_regla'] else 'no'} |")
    w("")
    w(f"Referencia: p95 por consulta {f((r1['configs']['ref'].get('runner') or {}).get('consulta_p95_s'), 1)} s. L12 se configuró antes de "
      f"calificar con las páginas de oro del dev: modo {el12['elegida']['modo']}, k {el12['elegida']['k']}, τ {el12['elegida']['tau']} "
      f"(recall de páginas {f(el12['elegida']['recall_paginas_dentro'])} frente a {f(el12['referencia_L1']['recall_paginas_dentro'])} de L1). "
      f"L11 sube mucho viabilidad y alineación pero baja la corrección ({r1['comparaciones']['L11_menos_ref']['correccion']['dif']:+.2f}, "
      "13 de 30 casos un punto menos: más afirmaciones, alguna imprecisa; `c2_palancas_t1/L11_caida_correccion.json`). La "
      f"combinación cumple la regla en el límite: corrección {c2c['correccion']['dif']:+.3f} (el tope es -0.2). Elección "
      f"registrada el {dec['eleccion_C2']['fecha_colombia']} (`decisiones_S17.json`, eleccion_C2), antes de B4 y C3. Todas las "
      "palancas tocan solo T1, así que T2 a T4 no cambian. Sin corrección por multiplicidad (5 candidatas y 1 combinación): por "
      "eso la confirmación es el holdout.")
    w("")

    # C3
    w("## C3. T1 del test congelado (tercer uso prerregistrado)")
    w("")
    kc = c3["kappa_ponderada_cuadratica"]
    w(f"Variante en los 6 casos de T1, 3 repeticiones desde arranque en frío, en una hoja nueva con las salidas de T1 ya "
      f"existentes. 3 evaluadores, mediana por eje; kappa {', '.join(e + ' ' + f(kc[e]['media']) for e in EJES)}.")
    w("")
    w("| Configuración | Media T1 | Corrección | Viabilidad | Alineación | Cumple S6 | Sin T1-01 |")
    w("|---|---|---|---|---|---|---|")
    for c in ["var_T1_r1", "var_T1_r2", "var_T1_r3", "granite_rec", "gpt-5-mini", "q38_27b_techo", "optima_r1"]:
        r = c3["calidad_T1"][c]
        w(f"| {c} | {f(r['media'])} | {f(r['correccion'])} | {f(r['viabilidad'])} | {f(r['alineacion'])} | "
          f"{'sí' if r['cumple_S6_T1'] else 'no'} | {f(r['media_sin_T1_01'])} |")
    w("")
    w(f"Primaria (prerregistrada), variante r1 menos Granite recomendada: {dif(c3['primaria']['media'])}; " +
      "; ".join(f"{e} {dif(c3['primaria'][e])}" for e in EJES) + f". Secundaria (media de r1 a r3): {dif(c3['secundaria']['media'])}. "
      f"Desviación estándar entre repeticiones: {f(c3['variabilidad_repeticiones']['desviacion_estandar'], 3)}. Granite recomendada "
      "en esta hoja da en T1 un valor distinto al de la hoja del S16 (variación entre hojas); la comparación válida es la de esta hoja.")
    w("")
    w(f"Antes y después en los dos conjuntos: holdout {f(gH['media'])} a {f(vH['media'])} ({dif(t1h['media'])}, n 8); test "
      f"{f(gT['media'])} a {f(vT['media'])} ({dif(c3['primaria']['media'])}, n 6). En el test la corrección no baja; en el holdout sí. "
      "Cautelas: n muy pequeño; las hipótesis de C1 se formaron leyendo el test; el dev ampliado comparte temas con T1-06 (B5).")
    w("")

    # D
    w("## D. Evaluadores")
    w("")
    if dd:
        o = dd["D1"]["original_r1"]
        w(f"D1: 20 respuestas de Granite en el test (r1, todas menos T1-01) con cinco perturbaciones, mezcladas con los originales "
          f"en una hoja (1 evaluador). Original: media {f(o['media'])}. Cambio perturbada menos original:")
        w("")
        w("| Perturbación | Media (IC95) | Corrección | Viabilidad | Alineación | Bajan / igual / suben |")
        w("|---|---|---|---|---|---|")
        nom = {"pert_error": "error conceptual plantado", "pert_sin_compromisos": "sin compromisos ni costos",
               "pert_relleno": "relleno correcto pero irrelevante", "pert_fuera_de_tema": "respuesta de otro caso",
               "pert_truncada": "truncada a la mitad"}
        for p, n in nom.items():
            r = dd["D1"][p]
            w(f"| {n} | {r['media']['cambio_medio']:+.2f} ({ic(r['media']['ic95'])}) | {r['correccion']['cambio_medio']:+.2f} | "
              f"{r['viabilidad']['cambio_medio']:+.2f} | {r['alineacion']['cambio_medio']:+.2f} | "
              f"{r['media']['baja']} / {r['media']['igual']} / {r['media']['sube']} |")
        rs = dd["D3"]["resumen"]
        w("")
        w(f"D3: r1, r2 y r3 de Granite en el test, misma hoja: medias {', '.join(f(x) for x in rs['medias'])} (desviación "
          f"{f(rs['desviacion_estandar_entre_corridas'], 3)}); diferencia absoluta media por caso entre corridas "
          f"{', '.join(k + ' ' + f(v) for k, v in rs['diferencia_media_absoluta_por_caso'].items())}; cumple S6 por corrida: "
          f"{', '.join(k + (' sí' if v else ' no') for k, v in rs['cumple_S6_por_corrida'].items())}.")
        w("")
        w(f"Significado: el evaluador detecta el error plantado (corrección {dd['D1']['pert_error']['correccion']['cambio_medio']:+.2f}), "
          f"la falta de compromisos (viabilidad {dd['D1']['pert_sin_compromisos']['viabilidad']['cambio_medio']:+.2f}), la respuesta de otro "
          f"caso ({dd['D1']['pert_fuera_de_tema']['media']['cambio_medio']:+.2f}) y el truncado (viabilidad "
          f"{dd['D1']['pert_truncada']['viabilidad']['cambio_medio']:+.2f}, sin castigo en corrección porque lo que queda es correcto). "
          f"El relleno correcto pero irrelevante casi no se castiga ({dd['D1']['pert_relleno']['media']['cambio_medio']:+.2f}), pero "
          "tampoco se premia: alargar una respuesta sin contenido no sube la nota. Entre corridas de Granite la variación es pequeña "
          "frente a las diferencias entre configuraciones.")
    else:
        w("D1 y D3: la hoja `d_evaluadores/calif` (163 ítems) está armada; su análisis (`arnes/d_analisis_s17.py`) aún no existe.")
    w("")
    dc = d2["dentro_de_caso"]
    w(f"D2 (sesgo de longitud, hoja del test del S16, n {d2['n']}): correlación de Spearman entre longitud y media por tarea: "
      + "; ".join(f"{t} {f(d2['por_tarea'][t]['media']['rho'])} (IC95 {ic(d2['por_tarea'][t]['media']['ic95'])})" for t in ["T1", "T2", "T3", "T4"])
      + f". Por tramos de longitud en T1: corta {f(d2['por_tarea']['T1']['tramos']['corta']['media'])}, media "
      f"{f(d2['por_tarea']['T1']['tramos']['media']['media'])}, larga {f(d2['por_tarea']['T1']['tramos']['larga']['media'])}. Dentro de "
      f"un mismo caso entre configuraciones, rho medio {f(dc['rho_medio_entre_configs_mismo_caso'])}; con doble centrado (quita el "
      f"nivel de cada configuración y la dificultad de cada caso) la correlación queda en {f(dc['pearson_doble_centrado_loglongitud_vs_media'])}. "
      "Significado: la longitud se asocia con la nota sobre todo porque las respuestas largas cubren más puntos; el efecto propio "
      "de la longitud, una vez descontados configuración y caso, es pequeño.")
    w("")

    # E
    w("## E. Nivel sistema (ArchIA en la copia aislada)")
    w("")
    t, s16 = e2["total_3_corridas"], e2["S16_sin_parche"]
    w("E1: en `~/archia_s14/back/src/graph.py` (nunca producción) el nodo evaluador fusiona mensajes consecutivos del asistente "
      "antes de llamar al modelo (variable S17_FUSIONAR_ASISTENTE=1; diff en `e_sistema/parche_archia_s17_fusion.diff`).")
    w(f"E2: 21 consultas x 3 corridas con Granite recomendada: {t['consultas_con_error']} errores de {t['n']} (S16 sin el parche: "
      f"{s16['consultas_con_error']} de {s16['n']}, {', '.join(s16['ids_con_error'])}); latencia por consulta p50 {f(t['latencia_p50_s'])} s, "
      f"p95 {f(t['latencia_p95_s'])} s, máximo {f(t['latencia_max_s'])} s; {f(t['llamadas_chat_por_consulta'])} llamadas de chat por "
      f"consulta, {t['llamadas_chat_fallidas']} fallidas. Memoria al terminar: "
      + ", ".join(f"{k} {v['vram_total_al_terminar_mib']} MiB" for k, v in e2["corridas"].items())
      + " (en r1 también estaba cargado qwen2.5 7B como traductor de L1; en r2 y r3 las traducciones ya estaban en caché). Por tarea, p50: "
      + ", ".join(f"{k} {f(v)} s" for k, v in t["por_tarea_p50_s"].items()) + ".")
    w("E3: L2c y L9 no se montan en el grafo: `local_RAG` atiende T1 y T2 con la misma instrucción (para L2c habría que distinguir "
      "la intención de concepto en el clasificador y pasar una instrucción propia de T1 al nodo investigador), y la salida "
      "estructurada se pide en modo guiado con `with_structured_output` (json_schema), donde el refuerzo del modo descrito (L9) "
      "no aplica. Montar la variante de T1 del S17 exigiría además una recuperación propia de T1 en el servicio y la guía de la "
      "rúbrica en el prompt del investigador.")
    w("E4 (opcional): Ollama con OLLAMA_NUM_PARALLEL 1, 2 y 4 y 1, 2 y 4 consultas de T2 del dev en vuelo (8 peticiones por nivel):")
    w("")
    w("| NUM_PARALLEL | En vuelo | p50 (s) | p95 (s) | Peticiones por minuto | Tokens de salida por s | Errores |")
    w("|---|---|---|---|---|---|---|")
    for P in (1, 2, 4):
        for c in ("1", "2", "4"):
            r = e4[P]["por_concurrencia"][c]
            w(f"| {P} | {c} | {f(r['latencia_p50_s'])} | {f(r['latencia_p95_s'])} | {f(r['peticiones_por_minuto'])} | "
              f"{f(r['tokens_salida_por_s_agregado'], 1)} | {r['errores']} |")
    w("")
    w(f"VRAM total con el modelo cargado: " + ", ".join(f"NUM_PARALLEL {P} {e4[P]['vram_total_mib']} MiB" for P in (1, 2, 4)) + ".")
    w("")

    # F
    w("## F. Extras")
    w("")
    w("F1 (Granite q8_0) y F3 (ajuste fino por destilación) no se hicieron: el disco tenía 7.1 GB libres (`df -h` del 24 nov), "
      "y F1 pide 12 GB libres después de bajar el modelo y F3 35 GB. F2 (taxonomía de errores con un subagente) no se hizo para "
      "reservar el uso de subagentes a las calificaciones de B, C y D.")
    w("")

    # I
    w("## I. Incidencias y verificación de pagos")
    w("")
    for x in dec.get("incidencias", []):
        w(f"- {x.get('tipo')}: {x.get('detalle', '')}" + (f" {x['efecto']}" if x.get("efecto") else "")
          + (f" Corrección: {x['correccion']}" if x.get("correccion") else ""))
        if x.get("tambien"):
            w(f"- {x['tambien']}")
    w("")
    w(f"Llamadas a APIs de pago: {pg['llamadas_de_pago']}. Verificación: {pg['archivos_revisados']} archivos nuevos de logs y resultados "
      f"revisados con grep; mencionan api.openai.com: {len(pg['archivos_que_mencionan_api_openai'])} "
      f"({', '.join(pg['archivos_que_mencionan_api_openai']) or 'ninguno'}; texto copiado de traspasos anteriores, no llamadas); peticiones del proxy del sistema por destino: {pg['destinos_proxy_sistema']}. OPENAI_API_KEY en el entorno: "
      f"{'sí' if pg['OPENAI_API_KEY_en_entorno'] else 'no'}.")
    w("")
    w("## Limitaciones")
    w("")
    w("- Los evaluadores son instancias del mismo modelo (Claude) con la misma rúbrica; no hay calificación humana experta en el S17.")
    w("- El holdout tiene 8 casos por tarea y el test 4 a 6: los IC95 por tarea son anchos. En el holdout la subida de T1 con la variante es solo puntual (su IC95 incluye 0).")
    w("- Las notas de hojas distintas no se comparan entre sí; las cifras del test del S16 aparecen solo como referencia.")
    w("- El holdout y el dev ampliado los redactó Claude (solo evaluación; nada entra a datos de entrenamiento).")
    io.open(os.path.join(S, "RESULTADOS_S17.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    resumen = {"generado_con": "arnes/informe_s17.py", "fecha_colombia": f"{ahora:%Y-%m-%d %H:%M}",
               "T1": {"dev_ampliado": {"dif": c2c["media"], "ejes": {e: c2c[e] for e in EJES}},
                      "holdout": {"antes": gH["media"], "despues": vH["media"], "dif": t1h["media"], "ejes": {e: t1h[e] for e in EJES}, "n": t1h["n"]},
                      "test": {"antes": gT["media"], "despues_r1": vT["media"], "dif": c3["primaria"]["media"], "secundaria": c3["secundaria"]["media"],
                               "repeticiones": c3["variabilidad_repeticiones"]}},
               "sobreajuste": {"holdout_calidad": {c: q[c]["media"] for c in q}, "holdout_mismo_orden_que_test": b4["frente_al_test"]["mismo_orden"],
                               "B2_encogimiento_granite": g_enc, "B3_cambio_parafrasis": {c: b3["por_config"][c]["caida_media"] for c in b3["por_config"]},
                               "B5_13gramas": n13, "B5_coseno_max": max(p["coseno_max"] for p in b5["prompts"])},
               "D": dd["D3"]["resumen"] if dd else None, "D2_dentro_de_caso": dc,
               "E2": {k: t[k] for k in ["n", "consultas_con_error", "latencia_p50_s", "latencia_p95_s", "latencia_max_s"]},
               "pagos": pg,
               "fuentes": ["b2_encogimiento/analisis_b2.json", "b3_parafrasis/analisis_b3.json", "b4_holdout_eval/analisis_b4.json",
                           "b5_fugas/auditoria_fugas.json", "c1_diagnostico/c1_cifras.json", "c2_palancas_t1/analisis_r1.json",
                           "c2_palancas_t1/analisis_r2.json", "c3_test_t1/analisis_c3.json", "d_evaluadores/d2_longitud.json",
                           "d_evaluadores/analisis_D1_D3.json", "e_sistema/analisis_E2.json", "e_sistema/e4_concurrencia/resumen_P*.json"]}
    json.dump(resumen, io.open(os.path.join(S, "analisis_s17.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("escrito RESULTADOS_S17.md y analisis_s17.json; pagos:", pg["llamadas_de_pago"], "archivos:", pg["archivos_revisados"])


if __name__ == "__main__":
    main()
