# -*- coding: utf-8 -*-
"""Conteo de fragmentos del indice de recuperacion: hoy frente a la version corregida.

Replica la division de build_vectorstore.py (RecursiveCharacterTextSplitter con chunk_size=1200,
chunk_overlap=200 y separadores ["\\n\\n", "\\n", ". ", " ", ""]) sobre el texto del corpus
extraido por pagina. No genera embeddings: solo cuenta, que es lo que se puede hacer sin la API.

El conteo es APROXIMADO: el texto viene de pypdfium2 y no de PyPDFLoader, y el divisor es una
reimplementacion del algoritmo recursivo, no la biblioteca de LangChain.

Hoy (build_vectorstore.py):
  - solo 2 de los 6 PDF entran (ALLOWED_BOOKS, lineas 31-42)
  - Chroma.from_documents se llama dos veces con los mismos fragmentos (lineas 116 y 122)
Corregido:
  - los 6 PDF, una sola ingesta

Uso: python conteo_corpus.py --corpus ../corpus --salida ../resultados/conteo_corpus.json
"""
import argparse
import glob
import io
import json
import os
import re

CHUNK, OVERLAP = 1200, 200
SEPARADORES = ["\n\n", "\n", ". ", " ", ""]
INDEXADOS_HOY = ["SAIP", "EVAL"]
TODOS = ["SAIP", "EVAL", "SSA18", "SSA20", "SSA21", "SSA25"]


def _dividir(texto, seps):
    if len(texto) <= CHUNK:
        return [texto]
    sep = next((x for x in seps if x == "" or x in texto), "")
    resto = seps[seps.index(sep) + 1:] if sep in seps else []
    partes = list(texto) if sep == "" else texto.split(sep)
    buenas, actual = [], []

    def cerrar():
        if actual:
            buenas.append(sep.join(actual))

    largo = 0
    for p in partes:
        if len(p) > CHUNK:
            cerrar(); actual.clear(); largo = 0
            buenas.extend(_dividir(p, resto) if resto else [p[i:i + CHUNK] for i in range(0, len(p), CHUNK - OVERLAP)])
            continue
        extra = len(p) + (len(sep) if actual else 0)
        if largo + extra > CHUNK and actual:
            cerrar()
            # conservar solapamiento desde el final
            while actual and largo > OVERLAP:
                largo -= len(actual[0]) + len(sep)
                actual.pop(0)
        actual.append(p)
        largo = sum(len(x) for x in actual) + len(sep) * (len(actual) - 1)
    cerrar()
    return [b for b in buenas if b.strip()]


def fragmentos_de(libro, corpus):
    n, paginas_indice = 0, 0
    for f in sorted(glob.glob(os.path.join(corpus, libro, "p*.txt"))):
        t = io.open(f, encoding="utf-8").read()
        n += len(_dividir(t, SEPARADORES))
        # pagina de indice: muchas lineas que terminan en numeros de pagina
        lineas = [l for l in t.splitlines() if l.strip()]
        if lineas and sum(1 for l in lineas if re.search(r"\d{1,3}(,\s*\d{1,3})*\s*$", l)) / len(lineas) > 0.5:
            paginas_indice += 1
    return n, paginas_indice, len(glob.glob(os.path.join(corpus, libro, "p*.txt")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="../corpus")
    ap.add_argument("--salida", default="../resultados/conteo_corpus.json")
    a = ap.parse_args()
    por_libro = {}
    for b in TODOS:
        n, idx, pags = fragmentos_de(b, a.corpus)
        por_libro[b] = {"paginas": pags, "fragmentos": n, "paginas_tipo_indice": idx}
        print(f"{b:6s} paginas={pags:4d} fragmentos={n:5d} paginas_tipo_indice={idx}")
    hoy_unicos = sum(por_libro[b]["fragmentos"] for b in INDEXADOS_HOY)
    res = {
        "aproximado": True,
        "por_libro": por_libro,
        "hoy_fragmentos_unicos": hoy_unicos,
        "hoy_vectores_en_coleccion": hoy_unicos * 2,
        "corregido_vectores": sum(por_libro[b]["fragmentos"] for b in TODOS),
        "corregido_libros": len(TODOS),
        "hoy_libros": len(INDEXADOS_HOY),
    }
    print(f"\nHoy: {hoy_unicos} fragmentos unicos de 2 libros, {res['hoy_vectores_en_coleccion']} vectores por la doble ingesta")
    print(f"Corregido: {res['corregido_vectores']} vectores de 6 libros, sin duplicados")
    io.open(a.salida, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
