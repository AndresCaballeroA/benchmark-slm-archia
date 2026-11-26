# -*- coding: utf-8 -*-
"""Proxy de medicion para correr ArchIA completo (nivel sistema) sin modificar su codigo.

ArchIA usa un solo OPENAI_BASE_URL para el modelo de chat y para los embeddings (el SDK de OpenAI lee
esa variable). Para correr el grafo con un modelo local y, a la vez, los embeddings de produccion
(text-embedding-3-small), este proxy enruta:
  /v1/chat/completions  -> Ollama (127.0.0.1:11434) si el modelo es local; API de OpenAI si es gpt-*
  /v1/embeddings        -> API de OpenAI
La clave real solo la agrega el proxy y solo hacia OpenAI (ArchIA corre con una clave ficticia).

Registra cada peticion en un JSONL: marca de tiempo, ruta, modelo, destino, estado HTTP, duracion,
si pidio response_format y los tokens que reporta el servidor. Asi se cuentan las llamadas reales al
modelo por consulta, los errores y los reintentos (LangChain reintenta con max_retries=2).

Uso:
  OPENAI_KEY_FILE=~/.clave_openai python proxy_archia.py --puerto 18080 --log ../resultados/sistema_S10/proxy.jsonl
"""
import argparse
import io
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

OLLAMA = "http://127.0.0.1:11434"
OPENAI = "https://api.openai.com"
_candado = threading.Lock()


def clave_real():
    ruta = os.path.expanduser(os.environ.get("OPENAI_KEY_FILE", "~/.clave_openai"))
    return io.open(ruta, encoding="utf-8").read().strip() if os.path.exists(ruta) else ""


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_ruta = None
    clave = ""
    emb_local = ""
    tok = None
    sesion = requests.Session()

    def log_message(self, *args):  # silencio en stderr
        pass

    def _registrar(self, d):
        with _candado:
            with io.open(self.log_ruta, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")

    def do_GET(self):
        destino = OLLAMA if not self.path.startswith("/v1/models/gpt") else OPENAI
        r = self.sesion.get(destino + self.path, timeout=30)
        self._responder(r.status_code, r.headers.get("Content-Type", "application/json"), r.content)

    def _responder(self, estado, ctype, cuerpo):
        self.send_response(estado)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0") or 0)
        crudo = self.rfile.read(n) if n else b""
        try:
            cuerpo = json.loads(crudo or b"{}")
        except json.JSONDecodeError:
            cuerpo = {}
        modelo = str(cuerpo.get("model", ""))
        ruta = self.path
        if ruta.endswith("/embeddings") and self.emb_local:
            # Variante 100% local: los embeddings van a Ollama. LangChain (OpenAIEmbeddings) envia listas de
            # tokens de cl100k_base en lugar de texto; Ollama espera texto, asi que se decodifican aqui.
            entrada = cuerpo.get("input")
            if isinstance(entrada, list) and entrada and isinstance(entrada[0], list):
                entrada = [self.tok.decode(x) for x in entrada]
            elif isinstance(entrada, list) and entrada and isinstance(entrada[0], int):
                entrada = self.tok.decode(entrada)
            cuerpo = {"model": self.emb_local, "input": entrada}
            crudo = json.dumps(cuerpo).encode()
            modelo = self.emb_local
        hacia_openai = (ruta.endswith("/embeddings") and not self.emb_local) or modelo.startswith("gpt-") \
            or modelo.startswith("text-embedding")
        destino = OPENAI if hacia_openai else OLLAMA
        cab = {"Content-Type": "application/json"}
        if hacia_openai:
            cab["Authorization"] = f"Bearer {self.clave}"
        t0 = time.perf_counter()
        info = {"t": time.time(), "ruta": ruta, "modelo": modelo, "destino": "openai" if hacia_openai else "ollama",
                "stream": bool(cuerpo.get("stream")), "response_format": (cuerpo.get("response_format") or {}).get("type"),
                "herramientas": len(cuerpo.get("tools") or []), "n_mensajes": len(cuerpo.get("messages") or [])}
        try:
            if cuerpo.get("stream"):
                r = self.sesion.post(destino + ruta, data=crudo, headers=cab, stream=True, timeout=600)
                self.send_response(r.status_code)
                self.send_header("Content-Type", r.headers.get("Content-Type", "text/event-stream"))
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for trozo in r.iter_content(chunk_size=None):
                    if trozo:
                        self.wfile.write(f"{len(trozo):X}\r\n".encode() + trozo + b"\r\n")
                self.wfile.write(b"0\r\n\r\n")
                info.update(estado=r.status_code)
            else:
                r = self.sesion.post(destino + ruta, data=crudo, headers=cab, timeout=600)
                uso = {}
                try:
                    uso = r.json().get("usage") or {}
                except ValueError:
                    pass
                info.update(estado=r.status_code, tokens_entrada=uso.get("prompt_tokens"),
                            tokens_salida=uso.get("completion_tokens"),
                            error=None if r.status_code == 200 else r.text[:300])
                self._responder(r.status_code, r.headers.get("Content-Type", "application/json"), r.content)
        except requests.RequestException as e:
            info.update(estado=599, error=str(e)[:300])
            self._responder(502, "application/json", json.dumps({"error": str(e)[:300]}).encode())
        info["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        self._registrar(info)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=18080)
    ap.add_argument("--log", required=True)
    ap.add_argument("--embeddings-local", default="",
                    help="modelo de embeddings de Ollama (p. ej. nomic-embed-text) para una variante 100%% local")
    a = ap.parse_args()
    if a.embeddings_local:
        import tiktoken
        Manejador.emb_local = a.embeddings_local
        Manejador.tok = tiktoken.get_encoding("cl100k_base")
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    Manejador.log_ruta = a.log
    Manejador.clave = clave_real()
    print(f"proxy en 127.0.0.1:{a.puerto} (clave OpenAI {'cargada' if Manejador.clave else 'AUSENTE'}; embeddings "
          f"{'Ollama ' + a.embeddings_local if a.embeddings_local else 'OpenAI'}) -> {a.log}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.puerto), Manejador).serve_forever()


if __name__ == "__main__":
    main()
