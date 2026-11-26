# -*- coding: utf-8 -*-
"""Ejecuta la matriz de configuraciones: un subproceso por (modelo, modo de formato).

Las configuraciones corren UNA A LA VEZ y el modelo anterior se descarga de la GPU antes de
cargar el siguiente. Asi la memoria en pico y la latencia de cada modelo no se contaminan con
las del anterior, que es la razon por la que la especificacion S6 pide un proceso por
configuracion.

Uso:
  python orquestador.py --config config.json
  python orquestador.py --config config.json --solo qwen2.5:3b --limite 3
"""
import argparse
import datetime as dt
import io
import json
import os
import subprocess
import sys
import time

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))


def descargar_de_gpu(base_url, modelo):
    """Pide a Ollama que libere el modelo de la VRAM (keep_alive=0)."""
    raiz = base_url.rstrip("/").replace("localhost", "127.0.0.1")
    raiz = raiz[:-3] if raiz.endswith("/v1") else raiz
    try:
        requests.post(f"{raiz}/api/generate", json={"model": modelo, "keep_alive": 0}, timeout=30)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(AQUI, "config.json"))
    ap.add_argument("--solo", default="", help="correr solo este modelo")
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--id-corrida", default=dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--saltar-completos", action="store_true",
                    help="no repetir configuraciones cuyo CSV ya tiene todos los casos")
    a = ap.parse_args()

    cfg = json.load(io.open(a.config, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.config))
    casos = os.path.normpath(os.path.join(base, cfg["casos"]))
    salida_dir = os.path.normpath(os.path.join(base, cfg["resultados"], a.id_corrida))
    os.makedirs(salida_dir, exist_ok=True)

    modelos = [m for m in cfg["modelos"] if not a.solo or m == a.solo]
    plan = [(m, modo) for m in modelos for modo in cfg["modos_formato"]]
    print(f"Corrida {a.id_corrida}: {len(plan)} configuraciones -> {salida_dir}", flush=True)
    json.dump({**cfg, "id_corrida": a.id_corrida, "plan": plan}, io.open(os.path.join(salida_dir, "config_usada.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    anterior = None
    for i, (modelo, modo) in enumerate(plan, 1):
        if anterior and anterior != modelo:
            descargar_de_gpu(cfg["base_url"], anterior)
            time.sleep(3)
        nombre = modelo.replace(":", "-").replace("/", "_")
        csv_out = os.path.join(salida_dir, f"{nombre}__{modo}.csv")
        if a.saltar_completos and os.path.exists(csv_out):
            import csv as _csv
            n_casos = sum(1 for l in io.open(casos, encoding="utf-8") if l.strip())
            hechos = {r["id_caso"] for r in _csv.DictReader(io.open(csv_out, encoding="utf-8"))}
            if len(hechos) >= (a.limite or n_casos):
                print(f"[{i}/{len(plan)}] {modelo} | {modo}: completo ({len(hechos)} casos), se salta", flush=True)
                anterior = modelo
                continue
        cmd = [sys.executable, os.path.join(AQUI, "runner.py"),
               "--casos", casos, "--backend", cfg.get("backend", "openai"), "--base-url", cfg["base_url"],
               "--modelo", modelo, "--modo-formato", modo, "--salida", csv_out, "--id-corrida", a.id_corrida,
               "--corpus", os.path.normpath(os.path.join(base, cfg["corpus"])) if cfg.get("corpus") else "", "--num-ctx", str(cfg.get("num_ctx", "")),
               "--reintentos", str(cfg.get("reintentos", 1)), "--max-tokens", str(cfg.get("max_tokens", 1024))]
        if modo in cfg.get("retro_en_modos", []):
            cmd += ["--retro"]
        if a.limite:
            cmd += ["--limite", str(a.limite)]
        print(f"\n[{i}/{len(plan)}] {modelo} | {modo}", flush=True)
        t0 = time.perf_counter()
        r = subprocess.run(cmd)
        print(f"[{i}/{len(plan)}] terminado en {time.perf_counter() - t0:.0f} s, codigo {r.returncode}", flush=True)
        anterior = modelo

    if anterior:
        descargar_de_gpu(cfg["base_url"], anterior)
    print(f"\nListo. Resumen: python resumen.py --dir \"{salida_dir}\"", flush=True)


if __name__ == "__main__":
    main()
