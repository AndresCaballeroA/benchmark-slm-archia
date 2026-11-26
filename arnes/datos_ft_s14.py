# -*- coding: utf-8 -*-
"""Datos de ajuste fino del S14 al estilo RAFT, generados por un MAESTRO ABIERTO local (sin salidas de modelos
propietarios; nada escrito por Claude entra en preguntas, respuestas ni ejemplos: Claude solo escribe este codigo
y las instrucciones genericas al maestro).

Fases (cada una reanudable; todo en resultados/S14_mejora/ft/datos/):
  preguntas   (venv_slm, Ollama)  el maestro escribe 4 preguntas por pagina (T1 a T4), mitad en espanol, desde paginas
              que no sustentan casos del test ni del dev y que no son indice
  contextos   (rag312)            oraculo + 2 a 4 distractores de L1; ~20% de T1/T2 sin oraculo (abstencion)
  respuestas  (venv_slm, Ollama)  el maestro responde con los MISMOS prompts del arnes con la pila (correr_s14),
              descrito con reintento retro; ademas 2 muestras extra (temperatura 0.7) para la autoconsistencia
  juez        (venv_slm, Ollama)  juez local distinto del maestro: fidelidad al contexto y cobertura, 1 a 5
  filtrar     (rag312)            esquema, negativas/vacias/truncadas/idioma, juez >= 4, autoconsistencia, ROUGE-L
              contra la pagina, dedup (hash, MinHash 128/0.8, coseno 0.92), descontaminacion (test y dev)

Uso: ver ~/logs/S14_mejora/datos_ft.sh
"""
import argparse
import hashlib
import io
import json
import os
import random
import re
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
DATOS = os.path.join(RAIZ, "resultados", "S14_mejora", "ft", "datos")
TEST = os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl")
DEV = os.path.join(RAIZ, "resultados", "S14_mejora", "dev", "dev.jsonl")
BASE_URL = "http://127.0.0.1:11434/v1"
SUF_T3 = {"en": " Return exactly three architectural tactics as a JSON array; each item must include name, rationale, "
                "categories, success_probability (a number between 0 and 1) and rank (1-3).",
          "es": " Devuelve exactamente tres tácticas arquitectónicas como un arreglo JSON; cada elemento debe incluir "
                "name, rationale, categories, success_probability (número entre 0 y 1) y rank (1-3)."}
RNG = random.Random(20261031)


def leer(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


def escribir(p, filas):
    with io.open(p, "w", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")


def anexar(p, fila):
    with io.open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(fila, ensure_ascii=False) + "\n")


def hechos(p, clave="id"):
    return {f[clave] for f in leer(p)} if os.path.exists(p) else set()


def chat(modelo, mensajes, temperatura=0.0, semilla=42, max_tokens=1024, extra=None):
    import requests
    cuerpo = {"model": modelo, "messages": mensajes, "temperature": temperatura, "seed": semilla,
              "max_tokens": max_tokens, **(extra or {})}
    r = requests.post(f"{BASE_URL}/chat/completions", json=cuerpo, timeout=600)
    r.raise_for_status()
    j = r.json()
    return j["choices"][0]["message"]["content"] or "", j["choices"][0].get("finish_reason"), j.get("usage", {})


def extraer_json(t):
    t = re.sub(r"^```(?:json)?|```$", "", (t or "").strip(), flags=re.M).strip()
    i, j = t.find("{"), t.rfind("}")
    return json.loads(t[i:j + 1]) if i >= 0 and j > i else None


# ------------------------------------------------------------------ fase 1: preguntas
INSTR_PREG = """You are helping build practice material for a software architecture course. Read the book page below and write FOUR different questions that this page helps to answer, all in {idioma}:

"T1": a question asking to explain a concept that appears on the page (what it is, what it is for, how it is used).
"T2": a specific question about what the book says on this page (it must be answerable from the page).
"T3": a realistic, specific quality-attribute requirement of a fictitious system (domain, load, numbers, constraints such as budget or mandated technology) related to the topic of the page, asking for architectural tactics. Do NOT add any output-format instructions.
"T4": a realistic description of a fictitious system and an architecture proposal for it (with its context: team, scale, constraints, goals), related to the topic of the page, ending with a request to evaluate whether the proposal is theoretically sound, feasible and aligned with the needs. The proposal may be good, bad or mixed.

Do not mention "the page", "the book" or "the text" in the questions. Return ONLY a JSON object with the keys "T1", "T2", "T3", "T4" and string values.

BOOK PAGE:
{pagina}"""


def cmd_preguntas(a):
    import rag_s14 as R
    os.makedirs(DATOS, exist_ok=True)
    usadas = set()
    for ruta in (TEST, DEV):
        for c in leer(ruta):
            usadas |= {(f["libro"], int(p)) for f in c["fuentes"] for p in f["paginas"]}
    pags = [p for p in R.paginas() if not p["indice"] and (p["libro"], p["pagina"]) not in usadas
            and len(p["texto"]) > 1000]
    RNG.shuffle(pags)
    pags = pags[:a.max_paginas]
    salida = os.path.join(DATOS, "preguntas.jsonl")
    ya = hechos(salida, "pagina_id")
    for i, p in enumerate(pags):
        pid = f"{p['libro']}-{p['pagina']}"
        if pid in ya:
            continue
        idioma = "es" if i % 2 == 0 else "en"
        txt, fin, _ = chat(a.maestro, [{"role": "user", "content": INSTR_PREG.format(
            idioma="Spanish" if idioma == "es" else "English", pagina=p["texto"][:4000])}], max_tokens=900)
        try:
            q = extraer_json(txt) or {}
        except ValueError:
            q = {}
        anexar(salida, {"pagina_id": pid, "libro": p["libro"], "pagina": p["pagina"], "idioma": idioma,
                        "preguntas": {k: v for k, v in q.items() if k in ("T1", "T2", "T3", "T4") and isinstance(v, str)},
                        "fin": fin})
        print(i, pid, len(q), flush=True)


# ------------------------------------------------------------------ fase 2: contextos (rag312)
def cmd_contextos(a):
    import rag_s14 as R
    cfg = json.load(io.open(a.config_l1, encoding="utf-8"))
    rec = R.Recuperador(cfg["emb"], cfg["excluir_indice"], cfg["rerank"], cfg["hibrido"])
    casos, ctx = [], {}
    for fila in leer(os.path.join(DATOS, "preguntas.jsonl")):
        orac = next(i for i, p in enumerate(rec.pags) if p["libro"] == fila["libro"] and p["pagina"] == fila["pagina"])
        for t, q in fila["preguntas"].items():
            cid = f"{fila['pagina_id']}-{t}"
            preg = q + (SUF_T3[fila["idioma"]] if t == "T3" else "")
            casos.append({"id": cid, "tarea": t, "idioma": fila["idioma"], "pregunta": preg, "libro": fila["libro"],
                          "pagina": fila["pagina"]})
            if t not in ("T1", "T2"):
                continue  # en la pila, T3 y T4 no reciben contexto
            abst = RNG.random() < 0.2
            rk = [pi for pi, _ in rec.paginas_rank(q) if pi != orac]
            dis = rk[:RNG.randint(2, 4)]
            sel = dis if abst else dis + [orac]
            RNG.shuffle(sel)
            frags = []
            for pi in sel:
                p = rec.pags[pi]
                t_ = p["texto"][:R.TOPE_PAG]
                frags.append(f"[{R.CORTO[p['libro']]} p.{p['pagina']} | {R.LIBROS[p['libro']]} | {p['seccion']}]\n{t_}")
            ctx[cid] = {"fragmentos": frags, "abstencion": abst, "paginas": [[rec.pags[pi]["libro"], rec.pags[pi]["pagina"]] for pi in sel]}
    escribir(os.path.join(DATOS, "casos_ft.jsonl"), casos)
    json.dump(ctx, io.open(os.path.join(DATOS, "contextos_ft.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(len(casos), "casos;", sum(v["abstencion"] for v in ctx.values()), "de", len(ctx), "T1/T2 sin oraculo")


# ------------------------------------------------------------------ fase 3: respuestas del maestro
def cmd_respuestas(a):
    import correr_s14
    import prompts
    import runner
    from backends import OpenAICompatible
    cfg = correr_s14.cargar_config(a.pila)
    cfg["contextos"] = os.path.join(DATOS, "contextos_ft.json")
    cfg["dos_pasos"] = []  # el estudiante aprende a responder en un paso
    correr_s14.instalar(cfg)
    be = OpenAICompatible(BASE_URL, a.maestro, max_tokens=2048)
    salida = os.path.join(DATOS, "respuestas.jsonl")
    ya = hechos(salida)
    casos = leer(os.path.join(DATOS, "casos_ft.jsonl"))
    for n, c in enumerate(casos):
        for k, ll in enumerate(prompts.construir_llamadas(c, "descrito")):
            rid = f"{c['id']}#{k}"
            if rid in ya:
                continue
            t0 = time.time()
            resp, ok, primera, extr, cat, errs, dato, intentos = runner.llamar_con_reintentos(
                be, ll, "descrito", 1, retro=True)
            final = resp.texto or ""
            alt = []
            for s in (7, 11):  # autoconsistencia: 2 muestras extra del mismo prompt
                txt, fin, _ = chat(a.maestro, ll["mensajes"], temperatura=0.7, semilla=s, max_tokens=2048)
                alt.append(txt)
            anexar(salida, {"id": rid, "caso": c["id"], "tarea": c["tarea"], "idioma": c["idioma"],
                            "etiqueta": ll["etiqueta"], "esquema": ll["esquema"], "mensajes": ll["mensajes"],
                            "respuesta": final, "valida": ok if ll["esquema"] else None, "intentos": intentos,
                            "tokens_salida": resp.tokens_salida, "alternas": alt, "s": round(time.time() - t0, 1)})
        print(n, c["id"], flush=True)


# ------------------------------------------------------------------ fase 4: juez local (distinto del maestro)
INSTR_JUEZ = """You are grading a training example for a software architecture assistant. Read the task given to the assistant (which may include retrieved context) and the assistant's answer.

Score two things from 1 to 5:
- fidelity: every claim attributed to the course books is supported by the given context; if the context does not contain the answer, the answer says so instead of inventing; no invented citations; technically correct in software architecture.
- coverage: the answer covers what the task asks (all parts of the question), concretely, with tradeoffs where relevant.

Return ONLY a JSON object: {{"fidelity": n, "coverage": n}}

TASK GIVEN TO THE ASSISTANT:
{tarea}

ASSISTANT ANSWER:
{respuesta}"""


def cmd_juez(a):
    salida = os.path.join(DATOS, "juez.jsonl")
    ya = hechos(salida)
    extra = {"reasoning_effort": "low"} if "gpt-oss" in a.juez else {}
    for r in leer(os.path.join(DATOS, "respuestas.jsonl")):
        if r["id"] in ya:
            continue
        tarea = "\n\n".join(m["content"] for m in r["mensajes"] if m["role"] != "assistant")
        txt, fin, _ = chat(a.juez, [{"role": "user", "content": INSTR_JUEZ.format(tarea=tarea[-12000:], respuesta=r["respuesta"])}],
                           max_tokens=1500, extra=extra)
        try:
            j = extraer_json(txt) or {}
        except ValueError:
            j = {}
        anexar(salida, {"id": r["id"], "fidelity": j.get("fidelity"), "coverage": j.get("coverage"), "fin": fin})


# ------------------------------------------------------------------ fase 5: filtros (rag312)
NEGATIVAS = re.compile(r"\b(I cannot|I can't|I'm sorry|as an AI|no puedo ayudar|lo siento)\b", re.I)
ES = set("el la los las de del que y en un una por para con no es se su al lo como más pero sus le ya o este".split())
EN = set("the of and to in is that for it as with be on are this by an or from at which".split())


def idioma_de(t):
    w = re.findall(r"[a-záéíóúñ]+", t.lower())
    es, en = sum(x in ES for x in w), sum(x in EN for x in w)
    return "es" if es > en else "en"


def texto_contenido(r):
    """Texto de la respuesta para filtros de idioma y copia (los JSON se aplanan a sus valores)."""
    try:
        d = json.loads(r["respuesta"]) if r["esquema"] else None
    except ValueError:
        d = None
    if d is None:
        return r["respuesta"]
    vals = []
    def rec(x):
        if isinstance(x, dict):
            [rec(v) for v in x.values()]
        elif isinstance(x, list):
            [rec(v) for v in x]
        elif isinstance(x, str):
            vals.append(x)
    rec(d)
    return " ".join(vals)


def cmd_filtrar(a):
    import numpy as np
    from datasketch import MinHash, MinHashLSH
    from rapidfuzz import fuzz
    from sentence_transformers import SentenceTransformer
    import descontaminar_s14 as D
    import rag_s14 as R
    resp = leer(os.path.join(DATOS, "respuestas.jsonl"))
    juez = {j["id"]: j for j in leer(os.path.join(DATOS, "juez.jsonl"))} if os.path.exists(os.path.join(DATOS, "juez.jsonl")) else {}
    ctx = json.load(io.open(os.path.join(DATOS, "contextos_ft.json"), encoding="utf-8"))
    casos = {c["id"]: c for c in leer(os.path.join(DATOS, "casos_ft.jsonl"))}
    pags = {(p["libro"], p["pagina"]): p["texto"] for p in R.paginas()}
    m = SentenceTransformer(R.EMBS["q06"], device="cuda")
    conteo = {"inicial": len(resp)}
    def paso(nombre, filas, cond):
        out = [r for r in filas if cond(r)]
        conteo[nombre] = len(filas) - len(out)
        return out
    filas = paso("esquema_json", resp, lambda r: r["esquema"] is None or r["valida"] is True)
    filas = paso("negativa_vacia_truncada", filas, lambda r: len(r["respuesta"].strip()) > 40 and not NEGATIVAS.search(r["respuesta"])
                 and (r["tokens_salida"] or 0) < 2040)
    filas = paso("idioma", filas, lambda r: idioma_de(texto_contenido(r)) == r["idioma"])
    filas = paso("juez_menor_4", filas, lambda r: (juez.get(r["id"], {}).get("fidelity") or 0) >= 4 and (juez.get(r["id"], {}).get("coverage") or 0) >= 4)
    # autoconsistencia: la respuesta debe parecerse a sus 2 muestras alternas (coseno medio >= 0.80); en abstencion,
    # las 3 deben declarar que el material no lo cubre
    abst_re = re.compile(r"(does not (cover|contain|include|mention)|not covered|no (cubre|contiene|incluye|menciona)|no se (cubre|menciona))", re.I)
    def consistente(r):
        c = ctx.get(r["caso"], {})
        if c.get("abstencion"):
            return all(abst_re.search(x or "") for x in [r["respuesta"]] + r["alternas"])
        E = m.encode([texto_contenido(r)] + r["alternas"], normalize_embeddings=True)
        return float(np.mean(E[1:] @ E[0])) >= 0.80
    filas = paso("autoconsistencia", filas, consistente)
    def copia(r):
        c = casos[r["caso"]]
        return fuzz.partial_ratio(texto_contenido(r)[:3000], pags.get((c["libro"], c["pagina"]), "")) / 100 <= 0.6
    filas = paso("copia_rougeL_rapidfuzz_mayor_0.6", filas, copia)
    vistos = set()
    def hash_ok(r):
        h = hashlib.sha256(r["respuesta"].encode()).hexdigest()
        if h in vistos:
            return False
        vistos.add(h)
        return True
    filas = paso("dedup_hash", filas, hash_ok)
    lsh, keep = MinHashLSH(threshold=0.8, num_perm=128), []
    for r in filas:
        mh = MinHash(num_perm=128)
        for w in set(re.findall(r"\w+", (casos[r["caso"]]["pregunta"] + " " + r["respuesta"]).lower())):
            mh.update(w.encode())
        if lsh.query(mh):
            continue
        lsh.insert(r["id"], mh)
        keep.append(r)
    conteo["dedup_minhash"] = len(filas) - len(keep)
    filas = keep
    E = m.encode([casos[r["caso"]]["pregunta"] for r in filas], normalize_embeddings=True)
    keep, idx = [], []
    for i, r in enumerate(filas):
        # T4 trae 3 llamadas por caso con la misma pregunta: la dedup semantica es entre CASOS distintos
        if any(float(E[i] @ E[j]) > 0.92 and filas[j]["caso"] != r["caso"] for j in idx):
            continue
        idx.append(i)
        keep.append(r)
    conteo["dedup_semantica_0.92"] = len(filas) - len(keep)
    filas = keep
    # descontaminacion contra test y dev (regla 3): 13-gramas en pregunta y respuesta, coseno > 0.85 en la pregunta
    ref = [D.limpiar(c["pregunta"]) for ruta in (TEST, DEV) for c in leer(ruta)]
    ng = set()
    for ruta in (TEST, DEV):
        for c in leer(ruta):
            ng |= D.ngramas(D.limpiar(c["pregunta"])) | D.ngramas(c["respuesta_referencia"])
    pr = "Instruct: Given a question, retrieve questions that ask the same thing\nQuery:"
    Er = m.encode(ref, prompt=pr, normalize_embeddings=True)
    Eq = m.encode([D.limpiar(casos[r["caso"]]["pregunta"]) for r in filas], prompt=pr, normalize_embeddings=True)
    sim = (Eq @ Er.T).max(axis=1) if len(filas) else []
    keep = [r for r, s in zip(filas, sim) if s <= 0.85 and not ((D.ngramas(D.limpiar(casos[r["caso"]]["pregunta"])) | D.ngramas(r["respuesta"])) & ng)]
    conteo["descontaminacion_test_dev"] = len(filas) - len(keep)
    filas = keep
    conteo["final"] = len(filas)
    # T4: solo se quedan los casos con sus 3 llamadas completas? No: cada llamada es un ejemplo independiente.
    RNG.shuffle(filas)
    nval = max(1, len(filas) // 10)
    ej = [{"id": r["id"], "tarea": r["tarea"], "messages": r["mensajes"] + [{"role": "assistant", "content": r["respuesta"]}]}
          for r in filas]
    escribir(os.path.join(DATOS, "ft_val.jsonl"), ej[:nval])
    escribir(os.path.join(DATOS, "ft_train.jsonl"), ej[nval:])
    from collections import Counter
    conteo["por_tarea_final"] = dict(Counter(r["tarea"] for r in filas))
    json.dump(conteo, io.open(os.path.join(DATOS, "filtros_conteo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(conteo, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("preguntas"); p.add_argument("--maestro", required=True); p.add_argument("--max-paginas", type=int, default=400)
    p = sp.add_parser("contextos"); p.add_argument("--config-l1", required=True)
    p = sp.add_parser("respuestas"); p.add_argument("--maestro", required=True); p.add_argument("--pila", required=True)
    p = sp.add_parser("juez"); p.add_argument("--juez", required=True)
    sp.add_parser("filtrar")
    a = ap.parse_args()
    {"preguntas": cmd_preguntas, "contextos": cmd_contextos, "respuestas": cmd_respuestas, "juez": cmd_juez,
     "filtrar": cmd_filtrar}[a.cmd](a)


if __name__ == "__main__":
    main()
