# -*- coding: utf-8 -*-
"""Decisiones prerregistradas del S16 (cierre del 22 al 25 de noviembre de 2026), ANTES de correr el test.

Lee la calificación de finalistas en el dev (calif_finalistas/: comparaciones de comparar_s14.py) y aplica las reglas que
fijó el autor el 22 de noviembre:
  - L9 y L10 se quedan si suben la validez al primer intento sin bajar la calidad más de 0.2 en ningún eje
    (gr_s16 frente a gr_l2c en el dev). Si no, se quitan.
  - Recomendada: Granite 4.2 8B con la mejor variante según la regla anterior (clase 8B, 8.79 mil millones de parámetros,
    0.79 por encima del límite de 8B del S6).
  - Alternativa dentro del catálogo estricto: qwen3.5 4B con la combinación del S16.
  - Techo local: qwen3.8 27B con la combinación del S16, solo si se midió en el dev.
Agrega la sección "prerregistro" a resultados/S16_final/decisiones_S16.json y escribe config_final_S16.json con las
configuraciones congeladas y el hash del código (como config_final.json del S14).

Uso: python prerregistro_s16.py [--sin-27b]
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")
S16 = os.path.join(RES, "S16_final")
CF = os.path.join(S16, "calif_finalistas")
BAR = os.path.join(S16, "barrido")
EJES = ["correccion", "viabilidad", "alineacion"]
CODIGO = ["arnes/correr_s14.py", "arnes/prompts_s14.py", "arnes/prompts.py", "arnes/runner.py", "arnes/esquemas.py",
          "arnes/experimento_recorte.py", "arnes/backends.py", "arnes/validacion_juez.py"]
JSON_HELPERS = os.path.expanduser("~/archia_s14/back/src/utils/json_helpers.py")


def h(p, n=16):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:n]


def leer(p):
    return json.load(io.open(p, encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-27b", action="store_true", help="el 27B no se midió en el dev")
    a = ap.parse_args()
    ahora = dt.datetime.now(dt.timezone.utc)
    col = ahora.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    sello = f"{ahora:%Y-%m-%d %H:%M} UTC ({col:%H:%M} del {col.day} de noviembre, hora de Colombia)"

    c = leer(os.path.join(CF, "comparacion_gr_l2c_vs_gr_s16.json"))
    run = c["runner"]
    v_base, v_cand = run["gr_l2c"]["validez_primer_intento"], run["gr_s16"]["validez_primer_intento"]
    dif = c["pareada_cand_menos_base"]
    sube_validez = v_cand > v_base
    ejes_ok = {e: dif[e]["diferencia"] >= -0.2 for e in EJES}
    quedan = sube_validez and all(ejes_ok.values())
    regla_l9l10 = {
        "regla": "L9 y L10 se quedan si suben la validez al primer intento sin bajar la calidad más de 0.2 en ningún eje "
                 "(Granite con la combinación del S16 frente a Granite con L2c, en el dev).",
        "validez_gr_l2c": v_base, "validez_gr_s16": v_cand, "sube_validez": sube_validez,
        "diferencias_por_eje": {e: dif[e] for e in EJES}, "media": dif["media"], "ningun_eje_baja_mas_de_0.2": ejes_ok,
        "decision": "se quedan" if quedan else "se quitan",
        "evidencia": "calif_finalistas/comparacion_gr_l2c_vs_gr_s16.json"}

    cfg_rec = os.path.join(BAR, "cfg_granite_sin_L2c_L9_L10.json" if quedan else "cfg_granite_sin_L2c_descrito.json")
    dir_rec = "granite4.2-8b-q4_K_M@sin+L2c+L9+L10" if quedan else "granite4.2-8b-q4_K_M@sin+L2c+descrito"
    cfg_alt = os.path.join(BAR, "cfg_pila_s16_qwen3.5-4b-q4_K_M.json")
    cfg_techo = os.path.join(BAR, "cfg_pila_s16_qwen3.8-27b-q4_K_M.json")
    p = os.path.join(CF, "calidad_finalistas.json")
    calidad = leer(p) if os.path.exists(p) else {}
    configs = {
        "recomendada": {
            "etiqueta_test": "granite_rec", "config_dev": os.path.relpath(cfg_rec, RAIZ), "corrida_dev": f"barrido/{dir_rec}/dev-r1",
            "modelo": "granite4.2:8b-q4_K_M", "digest_dev": "f586c02fdecd",
            "parametros": "8.79 mil millones (Hugging Face, IBM Granite 4.2 8B); 0.79 por encima del límite de 8B del catálogo S6",
            "presentacion": "clase 8B, con la salvedad del tamaño exacto (8.79B > 8B)", "licencia": "Apache-2.0",
            "palancas": ["L1", "L2 en T1 y T2", "L2c en T1", "L3 en T4"] + (["L9", "L10"] if quedan else []),
            "modo": "descrito, sin razonamiento (reasoning_effort none), contexto 8192, tope 2048 tokens"},
        "alternativa": {
            "etiqueta_test": "q35_4b_alt", "config_dev": os.path.relpath(cfg_alt, RAIZ),
            "corrida_dev": "barrido/qwen3.5-4b-q4_K_M@pila_s16/dev-r1",
            "modelo": "qwen3.5:4b-q4_K_M", "digest_dev": "d8b0f5e9760c",
            "parametros": "4.66 mil millones (Hugging Face); dentro del catálogo S6 (1 a 8B)", "licencia": "Apache-2.0",
            "palancas": ["L1", "L2 en T1 y T2", "L2c en T1", "L3 en T4", "L9", "L10"],
            "modo": "descrito, sin razonamiento (reasoning_effort none), contexto 8192, tope 2048 tokens"},
    }
    if not a.sin_27b:
        configs["techo_local"] = {
            "etiqueta_test": "q38_27b_techo", "config_dev": os.path.relpath(cfg_techo, RAIZ),
            "corrida_dev": "barrido/qwen3.8-27b-q4_K_M@pila_s16/dev-r1",
            "modelo": "qwen3.8:27b-q4_K_M", "digest_dev": "25b843619e94",
            "parametros": "27.3 mil millones (/api/show: 27320697856); muy fuera del catálogo S6, solo referencia de techo",
            "licencia": "Apache-2.0", "palancas": ["L1", "L2 en T1 y T2", "L2c en T1", "L3 en T4", "L9", "L10"],
            "modo": "descrito, sin razonamiento, contexto 8192, tope 2048 tokens; precarga del modelo antes del runner "
                    "(la carga desde el disco tarda de 3 a 5 min y el calentamiento del runner corta a 180 s)"}
    for k, v in configs.items():
        v["config_congelada"] = leer(os.path.join(RAIZ, v["config_dev"]))
    pre = {
        "fecha": sello, "momento": "antes de correr el test congelado del S16",
        "regla_L9_L10": regla_l9l10, "configuraciones": {k: {x: y for x, y in v.items() if x != "config_congelada"}
                                                          for k, v in configs.items()},
        "techo_local_medido": not a.sin_27b,
        "ajuste_fino": "No se hace: la condición era que el modelo elegido quedara bajo 3.5 en el dev, y Granite con L2c dio "
                       "4.23. El pipeline queda como trabajo futuro (ft/ESTADO_FT.md).",
        "test": "21 casos de casos_sin_T5.jsonl, 3 repeticiones desde arranque en frío, ~/logs/S16_final/test_s16.sh; "
                "hoja ciega con 3 evaluadores y mediana por eje.",
        "calidad_dev": calidad}
    p = os.path.join(S16, "decisiones_S16.json")
    d = leer(p)
    d["prerregistro_cierre"] = pre
    d["actualizado"] = sello
    json.dump(d, io.open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cod = {f: h(os.path.join(RAIZ, f)) for f in CODIGO}
    cod["~/archia_s14/back/src/utils/json_helpers.py (L10)"] = h(JSON_HELPERS)
    final = {"nombre": "config_final_S16", "congelada": sello + ", antes de correr el test del S16",
             "servidor": "Ollama 0.40.2, contexto 8192 fijado en el servidor (OLLAMA_CONTEXT_LENGTH), un modelo a la vez",
             "configuraciones": configs, "sha256_codigo": cod,
             "contextos_test": "resultados/S14_mejora/test_final/contextos_L1_test.json",
             "contextos_test_sha256": h(os.path.join(RES, "S14_mejora", "test_final", "contextos_L1_test.json")),
             "test_sha256": h(os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl"), 64),
             "dev_sha256": h(os.path.join(RES, "S14_mejora", "dev", "dev.jsonl"), 64),
             "decisiones": "decisiones_S16.json (sección prerregistro_cierre)"}
    json.dump(final, io.open(os.path.join(S16, "config_final_S16.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"fecha": sello, "L9_L10": regla_l9l10["decision"], "recomendada": configs["recomendada"]["config_dev"],
                      "configs": list(configs)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
