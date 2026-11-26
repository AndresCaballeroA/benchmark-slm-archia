# -*- coding: utf-8 -*-
"""S14 mejora maxima: corre runner.py sobre cualquier archivo de casos con una configuracion de palancas.

La configuracion base reproduce la optima (correr_optima.py --recuperacion local): qwen2.5:7b-instruct-q4_K_M,
descrito con reintento retro, salida maxima 2048, contexto 8192 (fijado en el servidor), temperatura 0, semilla 42;
T1, T3 y T4 con los prompts de ArchIA (prompts.py) y T2 con prompt_t2 sobre los fragmentos de --contextos.

Las palancas se activan en el JSON de configuracion (ver PALANCAS); runner.py y prompts.py no se tocan en disco:
se reemplaza en memoria prompts.construir_llamadas, igual que en correr_optima.py.

Uso:
  python correr_s14.py --config ../resultados/S14_mejora/palancas/base.json --casos ../resultados/S14_mejora/dev/dev.jsonl \
      --salida-dir ../resultados/S14_mejora/palancas/base/dev-r1
"""
import argparse
import csv
import hashlib
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import prompts  # noqa: E402
import runner  # noqa: E402
from experimento_recorte import prompt_t2  # noqa: E402

PALANCAS = {
    "modelo": "qwen2.5:7b-instruct-q4_K_M",
    "contextos": "",          # JSON id_caso -> {"fragmentos": [...]} (T2 en la base; mas tareas con L2)
    "rag_tareas": ["T2"],     # L2: tareas que reciben contexto
    "posproceso_archia_t3": False,  # L10: en T3, extract_json_array + normalize_tactics_json de ArchIA antes de validar
    "refuerzo_formato": False,  # L9: reglas de formato al final de cada llamada con esquema (modo descrito)
    "registrar_validacion": False,  # guarda cada validacion (texto, categoria, errores) en validaciones.jsonl
    "instr_ctx_tareas": {},   # L2c: tarea -> "general" (si el libro no lo cubre, lo dice y responde con conocimiento general)
    "prompt_t2": "optima",    # optima (experimento_recorte.prompt_t2) | l2 (instruccion con citas [libro p.N])
    "sistema_por_tarea": False,  # L3: True (todas) o lista de tareas
    "dos_pasos": [],          # L5: tareas JSON que primero redactan en texto y luego convierten a JSON
    "fewshot": "",            # L4: JSON id_tarea (o "T4:theory_tool") -> lista de pares (usuario, asistente) del dev
    "contextos_ref": "",      # L2b: JSON id_caso -> {"fragmentos": [...]} con consulta reescrita y sin umbral
    "rag_ref_tareas": [],     # L2b: tareas que reciben el contexto de referencia (T3, T4)
    "post_rangos": False,     # L8: T3, reordena los rangos por success_probability (determinista)
    "cove": [],               # L6: tareas con Chain-of-Verification con RAG (requiere el venv rag312)
    "cove_config_l1": "",     # L6: config de recuperacion (recuperacion/config_l1.json)
    "prompt_t1": "",          # S17 L11: "rubrica" = guía de contenido por campo del investigatorSchema, desde la rúbrica
    "largo_t1": [],           # S17 L15: [min, max] palabras en total en los tres campos de T1
    "contextos_t1": "",       # S17 L12: JSON id_caso -> {"fragmentos": [...]} solo para T1 (recuperación propia de T1)
    "sin_contexto_t1": "",    # S17 L12: "omitir" = si T1 no recibe pasajes, no se agrega bloque de contexto ni instrucción
    "bon": [],                # L7: tareas con Best-of-N (candidato voraz + N-1 muestras), elige un selector abierto
    "bon_n": 4,
    "bon_temperatura": 0.7,   # parametros de muestreo recomendados por Qwen que acepta /v1 (top_k y repeat_penalty no)
    "bon_top_p": 0.8,
    "bon_selector": "Skywork/Skywork-Reward-V2-Qwen3-1.7B",
    "max_tokens": 2048,
    "modo_formato": "descrito",  # descrito (con reintento retro) | json_schema (guiado, como with_structured_output de ArchIA)
    "extra_cuerpo": {},       # campos extra de la peticion /v1 (p. ej. {"reasoning_effort": "none"} apaga el razonamiento)
    "extra_cuerpo_clasificador": {},  # lo mismo solo para la llamada del clasificador (enrutador de ArchIA)
}

INSTR_CTX = ("Context from the course material (software architecture books) is given below. Use only what the "
             "context supports for claims about the books, and cite each passage you use with the label in brackets "
             "at the start of its header. If no passage was retrieved, or the passages do not cover the question, say "
             "explicitly that the course material does not cover it and do not cite anything. You may add general "
             "knowledge only when it is clearly correct, and never attribute it to the books.")


INSTR_REF = ("Reference passages from the course material (software architecture books) are given below. Use them "
             "when they are relevant to the case, to choose and justify your answer, and cite the label in brackets of "
             "each passage you use. If a passage is not relevant, ignore it and rely on sound software architecture "
             "knowledge; never attribute to the books something the passages do not say.")


INSTR_CTX_GENERAL = ("Context from the course material (software architecture books) is given below. Use it as the "
                     "primary source: for claims about the books, use only what the context supports and cite each "
                     "passage you use with the label in brackets at the start of its header. If no passage was "
                     "retrieved, or the passages do not cover the question, state that in one short sentence and then "
                     "answer the question fully from sound, widely accepted software architecture knowledge, without "
                     "citing it or attributing it to the books.")
INSTR_POR_NOMBRE = {"general": INSTR_CTX_GENERAL}
# S17 L11: diseñado desde la rúbrica (eje 1: definición exacta; eje 2 en T1: casos de uso y ejemplos concretos, con costos y
# compromisos explícitos; eje 3: cobertura de lo que pide la pregunta). No usa contenido de ningún caso.
GUIA_T1_RUBRICA = ("How to fill the fields (an expert explanation of the concept):\n"
                   "- definition: a precise definition of the concept in software architecture terms, its purpose (the "
                   "problem it solves) and how it relates to quality attributes (which ones it promotes and which ones it "
                   "can hurt).\n"
                   "- useCases: when to use it and when not to use it, and its tradeoffs or costs (what you gain and what "
                   "you pay).\n"
                   "- examples: at least one concrete example (a specific system, technology or scenario, with enough "
                   "detail to see how the concept is applied).")


def guia_t1(cfg):
    partes = []
    if cfg.get("prompt_t1") == "rubrica":
        partes.append(GUIA_T1_RUBRICA)
    if cfg.get("largo_t1"):
        a, b = cfg["largo_t1"]
        partes.append(f"Write between {a} and {b} words in total across the three fields.")
    return "\n".join(partes)
REFUERZO = ("\nFormatting rules: inside JSON string values write line breaks as \\n (never a raw line break) and escape "
            "double quotes; include every listed key in every object; when a JSON array of exactly 3 objects is "
            "requested, return exactly 3, each with all of its required keys.")


def bloque_contexto(frags):
    return "Retrieved context:\n" + ("\n\n".join(frags) if frags else "(no relevant passage was retrieved)")


def cargar_config(ruta):
    cfg = dict(PALANCAS)
    if ruta:
        cfg.update(json.load(io.open(ruta, encoding="utf-8")))
    return cfg


ETIQUETA = [None]


def instalar_extra(cfg):
    """Agrega cfg["extra_cuerpo"] a cada peticion del backend y, en la llamada del clasificador, ademas
    cfg["extra_cuerpo_clasificador"] (p. ej. sin razonamiento: es el enrutador, no responde al usuario)."""
    import backends
    orig = backends.OpenAICompatible._cuerpo

    def cuerpo(self, *x, **k):
        c = orig(self, *x, **k)
        c.update(cfg.get("extra_cuerpo") or {})
        if ETIQUETA[0] == "classifier":
            c.update(cfg.get("extra_cuerpo_clasificador") or {})
        return c

    backends.OpenAICompatible._cuerpo = cuerpo
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, *x, **k):
        ETIQUETA[0] = llamada.get("etiqueta")
        try:
            return original(backend, llamada, *x, **k)
        finally:
            ETIQUETA[0] = None

    runner.llamar_con_reintentos = envoltura


VALIDACIONES = []


def instalar_registro():
    """Registra cada validacion del runner (incluido el primer intento que luego se reintenta) con la etiqueta de la
    llamada, para ver los modos de falla de la validez al primer intento."""
    orig_eval = runner.evaluar_salida

    def evaluar(texto, validacion, nombre, modo):
        r = orig_eval(texto, validacion, nombre, modo)
        VALIDACIONES.append({"etiqueta": ETIQUETA[0], "esquema": nombre, "ok": r[0], "categoria": r[2],
                             "errores": str(r[3])[:300], "texto": (texto or "")[-1500:]})
        return r

    runner.evaluar_salida = evaluar


def instalar_posproceso_t3():
    """L10: el mismo posproceso determinista que aplica ArchIA a las tácticas (utils/json_helpers.py de la copia
    ~/archia_s14: extract_json_array y normalize_tactics_json, top 3). Si la salida cruda no valida pero la normalizada sí,
    cuenta como valida en ese intento y la respuesta guardada es la normalizada (es lo que ArchIA muestra)."""
    import importlib.util
    ruta = os.path.expanduser("~/archia_s14/back/src/utils/json_helpers.py")
    spec = importlib.util.spec_from_file_location("json_helpers_archia", ruta)
    jh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jh)
    orig_eval = runner.evaluar_salida

    def evaluar(texto, validacion, nombre, modo):
        r = orig_eval(texto, validacion, nombre, modo)
        if r[0] or nombre != "TACTICS_ARRAY_SCHEMA":
            return r
        arr = jh.extract_json_array(texto or "")
        if not arr:
            return r
        norm = jh.normalize_tactics_json(arr, top_n=3)
        if len(norm) == 3 and not runner.validar(norm, runner.POR_NOMBRE[nombre]):
            REPARADAS.append(norm)
            return True, True, "", "", norm
        return r

    runner.evaluar_salida = evaluar
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, *x, **k):
        res = original(backend, llamada, *x, **k)
        if llamada["etiqueta"] == "tactics" and res[1] and any(res[6] is n for n in REPARADAS):
            res[0].texto = json.dumps(res[6], ensure_ascii=False, indent=2)
        return res

    runner.llamar_con_reintentos = envoltura


REPARADAS = []


def instalar(cfg):
    if cfg.get("posproceso_archia_t3"):
        instalar_posproceso_t3()
    if cfg.get("extra_cuerpo") or cfg.get("extra_cuerpo_clasificador") or cfg.get("registrar_validacion"):
        instalar_extra(cfg)
    if cfg.get("registrar_validacion"):
        instalar_registro()
    ctxs = json.load(io.open(cfg["contextos"], encoding="utf-8")) if cfg["contextos"] else {}
    ctxs_t1 = json.load(io.open(cfg["contextos_t1"], encoding="utf-8")) if cfg.get("contextos_t1") else None
    sistema = {}
    if cfg["sistema_por_tarea"]:
        import prompts_s14
        sel = cfg["sistema_por_tarea"]
        sistema = {k: v for k, v in prompts_s14.SISTEMA.items() if sel is True or k in sel}
    fewshot = json.load(io.open(cfg["fewshot"], encoding="utf-8")) if cfg["fewshot"] else {}
    ctx_ref = json.load(io.open(cfg["contextos_ref"], encoding="utf-8")) if cfg["contextos_ref"] else {}
    original = prompts.construir_llamadas

    def construir(caso, modo_formato, contexto_textos=None):
        t = caso["tarea"]
        fuente_ctx = ctxs_t1 if (t == "T1" and ctxs_t1 is not None) else ctxs
        frags = (fuente_ctx.get(caso["id"]) or {}).get("fragmentos", [])
        if t == "T2":
            if cfg["prompt_t2"] == "optima":
                user = prompt_t2(caso["pregunta"], frags)
            else:
                user = f"{INSTR_CTX}\n\n{bloque_contexto(frags)}\n\nQuestion:\n{caso['pregunta']}"
            llamadas = [{"etiqueta": "local_RAG_sintesis", "esquema": None, "validacion": "texto",
                         "n_fragmentos": len(frags), "mensajes": [{"role": "user", "content": user}]}]
        else:
            llamadas = original(caso, modo_formato, contexto_textos)
            if t == "T1" and guia_t1(cfg):
                g = guia_t1(cfg)
                for ll in llamadas:
                    m = ll["mensajes"][-1]
                    i = m["content"].find("\n\nRespond ONLY with a JSON")
                    m["content"] = (m["content"][:i] + "\n\n" + g + m["content"][i:]) if i >= 0 else (m["content"] + "\n\n" + g)
            omitir = t == "T1" and cfg.get("sin_contexto_t1") == "omitir" and not frags
            if t in cfg["rag_tareas"] and not omitir:
                instr = INSTR_POR_NOMBRE.get(cfg["instr_ctx_tareas"].get(t), INSTR_CTX)
                for ll in llamadas:
                    m = ll["mensajes"][-1]
                    m["content"] = f"{instr}\n\n{bloque_contexto(frags)}\n\n---\n\n{m['content']}"
                    ll["n_fragmentos"] = len(frags)
            if t in cfg["rag_ref_tareas"]:
                fr = (ctx_ref.get(caso["id"]) or {}).get("fragmentos", [])
                for ll in llamadas:
                    m = ll["mensajes"][-1]
                    m["content"] = f"{INSTR_REF}\n\nReference passages:\n" + "\n\n".join(fr) + f"\n\n---\n\n{m['content']}"
                    ll["n_fragmentos"] = len(fr)
        for ll in llamadas:
            pre = []
            if t in sistema:
                pre.append({"role": "system", "content": sistema[t]})
            for u, r in fewshot.get(f"{t}:{ll['etiqueta']}", fewshot.get(t, [])):
                pre += [{"role": "user", "content": u}, {"role": "assistant", "content": r}]
            ll["mensajes"] = pre + ll["mensajes"]
            if cfg["refuerzo_formato"] and ll["esquema"] and modo_formato == "descrito":
                ll["mensajes"][-1]["content"] += REFUERZO
            if t in cfg["bon"]:
                ll["bon"] = True
                ll["_caso"] = caso["id"]
            if t in cfg["cove"] and ll["esquema"]:
                ll["cove"] = prompts.instruccion(ll["esquema"], modo_formato)
                ll["_caso"] = caso["id"]
            if t in cfg["dos_pasos"] and ll["esquema"]:
                ll["dos_pasos"] = prompts.instruccion(ll["esquema"], modo_formato)
                ll["_caso"] = caso["id"]
        return llamadas

    prompts.construir_llamadas = construir
    if cfg["dos_pasos"]:
        instalar_dos_pasos()
    if cfg["post_rangos"]:
        instalar_post_rangos()
    if cfg["cove"]:
        instalar_cove(cfg)
    if cfg["bon"]:
        instalar_bon(cfg)


CANDIDATOS = []
TOP_P = [None]


def instalar_bon(cfg):
    """L7: Best-of-N. Candidato 0 = la llamada normal (temperatura 0, semilla 42); candidatos 1..N-1 con temperatura
    bon_temperatura, top_p bon_top_p y semillas 43, 44, ... Cada candidato pasa por su validacion y reintento retro;
    el selector (modelo de recompensa abierto) puntua los validos y se queda el de mayor puntaje. La fila del CSV suma
    el tiempo de todos los candidatos y del selector; la validez al primer intento es la del candidato elegido."""
    import time
    import backends
    import selector_s14
    sel = selector_s14.Selector(cfg["bon_selector"])
    orig_cuerpo = backends.OpenAICompatible._cuerpo

    def cuerpo(self, *x, **k):
        c = orig_cuerpo(self, *x, **k)
        if TOP_P[0] is not None:
            c["top_p"] = TOP_P[0]
        return c

    backends.OpenAICompatible._cuerpo = cuerpo
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, modo_formato, reintentos_max, retro=False):
        if not llamada.get("bon"):
            return original(backend, llamada, modo_formato, reintentos_max, retro)
        t0, s0 = backend.temperatura, backend.semilla
        cands = []
        try:
            for i in range(cfg["bon_n"]):
                backend.temperatura = t0 if i == 0 else cfg["bon_temperatura"]
                backend.semilla = s0 + i
                TOP_P[0] = None if i == 0 else cfg["bon_top_p"]
                cands.append(original(backend, llamada, modo_formato, reintentos_max, retro))
        finally:
            backend.temperatura, backend.semilla, TOP_P[0] = t0, s0, None
        validos = [i for i, r in enumerate(cands) if r[1]]
        t1 = time.time()
        punt = {i: sel.puntuar(llamada["mensajes"], cands[i][0].texto or "") for i in validos}
        sel_ms = (time.time() - t1) * 1000
        eleg = max(validos, key=lambda i: punt[i]) if validos else 0
        CANDIDATOS.append({"id_caso": llamada.get("_caso"), "etiqueta": llamada["etiqueta"], "elegido": eleg,
                           "selector_ms": round(sel_ms, 1),
                           "candidatos": [{"i": i, "texto": r[0].texto, "valido": r[1], "primera": r[2],
                                           "intentos": r[7], "total_ms": r[0].total_ms, "puntaje": punt.get(i)}
                                          for i, r in enumerate(cands)]})
        res = list(cands[eleg])
        res[0].total_ms = sum((r[0].total_ms or 0) for r in cands) + sel_ms
        return tuple(res)

    runner.llamar_con_reintentos = envoltura


def reordenar_rangos(dato):
    """L8: rank 1 = mayor success_probability (orden estable). Solo reordena; no cambia el contenido."""
    orden = sorted(range(len(dato)), key=lambda i: (-float(dato[i].get("success_probability") or 0), i))
    out = []
    for r, i in enumerate(orden, 1):
        d = dict(dato[i])
        d["rank"] = r
        out.append(d)
    return out


def instalar_post_rangos():
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, modo_formato, reintentos_max, retro=False):
        res = list(original(backend, llamada, modo_formato, reintentos_max, retro))
        resp, ok, dato = res[0], res[1], res[6]
        if llamada["etiqueta"] == "tactics" and ok and isinstance(dato, list):
            nuevo = reordenar_rangos(dato)
            resp.texto = json.dumps(nuevo, ensure_ascii=False, indent=2)
            res[6] = nuevo
        return tuple(res)

    runner.llamar_con_reintentos = envoltura


VERIF = []
COVE_PREGUNTAS = ("Below is a draft answer to a software architecture question. Write up to 3 short, self-contained "
                  "factual verification questions (in English) that check its most important claims: definitions, "
                  "attributions to authors or books, mechanisms and tradeoffs. One question per line, no numbering, "
                  "nothing else.\n\nQUESTION:\n{q}\n\nDRAFT ANSWER:\n{b}")
COVE_RESPONDER = ("Answer the question in at most 3 sentences using ONLY the passages below. If the passages do not "
                  "answer it, reply exactly: NOT COVERED.\n\nPassages:\n{ctx}\n\nQuestion: {v}")
COVE_FINAL = ("Verification of your previous answer against the course material (software architecture books):\n{qa}\n\n"
              "Revise your previous answer. Correct ONLY the claims that this evidence contradicts and keep everything "
              "else as it is (do not shorten it). Return the complete answer in the same format.")


def instalar_cove(cfg):
    """L6: Chain-of-Verification con RAG (Dhuliawala et al., 2023), sin autocorreccion sin senal externa.
    1) borrador (llamada normal, validada); 2) preguntas de verificacion sobre sus afirmaciones; 3) cada pregunta se
    responde con la recuperacion de L1 SIN ver el borrador; 4) si hay evidencia, respuesta final corregida solo donde
    la evidencia lo contradiga, validada con el esquema (reintento retro). Si nada queda cubierto, se queda el borrador.
    La fila del CSV suma el tiempo de todas las llamadas extra y de la recuperacion."""
    import time
    import rag_s14
    c1 = json.load(io.open(cfg["cove_config_l1"], encoding="utf-8"))
    rec = rag_s14.Recuperador(c1["emb"], c1["excluir_indice"], c1["rerank"] or None, c1["hibrido"])
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, modo_formato, reintentos_max, retro=False):
        res = original(backend, llamada, modo_formato, reintentos_max, retro)
        if not llamada.get("cove") or not res[1]:
            return res
        resp = res[0]
        borrador = resp.texto or ""
        extra_ms = 0.0
        pq = llamada["mensajes"][-1]["content"]
        r2 = backend.completar([{"role": "user", "content": COVE_PREGUNTAS.format(q=pq[-3000:], b=borrador)}])
        extra_ms += r2.total_ms or 0
        vs = [v.strip(" -*0123456789.") for v in (r2.texto or "").splitlines() if v.strip()][:3]
        qa = []
        for v in vs:
            t0 = time.time()
            ctx = rec.contexto(v, 2, c1.get("tau"))
            extra_ms += (time.time() - t0) * 1000
            if not ctx:
                qa.append({"pregunta": v, "respuesta": "NOT COVERED", "paginas": []})
                continue
            r3 = backend.completar([{"role": "user", "content": COVE_RESPONDER.format(
                ctx="\n\n".join(x["texto"] for x in ctx), v=v)}])
            extra_ms += r3.total_ms or 0
            qa.append({"pregunta": v, "respuesta": (r3.texto or "").strip(),
                       "paginas": [[x["libro"], x["pagina"]] for x in ctx]})
        cubiertas = [x for x in qa if "NOT COVERED" not in x["respuesta"].upper()]
        reg = {"id_caso": llamada.get("_caso"), "etiqueta": llamada["etiqueta"], "verificacion": qa,
               "borrador": borrador, "final_cambio": False}
        if cubiertas:
            txt = "\n".join(f"- Q: {x['pregunta']}\n  Evidence: {x['respuesta']}" for x in cubiertas)
            m = llamada["mensajes"] + [{"role": "assistant", "content": borrador},
                                       {"role": "user", "content": COVE_FINAL.format(qa=txt) + llamada["cove"]}]
            res2 = original(backend, dict(llamada, mensajes=m), modo_formato, reintentos_max, retro)
            if res2[1]:
                reg["final_cambio"] = (res2[0].texto or "") != borrador
                res2[0].total_ms = (res2[0].total_ms or 0) + (resp.total_ms or 0) + extra_ms
                VERIF.append(reg)
                return (res2[0], res[1], res[2]) + tuple(res2[3:])
        resp.total_ms = (resp.total_ms or 0) + extra_ms
        VERIF.append(reg)
        return res

    runner.llamar_con_reintentos = envoltura


BORRADORES = []
PASO1 = ("\n\nFirst think the problem through and write your complete answer in plain text (no JSON, no code "
         "fences). It will be converted to the required format in a second step.")
PASO2 = ("Convert the answer below into the required JSON format. Keep all of its content (do not drop points, do "
         "not add new claims); fix only the structure.\n\nTASK:\n{tarea}\n\nANSWER:\n{borrador}")


def instalar_dos_pasos():
    """L5: el paso 1 redacta en texto sin la instruccion de formato; el paso 2 convierte a JSON y se valida con el
    esquema (con el reintento retro del runner si falla). La fila del CSV suma el tiempo y los tokens del paso 1."""
    original = runner.llamar_con_reintentos

    def envoltura(backend, llamada, modo_formato, reintentos_max, retro=False):
        instr = llamada.get("dos_pasos")
        if not instr:
            return original(backend, llamada, modo_formato, reintentos_max, retro)
        ult = llamada["mensajes"][-1]["content"]
        tarea = ult[:-len(instr)] if ult.endswith(instr) else ult
        m1 = llamada["mensajes"][:-1] + [{"role": "user", "content": tarea + PASO1}]
        r1 = backend.completar(m1)
        m2 = [m for m in llamada["mensajes"][:-1] if m["role"] == "system"] + [
            {"role": "user", "content": PASO2.format(tarea=tarea, borrador=r1.texto or "") + instr}]
        res = original(backend, dict(llamada, mensajes=m2), modo_formato, reintentos_max, retro)
        resp = res[0]
        resp.total_ms = (resp.total_ms or 0) + (r1.total_ms or 0)
        if resp.tokens_salida is not None and r1.tokens_salida is not None:
            resp.tokens_salida += r1.tokens_salida
        BORRADORES.append({"id_caso": llamada.get("_caso"), "etiqueta": llamada["etiqueta"], "borrador": r1.texto, "paso1_ms": r1.total_ms,
                           "error_paso1": r1.error})
        return res

    runner.llamar_con_reintentos = envoltura


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="")
    ap.add_argument("--casos", required=True)
    ap.add_argument("--salida-dir", required=True)
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--id-corrida", default="")
    a = ap.parse_args()
    cfg = cargar_config(a.config)
    instalar(cfg)
    os.makedirs(a.salida_dir, exist_ok=True)
    id_corrida = a.id_corrida or os.path.basename(os.path.normpath(a.salida_dir))
    salida = os.path.join(a.salida_dir, cfg["modelo"].replace(":", "-") + f"__{cfg['modo_formato']}.csv")
    hashes = {p: hashlib.sha256(io.open(os.path.join(AQUI, p), "rb").read()).hexdigest()[:16]
              for p in ("prompts.py", "correr_s14.py", "prompts_s14.py") if os.path.exists(os.path.join(AQUI, p))}
    json.dump({"id_corrida": id_corrida, "config": cfg, "casos": a.casos,
               "casos_sha256": hashlib.sha256(io.open(a.casos, "rb").read()).hexdigest(),
               "modo_formato": cfg["modo_formato"], "retro": True, "num_ctx": int(os.environ.get("CTX", "8192")), "temperatura": 0, "semilla": 42,
               "reintentos": 1, "hash_codigo": hashes},
              io.open(os.path.join(a.salida_dir, "config_usada.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.argv = ["runner.py", "--casos", a.casos, "--backend", "openai", "--base-url", a.base_url, "--modelo", cfg["modelo"],
                "--modo-formato", cfg["modo_formato"], "--retro", "--salida", salida, "--id-corrida", id_corrida,
                "--num-ctx", os.environ.get("CTX", "8192"), "--reintentos", "1", "--max-tokens", str(cfg["max_tokens"])]
    runner.main()
    if VALIDACIONES:
        with io.open(os.path.join(a.salida_dir, "validaciones.jsonl"), "w", encoding="utf-8") as fh:
            for b in VALIDACIONES:
                fh.write(json.dumps(b, ensure_ascii=False) + "\n")
    if CANDIDATOS:
        with io.open(os.path.join(a.salida_dir, "candidatos_bon.jsonl"), "w", encoding="utf-8") as fh:
            for b in CANDIDATOS:
                fh.write(json.dumps(b, ensure_ascii=False) + "\n")
    if VERIF:
        with io.open(os.path.join(a.salida_dir, "verificacion_cove.jsonl"), "w", encoding="utf-8") as fh:
            for b in VERIF:
                fh.write(json.dumps(b, ensure_ascii=False) + "\n")
    if BORRADORES:
        with io.open(os.path.join(a.salida_dir, "borradores_dos_pasos.jsonl"), "w", encoding="utf-8") as fh:
            for b in BORRADORES:
                fh.write(json.dumps(b, ensure_ascii=False) + "\n")
    filas = list(csv.DictReader(io.open(salida, encoding="utf-8")))
    for f in filas:
        if f["prueba"] == "tarea" and (f["id_tarea"] == "T2" or f["id_tarea"] in cfg["rag_tareas"]):
            f["config_recuperacion"] = os.path.basename(cfg["contextos"]) or "sin_contexto"
    with io.open(salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=runner.COLUMNAS)
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
