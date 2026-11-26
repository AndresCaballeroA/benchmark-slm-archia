# -*- coding: utf-8 -*-
"""Reconstruye corpus/<LIBRO>/pNNNN.txt (una página por archivo) desde los seis PDF del corpus de ArchIA.

El corpus no se publica porque los libros tienen derechos de autor. Los PDF están en la carpeta back/docs de la copia de
ArchIA. El texto se extrae con pypdf (PdfReader.extract_text), el mismo cargador que usa el PyPDFLoader de ArchIA; la
página N del PDF queda en pNNNN.txt (numeración desde 1), que es la que citan los casos en "fuentes".

Uso:
  python extraer_corpus.py --docs <ruta a ArchIA>/back/docs
"""
import argparse
import os

from pypdf import PdfReader

AQUI = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.normpath(os.path.join(AQUI, "..", "corpus"))

LIBROS = {
    "SAIP": "Software Architecture in practice.pdf",
    "EVAL": "Software architectures evaluation.pdf",
    "SSA18": "Software Systems Architecture cap18.pdf",
    "SSA20": "Software Systems Architecture cap20.pdf",
    "SSA21": "Software Systems Architecture cap21.pdf",
    "SSA25": "Software Systems Architecture cap25pdf.pdf",
}
# páginas por libro en el corpus usado en el proyecto (para verificar la extracción)
PAGINAS = {"EVAL": 342, "SSA18": 22}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", required=True, help="carpeta back/docs de ArchIA con los seis PDF")
    a = ap.parse_args()
    for codigo, archivo in LIBROS.items():
        r = PdfReader(os.path.join(a.docs, archivo))
        d = os.path.join(CORPUS, codigo)
        os.makedirs(d, exist_ok=True)
        for i, pagina in enumerate(r.pages, start=1):
            with open(os.path.join(d, f"p{i:04d}.txt"), "w", encoding="utf-8") as f:
                f.write(pagina.extract_text() or "")
        aviso = ""
        if codigo in PAGINAS and PAGINAS[codigo] != len(r.pages):
            aviso = f"  (OJO: el corpus del proyecto tenía {PAGINAS[codigo]} páginas)"
        print(f"{codigo}: {len(r.pages)} páginas{aviso}")


if __name__ == "__main__":
    main()
