# -*- coding: utf-8 -*-
"""S17, E4 (opcional): concurrencia en Ollama con Granite recomendada. Para el OLLAMA_NUM_PARALLEL con que se arrancó el
servidor (lo pasa e4_concurrencia_s17.sh), envía consultas de T2 del dev (prompt de Granite recomendada: L2 con contexto L1)
con 1, 2 y 4 en vuelo a la vez: 8 peticiones por nivel, en tandas del tamaño del nivel. Mide latencia por petición,
tiempo total de la tanda, peticiones por minuto, tokens de salida por segundo agregados y errores. Antes de medir, una
petición de calentamiento. Escribe una línea JSON por petición y un resumen por nivel.
Uso: ~/venv_slm/bin/python e4_concurrencia_s17.py --paralelo P --salida <dir>
"""
import argparse
import concurrent.futures as cf
import io
import json
import os
import subprocess
import time

import numpy as np
import requests

import correr_s14 as C
import prompts

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
CFG = os.path.join(RES, "S16_final", "barrido", "cfg_granite_sin_L2c_L9_L10.json")
DEV = os.path.join(RES, "S14_mejora", "dev", "dev.jsonl")
URL = "http://127.0.0.1:11434/v1/chat/completions"
N = 8


def peticion(cfg, msgs):
    t0 = time.time()
    try:
        r = requests.post(URL, timeout=600, json={"model": cfg["modelo"], "messages": msgs, "temperature": 0, "seed": 42,
                                                 "max_tokens": cfg["max_tokens"], **(cfg.get("extra_cuerpo") or {})})
        ok = r.status_code == 200
        j = r.json() if ok else {}
        return {"ok": ok, "http": r.status_code, "s": round(time.time() - t0, 3),
                "tokens_salida": (j.get("usage") or {}).get("completion_tokens"), "error": None if ok else r.text[:200]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "http": None, "s": round(time.time() - t0, 3), "tokens_salida": None, "error": str(e)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paralelo", type=int, required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    cfg = C.cargar_config(CFG)
    C.instalar(cfg)
    casos = [json.loads(l) for l in io.open(DEV, encoding="utf-8") if l.strip()]
    t2 = [c for c in casos if c["tarea"] == "T2"]
    msgs = [prompts.construir_llamadas(c, cfg["modo_formato"])[0]["mensajes"] for c in t2]
    os.makedirs(a.salida, exist_ok=True)
    peticion(cfg, msgs[0])  # calentamiento
    det = io.open(os.path.join(a.salida, f"peticiones_P{a.paralelo}.jsonl"), "w", encoding="utf-8")
    res = {"num_parallel": a.paralelo, "modelo": cfg["modelo"], "n_casos_T2_dev": len(t2), "por_concurrencia": {}}
    for c in (1, 2, 4):
        lat, toks, errs, t_ini = [], 0, 0, time.time()
        orden = [msgs[i % len(msgs)] for i in range(N)]
        for k in range(0, N, c):
            with cf.ThreadPoolExecutor(max_workers=c) as ex:
                for r in ex.map(lambda m: peticion(cfg, m), orden[k:k + c]):
                    r.update({"concurrencia": c, "num_parallel": a.paralelo})
                    det.write(json.dumps(r, ensure_ascii=False) + "\n")
                    lat.append(r["s"])
                    toks += r["tokens_salida"] or 0
                    errs += 0 if r["ok"] else 1
        tot = time.time() - t_ini
        res["por_concurrencia"][str(c)] = {"n": N, "errores": errs, "latencia_p50_s": round(float(np.percentile(lat, 50)), 2),
                                           "latencia_p95_s": round(float(np.percentile(lat, 95)), 2), "latencia_max_s": round(max(lat), 2),
                                           "tiempo_total_s": round(tot, 2), "peticiones_por_minuto": round(60 * N / tot, 2),
                                           "tokens_salida_por_s_agregado": round(toks / tot, 1)}
        print(a.paralelo, c, res["por_concurrencia"][str(c)], flush=True)
    det.close()
    ps = requests.get("http://127.0.0.1:11434/api/ps", timeout=30).json()
    res["ollama_ps"] = {m["name"]: {"size_vram_gb": round(m["size_vram"] / 1e9, 2), "context_length": m.get("context_length")} for m in ps["models"]}
    res["vram_total_mib"] = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                               capture_output=True, text=True).stdout.split()[0])
    json.dump(res, io.open(os.path.join(a.salida, f"resumen_P{a.paralelo}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
