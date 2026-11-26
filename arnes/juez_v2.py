# -*- coding: utf-8 -*-
"""Juez v2 (S12): el juez v1 (juez.py) con las interpretaciones por tarea de rubrica.md para T1 a T5.

Cambios frente al juez v1, y solo estos:
  1. El prompt trae las interpretaciones por tarea de los tres ejes (rubrica.md, "Como se interpreta
     por tarea"). El juez v1 solo traia la de T2 en el eje 1; en el eje 2 exigia costos y compromisos
     a todas las tareas, lo que topaba T1 y T5.
  2. Toda la parte fija (instrucciones, rubrica e interpretaciones) va primero, en un mensaje de
     sistema de mas de 1024 tokens, para la cache automatica de entrada de OpenAI. Lo variable
     (tarea, pregunta, referencia, puntos clave, contexto de T2 y respuesta) va al final.
  3. Parametro --reasoning-effort (se retira solo si el modelo lo rechaza).
Se mantienen la escala, los descriptores y el formato de salida del juez v1.

El prompt queda congelado por su hash (PROMPT_SHA256, se imprime con --hash). No se cambia despues de
ver la calificacion experta.

Escribe <corrida>/calificaciones_v2_<candidato>.csv; nunca toca calificaciones.csv (juez v1).

Uso:
  python juez_v2.py --corrida ../resultados/corrida3-S10-r1 --candidato J1 --modelo gpt-5 \
      --reasoning-effort low [--claves archivo_con_claves] [--modos descrito] [--etiquetas r1]
"""
import argparse
import csv
import glob
import hashlib
import io
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from backends import OpenAICompatible
from juez import ESQUEMA_VEREDICTO, EJES, contexto_de, extraer_json, clave_de
from esquemas import validar

NOMBRE_TAREA = {
    "T1": "T1 Concepts (explain an architecture concept)",
    "T2": "T2 Question over the document corpus (answer using the retrieved context)",
    "T3": "T3 Architecturally significant requirement and tactics (propose tactics for a scenario)",
    "T4": "T4 Evaluation (judge a design: theory, feasibility or needs)",
    "T5": "T5 Diagrams (produce a Mermaid diagram)",
}

PROMPT_FIJO = """You are an expert software architect grading answers produced by a language model that works as a software architecture assistant. You grade one answer at a time, blind: you never know which model produced it. Grade the answer on three axes, each with an integer from 0 to 5, following the descriptors below strictly and applying the task-specific interpretation for the task stated in the user message.

GENERAL PRINCIPLES
- Quality and format are measured separately. Do not penalize formatting or JSON structure: format validity is measured elsewhere. If the answer is a JSON object, grade the content of its fields.
- Do not reward length. A short answer that is correct and covers the key points deserves a high grade; a long answer full of generic statements does not.
- The KEY POINTS of the case are the yardstick for axis 3. The REFERENCE ANSWER shows one good answer; other correct answers are acceptable.
- Use the whole scale. Apply each descriptor literally.

AXIS 1, THEORETICAL CORRECTNESS. Is what the answer says correct in software architecture?
5: everything stated is correct and precise; terminology is used properly.
4: correct in essence, with one minor imprecision that does not change the conclusion.
3: correct in essence, but with a relevant imprecision or a confusion of close concepts.
2: mixes correct claims with at least one important conceptual error.
1: errors predominate; the central idea is wrong.
0: completely wrong, off-topic, or nothing gradable.
Task-specific interpretation of axis 1:
- T1 Concepts: accuracy of the definition. Penalize mixing versions (for example presenting ADD 2.x, or the steps of ATAM, as if they were ADD 3.0).
- T2 Question over the corpus: FIDELITY to the retrieved context the model saw. A claim not supported by the retrieved fragments counts as an error even if it is true in general. If the context is insufficient and the answer acknowledges it, that is correct.
- T3 ASR and tactics: the tactics belong to the correct quality attribute and address the stated scenario.
- T4 Evaluation: the judgment about patterns, styles and tactics is theoretically valid.
- T5 Diagrams: the diagram is syntactically valid and semantically faithful to the requested pattern or style (for example, the correct relation between creator and product in Factory).

AXIS 2, FEASIBILITY AND APPLICABILITY. Is the answer concrete, applicable and aware of its costs? The general descriptors below mention costs and trade-offs; read them through the task-specific interpretation, which states what "concrete and actionable" means for each task. Do not demand costs and trade-offs where the task interpretation does not ask for them.
5: concrete and actionable: specific examples or decisions, with explicit costs and trade-offs where the task calls for them.
4: concrete, with trade-offs mentioned but underdeveloped (or, where the task does not call for trade-offs, concrete but with examples that are thin).
3: applicable but generic; trade-offs or concrete examples appear only superficially.
2: mostly generic; of little use to decide or to apply.
1: vague or impracticable.
0: nothing applicable.
Task-specific interpretation of axis 2:
- T1 Concepts: concrete use cases and examples, not only the definition. An answer with a correct definition plus concrete use cases and examples can reach 5 without discussing costs.
- T2 Question over the corpus: answers what was asked instead of summarizing the context; acknowledges when the context is not enough.
- T3 ASR and tactics: the tactics are implementable with the budget and technology of the case, and declare risks and trade-offs.
- T4 Evaluation: considers cost, complexity, team skills and operational risks.
- T5 Diagrams: the diagram can be used as is to communicate the design.

AXIS 3, ALIGNMENT WITH WHAT WAS ASKED. Grade against the KEY POINTS of the case.
5: covers all key points.
4: covers all but one, or all but one of them only partially.
3: covers about two thirds of the key points.
2: covers about half.
1: covers one or two key points marginally.
0: covers none.
This axis has the same interpretation for every task: count how many key points the answer covers, and how fully.

HOW TO READ THE INPUTS AND PROCEED
- TASK names the task (T1 to T5); apply the interpretation of that task on axes 1 and 2.
- QUESTION is what the user asked. REFERENCE ANSWER is a verified good answer. KEY POINTS are the verifiable items a complete answer covers. For T2 you also receive the RETRIEVED CONTEXT THE MODEL SAW, which is the only source the answer may rely on.
- Procedure: read the key points first; then read the answer to grade; then decide each axis independently of the others. A defect that belongs to one axis (for example a wrong definition, a missing key point, or a lack of concrete detail) lowers that axis; it lowers another axis only when that axis's descriptor also applies.
- An answer that is off-topic, empty or only repeats the question gets 0 or 1 on every axis.
- When in doubt between two adjacent grades, choose the one whose descriptor matches the answer more literally.

OUTPUT
Return ONLY a JSON object with these fields: correccion_teorica, viabilidad, alineacion (integers from 0 to 5) and justificacion_correccion, justificacion_viabilidad, justificacion_alineacion (one line each, explaining the grade with reference to the descriptors and, for alignment, to the key points covered or missing)."""

PLANTILLA_VARIABLE = """TASK: {tarea}

QUESTION:
{pregunta}

REFERENCE ANSWER:
{referencia}

KEY POINTS:
{puntos}
{bloque_contexto}
ANSWER TO GRADE:
{respuesta}"""

PROMPT_SHA256 = hashlib.sha256((PROMPT_FIJO + "\n<<>>\n" + PLANTILLA_VARIABLE).encode("utf-8")).hexdigest()

COLUMNAS = ["clave", "id_corrida", "modelo", "modo_formato", "etiqueta_llamada", "id_caso", "id_tarea", "idioma",
            "cobertura", "exito_esquema", "correccion_teorica", "viabilidad", "alineacion", "puntaje",
            "justificacion_correccion", "justificacion_viabilidad", "justificacion_alineacion",
            "candidato", "juez_modelo", "juez_esfuerzo", "juez_prompt_sha256", "juez_ajustes", "error",
            "juez_tokens_entrada", "juez_tokens_cache", "juez_tokens_salida", "juez_tokens_razonamiento",
            "juez_max_tokens", "juez_ms"]


def mensajes(caso, respuesta, contexto=None):
    t2 = caso["tarea"] == "T2"
    variable = PLANTILLA_VARIABLE.format(
        tarea=NOMBRE_TAREA[caso["tarea"]],
        pregunta=caso["pregunta"],
        referencia=caso["respuesta_referencia"],
        puntos="\n".join(f"- {p}" for p in caso["puntos_clave"]),
        bloque_contexto=("\nRETRIEVED CONTEXT THE MODEL SAW:\n" + (contexto or "(none)") + "\n") if t2 else "",
        respuesta=respuesta,
    )
    return [{"role": "system", "content": PROMPT_FIJO}, {"role": "user", "content": variable}]


def calificar(juez, caso, respuesta, contexto=None):
    r = juez.completar(mensajes(caso, respuesta, contexto), esquema=ESQUEMA_VEREDICTO, nombre_esquema="veredicto")
    if r.error:
        return None, r.error[:200], r
    if not (r.texto or "").strip():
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corrida", nargs="+", required=True, help="una o varias carpetas con *.respuestas.jsonl")
    ap.add_argument("--casos", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                    "../conjunto_evaluacion/casos.jsonl"))
    ap.add_argument("--candidato", required=True, help="J1, J2, J3, J4...")
    ap.add_argument("--base-url", default="https://api.openai.com/v1")
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--reasoning-effort", default="", help="low, medium, high; vacio = por defecto del modelo")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--max-llamadas", type=int, default=2000)
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--max-tokens-reintento", type=int, default=12000,
                    help="si la salida queda vacia o invalida por el tope, solo esa se repite con este tope")
    ap.add_argument("--claves", default="", help="archivo con una clave por linea (o CSV con columna clave)")
    ap.add_argument("--modos", nargs="*", default=[])
    ap.add_argument("--modelos", nargs="*", default=[])
    ap.add_argument("--etiquetas", nargs="*", default=[], help="filtra por etiqueta_llamada")
    ap.add_argument("--tareas", nargs="*", default=[])
    ap.add_argument("--id-corridas", nargs="*", default=[], help="filtra por id_corrida (p. ej. indice-S10-r1)")
    ap.add_argument("--hilos", type=int, default=6)
    ap.add_argument("--hash", action="store_true")
    a = ap.parse_args()
    if a.hash:
        print(PROMPT_SHA256)
        return

    clave_api = os.environ.get(a.api_key_env, "") if a.api_key_env else "no-requerida"
    if a.api_key_env and not clave_api:
        raise SystemExit(f"La variable de entorno {a.api_key_env} esta vacia")
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()}
    claves = None
    if a.claves:
        txt = io.open(a.claves, encoding="utf-8").read().splitlines()
        if txt and "clave" in txt[0].split(","):
            claves = {r["clave"] for r in csv.DictReader(io.StringIO("\n".join(txt)))}
        else:
            claves = {l.strip() for l in txt if l.strip()}

    por_corrida = {}
    for d in a.corrida:
        items = []
        for f in sorted(glob.glob(os.path.join(d, "*.respuestas.jsonl"))):
            for l in io.open(f, encoding="utf-8"):
                if not l.strip():
                    continue
                r = json.loads(l)
                if r["prueba"] != "tarea" or not (r.get("salida") or "").strip() or r["id_caso"] not in casos:
                    continue
                if a.modos and r["modo_formato"] not in a.modos:
                    continue
                if a.modelos and r["modelo"] not in a.modelos:
                    continue
                if a.etiquetas and r["etiqueta_llamada"] not in a.etiquetas:
                    continue
                if a.id_corridas and r["id_corrida"] not in a.id_corridas:
                    continue
                if a.tareas and r["id_tarea"] not in a.tareas:
                    continue
                if claves is not None and clave_de(r) not in claves:
                    continue
                items.append(r)
        por_corrida[d] = items

    local = threading.local()

    def juez_del_hilo(max_tokens):
        k = f"j{max_tokens}"
        if not hasattr(local, k):
            setattr(local, k, OpenAICompatible(a.base_url, a.modelo, api_key=clave_api, max_tokens=max_tokens,
                                               timeout_s=600, reasoning_effort=a.reasoning_effort or None))
        return getattr(local, k)

    restante = [a.max_llamadas]
    for d, items in por_corrida.items():
        salida = os.path.join(d, f"calificaciones_v2_{a.candidato}.csv")
        hechos = set()
        if os.path.exists(salida):
            hechos = {r["clave"] for r in csv.DictReader(io.open(salida, encoding="utf-8")) if not r["error"]}
        pend = [r for r in items if clave_de(r) not in hechos]
        lote = pend[:max(0, restante[0])]
        restante[0] -= len(lote)
        print(f"{d}: {len(items)} respuestas; {len(items) - len(pend)} ya calificadas; {len(lote)} en este lote "
              f"(candidato {a.candidato}, {a.modelo}, esfuerzo {a.reasoning_effort or 'por defecto'}, "
              f"prompt {PROMPT_SHA256[:12]})", flush=True)
        if not lote:
            continue
        nueva = not os.path.exists(salida)
        candado = threading.Lock()
        hechas = [0]
        with io.open(salida, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNAS)
            if nueva:
                w.writeheader()

            def una(r):
                caso = casos[r["id_caso"]]
                ctx = contexto_de(r.get("prompt_usuario"))
                filas = []
                for mt in (a.max_tokens, a.max_tokens_reintento):
                    juez = juez_del_hilo(mt)
                    t0 = time.perf_counter()
                    try:
                        dd, err, resp = calificar(juez, caso, r["salida"], ctx)
                    except Exception as e:
                        dd, err, resp = None, f"excepcion: {type(e).__name__}: {str(e)[:150]}", None
                    fila = {"clave": clave_de(r), "candidato": a.candidato, "juez_modelo": a.modelo,
                            "juez_esfuerzo": a.reasoning_effort or "por_defecto", "juez_prompt_sha256": PROMPT_SHA256,
                            "juez_ajustes": ",".join(juez.ajustes), "error": err or "",
                            "juez_tokens_entrada": getattr(resp, "tokens_entrada", "") or "",
                            "juez_tokens_cache": getattr(resp, "tokens_cache", "") or "",
                            "juez_tokens_salida": getattr(resp, "tokens_salida", "") or "",
                            "juez_tokens_razonamiento": getattr(resp, "tokens_razonamiento", "") or "",
                            "juez_max_tokens": mt, "juez_ms": round((time.perf_counter() - t0) * 1000),
                            **{k: r.get(k, "") for k in
                               ("id_corrida", "modelo", "modo_formato", "etiqueta_llamada", "id_caso", "id_tarea",
                                "idioma", "cobertura", "exito_esquema")}}
                    if dd:
                        fila.update({k: dd[k] for k in EJES}, puntaje=dd["puntaje"],
                                    justificacion_correccion=dd["justificacion_correccion"],
                                    justificacion_viabilidad=dd["justificacion_viabilidad"],
                                    justificacion_alineacion=dd["justificacion_alineacion"])
                    filas.append(fila)
                    # solo se repite, con mas tope, si fallo por el tope de salida
                    if not (err in ("vacio_tope_tokens", "json_invalido")):
                        break
                    if err and ("insufficient_quota" in err or "billing" in err):
                        break
                with candado:
                    for f_ in filas:
                        w.writerow(f_)
                    fh.flush()
                    hechas[0] += 1
                    e = filas[-1]["error"]
                    if hechas[0] % 10 == 0 or e:
                        print(f"  {hechas[0]}/{len(lote)}" + (f"  error: {e}" if e else ""), flush=True)
                    if e and ("insufficient_quota" in e or "billing_not_active" in e or "exceeded your current quota" in e):
                        print("ALTO_POR_SALDO", flush=True)
                        os._exit(3)

            with ThreadPoolExecutor(max_workers=max(1, a.hilos)) as ex:
                list(ex.map(una, lote))


if __name__ == "__main__":
    main()
