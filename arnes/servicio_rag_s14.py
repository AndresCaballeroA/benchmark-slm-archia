# -*- coding: utf-8 -*-
"""Servicio HTTP local de la recuperacion L1 del S14, para el nivel sistema (copia aislada de ArchIA).

La copia de ArchIA corre en ~/venv_archia (sin torch); la recuperacion de L1 (Qwen3-Embedding-4B + BM25 sobre la
consulta traducida al ingles por qwen2.5:7b + RRF k=60 + bge-reranker-v2-m3, paginas completas con encabezado) vive
en ~/rag312. Este servicio la expone en 127.0.0.1 para que el adaptador de ArchIA (src/rag_agent.py de la copia) la
llame. Solo escucha en 127.0.0.1; sin dependencias nuevas (http.server de la biblioteca estandar).

  POST /buscar  {"q": "...", "k": 4, "tau": 0.05}  ->  {"paginas": [{"texto", "libro", "pagina", "puntaje", "seccion"}], "s": ...}
  POST /puntuar {"mensajes": [...], "respuestas": [...]}  ->  {"puntajes": [...]}   (solo con --selector; L7)
  GET  /salud

Uso (rag312, Ollama arriba con el modelo de chat para traducir):
  HF_HOME=~/hf ~/rag312/bin/python servicio_rag_s14.py --config-l1 ../resultados/S14_mejora/recuperacion/config_l1.json --puerto 18090
"""
import argparse
import io
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import rag_s14  # noqa: E402

CANDADO = threading.Lock()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config-l1", required=True)
    ap.add_argument("--puerto", type=int, default=18090)
    ap.add_argument("--selector", default="", help="modelo de recompensa para L7 (p. ej. Skywork/Skywork-Reward-V2-Qwen3-1.7B)")
    ap.add_argument("--log", default=os.path.expanduser("~/logs/S14_mejora/servicio_rag.jsonl"))
    a = ap.parse_args()
    cfg = json.load(io.open(a.config_l1, encoding="utf-8"))
    rec = rag_s14.Recuperador(cfg["emb"], cfg["excluir_indice"], cfg["rerank"] or None, cfg["hibrido"])
    sel = None
    if a.selector:
        import selector_s14
        sel = selector_s14.Selector(a.selector)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def _resp(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            self._resp(200, {"ok": True, "config": cfg})

        def do_POST(self):
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path.startswith("/puntuar"):
                if sel is None:
                    return self._resp(400, {"error": "servicio sin --selector"})
                t0 = time.time()
                with CANDADO:
                    p = [sel.puntuar(d["mensajes"], r) for r in d["respuestas"]]
                with io.open(a.log, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"t": t0, "puntuar": len(p), "elegido": max(range(len(p)), key=lambda i: p[i]),
                                         "s": round(time.time() - t0, 3)}) + "\n")
                return self._resp(200, {"puntajes": p})
            q = (d.get("q") or "").strip()
            k = int(d.get("k", cfg["k"]))
            tau = d.get("tau", cfg.get("tau"))
            t0 = time.time()
            with CANDADO:  # una consulta a la vez en la GPU
                if cfg["hibrido"] and q and q not in rec.trad:
                    rec.trad.update(rag_s14.traducir([q]))
                ctx = rec.contexto(q, k, tau) if q else []
            s = round(time.time() - t0, 3)
            pags = []
            for x in ctx:
                p = next(pp for pp in rec.pags if pp["libro"] == x["libro"] and pp["pagina"] == x["pagina"])
                pags.append({"texto": x["texto"], "libro": x["libro"], "pagina": x["pagina"], "puntaje": x["puntaje"],
                             "seccion": p.get("seccion", ""), "titulo": rag_s14.LIBROS[x["libro"]]})
            with io.open(a.log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": t0, "q": q[:300], "k": k, "tau": tau, "n": len(pags), "s": s}, ensure_ascii=False) + "\n")
            self._resp(200, {"paginas": pags, "s": s})

    srv = ThreadingHTTPServer(("127.0.0.1", a.puerto), H)
    print("servicio_rag_s14 en 127.0.0.1:%d" % a.puerto, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
