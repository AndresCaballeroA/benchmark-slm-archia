# -*- coding: utf-8 -*-
"""S17, bloque A: ejemplos_test.json. Un caso del test por tarea, elegido con una regla fija (no por favorable):
el caso cuya nota de Granite recomendada (media de los tres ejes, cada eje con la mediana de los 3 evaluadores) queda más
cerca de la media de Granite en esa tarea; empate: el id menor. Para cada caso: la pregunta y los primeros 350
caracteres de las respuestas de la línea base (optima_r1), Granite recomendada (granite_rec) y gpt-5-mini, con su nota y
las justificaciones ya existentes de la hoja del test del S16 (test_final/calif). No genera calificaciones nuevas.
Uso: ~/venv_slm/bin/python ejemplos_test_s17.py
"""
import glob
import io
import json
import os
import statistics as st

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
CAL = os.path.join(RAIZ, "resultados", "S16_final", "test_final", "calif")
SAL = os.path.join(RAIZ, "resultados", "S17_estudios", "documentos", "ejemplos_test.json")
EJES = ["correccion", "viabilidad", "alineacion"]
CONFIGS = {"optima_r1": "Línea base (S14_optima, r1)", "granite_rec": "Granite 4.2 8B recomendada (S16)",
           "gpt-5-mini": "gpt-5-mini (salidas guardadas del S10)"}


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def main():
    llave = {x["id_ciego"]: x for x in lj(os.path.join(CAL, "llave.json"))["items"]}
    hoja = {x["id_ciego"]: x for p in sorted(glob.glob(os.path.join(CAL, "hoja_lote*.json"))) for x in lj(p)}
    notas = {}
    for p in sorted(glob.glob(os.path.join(CAL, "calif_e*_lote*.json"))):
        ev = os.path.basename(p).split("_")[1]
        for x in lj(p):
            notas.setdefault(x["id_ciego"], []).append((ev, x))
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl"), encoding="utf-8")}

    def nota(idc):
        med = {e: st.median([x[e] for _, x in notas[idc]]) for e in EJES}
        med["media"] = round(sum(med[e] for e in EJES) / 3, 3)
        return med

    por = {}
    for idc, k in llave.items():
        por.setdefault((k["config"], k["id_caso"]), idc)
    salida = {"generado_con": "arnes/ejemplos_test_s17.py",
              "regla_de_eleccion": ("Por tarea, el caso cuya nota de Granite recomendada queda más cerca de la media de Granite "
                                    "en esa tarea (empate: id menor). Es una regla fija para ilustrar el caso típico, no el favorable."),
              "fuente_notas": "resultados/S16_final/test_final/calif (3 evaluadores ciegos; mediana por eje)", "ejemplos": []}
    for t in ["T1", "T2", "T3", "T4"]:
        ids = sorted(c for c in casos if casos[c]["tarea"] == t)
        g = {c: nota(por[("granite_rec", c)])["media"] for c in ids}
        m = st.mean(g.values())
        elegido = min(ids, key=lambda c: (abs(g[c] - m), c))
        caso = casos[elegido]
        ej = {"tarea": t, "id_caso": elegido, "idioma": caso["idioma"], "cobertura": caso["cobertura"],
              "pregunta": caso["pregunta"], "media_granite_en_la_tarea": round(m, 3), "respuestas": []}
        for cfg, nombre in CONFIGS.items():
            idc = por[(cfg, elegido)]
            ej["respuestas"].append({"config": cfg, "nombre": nombre, "id_ciego": idc,
                                     "inicio_respuesta": hoja[idc]["respuesta"][:350],
                                     "nota_mediana": nota(idc),
                                     "justificaciones": {ev: x.get("justificacion", "") for ev, x in sorted(notas[idc])}})
        salida["ejemplos"].append(ej)
        print(t, elegido, round(m, 3), [(r["config"], r["nota_mediana"]["media"]) for r in ej["respuestas"]])
    json.dump(salida, io.open(SAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
