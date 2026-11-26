# -*- coding: utf-8 -*-
"""Lleva a la copia aislada de ArchIA (~/archia_s14) los prompts de la configuracion final del S14, sin reescribirlos:
L3 (prompts_s14.SISTEMA de las tareas de sistema_por_tarea), L4 (ejemplos de fewshot) y L2b (tareas con referencia).
Escribe el JSON que lee graph.py de la copia por la variable S14_PROMPTS.

Uso: python prompts_archia_s14.py --config ../resultados/S14_mejora/config_final.json --salida ~/archia_s14/back/s14_prompts.json
"""
import argparse
import hashlib
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import prompts_s14  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    cfg = json.load(io.open(a.config, encoding="utf-8"))
    sel = cfg.get("sistema_por_tarea") or []
    sistema = {k: v for k, v in prompts_s14.SISTEMA.items() if sel is True or k in sel}
    fewshot = {}
    if cfg.get("fewshot"):
        fewshot = {k: v for k, v in json.load(io.open(cfg["fewshot"], encoding="utf-8")).items() if k != "_meta"}
    out = {"sistema": sistema, "fewshot": fewshot, "referencia": cfg.get("rag_ref_tareas") or [],
           "_meta": {"config": a.config, "generado_con": "arnes/prompts_archia_s14.py"}}
    txt = json.dumps(out, ensure_ascii=False, indent=1)
    io.open(os.path.expanduser(a.salida), "w", encoding="utf-8").write(txt)
    print(a.salida, "sistema", sorted(sistema), "fewshot", sorted(fewshot), "referencia", out["referencia"],
          "sha256", hashlib.sha256(txt.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
