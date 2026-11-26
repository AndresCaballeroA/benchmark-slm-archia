# -*- coding: utf-8 -*-
"""S17, C1: junta todos los ítems de T1 ya calificados (hoja del test del S16, hoja del test del S14 y hojas del dev del
S14 y del S16) con sus notas, justificaciones y longitud de la respuesta. No califica nada nuevo.
Salida: resultados/S17_estudios/c1_diagnostico/t1_items.jsonl (un ítem por línea; en hojas con 3 evaluadores, la
mediana por eje y las tres justificaciones).
Uso: ~/venv_slm/bin/python c1_t1_items_s17.py
"""
import glob
import io
import json
import os
import re
import statistics as st

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")
SAL = os.path.join(RES, "S17_estudios", "c1_diagnostico", "t1_items.jsonl")
EJES = ["correccion", "viabilidad", "alineacion"]
HOJAS = [  # (nombre, carpeta, conjunto)
    ("test_S16", "S16_final/test_final/calif", "test"),
    ("test_S14", "S14_mejora/test_final/calif", "test"),
    ("dev_finalistas_S16", "S16_final/calif_finalistas", "dev"),
    ("dev_barrido1_S16", "S16_final/calif_barrido1", "dev"),
    ("dev_barrido2_S16", "S16_final/calif_barrido2", "dev"),
    ("dev_ronda1_S14", "S14_mejora/palancas/calif_ronda1", "dev"),
    ("dev_ronda4_S14", "S14_mejora/palancas/calif_ronda4", "dev"),
    ("dev_ronda5_S14", "S14_mejora/palancas/calif_ronda5", "dev"),
    ("dev_ronda6_S14", "S14_mejora/palancas/calif_ronda6", "dev"),
]


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def campos(resp):
    """Longitud en palabras de cada campo del investigatorSchema si la respuesta es JSON."""
    txt = resp.strip()
    m = re.search(r"\{.*\}", txt, re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except Exception:
        d = None
    if not isinstance(d, dict):
        return None
    return {k: len(re.findall(r"\w+", str(d.get(k, "")))) for k in ("definition", "useCases", "examples")}


def main():
    casos = {}
    for p in [os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl"), os.path.join(RES, "S14_mejora", "dev", "dev.jsonl")]:
        for l in io.open(p, encoding="utf-8"):
            c = json.loads(l)
            casos[c["id"]] = c
    n = 0
    with io.open(SAL, "w", encoding="utf-8") as fh:
        for nombre, carpeta, conj in HOJAS:
            d = os.path.join(RES, carpeta)
            llave = lj(os.path.join(d, "llave.json"))
            llave = {x["id_ciego"]: x for x in (llave["items"] if isinstance(llave, dict) else llave)}
            hoja = {x["id_ciego"]: x for p in glob.glob(os.path.join(d, "hoja_lote*.json")) for x in lj(p)}
            notas = {}
            for p in sorted(glob.glob(os.path.join(d, "calif_*.json"))):
                b = os.path.basename(p)
                if not re.match(r"calif_(e[A-C]_)?lote\d+\.json$", b):
                    continue
                for x in lj(p):
                    notas.setdefault(x["id_ciego"], []).append(x)
            for idc, k in llave.items():
                if k["tarea"] != "T1" or idc not in notas:
                    continue
                ns = notas[idc]
                med = {e: st.median([x[e] for x in ns]) for e in EJES}
                resp = hoja[idc]["respuesta"]
                c = casos[k["id_caso"]]
                fh.write(json.dumps({"hoja": nombre, "conjunto": conj, "config": k["config"], "id_caso": k["id_caso"],
                                     "idioma": c["idioma"], "cobertura": c["cobertura"], "n_evaluadores": len(ns),
                                     **med, "media": round(sum(med.values()) / 3, 3),
                                     "justificaciones": [x.get("justificacion", "") for x in ns],
                                     "palabras": len(re.findall(r"\w+", resp)), "caracteres": len(resp),
                                     "campos": campos(resp), "n_puntos_clave": len(c["puntos_clave"])},
                                    ensure_ascii=False) + "\n")
                n += 1
    print(n, "ítems de T1 ->", SAL)


if __name__ == "__main__":
    main()
