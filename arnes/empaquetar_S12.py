# -*- coding: utf-8 -*-
"""Empaqueta los resultados del S12 en ~/paquete_S10/S12/resultados_S12.zip: resultados nuevos, analisis_s12,
la carpeta arnes/ (con lo nuevo), los generadores *_s12.py y el conjunto sin T5. Nunca incluye la clave."""
import glob
import os
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(AQUI)
PAQ = os.path.dirname(BASE)
OUT = os.path.join(PAQ, "S12", "resultados_S12.zip")
PATRONES = ["resultados/corrida4-S12-*/**", "resultados/corrida4-S12-*", "resultados/indice_S12/**", "resultados/sistema_S12/**",
            "resultados/juez_v2_S12/**", "resultados/analisis_s12/**", "resultados/modelos_S12_api_show.json",
            "resultados/corrida3-S10-r*/calificaciones_v2_*.csv", "resultados/indice_S10/calificaciones_v2_*.csv",
            "resultados/CONTINUAR_AQUI_S10_original.md", "arnes/*.py", "arnes/*.json", "arnes/*.orig_S10",
            "entregable/*s12*.py", "entregable/estado_s12.json", "entregable/trazas_deck_s12.json",
            "conjunto_evaluacion/casos_sin_T5.jsonl", "conjunto_evaluacion/rubrica.md", "CONTINUAR_AQUI.md"]
archivos = set()
for p in PATRONES:
    for f in glob.glob(os.path.join(BASE, p), recursive=True):
        if os.path.isfile(f) and "clave" not in os.path.basename(f).lower() and "__pycache__" not in f:
            archivos.add(f)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(archivos):
        z.write(f, os.path.join("benchmark-slm", os.path.relpath(f, BASE)))
print("OK ->", OUT, "|", len(archivos), "archivos")
