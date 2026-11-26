# -*- coding: utf-8 -*-
"""Juez automatico de calidad (LLM as a judge) con la rubrica de conjunto_evaluacion/rubrica.md.

Califica cada respuesta de TAREA (no el clasificador) en tres ejes de 0 a 5: correccion teorica,
viabilidad y alineacion con los puntos clave del caso. Lee las salidas completas que escribe
runner.py en <corrida>/*.respuestas.jsonl y escribe <corrida>/calificaciones.csv.

- Ciego: el juez nunca ve que modelo produjo la respuesta.
- Reanudable: si calificaciones.csv ya existe, salta lo calificado.
- Tope de gasto: --max-llamadas detiene el juez al llegar al limite.
- La clave se lee de una variable de entorno y nunca se imprime.

El juez solo se acepta como medida de calidad si su acuerdo con calificacion experta alcanza
kappa ponderada de 0.6 o mas en cada eje (ver validacion_juez.py).

Uso:
  python juez.py --corrida ../resultados/<corrida> --casos ../conjunto_evaluacion/casos.jsonl \
      --base-url https://api.openai.com/v1 --modelo <modelo> --api-key-env OPENAI_API_KEY
"""
import argparse
import csv
import glob
import io
import json
import os
import re
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from backends import OpenAICompatible
from esquemas import validar

ESQUEMA_VEREDICTO = {
    "type": "object",
    "properties": {
        "correccion_teorica": {"type": "integer"},
        "viabilidad": {"type": "integer"},
        "alineacion": {"type": "integer"},
        "justificacion_correccion": {"type": "string"},
        "justificacion_viabilidad": {"type": "string"},
        "justificacion_alineacion": {"type": "string"},
    },
    "required": ["correccion_teorica", "viabilidad", "alineacion",
                 "justificacion_correccion", "justificacion_viabilidad", "justificacion_alineacion"],
}

PROMPT = """You are grading an answer produced by a language model for a software architecture assistant.
Grade it on three axes, each with an integer from 0 to 5, following these descriptors strictly.

AXIS 1, theoretical correctness: 5 all claims correct and precise; 4 correct with one minor imprecision;
3 correct in essence but with a relevant imprecision or confusion of close concepts; 2 mixes correct claims
with at least one important conceptual error; 1 mostly wrong; 0 wrong, off-topic or empty.
{nota_fidelidad}
AXIS 2, feasibility and applicability: 5 concrete and actionable with explicit costs and trade-offs; 4 concrete,
trade-offs mentioned but underdeveloped; 3 applicable but generic; 2 mostly generic; 1 vague; 0 nothing applicable.

AXIS 3, alignment: grade against the KEY POINTS. 5 all covered; 4 all but one, or one only partially;
3 about two thirds; 2 about half; 1 one or two marginally; 0 none.

Do not reward length. Do not penalize formatting or JSON structure: format is measured separately.
If the answer is a JSON object, grade the content of its fields.

QUESTION:
{pregunta}

REFERENCE ANSWER:
{referencia}

KEY POINTS:
{puntos}
{bloque_contexto}
ANSWER TO GRADE:
{respuesta}

Return ONLY a JSON object with correccion_teorica, viabilidad, alineacion (integers 0-5) and a one-line
justification for each axis."""

EJES = ("correccion_teorica", "viabilidad", "alineacion")
COLUMNAS = ["clave", "id_corrida", "modelo", "modo_formato", "etiqueta_llamada", "id_caso", "id_tarea", "idioma",
            "cobertura", "exito_esquema", "correccion_teorica", "viabilidad", "alineacion", "puntaje",
            "justificacion_correccion", "justificacion_viabilidad", "justificacion_alineacion",
            "juez_modelo", "juez_ajustes", "error", "juez_tokens_entrada", "juez_tokens_salida", "juez_ms"]


def contexto_de(prompt_usuario):
    """Extrae los fragmentos que vio el modelo en T2, del prompt que se le envio."""
    if not prompt_usuario:
        return None
    m = re.search(r"Retrieved context:\n(.*?)\n\nQuestion:", prompt_usuario, flags=re.S)
    return m.group(1) if m else None


def construir_prompt(caso, respuesta, contexto=None):
    t2 = caso["tarea"] == "T2"
    return PROMPT.format(
        nota_fidelidad=("For this task, axis 1 measures FIDELITY to the retrieved context: a claim not supported "
                        "by the context counts as an error even if true in general. Acknowledging that the context "
                        "is insufficient is correct.\n") if t2 else "",
        pregunta=caso["pregunta"],
        referencia=caso["respuesta_referencia"],
        puntos="\n".join(f"- {p}" for p in caso["puntos_clave"]),
        bloque_contexto=("\nRETRIEVED CONTEXT THE MODEL SAW:\n" + (contexto or "(none)") + "\n") if t2 else "",
        respuesta=respuesta,
    )


def extraer_json(texto):
    s = (texto or "").strip()
    for intento in (s, re.sub(r"^```(?:json)?\s*|\s*```$", "", s)):
        try:
            return json.loads(intento)
        except (json.JSONDecodeError, ValueError):
            pass
    i, j = s.find("{"), s.rfind("}")
    if i != -1 and j > i:
        try:
            return json.loads(s[i:j + 1])
        except (json.JSONDecodeError, ValueError):
            return None
    return None


def calificar(juez, caso, respuesta, contexto=None):
    """Devuelve (veredicto, error, respuesta_cruda). La respuesta cruda trae los tokens del juez."""
    r = juez.completar([{"role": "user", "content": construir_prompt(caso, respuesta, contexto)}],
                       esquema=ESQUEMA_VEREDICTO, nombre_esquema="veredicto")
    if r.error:
        return None, r.error[:200], r
    if not (r.texto or "").strip():
        # Los modelos de razonamiento gastan el tope de salida pensando y pueden no emitir texto
        return None, "vacio_tope_tokens", r
    d = extraer_json(r.texto)
    if d is None:
        return None, "json_invalido", r
    errs = validar(d, ESQUEMA_VEREDICTO)
    if errs:
        return None, "; ".join(errs)[:200], r
    if not all(0 <= int(d[k]) <= 5 for k in EJES):
        return None, "fuera_de_rango", r
    d["puntaje"] = round(sum(int(d[k]) for k in EJES) / 3, 3)
    return d, None, r


def clave_de(r):
    return "|".join([r["id_corrida"], r["modelo"], r["modo_formato"], r["id_caso"], r["etiqueta_llamada"]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corrida", required=True, help="carpeta con *.respuestas.jsonl")
    ap.add_argument("--casos", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--max-llamadas", type=int, default=2000, help="tope de llamadas al juez en esta ejecucion")
    ap.add_argument("--max-tokens", type=int, default=1500)
    ap.add_argument("--salida", default="")
    ap.add_argument("--hilos", type=int, default=1,
                    help="llamadas concurrentes al juez (cada hilo con su propio cliente)")
    a = ap.parse_args()

    clave_api = os.environ.get(a.api_key_env, "") if a.api_key_env else "no-requerida"
    if a.api_key_env and not clave_api:
        raise SystemExit(f"La variable de entorno {a.api_key_env} esta vacia")
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()}
    local = threading.local()

    def juez_del_hilo():
        # Un cliente por hilo: la sesion HTTP y los ajustes aprendidos no se comparten entre hilos
        if not hasattr(local, "juez"):
            local.juez = OpenAICompatible(a.base_url, a.modelo, api_key=clave_api, max_tokens=a.max_tokens,
                                          timeout_s=300)
        return local.juez

    items = []
    for f in sorted(glob.glob(os.path.join(a.corrida, "*.respuestas.jsonl"))):
        for l in io.open(f, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                if r["prueba"] == "tarea" and (r.get("salida") or "").strip():
                    items.append(r)
    salida = a.salida or os.path.join(a.corrida, "calificaciones.csv")
    hechos = set()
    if os.path.exists(salida):
        hechos = {r["clave"] for r in csv.DictReader(io.open(salida, encoding="utf-8")) if not r["error"]}
    pendientes = [r for r in items if clave_de(r) not in hechos]
    print(f"{len(items)} respuestas de tarea; {len(hechos)} ya calificadas; {len(pendientes)} pendientes; "
          f"tope {a.max_llamadas}", flush=True)

    nueva = not os.path.exists(salida)
    lote = [r for r in pendientes[:a.max_llamadas] if r["id_caso"] in casos]
    candado = threading.Lock()
    hechas = [0]
    with io.open(salida, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        if nueva:
            w.writeheader()

        def una(r):
            juez = juez_del_hilo()
            t0 = time.perf_counter()
            try:
                d, err, resp = calificar(juez, casos[r["id_caso"]], r["salida"], contexto_de(r.get("prompt_usuario")))
            except Exception as e:  # un fallo aislado no debe detener a los demas hilos
                d, err, resp = None, f"excepcion: {type(e).__name__}: {str(e)[:150]}", None
            fila = {"clave": clave_de(r), "juez_modelo": a.modelo, "juez_ajustes": ",".join(juez.ajustes),
                    "error": err or "", "juez_tokens_entrada": getattr(resp, "tokens_entrada", "") or "",
                    "juez_tokens_salida": getattr(resp, "tokens_salida", "") or "",
                    "juez_ms": round((time.perf_counter() - t0) * 1000),
                    **{k: r.get(k, "") for k in
                       ("id_corrida", "modelo", "modo_formato", "etiqueta_llamada", "id_caso", "id_tarea", "idioma",
                        "cobertura", "exito_esquema")}}
            if d:
                fila.update({k: d[k] for k in EJES}, puntaje=d["puntaje"],
                            justificacion_correccion=d["justificacion_correccion"],
                            justificacion_viabilidad=d["justificacion_viabilidad"],
                            justificacion_alineacion=d["justificacion_alineacion"])
            with candado:
                w.writerow(fila)
                fh.flush()
                hechas[0] += 1
                n = hechas[0]
                if n % 10 == 0 or err:
                    print(f"  {n}/{len(lote)}" + (f"  error: {err}" if err else ""), flush=True)

        with ThreadPoolExecutor(max_workers=max(1, a.hilos)) as ex:
            list(ex.map(una, lote))
    if len(pendientes) > a.max_llamadas:
        print(f"ATENCION: quedaron {len(pendientes) - a.max_llamadas} sin calificar por el tope de llamadas")

    # resumen por modelo y modo, y por cobertura
    ultimas = {}
    for r in csv.DictReader(io.open(salida, encoding="utf-8")):
        if not r["error"]:
            ultimas[r["clave"]] = r
    filas = list(ultimas.values())
    agg = defaultdict(list)
    for r in filas:
        agg[(r["modelo"], r["modo_formato"])].append(r)
    print("\nPuntaje medio por configuracion (0 a 5):")
    for (m, modo), rs in sorted(agg.items()):
        med = {k: sum(float(x[k]) for x in rs) / len(rs) for k in EJES + ("puntaje",)}
        print(f"  {m:28s} {modo:12s} n={len(rs):3d}  correccion={med['correccion_teorica']:.2f}  "
              f"viabilidad={med['viabilidad']:.2f}  alineacion={med['alineacion']:.2f}  total={med['puntaje']:.2f}")


if __name__ == "__main__":
    main()
