# -*- coding: utf-8 -*-
"""S17, B5: auditoría de fugas entre los textos de los prompts y palancas y el test congelado.
1. Para cada texto de prompt o palanca (L2, L2b, L2c, L3, L9, L11, L12, L15, instrucciones de formato, prefijos de T4,
   clasificador, prompt de T2 y traducción): 13-gramas de palabras compartidos con las preguntas, respuestas de referencia
   y puntos clave del test (umbral del S14), 6-gramas compartidos (más sensible, solo para listar) y coseno máximo
   (Qwen3-Embedding-0.6B, misma instrucción simétrica del S14) entre cada oración del prompt y cada pregunta o punto clave.
2. Conceptos de T1 del test que aparecen en el dev (y en el dev ampliado si existe): dónde aparecen (pregunta, respuesta
   o punto clave) y coseno entre la pregunta del dev y la del test, para separar solapamiento de tema y de pregunta.
Uso (venv ~/rag312, HF_HOME=~/hf): python b5_fugas_s17.py
"""
import io
import json
import os
import re
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.normpath(os.path.join(AQUI, ".."))
RES = os.path.join(RAIZ, "resultados")
SAL = os.path.join(RES, "S17_estudios", "b5_fugas", "auditoria_fugas.json")
TEST = os.path.join(RAIZ, "conjunto_evaluacion", "casos_sin_T5.jsonl")
DEV = os.path.join(RES, "S14_mejora", "dev", "dev.jsonl")
DEV_AMP = os.path.join(RES, "S17_estudios", "c2_palancas_t1", "dev_T1_ampliado.jsonl")
PR = "Instruct: Given a question, retrieve questions that ask the same thing\nQuery:"
# términos de los 6 conceptos de T1 del test (para el punto 2)
CONCEPTOS_T1 = {"T1-01": [r"(?-i:\bADD\b)", r"attribute[- ]driven design"], "T1-02": [r"\bproxy\b", r"\bproxies\b"],
                "T1-03": [r"\bfactory\b", r"\bf[aá]brica\b"],
                "T1-04": [r"quality attribute scenario", r"escenario[s]? de atributo"],
                "T1-05": [r"utility tree", r"[aá]rbol de utilidad"], "T1-06": [r"viewtype"]}


def leer(p):
    return [json.loads(l) for l in io.open(p, encoding="utf-8") if l.strip()]


def palabras(t):
    return re.findall(r"\w+", t.lower())


def ngr(t, n):
    w = palabras(t)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def textos_prompts():
    import correr_s14 as C
    import prompts as P
    import prompts_s14 as P14
    import contextos_t1_s17 as H
    from experimento_recorte import prompt_t2
    t = {"L2 (INSTR_CTX, T1 y T2)": C.INSTR_CTX, "L2b (INSTR_REF, descartada)": C.INSTR_REF,
         "L2c (INSTR_CTX_GENERAL, T1)": C.INSTR_CTX_GENERAL, "L9 (REFUERZO de formato)": C.REFUERZO,
         "L11 (GUIA_T1_RUBRICA, S17)": C.GUIA_T1_RUBRICA, "L15 (extensión de T1, S17)": "Write between 250 and 400 words in total across the three fields.",
         "L12 (PROMPT_HYDE, S17)": H.PROMPT_HYDE, "prompt de T2 de la línea base (optima)": prompt_t2("", []),
         "clasificador de ArchIA": P.clasificador(""),
         "traducción de L1": "Translate the following text into English. If it is already in English, repeat it unchanged. Output only the translation."}
    for k, v in P14.SISTEMA.items():
        t[f"L3 sistema {k}" + (" (en uso)" if k == "T4" else " (descartado)")] = v
    for k, v in P.EVAL_PREFIJOS.items():
        t[f"prefijo de T4 de ArchIA ({k})"] = v
    for e in ["investigatorSchema", "evaluatorSchema", "TACTICS_ARRAY_SCHEMA", "ClassifyOut"]:
        t[f"instrucción de formato descrito ({e})"] = P.instruccion(e, "descrito")
    caso_t3 = {"id": "x", "tarea": "T3", "pregunta": "", "idioma": "en"}
    t["envoltura de T3 de ArchIA"] = P.construir_llamadas(caso_t3, "descrito")[0]["mensajes"][-1]["content"]
    return t


def oraciones(t):
    return [s.strip() for s in re.split(r"(?<=[.:;!?])\s+|\n+", t) if len(palabras(s)) >= 4]


def main():
    from sentence_transformers import SentenceTransformer
    test = leer(TEST)
    ref = []
    for c in test:
        ref.append((c["id"], "pregunta", c["pregunta"]))
        ref.append((c["id"], "respuesta_referencia", c["respuesta_referencia"]))
        for i, p in enumerate(c["puntos_clave"]):
            ref.append((c["id"], f"punto_clave_{i}", p))
    m = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B", device="cuda")
    tp = textos_prompts()
    cos_ref = [r for r in ref if r[1] != "respuesta_referencia"]
    e_ref = m.encode([r[2] for r in cos_ref], prompt=PR, normalize_embeddings=True, batch_size=32)
    filas = []
    for nombre, txt in tp.items():
        n13 = {(cid, campo): sorted(" ".join(g) for g in (ngr(txt, 13) & ngr(t, 13))) for cid, campo, t in ref}
        n6 = {(cid, campo): sorted(" ".join(g) for g in (ngr(txt, 6) & ngr(t, 6))) for cid, campo, t in ref}
        os_ = oraciones(txt) or [txt]
        e = m.encode(os_, prompt=PR, normalize_embeddings=True, batch_size=32)
        s = e @ e_ref.T
        i, j = np.unravel_index(int(np.argmax(s)), s.shape)
        filas.append({"texto": nombre, "palabras": len(palabras(txt)),
                      "n_13gramas_compartidos": sum(len(v) for v in n13.values()),
                      "casos_con_13grama": sorted({k[0] for k, v in n13.items() if v}),
                      "6gramas_compartidos": {f"{k[0]}|{k[1]}": v for k, v in n6.items() if v},
                      "coseno_max": round(float(s[i, j]), 4), "par_coseno_max": {"oracion_prompt": os_[i], "test": f"{cos_ref[j][0]}|{cos_ref[j][1]}"},
                      "supera_0.85": bool(s[i, j] > 0.85)})
    # conceptos de T1 del test en el dev
    conj = [("dev", leer(DEV))] + ([("dev_T1_ampliado", leer(DEV_AMP))] if os.path.exists(DEV_AMP) else [])
    tq = {c["id"]: c["pregunta"] for c in test if c["tarea"] == "T1"}
    conceptos = {}
    for cid, pats in CONCEPTOS_T1.items():
        apar = []
        for nombre, casos in conj:
            for c in casos:
                donde = []
                for campo in ["pregunta", "respuesta_referencia", "puntos_clave"]:
                    v = c[campo] if campo != "puntos_clave" else " ".join(c[campo])
                    if any(re.search(p, v, re.I) for p in pats):
                        donde.append(campo)
                if donde:
                    if nombre == "dev_T1_ampliado" and c["id"] <= "D-T1-10":
                        continue  # ya contado en el dev
                    ev = m.encode([c["pregunta"], tq[cid]], prompt=PR, normalize_embeddings=True)
                    apar.append({"conjunto": nombre, "id": c["id"], "tarea": c["tarea"], "campos": donde,
                                 "coseno_pregunta_con_test": round(float(ev[0] @ ev[1]), 4),
                                 "tipo": "pregunta" if ("pregunta" in donde and c["tarea"] == "T1" and float(ev[0] @ ev[1]) > 0.85) else "tema"})
        conceptos[cid] = {"patrones": pats, "apariciones": apar}
    out = {"generado_con": "arnes/b5_fugas_s17.py", "umbral_13gramas": 13, "umbral_coseno": 0.85,
           "modelo_embeddings": "Qwen/Qwen3-Embedding-0.6B", "prompts": filas, "conceptos_T1_test_en_dev": conceptos}
    os.makedirs(os.path.dirname(SAL), exist_ok=True)
    json.dump(out, io.open(SAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in filas:
        print(f["texto"][:45].ljust(45), f["n_13gramas_compartidos"], f["coseno_max"], f["par_coseno_max"]["test"], len(f["6gramas_compartidos"]))
    for cid, v in conceptos.items():
        print(cid, [(a["conjunto"], a["id"], a["campos"], a["coseno_pregunta_con_test"], a["tipo"]) for a in v["apariciones"]])


if __name__ == "__main__":
    main()
