# -*- coding: utf-8 -*-
"""S14: experimento de techo local. Consolida la capacidad de cada modelo grande en la vGPU (sin API).

Lee resultados/capacidad_S14/<modelo>__memoria.json, __ollama_ps.txt, __show.json y humo/<modelo>__descrito.csv
(runner.py --limite 3, descrito con retro). Escribe capacidad.json y capacidad.md en la misma carpeta.
La fila del Qwen2.5 7B sale de los mismos 3 casos de corrida5-optima-r1 (no es candidato: es la base).

Uso: python capacidad_s14.py
"""
import io
import json
import os

import pandas as pd

import analisis_v1 as av1

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
CAP = os.path.join(RES, "capacidad_S14")
CANDIDATOS = ["qwen2.5:14b-instruct-q4_K_M", "gpt-oss:20b", "mistral-small:24b", "qwen2.5:32b-instruct-q4_K_M"]
BASE = "qwen2.5:7b-instruct-q4_K_M"


def nombre(m):
    return m.replace(":", "-").replace("/", "_")


def leer(p, d=None):
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else d


def tamano_disco(m):
    borr = {x["nombre"]: x for x in (leer(os.path.join(RES, "modelos_borrados_S14.json"), {}) or {}).get("modelos", [])}
    if m in borr:
        return borr[m]["tamano_gb"], "modelos_borrados_S14.json (antes de borrar)"
    try:
        import requests
        t = {x["name"]: x for x in requests.get("http://127.0.0.1:11434/api/tags", timeout=10).json()["models"]}
        if m in t:
            return round(t[m]["size"] / 1e9, 2), "ollama /api/tags"
    except Exception:
        pass
    return None, "no disponible"


def humo(csv):
    g = pd.read_csv(csv, dtype=str, keep_default_na=False)
    est = g[g["exito_primer_intento"].str.lower().isin(["true", "false"])]
    lat = av1.latencia(g)
    tok = pd.to_numeric(g["tokens_salida"], errors="coerce")
    return {"llamadas": int(len(g)), "casos": sorted(g["id_caso"].unique().tolist()),
            "validez_primer_intento": f"{int(est['exito_primer_intento'].map(av1.b).sum())} de {len(est)}",
            "validez_tras_reintento": f"{int(est['exito_esquema'].map(av1.b).sum())} de {len(est)}",
            "fallos": {k: int(v) for k, v in g[g["categoria_fallo"] != ""]["categoria_fallo"].value_counts().items()},
            "salidas_en_el_tope_de_2048": int((tok >= 0.98 * 2048).sum()),
            "tokens_por_s": lat["tokens_por_s"], "tokens_por_s_tiempo_total": lat["tokens_por_s_total"], "ttft_p50_ms": lat["ttft_p50_ms"],
            "llamada_p50_s": lat["llamada_p50_s"], "llamada_p95_s": lat["llamada_p95_s"]}


def main():
    filas = []
    for m in CANDIDATOS:
        n = nombre(m)
        mem = (leer(os.path.join(CAP, f"{n}__memoria.json"), {}) or {}).get(m)
        if mem is None:
            filas.append({"modelo": m, "medido": False, "estado": "pendiente o no descargado"})
            continue
        show = leer(os.path.join(CAP, f"{n}__show.json"), {}) or {}
        det = show.get("details", {})
        ps = io.open(os.path.join(CAP, f"{n}__ollama_ps.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(CAP, f"{n}__ollama_ps.txt")) else ""
        cabe = mem.get("pct_gpu") == 100 and mem.get("contexto") == 8192
        disco, fuente = tamano_disco(m)
        f = {"modelo": m, "medido": True, "parametros": det.get("parameter_size"),
             "parametros_exactos": (show.get("model_info") or {}).get("general.parameter_count"),
             "cuantizacion": det.get("quantization_level"), "tamano_disco_gb": disco, "fuente_tamano": fuente,
             "vram_gb": mem.get("vram_gb"), "pct_gpu": mem.get("pct_gpu"), "contexto": mem.get("contexto"),
             "carga_en_frio_ms": mem.get("carga_en_frio_ms"), "ollama_ps": ps.strip(),
             "cabe_100_gpu": cabe,
             "estado": "cabe al 100% en la GPU" if cabe else "no cabe sin descargar capas a la CPU"}
        h = os.path.join(CAP, "humo", f"{n}__descrito.csv")
        if cabe and os.path.exists(h):
            f["humo"] = humo(h)
        if m.startswith("gpt-oss"):
            f["razonamiento"] = {
                "esfuerzo_en_las_mediciones": "no fijado por el arnés (sin reasoning_effort): el valor por defecto del servidor",
                "prueba": leer(os.path.join(CAP, "gpt-oss-20b__esfuerzo_razonamiento.json")),
                "lectura": "sin reasoning_effort la salida es idéntica a medium; el razonamiento cuenta dentro del tope de 2048 tokens",
                "metricas": ("tokens/s de la tabla = tokens de salida (razonamiento incluido) entre el tiempo total de la llamada; "
                             "el tokens_por_s del arnés divide por el tiempo después del primer token visible y no aplica. "
                             "El primer token es el primer token de la respuesta visible: incluye todo el razonamiento.")}
        filas.append(f)

    # base: Qwen2.5 7B, mismos 3 casos de corrida5-optima-r1
    opt = os.path.expanduser("~/paquete_S10/S14_optima/corrida5-optima-r1/qwen2.5-7b-instruct-q4_K_M__descrito.csv")
    base = None
    if os.path.exists(opt):
        g = pd.read_csv(opt, dtype=str, keep_default_na=False)
        tres = list(dict.fromkeys(g["id_caso"]))[:3]
        tmp = os.path.join(CAP, "humo", "_base_qwen7b_tres_casos.csv")
        g[g["id_caso"].isin(tres)].to_csv(tmp, index=False)
        mem7 = (leer(os.path.expanduser("~/paquete_S10/S14_optima/corrida5-optima-memoria_modelos.json"), {}) or {}).get(BASE, {})
        base = {"modelo": BASE, "parametros": "7.6B", "cuantizacion": "Q4_K_M", "vram_gb": mem7.get("vram_gb"),
                "tamano_disco_gb": tamano_disco(BASE)[0],
                "pct_gpu": mem7.get("pct_gpu"), "contexto": mem7.get("contexto"), "humo": humo(tmp),
                "fuente": "corrida5-optima-r1, mismos 3 casos (base de comparación, no candidato)"}
        os.remove(tmp)

    caben = [f for f in filas if f.get("cabe_100_gpu")]
    mayor = max(caben, key=lambda f: f.get("parametros_exactos") or 0) if caben else None
    out = {"generado_con": "arnes/capacidad_s14.py", "sin_api_de_pago": True,
           "alcance": ("Experimento de techo local para construir la curva de calidad según el tamaño. La especificación S6 "
                       "limita el catálogo a modelos de 1 a 8B: estos modelos NO son candidatos del catálogo."),
           "hardware": "NVIDIA L40-24C (vGPU de 24 GB), Ollama 0.40.2, OLLAMA_CONTEXT_LENGTH=8192, un modelo cargado, 127.0.0.1",
           "prueba_de_humo": "runner.py --limite 3 (los 3 primeros casos de casos_sin_T5.jsonl), modo descrito con --retro, 2048 tokens",
           "criterio_cabe": "ollama ps: CONTEXT 8192 y 100% GPU; si no, no cabe sin descargar capas a la CPU",
           "modelos": filas, "base_qwen7b": base,
           "mayor_que_cabe_100_gpu": mayor["modelo"] if mayor else None}
    io.open(os.path.join(CAP, "capacidad.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))

    def celda(x, suf=""):
        return "n/a" if x is None else f"{x}{suf}"
    L = ["# Capacidad de la vGPU de 24 GB (S14)", "", out["alcance"], "",
         "| Modelo | Parámetros | Cuantización | Disco | VRAM | GPU | Contexto | Tokens/s | Primer token p50 | Llamada p50 | Llamada p95 | Validez humo (1.er intento) | Estado |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in ([base] if base else []) + filas:
        h = f.get("humo") or {}
        tps = h.get("tokens_por_s_tiempo_total") if f["modelo"].startswith("gpt-oss") else h.get("tokens_por_s")
        r2 = lambda x: None if x is None else f"{x:.2f}"
        L.append(f"| {f['modelo']}{' (base)' if f is base else ''} | {celda(f.get('parametros'))} | {celda(f.get('cuantizacion'))} | "
                 f"{celda(f.get('tamano_disco_gb'), ' GB')} | {celda(f.get('vram_gb'), ' GB')} | {celda(f.get('pct_gpu'), '%')} | "
                 f"{celda(f.get('contexto'))} | {celda(None if tps is None else round(tps, 1))}{' (1)' if f['modelo'].startswith('gpt-oss') else ''} | "
                 f"{celda(None if h.get('ttft_p50_ms') is None else round(h['ttft_p50_ms']), ' ms')}{' (1)' if f['modelo'].startswith('gpt-oss') else ''} | "
                 f"{celda(r2(h.get('llamada_p50_s')), ' s')} | {celda(r2(h.get('llamada_p95_s')), ' s')} | {celda(h.get('validez_primer_intento'))} | "
                 f"{f.get('estado', 'base')} |")
    L += ["", "(1) gpt-oss es de razonamiento y el arnés no fija su esfuerzo (por defecto equivale a medium). Tokens/s sobre el tiempo "
          "total de la llamada, razonamiento incluido; el primer token es el de la respuesta visible, después de razonar. "
          "El fallo de su prueba de humo es una salida vacía: gastó los 2048 tokens razonando (T1-01).",
          "", "Prueba de humo: los 3 primeros casos de casos_sin_T5.jsonl (T1-01 a T1-03), 6 llamadas por modelo. La fila base sale "
          "de los mismos 3 casos de corrida5-optima-r1."]
    io.open(os.path.join(CAP, "capacidad.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
