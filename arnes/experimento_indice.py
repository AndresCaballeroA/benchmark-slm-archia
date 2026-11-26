# -*- coding: utf-8 -*-
"""Linea base del corpus: indice reconstruido y tasa de rechazo en T2 con recuperacion REAL.

Compromiso del S8 para el S9: "Reconstruir el indice: 6 PDF, una ingesta, titulos correctos y recorte
de 2 x 2000. Entregable: conteo de fragmentos y tasa de rechazo en T2."

Dos condiciones, con la misma recuperacion de local_RAG (graph.py:985-1022):
  hoy        build_vectorstore.py tal cual: 2 de los 6 PDF, Chroma.from_documents dos veces con los
             mismos fragmentos (cada fragmento queda duplicado) y recorte de 2 fragmentos x 400 caracteres.
  corregido  los 6 PDF, una sola ingesta, titulos correctos y recorte de 2 x 2000.

Mismo divisor que ArchIA (RecursiveCharacterTextSplitter de LangChain, 1200/200, mismos separadores),
mismo cargador (pypdf, que es lo que usa PyPDFLoader) y el mismo modelo de embeddings
(text-embedding-3-small). La busqueda es por similitud coseno, que con embeddings normalizados ordena
igual que la distancia L2 por defecto de Chroma. El indice vive aqui, nunca en el chroma_db de ArchIA.

Fases:
  indice   carga, divide, cuenta, calcula embeddings (API) y guarda la recuperacion de cada caso T2
  t2       corre T2 con la recuperacion guardada, para un modelo, en formato del runner (el juez lo lee)

Uso:
  python experimento_indice.py indice --api-key-env OPENAI_API_KEY
  python experimento_indice.py t2 --modelo qwen2.5:3b --reps 3
  python experimento_indice.py t2 --modelo gpt-5-mini --base-url https://api.openai.com/v1 --api-key-env OPENAI_API_KEY --max-tokens 8000 --reps 3
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import time

import numpy as np
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(AQUI, "..", "..", "ArchIA-main", "back", "docs"))
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos.jsonl"))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "resultados", "indice_S10"))

# archivo -> (clave del corpus, titulo que le pone ArchIA hoy, titulo correcto)
LIBROS = {
    "Software Architecture in practice.pdf": ("SAIP", "Software Architecture in Practice (3e)",
                                              "Software Architecture in Practice, 3a ed. (extracto)"),
    "Software architectures evaluation.pdf": ("EVAL", "Evaluating Software Architectures",
                                              "Documenting Software Architectures (Clements et al., borrador 2001)"),
    "Software Systems Architecture cap18.pdf": ("SSA18", None, "Software Systems Architecture, cap. 18"),
    "Software Systems Architecture cap20.pdf": ("SSA20", None, "Software Systems Architecture, cap. 20"),
    "Software Systems Architecture cap21.pdf": ("SSA21", None, "Software Systems Architecture, cap. 21"),
    "Software Systems Architecture cap25pdf.pdf": ("SSA25", None, "Software Systems Architecture, cap. 25"),
}
CONDICIONES = {"hoy_2x400": 400, "corregido_2x2000": 2000}


def cargar_paginas(archivo):
    from pypdf import PdfReader
    r = PdfReader(os.path.join(DOCS, archivo))
    return [(i, p.extract_text() or "") for i, p in enumerate(r.pages)]


def dividir(paginas, libro, titulo):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    sp = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=200, add_start_index=True,
                                        separators=["\n\n", "\n", ". ", " ", ""])
    out = []
    for i, texto in paginas:
        for d in sp.create_documents([texto], metadatas=[{"libro": libro, "titulo": titulo, "pagina0": i}]):
            out.append({"texto": d.page_content, **d.metadata})
    return out


def embeddings(textos, clave, modelo="text-embedding-3-small", lote=96):
    if EMB.startswith("ollama:"):
        return embeddings_ollama(textos, EMB.split(":", 1)[1])
    vecs, tokens = [], 0
    for i in range(0, len(textos), lote):
        for intento in range(5):
            r = requests.post("https://api.openai.com/v1/embeddings", timeout=120,
                              headers={"Authorization": f"Bearer {clave}"},
                              json={"model": modelo, "input": textos[i:i + lote]})
            if r.status_code == 200:
                break
            time.sleep(2 + 3 * intento)
        r.raise_for_status()
        d = r.json()
        vecs += [x["embedding"] for x in sorted(d["data"], key=lambda x: x["index"])]
        tokens += d.get("usage", {}).get("prompt_tokens", 0)
    return np.array(vecs, dtype=np.float32), tokens


EMB = "openai"  # o "ollama:<modelo>" para una variante 100% local


def embeddings_ollama(textos, modelo, lote=64):
    """Variante local: embeddings de Ollama (/api/embed), normalizados para busqueda coseno."""
    vecs = []
    for i in range(0, len(textos), lote):
        r = requests.post("http://127.0.0.1:11434/api/embed", json={"model": modelo, "input": textos[i:i + lote]},
                          timeout=600)
        r.raise_for_status()
        vecs += r.json()["embeddings"]
    V = np.array(vecs, dtype=np.float32)
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-12
    return V, None


def consultas_local_rag(q):
    """Textual de local_RAG (graph.py:991-1000): la pregunta y sus variantes con sinonimos."""
    q = (q or "").strip()
    sin = []
    if re.search(r"\badd\b", q, re.I):
        sin += ["Attribute-Driven Design", "ADD 3.0", "architecture design method ADD", "Bass Clements Kazman ADD",
                "quality attribute scenarios ADD"]
    if re.search(r"scalab|latenc|throughput|performance|tactic", q, re.I):
        sin += ["performance and scalability tactics", "latency tactics", "scalability tactics",
                "architectural tactics performance"]
    return [q] + [f"{q} — {s}" for s in sin]


def recuperar(qvecs, M, ids, k=6, tope=8):
    """Replica el ciclo de local_RAG: k=6 por consulta, acumula hasta 8 documentos."""
    docs = []
    for qv in qvecs:
        sims = M @ qv
        orden = np.argsort(-sims, kind="stable")[:k]
        for j in orden:
            docs.append((ids[j], float(sims[j])))
            if len(docs) >= tope:
                break
        if len(docs) >= tope:
            break
    return docs


def fase_indice(a):
    clave = os.environ.get(a.api_key_env, "")
    if not clave and not EMB.startswith("ollama:"):
        raise SystemExit(f"La variable {a.api_key_env} esta vacia")
    os.makedirs(SALIDA, exist_ok=True)
    casos = [json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()]
    t2 = [c for c in casos if c["tarea"] == "T2"]

    frag = {}  # condicion -> lista de fragmentos (con duplicados en "hoy")
    unicos = []  # fragmentos unicos para embeber, por (libro, pagina0, start_index)
    por_libro = {}
    for archivo, (libro, titulo_hoy, titulo_ok) in LIBROS.items():
        pags = cargar_paginas(archivo)
        partes = dividir(pags, libro, titulo_ok)
        por_libro[libro] = {"archivo": archivo, "paginas": len(pags), "fragmentos": len(partes),
                            "titulo_hoy": titulo_hoy, "titulo_correcto": titulo_ok,
                            "indexado_hoy": titulo_hoy is not None}
        for p in partes:
            p["uid"] = len(unicos)
            unicos.append(p)
    hoy_unicos = [p for p in unicos if por_libro[p["libro"]]["indexado_hoy"]]
    frag["hoy_2x400"] = [u for p in hoy_unicos for u in (p, p)]  # dos ingestas: cada fragmento dos veces, adyacentes
    frag["corregido_2x2000"] = list(unicos)

    vec_path = os.path.join(SALIDA, "embeddings_fragmentos.npy")
    if os.path.exists(vec_path) and np.load(vec_path).shape[0] == len(unicos):
        V, tok_frag = np.load(vec_path), None
    else:
        V, tok_frag = embeddings([p["texto"] for p in unicos], clave)
        np.save(vec_path, V)
    Q, tok_q = {}, 0
    for c in t2:
        qs = consultas_local_rag(c["pregunta"])
        qv, t = embeddings(qs, clave)
        Q[c["id"]] = qv
        tok_q += t or 0

    recup = {}
    for cond, lista in frag.items():
        M = V[[p["uid"] for p in lista]]
        ids = list(range(len(lista)))
        tope = CONDICIONES[cond]
        recup[cond] = {}
        for c in t2:
            docs = recuperar(Q[c["id"]], M, ids)
            elegidos = [lista[i] for i, _ in docs]
            citadas = {(f["libro"], int(p)) for f in c.get("fuentes") or [] for p in f.get("paginas") or []}
            pag = lambda p: (p["libro"], p["pagina0"] + 1)  # el corpus numera desde 1; pypdf desde 0
            preview = []
            for i, p in enumerate(elegidos[:2], 1):
                s = (p["texto"] or "").replace("\n", " ").strip()
                s = (s[:tope] + "…") if len(s) > tope else s
                preview.append(f"[{i}] {s}")
            recup[cond][c["id"]] = {
                "fragmentos": preview,
                "caracteres_contexto": sum(len(x) for x in preview),
                "top2": [{"libro": p["libro"], "pagina": p["pagina0"] + 1, "uid": p["uid"], "sim": round(s, 4)}
                         for p, (_, s) in zip(elegidos[:2], docs[:2])],
                "top2_mismo_fragmento": len(elegidos) >= 2 and elegidos[0]["uid"] == elegidos[1]["uid"],
                "acierto_top2": any(pag(p) in citadas for p in elegidos[:2]) if citadas else None,
                "acierto_top8": any(pag(p) in citadas for p in elegidos) if citadas else None,
                "libros_top8": sorted({p["libro"] for p in elegidos}),
            }
    res = {
        "generado_con": "arnes/experimento_indice.py indice", "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "divisor": "RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=200, add_start_index=True)",
        "cargador": "pypdf PdfReader.extract_text (lo que usa PyPDFLoader)",
        "embeddings": "text-embedding-3-small" if EMB == "openai" else EMB, "busqueda": "coseno, k=6 por consulta, hasta 8 documentos, 2 al prompt",
        "por_libro": por_libro,
        "hoy": {"libros": sum(v["indexado_hoy"] for v in por_libro.values()),
                "fragmentos_unicos": len(hoy_unicos), "vectores_en_coleccion": len(frag["hoy_2x400"])},
        "corregido": {"libros": len(por_libro), "vectores": len(unicos)},
        "tokens_embeddings": {"fragmentos": tok_frag, "consultas": tok_q},
        "recuperacion": recup,
    }
    io.open(os.path.join(SALIDA, "indice.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))
    print(json.dumps({k: res[k] for k in ("por_libro", "hoy", "corregido", "tokens_embeddings")}, ensure_ascii=False, indent=2))
    for cond in CONDICIONES:
        print(cond, {cid: (r["acierto_top2"], r["top2_mismo_fragmento"]) for cid, r in recup[cond].items()})


def fase_t2(a):
    import prompts  # noqa: F401  (mismo paquete del arnes)
    from backends import OpenAICompatible
    from experimento_recorte import PATRONES_RECHAZO, prompt_t2

    idx = json.load(io.open(os.path.join(SALIDA, "indice.json"), encoding="utf-8"))
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()}
    clave = os.environ.get(a.api_key_env, "") if a.api_key_env else "no-requerida"
    be = OpenAICompatible(a.base_url, a.modelo, api_key=clave, max_tokens=a.max_tokens)
    r0 = be.completar([{"role": "user", "content": "Reply with the single word: ok"}])
    if r0.error:
        raise SystemExit(f"El servidor no respondio: {r0.error}")
    nombre = a.modelo.replace(":", "-").replace("/", "_")
    cols = ["id_corrida", "modelo", "condicion", "id_caso", "cobertura", "idioma", "caracteres_contexto",
            "acierto_top2", "top2_mismo_fragmento", "tokens_entrada", "tokens_salida", "ttft_ms", "total_ms",
            "rechaza_heuristica", "cita_fragmento", "salida_recortada"]
    # S12: --salida-t2 escribe en otra carpeta (el indice y su recuperacion se leen de SALIDA)
    dir_t2 = a.salida_t2 or SALIDA
    os.makedirs(dir_t2, exist_ok=True)
    ruta_csv = os.path.join(dir_t2, f"{nombre}__t2.csv")
    ruta_jsonl = os.path.join(dir_t2, f"{nombre}__t2.respuestas.jsonl")
    with io.open(ruta_csv, "w", newline="", encoding="utf-8") as fh, io.open(ruta_jsonl, "w", encoding="utf-8") as fj:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for rep in range(1, a.reps + 1):
            idc = f"{a.prefijo_corrida}-r{rep}"
            for cond in CONDICIONES:
                for cid, rc in idx["recuperacion"][cond].items():
                    c = casos[cid]
                    prompt = prompt_t2(c["pregunta"], rc["fragmentos"])
                    r = be.completar([{"role": "user", "content": prompt}])
                    txt = r.texto or ""
                    w.writerow({"id_corrida": idc, "modelo": a.modelo, "condicion": cond, "id_caso": cid,
                                "cobertura": c["cobertura"], "idioma": c["idioma"],
                                "caracteres_contexto": rc["caracteres_contexto"], "acierto_top2": rc["acierto_top2"],
                                "top2_mismo_fragmento": rc["top2_mismo_fragmento"],
                                "tokens_entrada": r.tokens_entrada, "tokens_salida": r.tokens_salida,
                                "ttft_ms": round(r.ttft_ms or 0, 1), "total_ms": round(r.total_ms or 0, 1),
                                "rechaza_heuristica": bool(PATRONES_RECHAZO.search(txt[:400])),
                                "cita_fragmento": bool(re.search(r"\[\d+\]", txt)),
                                "salida_recortada": txt[:300].replace("\n", " ")})
                    # mismo formato que runner.py, para que juez.py califique (modo_formato = condicion)
                    fj.write(json.dumps({"id_corrida": idc, "modelo": a.modelo, "modo_formato": cond, "prueba": "tarea",
                                         "etiqueta_llamada": "local_RAG_sintesis", "id_caso": cid, "id_tarea": "T2",
                                         "idioma": c["idioma"], "cobertura": c["cobertura"], "exito_esquema": None,
                                         "ajustes_servidor": list(be.ajustes), "prompt_usuario": prompt,
                                         "salida": txt, "error": r.error}, ensure_ascii=False) + "\n")
                    fh.flush()
                    fj.flush()
                    print(f"  r{rep} {cond:17s} {cid} rechaza={bool(PATRONES_RECHAZO.search(txt[:400]))}", flush=True)
    print("OK ->", ruta_csv)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="fase", required=True)
    i = sub.add_parser("indice")
    i.add_argument("--api-key-env", default="OPENAI_API_KEY")
    t = sub.add_parser("t2")
    t.add_argument("--modelo", required=True)
    t.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    t.add_argument("--api-key-env", default="")
    t.add_argument("--max-tokens", type=int, default=2048)
    t.add_argument("--reps", type=int, default=3)
    t.add_argument("--salida-t2", default="", help="S12: carpeta de salida de T2 (por defecto, la del indice)")
    t.add_argument("--prefijo-corrida", default="indice-S10")
    for sp in (i, t):
        sp.add_argument("--embeddings", default="openai",
                        help='"openai" (text-embedding-3-small, como ArchIA) u "ollama:<modelo>" (variante local, resultados en indice_S10_local)')
    a = ap.parse_args()
    global SALIDA, EMB
    if a.embeddings != "openai":
        EMB = a.embeddings
        SALIDA = SALIDA + "_local"
    fase_indice(a) if a.fase == "indice" else fase_t2(a)


if __name__ == "__main__":
    main()
