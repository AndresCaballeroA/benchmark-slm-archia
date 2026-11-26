# -*- coding: utf-8 -*-
"""Nivel sistema: el grafo completo de ArchIA (copia aislada) con un modelo dado, de punta a punta.

Envia cada pregunta del conjunto de evaluacion a POST /message de una copia aislada de ArchIA (nunca
la de produccion), una sesion nueva por caso, y mide la latencia de punta a punta. Cruza el registro
del proxy de medicion (proxy_archia.py) por ventana de tiempo para contar, por consulta, las llamadas
reales al modelo, las que fallaron (HTTP distinto de 200, que LangChain reintenta) y los embeddings.

Uso (con el proxy y ArchIA ya corriendo, ver CONTINUAR_AQUI.md):
  python sistema_archia.py --modelo qwen2.5:3b --url http://127.0.0.1:18010 \
      --proxy-log ../resultados/sistema_S10/proxy.jsonl --salida ../resultados/sistema_S10
"""
import argparse
import csv
import io
import json
import os
import time

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos.jsonl"))


def leer_proxy(ruta, t0, t1):
    out = []
    if not os.path.exists(ruta):
        return out
    for l in io.open(ruta, encoding="utf-8"):
        try:
            d = json.loads(l)
        except json.JSONDecodeError:
            continue
        # el registro se escribe al terminar la peticion: la marca t es el inicio
        if t0 - 0.5 <= d.get("t", 0) <= t1 + 0.5:
            out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True, help="solo para nombrar la salida; el modelo lo fija ROS_LG_LLM_MODEL del servidor")
    ap.add_argument("--url", default="http://127.0.0.1:18010")
    ap.add_argument("--proxy-log", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--tareas", default="T1,T2,T3,T4,T5")
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--variante", default="", help="etiqueta de la variante (p. ej. emb_openai); va en el nombre del archivo")
    a = ap.parse_args()

    casos = [json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()]
    casos = [c for c in casos if c["tarea"] in a.tareas.split(",")]
    os.makedirs(a.salida, exist_ok=True)
    nombre = a.modelo.replace(":", "-").replace("/", "_")
    sufijo = f"__sistema-{a.variante}" if a.variante else "__sistema"
    ruta_csv = os.path.join(a.salida, f"{nombre}{sufijo}_r{a.rep}.csv")
    ruta_jsonl = os.path.join(a.salida, f"{nombre}{sufijo}_r{a.rep}.respuestas.jsonl")
    cols = ["modelo", "rep", "id_caso", "tarea", "idioma", "cobertura", "http", "latencia_s", "llamadas_chat",
            "llamadas_chat_fallidas", "llamadas_estructuradas", "llamadas_embeddings", "tokens_entrada", "tokens_salida",
            "ms_modelo", "respuesta_vacia", "mermaid", "error"]
    with io.open(ruta_csv, "w", newline="", encoding="utf-8") as fh, io.open(ruta_jsonl, "w", encoding="utf-8") as fj:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for c in casos:
            sid = f"bench-{nombre}-r{a.rep}-{c['id']}-{int(time.time())}"
            t0 = time.time()
            err, http, cuerpo = "", None, {}
            try:
                r = requests.post(f"{a.url}/message", data={"message": c["pregunta"], "session_id": sid}, timeout=a.timeout)
                http = r.status_code
                try:
                    cuerpo = r.json()
                except ValueError:
                    err = r.text[:300]
            except requests.RequestException as e:
                err = f"{type(e).__name__}: {str(e)[:200]}"
            t1 = time.time()
            time.sleep(1.0)  # deja que el proxy termine de escribir
            px = leer_proxy(a.proxy_log, t0, t1)
            chat = [d for d in px if d.get("ruta", "").endswith("/chat/completions")]
            emb = [d for d in px if d.get("ruta", "").endswith("/embeddings")]
            fin = (cuerpo.get("endMessage") or "") if isinstance(cuerpo, dict) else ""
            fila = {"modelo": a.modelo, "rep": a.rep, "id_caso": c["id"], "tarea": c["tarea"], "idioma": c["idioma"],
                    "cobertura": c["cobertura"], "http": http, "latencia_s": round(t1 - t0, 3),
                    "llamadas_chat": len(chat), "llamadas_chat_fallidas": sum(1 for d in chat if d.get("estado") != 200),
                    "llamadas_estructuradas": sum(1 for d in chat if d.get("response_format") or d.get("herramientas")),
                    "llamadas_embeddings": len(emb),
                    "tokens_entrada": sum(d.get("tokens_entrada") or 0 for d in chat),
                    "tokens_salida": sum(d.get("tokens_salida") or 0 for d in chat),
                    "ms_modelo": round(sum(d.get("ms") or 0 for d in chat), 1),
                    "respuesta_vacia": not fin.strip(),
                    "mermaid": bool((cuerpo.get("mermaidCode") or "").strip()) if isinstance(cuerpo, dict) else False,
                    "error": err or (cuerpo.get("detail", "") if isinstance(cuerpo, dict) else "")}
            w.writerow(fila)
            fh.flush()
            fj.write(json.dumps({**fila, "endMessage": fin, "mermaidCode": cuerpo.get("mermaidCode") if isinstance(cuerpo, dict) else None,
                                 "llamadas": chat}, ensure_ascii=False) + "\n")
            fj.flush()
            print(f"  {c['id']} http={http} {fila['latencia_s']:.1f} s  chat={fila['llamadas_chat']} "
                  f"fallidas={fila['llamadas_chat_fallidas']} emb={fila['llamadas_embeddings']}"
                  + (f"  error={fila['error'][:80]}" if fila["error"] else ""), flush=True)
    print("OK ->", ruta_csv)


if __name__ == "__main__":
    main()
