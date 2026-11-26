# -*- coding: utf-8 -*-
"""Evaluador ciego de otra familia (gpt-5) sobre la hoja del test del S16, autorizado por el autor el 22 nov 2026 con tope
duro de USD 5. Misma instrucción y misma rúbrica que los evaluadores Claude (instruccion_evaluador_s16.md, rubrica.md),
adaptadas a una llamada por ítem: el ítem viaja en el mensaje; el evaluador no ve la llave ni otras notas.

- Prefijo fijo (instrucción + rúbrica) en el mensaje de sistema, para la caché automática de entrada.
- Salida con json_schema estricto: correccion, viabilidad, alineacion (enteros 0 a 5) y justificacion.
- Control de gasto: suma el costo real de cada llamada (usage) y no lanza más llamadas si el gasto acumulado más la
  proyección de la siguiente supera el tope.
- La clave se lee de ~/.clave_openai (o OPENAI_KEY_FILE) y nunca se imprime ni se escribe en los registros.

Uso: python evaluador_gpt_s16.py [--limite N] [--tope-usd 5] [--hilos 4]
"""
import argparse
import glob
import hashlib
import io
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
HOJAS = os.path.join(RAIZ, "resultados", "S16_final", "test_final", "calif")
SAL = os.path.join(RAIZ, "resultados", "S16_final", "test_final", "calif_gpt")
MODELO = "gpt-5"
ESFUERZO = "low"
PRECIO = {"entrada": 1.25, "cache": 0.125, "salida": 10.0}  # USD por millón; página oficial de gpt-5 (consultada 22 nov 2026)
URL = "https://api.openai.com/v1/chat/completions"

INSTRUCCION = """Eres un evaluador independiente y ciego de respuestas de asistentes de arquitectura de software.

Recibes la rúbrica completa (abajo) y, en el mensaje del usuario, UN ítem en JSON con `id_ciego`, `tarea`, `idioma`,
`pregunta`, `respuesta_referencia`, `puntos_clave`, `contexto` (solo en T2) y `respuesta`.

Califica el ítem con enteros de 0 a 5 en los tres ejes de la rúbrica: `correccion`, `viabilidad` y `alineacion`.
- Aplica los descriptores por nivel y la interpretación por tarea de la rúbrica.
- La alineación se califica contra los `puntos_clave` del ítem.
- En T2, la corrección es fidelidad al `contexto` entregado; si el contexto no alcanza y la respuesta lo reconoce, eso es correcto.
- En T4 la respuesta junta tres partes ([THEORY], [VIABILITY], [NEEDS]): califica el conjunto, que es lo que recibe el usuario.
- Si la respuesta viene en JSON, califica el contenido, no el formato (el formato se mide aparte).
- Califica el ítem por sí solo.
No sabes qué sistema produjo la respuesta y no debes intentar averiguarlo.
Devuelve solo el JSON pedido, con una justificación de una línea en español, sin guiones largos ni medios.

=== RÚBRICA ===
"""
ESQUEMA = {"type": "json_schema", "json_schema": {"name": "calificacion", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": ["correccion", "viabilidad", "alineacion", "justificacion"],
    "properties": {"correccion": {"type": "integer", "enum": [0, 1, 2, 3, 4, 5]},
                   "viabilidad": {"type": "integer", "enum": [0, 1, 2, 3, 4, 5]},
                   "alineacion": {"type": "integer", "enum": [0, 1, 2, 3, 4, 5]},
                   "justificacion": {"type": "string"}}}}}


def costo(u):
    pin = u.get("prompt_tokens", 0)
    cache = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
    out = u.get("completion_tokens", 0)
    return ((pin - cache) * PRECIO["entrada"] + cache * PRECIO["cache"] + out * PRECIO["salida"]) / 1e6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0, help="solo los primeros N ítems pendientes (piloto)")
    ap.add_argument("--tope-usd", type=float, default=5.0)
    ap.add_argument("--hilos", type=int, default=4)
    a = ap.parse_args()
    clave = io.open(os.path.expanduser(os.environ.get("OPENAI_KEY_FILE", "~/.clave_openai")), encoding="utf-8").read().strip()
    sistema = INSTRUCCION + io.open(os.path.join(RAIZ, "conjunto_evaluacion", "rubrica.md"), encoding="utf-8").read()
    os.makedirs(SAL, exist_ok=True)
    io.open(os.path.join(SAL, "prompt_sistema.txt"), "w", encoding="utf-8").write(sistema)
    sha = hashlib.sha256(sistema.encode("utf-8")).hexdigest()[:16]
    reg_p = os.path.join(SAL, "registro_llamadas.jsonl")
    hechos, gastado = {}, 0.0
    if os.path.exists(reg_p):  # reanudable
        for l in io.open(reg_p, encoding="utf-8"):
            d = json.loads(l)
            gastado += d.get("usd", 0.0)
            if d.get("nota"):
                hechos[d["id_ciego"]] = d["nota"]
    items = []
    for p in sorted(glob.glob(os.path.join(HOJAS, "hoja_lote*.json"))):
        lote = os.path.basename(p).split("hoja_")[1].split(".")[0]
        for it in json.load(io.open(p, encoding="utf-8")):
            items.append((lote, it))
    pend = [(l, it) for l, it in items if it["id_ciego"] not in hechos]
    if a.limite:
        pend = pend[:a.limite]
    print(f"modelo {MODELO} (reasoning_effort {ESFUERZO}), prompt de sistema sha256 {sha}; ítems {len(items)}, hechos "
          f"{len(hechos)}, a calificar {len(pend)}; gastado {gastado:.4f} USD de {a.tope_usd:.2f}")
    cand = threading.Lock()
    estado = {"gastado": gastado, "max_llamada": 0.03, "parado": False, "n": 0}
    s = requests.Session()

    def una(par):
        lote, it = par
        with cand:
            if estado["gastado"] + 2 * estado["max_llamada"] * a.hilos > a.tope_usd:
                estado["parado"] = True
                return
        cuerpo = {"model": MODELO, "reasoning_effort": ESFUERZO, "max_completion_tokens": 6000, "response_format": ESQUEMA,
                  "messages": [{"role": "system", "content": sistema},
                               {"role": "user", "content": json.dumps(it, ensure_ascii=False)}]}
        for intento in range(4):
            t0 = time.time()
            try:
                r = s.post(URL, json=cuerpo, headers={"Authorization": f"Bearer {clave}"}, timeout=300)
            except requests.RequestException as e:
                err, r = str(e)[:200], None
            if r is not None and r.status_code == 200:
                d = r.json()
                u = d.get("usage", {})
                usd = costo(u)
                try:
                    nota = json.loads(d["choices"][0]["message"]["content"])
                    nota = {"id_ciego": it["id_ciego"], **nota}
                except (KeyError, ValueError, TypeError):
                    nota = None
                fila = {"t": round(t0, 1), "id_ciego": it["id_ciego"], "lote": lote, "modelo": d.get("model"), "estado": 200,
                        "s": round(time.time() - t0, 2), "usage": u, "usd": round(usd, 6), "nota": nota,
                        "finish_reason": d["choices"][0].get("finish_reason")}
                with cand:
                    estado["gastado"] += usd
                    estado["max_llamada"] = max(estado["max_llamada"], usd)
                    estado["n"] += 1
                    io.open(reg_p, "a", encoding="utf-8").write(json.dumps(fila, ensure_ascii=False) + "\n")
                    if estado["n"] % 10 == 0:
                        print(f"  {estado['n']} llamadas, gastado {estado['gastado']:.4f} USD")
                return
            cod = r.status_code if r is not None else None
            err = (r.text[:300] if r is not None else err)
            with cand:
                io.open(reg_p, "a", encoding="utf-8").write(json.dumps(
                    {"t": round(t0, 1), "id_ciego": it["id_ciego"], "lote": lote, "estado": cod, "error": err, "usd": 0.0},
                    ensure_ascii=False) + "\n")
            if cod in (400, 401, 403, 404):
                return
            time.sleep(5 * (intento + 1))

    with ThreadPoolExecutor(a.hilos) as ex:
        list(ex.map(una, pend))
    # notas por lote, en el orden de la hoja
    hechos = {}
    for l in io.open(reg_p, encoding="utf-8"):
        d = json.loads(l)
        if d.get("nota"):
            hechos[d["id_ciego"]] = d["nota"]
    for p in sorted(glob.glob(os.path.join(HOJAS, "hoja_lote*.json"))):
        lote = os.path.basename(p).split("hoja_")[1].split(".")[0]
        notas = [hechos[it["id_ciego"]] for it in json.load(io.open(p, encoding="utf-8")) if it["id_ciego"] in hechos]
        json.dump(notas, io.open(os.path.join(SAL, f"calif_gpt5_{lote}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"FIN: {len(hechos)} de {len(items)} ítems calificados; gastado {estado['gastado']:.4f} USD"
          + ("; PARADO por el tope" if estado["parado"] else ""))


if __name__ == "__main__":
    main()
