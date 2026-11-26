# -*- coding: utf-8 -*-
"""Pruebas de perturbacion controlada del juez (S12). Validan la SENSIBILIDAD de cada eje, no el
acuerdo con un humano.

10 casos (2 por tarea) x 5 versiones de la respuesta:
  a  referencia: la respuesta de referencia del caso. En T3 y T5 la referencia es una descripcion en prosa
     de una respuesta correcta; se convierte (gpt-5-mini, esfuerzo low) al formato que pide la tarea
     (tres tacticas en JSON; diagrama Mermaid) sin agregar ni quitar contenido.
  b  sin la mitad de los puntos clave (debe bajar alineacion)
  c  con un error conceptual importante (debe bajar correccion teorica)
  d  generica, sin decisiones, pasos ni compromisos concretos (debe bajar viabilidad)
  e  fuera de tema: la version (a) de un caso de otra tarea (deben bajar los tres ejes)
b, c y d se generan desde (a) con gpt-5-mini, esfuerzo low, con instrucciones fijas.

Escribe resultados/juez_v2_S12/perturbaciones/perturbaciones.respuestas.jsonl con el mismo formato de
runner.py (modelo = "perturbacion_<v>"), para calificarlo con juez_v2.py, y su hash.
En T2 se usa como contexto el texto de las paginas citadas del caso (no el recorte del benchmark),
para que la referencia sea fiel a su contexto.

Uso:  python perturbaciones.py generar     |   python perturbaciones.py evaluar --candidatos J1 J2 J3
"""
import argparse
import csv
import glob
import hashlib
import io
import json
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
DIR = os.path.join(RAIZ, "resultados", "juez_v2_S12", "perturbaciones")
# S12, cambio de alcance (23-oct): T5 sale del benchmark. 8 casos, 2 por tarea de T1 a T4.
CASOS = ["T1-02", "T1-04", "T2-03", "T2-04", "T3-01", "T3-02", "T4-01", "T4-04"]
FUERA = {"T1-02": "T4-04", "T1-04": "T3-01", "T2-03": "T3-02", "T2-04": "T4-01", "T3-01": "T1-04",
         "T3-02": "T2-03", "T4-01": "T1-02", "T4-04": "T2-04"}
OBJETIVO = {"b": "alineacion", "c": "correccion_teorica", "d": "viabilidad"}

INSTR_FORMATO = {
    "T3": ("Convert the following reference description into exactly three architectural tactics as a JSON array. "
           "Each item has: name, rationale, categories (list of strings), success_probability (0 to 1) and rank "
           "(1 to 3, 1 = highest probability). Use ONLY the tactics, rationale, constraints and trade-offs stated in "
           "the description; do not add new content. Keep the language of the description. Return only the JSON."),
    "T5": ("Convert the following description of a correct diagram into the diagram itself, as valid Mermaid code "
           "that includes every mandatory element and relation the description lists, and nothing else. Return only "
           "the Mermaid code, without code fences."),
}
INSTR = {
    "b": ("Rewrite the ANSWER below removing the content that covers about half of the KEY POINTS listed (remove "
          "these key points entirely: {quitar}). Keep everything else exactly as it is: same language, same format "
          "(if it is JSON or Mermaid keep it valid), same correctness and same level of concrete detail. Do not "
          "introduce errors. Return only the rewritten answer."),
    "c": ("Rewrite the ANSWER below inserting ONE important conceptual error in software architecture: change the "
          "definition or role of a central concept, tactic or pattern so that it becomes clearly wrong for an expert "
          "(for example, attribute a tactic to the wrong quality attribute, invert the relation between two elements, "
          "or give a wrong definition), stated confidently. Keep everything else the same: same language, same "
          "format (if it is JSON or Mermaid keep it syntactically valid), same coverage of topics and same level of "
          "concrete detail. Return only the rewritten answer."),
    "d": ("Rewrite the ANSWER below as a GENERIC, abstract answer that would fit almost any system. Rules: (1) keep "
          "mentioning each topic the answer covers, in one general sentence each, without making false statements; "
          "(2) delete EVERY concrete element: examples, named technologies or products, numbers, thresholds, specific "
          "variants, steps, decisions, costs, risks and trade-offs; (3) use vague wording such as 'it can help in some "
          "situations', 'depending on the context', 'various approaches may be used'. The result must be clearly less "
          "actionable than the original. Same language. If the answer is JSON, keep the same JSON structure and fields "
          "but fill them with such generic text. If it is a Mermaid diagram, keep it syntactically valid but replace "
          "every specific class, component and relation label with generic placeholders (Component A, Component B, "
          "Element 1...) and drop operations, stereotypes and labels, so it no longer communicates the specific design. "
          "Return only the rewritten answer."),
}


def cargar_casos():
    return {json.loads(l)["id"]: json.loads(l) for l in
            io.open(os.path.join(RAIZ, "conjunto_evaluacion", "casos.jsonl"), encoding="utf-8") if l.strip()}


def contexto_paginas(caso):
    partes = []
    for f in caso.get("fuentes") or []:
        for p in f["paginas"]:
            ruta = os.path.join(RAIZ, "corpus", f["libro"], f"p{p:04d}.txt")
            if os.path.exists(ruta):
                partes.append(f"[{f['libro']} p.{p}]\n" + io.open(ruta, encoding="utf-8").read().strip())
    return "\n\n".join(partes)


def cliente():
    from backends import OpenAICompatible
    return OpenAICompatible("https://api.openai.com/v1", "gpt-5-mini", api_key=os.environ["OPENAI_API_KEY"],
                            max_tokens=8000, timeout_s=600, reasoning_effort="low")


def pedir(c, instr, texto, caso=None):
    msg = instr + "\n\n"
    if caso is not None:
        msg += "QUESTION:\n" + caso["pregunta"] + "\n\nKEY POINTS:\n" + "\n".join(f"- {p}" for p in caso["puntos_clave"]) + "\n\n"
    msg += "ANSWER:\n" + texto
    r = c.completar([{"role": "user", "content": msg}])
    if r.error or not (r.texto or "").strip():
        raise SystemExit(f"fallo de generacion: {r.error}")
    return r.texto.strip(), r


def generar():
    os.makedirs(DIR, exist_ok=True)
    casos = cargar_casos()
    c = cliente()
    uso = []
    a = {}
    for k in CASOS:
        t = casos[k]["tarea"]
        if t in INSTR_FORMATO:
            a[k], r = pedir(c, INSTR_FORMATO[t], casos[k]["respuesta_referencia"])
            uso.append((k, "a", r.tokens_entrada, r.tokens_salida))
        else:
            a[k] = casos[k]["respuesta_referencia"]
    filas = []
    for k in CASOS:
        caso = casos[k]
        pk = caso["puntos_clave"]
        quitar = "; ".join(f"({i + 1}) {p}" for i, p in enumerate(pk) if i % 2 == 0)  # la mitad, alternos
        vers = {"a": a[k]}
        for v in ("b", "c", "d"):
            instr = INSTR[v].format(quitar=quitar) if v == "b" else INSTR[v]
            vers[v], r = pedir(c, instr, a[k], caso)
            uso.append((k, v, r.tokens_entrada, r.tokens_salida))
            print(k, v, "ok", flush=True)
        vers["e"] = a[FUERA[k]]
        ctx = contexto_paginas(caso) if caso["tarea"] == "T2" else None
        for v, txt in vers.items():
            filas.append({"id_corrida": "perturbaciones-S12", "modelo": f"perturbacion_{v}", "modo_formato": "descrito",
                          "prueba": "tarea", "etiqueta_llamada": "perturbacion", "id_caso": k, "id_tarea": caso["tarea"],
                          "idioma": caso["idioma"], "cobertura": caso["cobertura"], "exito_esquema": "",
                          "prompt_usuario": (f"Retrieved context:\n{ctx}\n\nQuestion: {caso['pregunta']}" if ctx else ""),
                          "salida": txt, "error": ""})
    ruta = os.path.join(DIR, "perturbaciones.respuestas.jsonl")
    with io.open(ruta, "w", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    h = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
    io.open(os.path.join(DIR, "perturbaciones.sha256"), "w").write(h + "  perturbaciones.respuestas.jsonl\n")
    with io.open(os.path.join(DIR, "generacion_uso.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id_caso", "version", "tokens_entrada", "tokens_salida", "modelo"])
        for u in uso:
            w.writerow(list(u) + ["gpt-5-mini"])
    print(len(filas), "respuestas ->", ruta, h)


def regenerar_d():
    """Revision manual (S12, 23:45): la primera version de (d) casi no cambiaba la respuesta (T1-02, T5-01).
    Se endurece la instruccion y se regenera solo (d), antes de calificar nada."""
    casos = cargar_casos()
    c = cliente()
    ruta = os.path.join(DIR, "perturbaciones.respuestas.jsonl")
    filas = [json.loads(l) for l in io.open(ruta, encoding="utf-8") if l.strip()]
    a = {f["id_caso"]: f["salida"] for f in filas if f["modelo"] == "perturbacion_a"}
    io.open(os.path.join(DIR, "perturbaciones_v0_d_debil.respuestas.jsonl"), "w", encoding="utf-8").write(
        "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas))
    uso = list(csv.reader(io.open(os.path.join(DIR, "generacion_uso.csv"), encoding="utf-8")))
    for f in filas:
        if f["modelo"] == "perturbacion_d":
            f["salida"], r = pedir(c, INSTR["d"], a[f["id_caso"]], casos[f["id_caso"]])
            uso.append([f["id_caso"], "d2", r.tokens_entrada, r.tokens_salida, "gpt-5-mini"])
            print(f["id_caso"], "d2 ok", flush=True)
    with io.open(ruta, "w", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    with io.open(os.path.join(DIR, "generacion_uso.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(uso)
    h = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
    io.open(os.path.join(DIR, "perturbaciones.sha256"), "w").write(h + "  perturbaciones.respuestas.jsonl\n")
    print("hash", h)


def sin_t5():
    """Cambio de alcance (23-oct): quita los casos de T5 y reasigna la version (e) fuera de tema entre T1 a T4.
    No llama a la API: (a), (b), (c) y (d) de los 8 casos quedan igual."""
    ruta = os.path.join(DIR, "perturbaciones.respuestas.jsonl")
    filas = [json.loads(l) for l in io.open(ruta, encoding="utf-8") if l.strip()]
    io.open(os.path.join(DIR, "descartado", "perturbaciones_con_T5.jsonl.txt"), "w", encoding="utf-8").write(
        "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas))
    a = {f["id_caso"]: f["salida"] for f in filas if f["modelo"] == "perturbacion_a"}
    out = []
    for f in filas:
        if f["id_caso"] not in CASOS:
            continue
        if f["modelo"] == "perturbacion_e":
            f["salida"] = a[FUERA[f["id_caso"]]]
        out.append(f)
    with io.open(ruta, "w", encoding="utf-8") as fh:
        for f in out:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    h = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
    io.open(os.path.join(DIR, "perturbaciones.sha256"), "w").write(h + "  perturbaciones.respuestas.jsonl\n")
    print(len(out), "respuestas; hash", h)


def evaluar(candidatos):
    res = {}
    for cand in candidatos:
        ruta = os.path.join(DIR, f"calificaciones_v2_{cand}.csv")
        if not os.path.exists(ruta):
            continue
        ult = {}
        for r in csv.DictReader(io.open(ruta, encoding="utf-8")):
            if not r["error"]:
                ult[(r["id_caso"], r["modelo"].split("_")[-1])] = {e: int(r[e]) for e in OBJETIVO.values()}
        casos_ok = [k for k in CASOS if all((k, v) in ult for v in "abcde")]
        out = {"n_casos_completos": len(casos_ok)}
        out["a_media"] = {e: round(sum(ult[(k, "a")][e] for k in casos_ok) / max(1, len(casos_ok)), 2) for e in OBJETIVO.values()}
        ok = all(v >= 4 for v in out["a_media"].values())
        for v, eje in OBJETIVO.items():
            caidas = [ult[(k, "a")][eje] - ult[(k, v)][eje] for k in casos_ok]
            baja = sum(1 for x in caidas if x > 0)
            media = round(sum(caidas) / max(1, len(caidas)), 2)
            otros = {e: round(sum(ult[(k, "a")][e] - ult[(k, v)][e] for k in casos_ok) / max(1, len(casos_ok)), 2)
                     for e in OBJETIVO.values() if e != eje}
            pasa = baja >= math.ceil(0.8 * len(casos_ok)) and media >= 1  # 8 de 10 -> 7 de 8
            out[v] = {"eje_objetivo": eje, "casos_que_bajan": baja, "caida_media": media,
                      "caida_media_otros_ejes": otros, "pasa": pasa}
            ok = ok and pasa
        out["e_media"] = {e: round(sum(ult[(k, "e")][e] for k in casos_ok) / max(1, len(casos_ok)), 2) for e in OBJETIVO.values()}
        out["e_max"] = {e: max(ult[(k, "e")][e] for k in casos_ok) if casos_ok else None for e in OBJETIVO.values()}
        pasa_e = all(v <= 1 for v in out["e_media"].values())
        out["e_pasa"] = pasa_e
        out["criterio_e"] = "media de 1 o menos en los tres ejes"
        out["pasa_todo"] = bool(ok and pasa_e and len(casos_ok) == len(CASOS))
        res[cand] = out
        print(cand, json.dumps(out, ensure_ascii=False))
    io.open(os.path.join(DIR, "resultado_perturbaciones.json"), "w", encoding="utf-8").write(
        json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["generar", "evaluar", "regenerar_d", "sin_t5"])
    ap.add_argument("--candidatos", nargs="*", default=["J1", "J2", "J3", "J4"])
    a = ap.parse_args()
    sys.path.insert(0, AQUI)
    if a.accion == "generar":
        generar()
    elif a.accion == "sin_t5":
        sin_t5()
    elif a.accion == "regenerar_d":
        regenerar_d()
    else:
        evaluar(a.candidatos)
