# -*- coding: utf-8 -*-
"""Registra un modelo de Ollama antes de borrarlo (para volver a bajarlo igual): etiqueta, digest y tamaño.
Uso: python registrar_borrado.py <etiqueta> <motivo>"""
import datetime
import json
import os
import subprocess
import sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados", "modelos_borrados_S14.json")
etq, motivo = sys.argv[1], sys.argv[2]
env = dict(os.environ, OLLAMA_HOST="127.0.0.1:11434")
lst = subprocess.run([os.path.expanduser("~/ollama/bin/ollama"), "list"], capture_output=True, text=True, env=env).stdout
fila = next((l.split() for l in lst.splitlines() if l.startswith(etq + " ") or l.split()[:1] == [etq]), [])
d = json.load(open(P))
reg = {"modelo": etq, "tipo": "ollama", "id": fila[1] if len(fila) > 1 else None, "tamano": " ".join(fila[2:4]) if len(fila) > 3 else None,
       "borrado": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "motivo": motivo, "como_bajar": f"ollama pull {etq}"}
if isinstance(d, dict):
    d.setdefault("borrados_entrega_final", []).append(reg)
else:
    d.append(reg)
json.dump(d, open(P, "w"), ensure_ascii=False, indent=1)
print("registrado", reg)
