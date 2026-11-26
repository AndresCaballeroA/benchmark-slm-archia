# -*- coding: utf-8 -*-
"""S17, E2: nivel sistema (ArchIA completo, copia aislada ~/archia_s14, con el parche E1 de fusión de mensajes del
asistente) con Granite recomendada: 21 consultas x 3 corridas, cada una desde arranque en frío (sistema_s17.sh).
Reporta por corrida y en total: latencia por consulta p50, p95 y máximo; consultas con error (http distinto de 200,
error registrado o respuesta vacía); llamadas al modelo por consulta (chat, fallidas, estructuradas, embeddings);
memoria (VRAM total al terminar, por nvidia-smi, y tamaño en VRAM de cada modelo cargado, por ollama ps); y peticiones
del proxy hacia destinos distintos de Ollama local. Compara con la corrida única del S16 (sin el parche).
Uso: ~/venv_slm/bin/python e2_sistema_s17.py
"""
import csv
import glob
import io
import json
import os
import re

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
E = os.path.join(RES, "S17_estudios", "e_sistema")
S16 = os.path.join(RES, "S16_final", "sistema")


def filas(p):
    return list(csv.DictReader(io.open(p, encoding="utf-8")))


def resumen(fs, proxy, estado, ps):
    lat = [float(f["latencia_s"]) for f in fs]
    err = [f["id_caso"] for f in fs if f["http"] != "200" or f["error"].strip() or f["respuesta_vacia"] == "True"]
    r = {"n": len(fs), "latencia_p50_s": round(float(np.percentile(lat, 50)), 2), "latencia_p95_s": round(float(np.percentile(lat, 95)), 2),
         "latencia_max_s": round(max(lat), 2), "consultas_con_error": len(err), "ids_con_error": err,
         "llamadas_chat_por_consulta": round(float(np.mean([int(f["llamadas_chat"]) for f in fs])), 2),
         "llamadas_chat_total": sum(int(f["llamadas_chat"]) for f in fs),
         "llamadas_chat_fallidas": sum(int(f["llamadas_chat_fallidas"]) for f in fs),
         "llamadas_estructuradas": sum(int(f["llamadas_estructuradas"]) for f in fs),
         "llamadas_embeddings": sum(int(f["llamadas_embeddings"]) for f in fs),
         "por_tarea_p50_s": {t: round(float(np.percentile([float(f["latencia_s"]) for f in fs if f["tarea"] == t], 50)), 2) for t in ["T1", "T2", "T3", "T4"]}}
    if proxy:
        px = [json.loads(l) for l in io.open(proxy, encoding="utf-8") if l.strip()]
        r["proxy_peticiones"] = len(px)
        r["proxy_destinos"] = sorted({x.get("destino") for x in px})
        r["proxy_errores"] = sum(1 for x in px if x.get("estado") != 200 or x.get("error"))
    if estado and os.path.exists(estado):
        m = re.findall(r"(\d+) MiB", io.open(estado, encoding="utf-8").read())
        r["vram_total_al_terminar_mib"] = int(m[-1]) if m else None
    if ps and os.path.exists(ps):
        r["ollama_ps"] = {x["name"]: {"size_vram_gb": round(x["size_vram"] / 1e9, 2), "context_length": x.get("context_length")}
                          for x in json.load(io.open(ps, encoding="utf-8"))["models"]}
    return r


def main():
    out = {"generado_con": "arnes/e2_sistema_s17.py", "corridas": {}, "S16_sin_parche": None}
    todas = []
    for r in (1, 2, 3):
        v = f"granite_rec_fusion_r{r}"
        p = glob.glob(os.path.join(E, f"*sistema-{v}_r*.csv"))[0]
        fs = filas(p)
        todas += fs
        out["corridas"][f"r{r}"] = resumen(fs, os.path.join(E, f"proxy_{v}.jsonl"), os.path.join(E, f"estado_servidor_{v}.txt"),
                                           os.path.join(E, f"ollama_ps_despues_{v}.json"))
    out["total_3_corridas"] = resumen(todas, None, None, None)
    out["total_3_corridas"]["proxy_peticiones"] = sum(out["corridas"][r]["proxy_peticiones"] for r in out["corridas"])
    out["total_3_corridas"]["proxy_destinos"] = sorted({d for r in out["corridas"].values() for d in r["proxy_destinos"]})
    p16 = glob.glob(os.path.join(S16, "*sistema-granite_rec_r1.csv"))
    if p16:
        out["S16_sin_parche"] = resumen(filas(p16[0]), os.path.join(S16, "proxy_granite_rec.jsonl"),
                                        os.path.join(S16, "estado_servidor_granite_rec.txt"), os.path.join(S16, "ollama_ps_despues_granite_rec.json"))
    json.dump(out, io.open(os.path.join(E, "analisis_E2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, r in list(out["corridas"].items()) + [("total", out["total_3_corridas"]), ("S16", out["S16_sin_parche"])]:
        print(k, {x: r.get(x) for x in ["n", "latencia_p50_s", "latencia_p95_s", "latencia_max_s", "consultas_con_error", "ids_con_error",
                                        "llamadas_chat_por_consulta", "llamadas_chat_fallidas", "vram_total_al_terminar_mib", "proxy_destinos", "por_tarea_p50_s"]})


if __name__ == "__main__":
    main()
