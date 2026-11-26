# -*- coding: utf-8 -*-
"""Memoria exacta que ocupa cada modelo en la GPU, segun Ollama (/api/ps).

El muestreo de nvidia-smi del runner mide la memoria total del dispositivo, que incluye el
escritorio y otras aplicaciones. Esta medicion aisla el modelo: lo carga solo, lee size_vram
y lo descarga. Se usa la misma ventana de contexto de la corrida.

Uso: python medir_memoria.py --modelos qwen2.5:3b phi3.5 llama3.2:3b --salida ../resultados/<corrida>/memoria_modelos.json
"""
import argparse
import io
import json
import time

import requests

RAIZ = "http://127.0.0.1:11434"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="+", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    out = {}
    for m in a.modelos:
        for otro in requests.get(f"{RAIZ}/api/ps", timeout=10).json().get("models", []):
            requests.post(f"{RAIZ}/api/generate", json={"model": otro["name"], "keep_alive": 0}, timeout=60)
        time.sleep(2)
        t0 = time.perf_counter()
        requests.post(f"{RAIZ}/api/generate", json={"model": m, "prompt": "ok", "stream": False,
                                                    "keep_alive": "2m", "options": {"num_predict": 1}}, timeout=300)
        carga = (time.perf_counter() - t0) * 1000
        info = next((x for x in requests.get(f"{RAIZ}/api/ps", timeout=10).json().get("models", [])
                     if x["name"].split(":")[0] == m.split(":")[0]), None)
        if info:
            out[m] = {"vram_gb": round(info["size_vram"] / 1e9, 2), "total_gb": round(info["size"] / 1e9, 2),
                      "pct_gpu": round(100 * info["size_vram"] / max(1, info["size"])),
                      "contexto": info.get("context_length"), "carga_en_frio_ms": round(carga)}
            print(f"{m:14s} {out[m]}")
        requests.post(f"{RAIZ}/api/generate", json={"model": m, "keep_alive": 0}, timeout=60)
    io.open(a.salida, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
    print("->", a.salida)


if __name__ == "__main__":
    main()
