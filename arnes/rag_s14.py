# -*- coding: utf-8 -*-
"""L1 del S14: recuperacion local translingue de "pequeno a grande" sobre el corpus (venv ~/rag312, sin API).

  trozos     fragmentos de ~900 caracteres (solape 150) por pagina de corpus/<LIBRO>/pNNNN.txt, cada uno con el
             encabezado "[libro | p.N | seccion]"; al modelo se le entrega la PAGINA (recortada a 3500 caracteres
             alrededor del mejor fragmento si es mas larga)
  densa      Qwen3-Embedding (0.6B o 4B, FP16, sentence-transformers); consultas con "Instruct: ...\\nQuery:"
  lexica     BM25 (bm25s, stemmer ingles) sobre la consulta traducida al ingles por qwen2.5:7b (temperatura 0, 64 tokens)
  fusion     RRF k=60, top 30 fragmentos
  reorden    CrossEncoder (tomaarsen/Qwen3-Reranker-0.6B-seq-cls o BAAI/bge-reranker-v2-m3) sobre los 30; la pagina
             toma el mejor puntaje de sus fragmentos; se quedan k paginas con puntaje >= tau (abstencion si ninguna)

Subcomandos:
  traducir   --casos X.jsonl [...]  cachea traducciones (Ollama) en recuperacion/traducciones.json
  sinteticas --n 100                preguntas sinteticas de qwen2.5:7b desde paginas al azar (no test, no dev, no indice)
  evaluar                           malla de configuraciones: recall@5, recall@10 y MRR por pagina
  contextos  --casos X.jsonl --config cfg.json --salida ctx.json   contextos para correr_s14.py
"""
import argparse
import glob
import hashlib
import io
import json
import os
import random
import re
import time

import numpy as np
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
CORPUS = os.path.join(RAIZ, "corpus")
REC = os.path.join(RAIZ, "resultados", "S14_mejora", "recuperacion")
CACHE = os.path.join(os.path.expanduser("~"), "hf", "cache_rag_s14")
TEST = os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl")
DEV = os.path.join(RAIZ, "resultados", "S14_mejora", "dev", "dev.jsonl")
OLLAMA = "http://127.0.0.1:11434"
CHAT = "qwen2.5:7b-instruct-q4_K_M"

LIBROS = {"SAIP": "Software Architecture in Practice (3rd ed., excerpt)",
          "EVAL": "Documenting Software Architectures (Clements et al.)",
          "SSA18": "Software Systems Architecture, ch. 18 Concurrency Viewpoint",
          "SSA20": "Software Systems Architecture, ch. 20 Deployment Viewpoint",
          "SSA21": "Software Systems Architecture, ch. 21 Operational Viewpoint",
          "SSA25": "Software Systems Architecture, ch. 25 Performance and Scalability Perspective"}
CORTO = {"SAIP": "SAIP", "EVAL": "DSA", "SSA18": "SSA ch.18", "SSA20": "SSA ch.20", "SSA21": "SSA ch.21",
         "SSA25": "SSA ch.25"}
INSTR_Q = "Instruct: Given a question about software architecture, retrieve passages from the course books that answer it\nQuery:"
TAM, SOLAPE, TOPE_PAG = 900, 150, 3500
EMBS = {"q06": "Qwen/Qwen3-Embedding-0.6B", "q4b": "Qwen/Qwen3-Embedding-4B"}
RERANKS = {"qwen06": "tomaarsen/Qwen3-Reranker-0.6B-seq-cls", "bge": "BAAI/bge-reranker-v2-m3"}
# formato del card de tomaarsen/Qwen3-Reranker-0.6B-seq-cls
QR_PREFIX = ('<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct '
             'provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n')
QR_SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
QR_TASK = "Given a question about software architecture, retrieve passages from the course books that answer it"


def leer(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


# ------------------------------------------------------------------ corpus
def es_indice(t):
    w = len(t.split()) or 1
    return len(t) < 300 or len(re.findall(r"\b\d{1,3}(?:[–-]\d{1,3})?\b", t)) / w > 0.18


def paginas():
    out = []
    for libro in LIBROS:
        seccion = LIBROS[libro]
        for f in sorted(glob.glob(os.path.join(CORPUS, libro, "p*.txt"))):
            n = int(os.path.basename(f)[1:5])
            t = io.open(f, encoding="utf-8").read()
            m = re.findall(r"^\s*(\d{1,2}\.\d{1,2}(?:\.\d)?\s+[A-Z][^\n]{3,70})$", t, re.M)
            if m and not es_indice(t):
                seccion = m[0].strip()
            out.append({"libro": libro, "pagina": n, "texto": " ".join(t.split()), "indice": es_indice(t),
                        "seccion": seccion})
    return out


def trozos(pags, excluir_indice):
    out = []
    for pi, p in enumerate(pags):
        if excluir_indice and p["indice"]:
            continue
        t = p["texto"]
        if not t:
            continue
        cab = f"[{CORTO[p['libro']]} | p.{p['pagina']} | {p['seccion']}] "
        ini = 0
        while True:
            seg = t[ini:ini + TAM]
            out.append({"pi": pi, "ini": ini, "texto": cab + seg})
            if ini + TAM >= len(t):
                break
            ini += TAM - SOLAPE
    return out


# ------------------------------------------------------------------ modelos
def emb_trozos(nombre, tz, m):
    os.makedirs(CACHE, exist_ok=True)
    h = hashlib.sha256(("\n".join(x["texto"] for x in tz)).encode()).hexdigest()[:12]
    ruta = os.path.join(CACHE, f"emb_{nombre}_{h}.npy")
    if os.path.exists(ruta):
        return np.load(ruta)
    V = m.encode([x["texto"] for x in tz], batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    np.save(ruta, V)
    return V


def cargar_emb(nombre):
    import torch
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBS[nombre], device="cuda", model_kwargs={"torch_dtype": torch.float16})


def cargar_rerank(nombre):
    import torch
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANKS[nombre], device="cuda", model_kwargs={"torch_dtype": torch.float16})


def puntuar(rr, nombre, q, docs):
    if nombre == "qwen06":
        pares = [[f"{QR_PREFIX}<Instruct>: {QR_TASK}\n<Query>: {q}\n", f"<Document>: {d}{QR_SUFFIX}"] for d in docs]
    else:
        pares = [[q, d] for d in docs]
    return np.asarray(rr.predict(pares, batch_size=8, show_progress_bar=False), float)


# ------------------------------------------------------------------ traduccion (Ollama)
def ruta_trad():
    # S17: RAG_TRADUCCIONES apunta a una copia de la caché (no se toca la del S14)
    return os.environ.get("RAG_TRADUCCIONES") or os.path.join(REC, "traducciones.json")


def traducir(textos):
    os.makedirs(REC, exist_ok=True)
    cache = json.load(io.open(ruta_trad(), encoding="utf-8")) if os.path.exists(ruta_trad()) else {}
    for t in textos:
        if t in cache:
            continue
        r = requests.post(f"{OLLAMA}/v1/chat/completions", timeout=120, json={
            "model": CHAT, "temperature": 0, "seed": 42, "max_tokens": 64,
            "messages": [{"role": "user", "content": "Translate the following text into English. If it is already in "
                          "English, repeat it unchanged. Output only the translation.\n\n" + t}]})
        r.raise_for_status()
        cache[t] = r.json()["choices"][0]["message"]["content"].strip()
        json.dump(cache, io.open(ruta_trad(), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cache


# ------------------------------------------------------------------ recuperador
class Recuperador:
    def __init__(self, emb="q06", excluir_indice=True, rerank="qwen06", hibrido=True):
        self.pags = paginas()
        self.tz = trozos(self.pags, excluir_indice)
        self.emb_n, self.rr_n, self.hibrido = emb, rerank, hibrido
        self.m = cargar_emb(emb)
        self.V = emb_trozos(emb, self.tz, self.m)
        import bm25s
        import Stemmer
        self.stem = Stemmer.Stemmer("english")
        self.bm = bm25s.BM25()
        self.bm.index(bm25s.tokenize([x["texto"] for x in self.tz], stopwords="en", stemmer=self.stem,
                                     show_progress=False), show_progress=False)
        self.rr = cargar_rerank(rerank) if rerank else None
        self.trad = json.load(io.open(ruta_trad(), encoding="utf-8")) if os.path.exists(ruta_trad()) else {}

    def candidatos(self, q, top=30):
        import bm25s
        qv = self.m.encode([q], prompt=INSTR_Q, normalize_embeddings=True)[0]
        dens = np.argsort(-(self.V @ qv))[:100]
        rank = {int(j): 1 / (60 + r + 1) for r, j in enumerate(dens)}
        if self.hibrido:
            qe = self.trad.get(q) or q
            res, _ = self.bm.retrieve(bm25s.tokenize([qe], stopwords="en", stemmer=self.stem, show_progress=False),
                                      k=100, show_progress=False)
            for r, j in enumerate(res[0]):
                rank[int(j)] = rank.get(int(j), 0) + 1 / (60 + r + 1)
        return sorted(rank, key=lambda j: -rank[j])[:top], rank

    def paginas_rank(self, q, top=30):
        cand, rrf = self.candidatos(q, top)
        if self.rr is not None:
            s = puntuar(self.rr, self.rr_n, q, [self.tz[j]["texto"] for j in cand])
        else:
            s = np.array([rrf[j] for j in cand])
        mejor = {}
        for j, sc in zip(cand, s):
            pi = self.tz[j]["pi"]
            if pi not in mejor or sc > mejor[pi][0]:
                mejor[pi] = (float(sc), j)
        return sorted(mejor.items(), key=lambda kv: -kv[1][0])  # [(pi, (puntaje, trozo))]

    def contexto(self, q, k=4, tau=None):
        out = []
        for pi, (sc, j) in self.paginas_rank(q)[:k]:
            if tau is not None and sc < tau:
                continue
            p = self.pags[pi]
            t = p["texto"]
            if len(t) > TOPE_PAG:
                c = self.tz[j]["ini"] + TAM // 2
                a = max(0, min(len(t) - TOPE_PAG, c - TOPE_PAG // 2))
                t = ("…" if a else "") + t[a:a + TOPE_PAG] + ("…" if a + TOPE_PAG < len(t) else "")
            out.append({"libro": p["libro"], "pagina": p["pagina"], "puntaje": round(sc, 4),
                        "texto": f"[{CORTO[p['libro']]} p.{p['pagina']} | {LIBROS[p['libro']]} | {p['seccion']}]\n{t}"})
        return out


# ------------------------------------------------------------------ consultas con paginas de oro
def consultas_oro():
    qs = []
    for fuente, ruta in (("dev", DEV), ("test_info", TEST)):
        for c in leer(ruta):
            if fuente == "test_info" and c["tarea"] != "T2":
                continue
            oro = {(f["libro"], int(p)) for f in c["fuentes"] for p in f["paginas"]}
            if oro:
                qs.append({"fuente": fuente, "id": c["id"], "q": c["pregunta"], "oro": sorted(oro)})
    sint = os.path.join(REC, "sinteticas.jsonl")
    if os.path.exists(sint):
        for s in leer(sint):
            qs.append({"fuente": "sintetica", "id": s["id"], "q": s["pregunta"], "oro": [(s["libro"], s["pagina"])]})
    return qs


def metricas(rankings, qs):
    out = {}
    for f in sorted({q["fuente"] for q in qs}):
        sub = [(r, q) for r, q in zip(rankings, qs) if q["fuente"] == f]
        r5 = np.mean([any(x in r[:5] for x in map(tuple, q["oro"])) for r, q in sub])
        r10 = np.mean([any(x in r[:10] for x in map(tuple, q["oro"])) for r, q in sub])
        mrr = np.mean([next((1 / (i + 1) for i, x in enumerate(r) if x in set(map(tuple, q["oro"]))), 0) for r, q in sub])
        out[f] = {"n": len(sub), "recall@5": round(float(r5), 3), "recall@10": round(float(r10), 3),
                  "mrr": round(float(mrr), 3)}
    return out


def cmd_evaluar(a):
    qs = consultas_oro()
    res = []
    for emb in a.embs.split(","):
        for exc in (True, False):
            base = None
            for rr in ["", "qwen06", "bge"]:
                for hib in (False, True):
                    t0 = time.time()
                    if base is None or base.emb_n != emb:
                        base = Recuperador(emb, exc, None, hib)
                    base.hibrido = hib
                    if rr and (base.rr is None or base.rr_n != rr):
                        import torch
                        base.rr = None
                        torch.cuda.empty_cache()
                        base.rr, base.rr_n = cargar_rerank(rr), rr
                    if not rr:
                        base.rr, base.rr_n = None, ""
                    rk = [[(base.pags[pi]["libro"], base.pags[pi]["pagina"]) for pi, _ in base.paginas_rank(q["q"])]
                          for q in qs]
                    fila = {"emb": emb, "excluir_indice": exc, "rerank": rr or "ninguno", "hibrido": hib,
                            "s_por_consulta": round((time.time() - t0) / len(qs), 3), "metricas": metricas(rk, qs)}
                    print(json.dumps(fila, ensure_ascii=False), flush=True)
                    res.append(fila)
            del base
            import torch
            torch.cuda.empty_cache()
    json.dump({"consultas": {f: sum(q["fuente"] == f for q in qs) for f in {q["fuente"] for q in qs}},
               "nota": "test_info: 5 casos T2 del test con paginas citadas, solo informativo (no se usa para elegir)",
               "malla": res}, io.open(os.path.join(REC, "malla_recuperacion.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def cmd_traducir(a):
    textos = []
    for ruta in a.casos:
        textos += [c["pregunta"] for c in leer(ruta)]
    sint = os.path.join(REC, "sinteticas.jsonl")
    if a.sinteticas and os.path.exists(sint):
        textos += [s["pregunta"] for s in leer(sint)]
    c = traducir(textos)
    print(len(c), "traducciones en cache")


def cmd_sinteticas(a):
    usadas = set()
    for ruta in (TEST, DEV):
        for c in leer(ruta):
            usadas |= {(f["libro"], int(p)) for f in c["fuentes"] for p in f["paginas"]}
    cand = [p for p in paginas() if not p["indice"] and (p["libro"], p["pagina"]) not in usadas and len(p["texto"]) > 1200]
    rnd = random.Random(20261030)
    elegidas = rnd.sample(cand, min(a.n, len(cand)))
    out = []
    for i, p in enumerate(elegidas):
        es = i % 2 == 0
        instr = ("Write ONE question in Spanish" if es else "Write ONE question in English")
        r = requests.post(f"{OLLAMA}/v1/chat/completions", timeout=180, json={
            "model": CHAT, "temperature": 0, "seed": 42, "max_tokens": 96,
            "messages": [{"role": "user", "content": f"{instr} that a software architecture student could ask and that "
                          "is answered by the following book page. Do not mention the page or the book. Output only "
                          f"the question.\n\nPAGE:\n{p['texto'][:3000]}"}]})
        r.raise_for_status()
        q = r.json()["choices"][0]["message"]["content"].strip().strip('"')
        out.append({"id": f"S{i + 1:03d}", "idioma": "es" if es else "en", "libro": p["libro"], "pagina": p["pagina"],
                    "pregunta": q})
    with io.open(os.path.join(REC, "sinteticas.jsonl"), "w", encoding="utf-8") as fh:
        for s in out:
            fh.write(json.dumps(s, ensure_ascii=False) + "\n")
    print(len(out), "sinteticas")


def cmd_contextos(a):
    cfg = json.load(io.open(a.config, encoding="utf-8"))
    r = Recuperador(cfg["emb"], cfg["excluir_indice"], cfg["rerank"] or None, cfg["hibrido"])
    tareas = set(cfg.get("tareas", ["T1", "T2", "T3", "T4"]))
    out = {"_meta": {"config": cfg, "generado_con": "arnes/rag_s14.py contextos"}}
    for c in leer(a.casos):
        if c["tarea"] not in tareas:
            continue
        t0 = time.time()
        ctx = r.contexto(c["pregunta"], cfg["k"], cfg.get("tau"))
        out[c["id"]] = {"fragmentos": [x["texto"] for x in ctx],
                        "paginas": [[x["libro"], x["pagina"], x["puntaje"]] for x in ctx],
                        "s_recuperacion": round(time.time() - t0, 3)}
    json.dump(out, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(a.salida, len(out) - 1)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("traducir"); p.add_argument("--casos", nargs="*", default=[]); p.add_argument("--sinteticas", action="store_true")
    p = sp.add_parser("sinteticas"); p.add_argument("--n", type=int, default=100)
    p = sp.add_parser("evaluar"); p.add_argument("--embs", default="q06,q4b")
    p = sp.add_parser("contextos"); p.add_argument("--casos", required=True); p.add_argument("--config", required=True); p.add_argument("--salida", required=True)
    a = ap.parse_args()
    {"traducir": cmd_traducir, "sinteticas": cmd_sinteticas, "evaluar": cmd_evaluar, "contextos": cmd_contextos}[a.cmd](a)


if __name__ == "__main__":
    main()
