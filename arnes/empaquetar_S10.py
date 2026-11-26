# -*- coding: utf-8 -*-
"""Empaqueta los resultados nuevos del S10 en ~/paquete_S10/resultados_S10.zip.

Incluye: las tres repeticiones de la corrida 3, el analisis v1, el indice reconstruido, el render de
Mermaid, el nivel sistema, la memoria, los scripts del arnes que se crearon o cambiaron en el S10 y los
entregables (pptx, docx y pdf). Antes de escribir el zip busca cualquier cosa con forma de clave de API
y aborta si la encuentra: ninguna clave puede salir en los resultados.

Uso: python empaquetar_S10.py
"""
import glob
import io
import os
import re
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.normpath(os.path.join(AQUI, ".."))
PAQUETE = os.path.normpath(os.path.join(BENCH, ".."))
SALIDA = os.path.join(PAQUETE, "resultados_S10.zip")

RESULTADOS = ["corrida3-S10-r1", "corrida3-S10-r2", "corrida3-S10-r3", "analisis_v1", "indice_S10", "indice_S10_local",
              "mermaid_S10", "sistema_S10", "corrida3-S10-memoria_modelos.json", "gasto_api.md"]
ARNES = ["analisis_v1.py", "costo_api.py", "experimento_indice.py", "proxy_archia.py", "sistema_archia.py",
         "validar_mermaid.py", "clasificar_t2.py", "juez.py", "validacion_juez.py", "resumen.py", "empaquetar_S10.py",
         "juez.py.orig_S8", "validacion_juez.py.orig_S8", "resumen.py.orig_S8"]
ENTREGABLE = ["build_deck_s10.py", "build_informe_s10.py", "build_guia_s10.py", "contenido_S10.md", "estado_sprint1.json"]
RAIZ = ["Checkpoint S10 - Benchmark v1.pptx", "Checkpoint S10 - Benchmark v1.pdf", "S10 - Benchmark v1.docx",
        "S10 - Benchmark v1.pdf", "Guia para presentar el checkpoint S10.docx", "Guia para presentar el checkpoint S10.pdf"]
CLAVE = re.compile(rb"sk-(proj-)?[A-Za-z0-9_\-]{20,}")


def archivos():
    for r in RESULTADOS:
        ruta = os.path.join(BENCH, "resultados", r)
        if os.path.isfile(ruta):
            yield ruta, os.path.join("resultados", r)
        for f in glob.glob(os.path.join(ruta, "**", "*"), recursive=True):
            if os.path.isfile(f) and not f.endswith(".npy"):
                yield f, os.path.relpath(f, BENCH)
    for a in ARNES:
        f = os.path.join(AQUI, a)
        if os.path.exists(f):
            yield f, os.path.join("arnes", a)
    for e in ENTREGABLE:
        f = os.path.join(BENCH, "entregable", e)
        if os.path.exists(f):
            yield f, os.path.join("entregable", e)
    for r in RAIZ:
        f = os.path.join(PAQUETE, r)
        if os.path.exists(f):
            yield f, os.path.join("entregables", r)
    f = os.path.join(BENCH, "CONTINUAR_AQUI.md")
    if os.path.exists(f):
        yield f, "CONTINUAR_AQUI.md"
    # accesos directos pedidos por Andres en la raiz del zip
    for nombre, ruta in (("S10_variabilidad.csv", os.path.join(BENCH, "resultados", "analisis_v1", "S10_variabilidad.csv")),
                         ("analisis_v1.json", os.path.join(BENCH, "resultados", "analisis_v1", "analisis_v1.json")),
                         ("gasto_api.md", os.path.join(BENCH, "resultados", "gasto_api.md"))):
        if os.path.exists(ruta):
            yield ruta, nombre


def main():
    lista = list(archivos())
    for f, _ in lista:
        if CLAVE.search(io.open(f, "rb").read()):
            raise SystemExit(f"ABORTADO: {f} contiene algo con forma de clave de API")
    with zipfile.ZipFile(SALIDA, "w", zipfile.ZIP_DEFLATED) as z:
        for f, nombre in lista:
            z.write(f, os.path.join("resultados_S10", nombre))
    print(f"{len(lista)} archivos -> {SALIDA} ({os.path.getsize(SALIDA) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
