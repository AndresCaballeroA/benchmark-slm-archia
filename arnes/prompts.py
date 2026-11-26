# -*- coding: utf-8 -*-
"""Constructores de prompt que reproducen los de ArchIA.

Los prompts que en graph.py son constantes de modulo (MERMAID_SYSTEM y los prefijos del
evaluador) se extraen del propio codigo fuente con `ast`, para que sean textuales y se
actualicen solos si ArchIA cambia. El prompt del clasificador vive dentro de una funcion
como f-string, asi que se copia a mano (graph.py:2524-2533).
"""
import ast
import io
import json
import os

from esquemas import POR_NOMBRE

VERSION = "v1"
_CANDIDATOS_GRAPH = [
    os.environ.get("ARCHIA_GRAPH_PY", ""),
    # dentro del paquete: <paquete>/benchmark-slm/arnes -> <paquete>/ArchIA-main/back/src/graph.py
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArchIA-main", "back", "src", "graph.py"),
    r"C:\Users\USUARIO\Downloads\ArchIA-main\ArchIA-main\back\src\graph.py",
]
GRAPH_PY = next((os.path.normpath(c) for c in _CANDIDATOS_GRAPH if c and os.path.exists(c)), _CANDIDATOS_GRAPH[-1])


def _constantes_de_graph(nombres):
    """Lee graph.py y devuelve {nombre: valor} para constantes de texto de nivel modulo."""
    if not os.path.exists(GRAPH_PY):
        return {}
    arbol = ast.parse(io.open(GRAPH_PY, encoding="utf-8").read())
    out = {}
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            nombre = nodo.targets[0].id
            if nombre in nombres:
                try:
                    out[nombre] = ast.literal_eval(nodo.value)
                except ValueError:
                    pass
    return out


_C = _constantes_de_graph({"MERMAID_SYSTEM", "EVAL_THEORY_PREFIX", "EVAL_VIABILITY_PREFIX", "EVAL_NEEDS_PREFIX"})

# Respaldo textual por si graph.py no esta disponible en la maquina donde se corre.
EVAL_PREFIJOS = {
    "theory": _C.get("EVAL_THEORY_PREFIX",
                     "You are assessing the theoretical correctness of a proposed software architecture "
                     "(patterns, tactics, views, styles). Be specific and concise."),
    "viability": _C.get("EVAL_VIABILITY_PREFIX",
                        "You are assessing feasibility/viability (cost, complexity, operability, risks, team skill). "
                        "Be realistic and actionable."),
    "needs": _C.get("EVAL_NEEDS_PREFIX",
                    "You are checking alignment with user needs and architecture significant requirements (ASRs/QAS). "
                    "Trace each point back to needs when possible."),
}
MERMAID_SYSTEM = _C.get("MERMAID_SYSTEM", "You are an expert software architect and Mermaid diagram author. "
                                          "Answer ONLY with Mermaid code.")
FUENTE_PROMPTS = "graph.py (extraido con ast)" if _C else "respaldo textual"


def _instruccion_formato(nombre_esquema):
    """En modo libre el esquema solo viaja en el prompt, como texto."""
    esquema = POR_NOMBRE[nombre_esquema]
    return ("\n\nRespond ONLY with a JSON value that validates against this JSON Schema. "
            "No prose, no markdown fences.\n" + json.dumps(esquema, ensure_ascii=False))


def _tipo_en_prosa(sub):
    t = sub.get("type")
    if t == "array":
        return f"array of {sub.get('items', {}).get('type', 'value')}s"
    if "enum" in sub:
        return f"{t}, one of {json.dumps(sub['enum'])}"
    return t


def _instruccion_descrita(nombre_esquema):
    """Modo descrito: los campos se describen en prosa, como hace el prompt del clasificador
    (graph.py:2524), en lugar de pegar el JSON Schema. Mismo esquema de validacion.

    Motivo: en la corrida 1 el clasificador, que describe sus campos asi, fue valido el 100%
    de las veces en modo libre, mientras que 24 de los 32 fallos de las tareas fueron el
    modelo devolviendo un esquema en lugar de una instancia.
    """
    esquema = POR_NOMBRE[nombre_esquema]
    if esquema.get("type") == "array":
        obj, n = esquema["items"], esquema.get("minItems")
        cabeza = f"Respond ONLY with a JSON array of exactly {n} objects. Each object has these keys:"
    else:
        obj = esquema
        cabeza = "Respond ONLY with a JSON object with these keys:"
    req = set(obj.get("required", []))
    lineas = [f"- {k}: {_tipo_en_prosa(v)}" + (" (required)" if k in req and len(req) < len(obj["properties"]) else "")
              for k, v in obj["properties"].items()]
    return ("\n\n" + cabeza + "\n" + "\n".join(lineas) +
            "\nFill every value with your actual answer. Do not return a schema. No prose, no markdown fences.")


def instruccion(nombre_esquema, modo_formato):
    if modo_formato == "libre":
        return _instruccion_formato(nombre_esquema)
    if modo_formato == "descrito":
        return _instruccion_descrita(nombre_esquema)
    return ""  # json_schema: el esquema viaja en response_format


# ------------------------------------------------------------------ clasificador
def clasificador(pregunta):
    """Textual de classifier_node, graph.py:2524-2533."""
    return f"""
Classify the user's last message. Return JSON with:
- language: "en" or "es"
- intent: one of ["greeting","smalltalk","architecture","diagram","asr","tactics","style","other"]
- use_rag: true if this is a software-architecture question (ADD, tactics, latency, scalability,
  quality attributes, views, styles, diagrams, ASR), else false.

User message:
{pregunta}
"""


INTENCION_ESPERADA = {
    "T1": {"architecture"},
    "T2": {"architecture", "tactics"},
    "T3": {"asr", "tactics"},
    "T4": {"architecture", "style"},
    "T5": {"diagram"},
}


# ------------------------------------------------------------------ tareas
def fragmentos_archia(textos, n=2, max_chars=400):
    """Reproduce el recorte de local_RAG (graph.py:1013-1022): 2 fragmentos de 400 caracteres."""
    out = []
    for i, t in enumerate(textos[:n], 1):
        s = " ".join((t or "").split())
        s = (s[:max_chars] + "…") if len(s) > max_chars else s
        out.append(f"[{i}] {s}")
    return out


def construir_llamadas(caso, modo_formato, contexto_textos=None):
    """Devuelve la lista de llamadas que ArchIA haria para este caso.

    Cada llamada: {etiqueta, mensajes, esquema (nombre o None), validacion}.
    """
    t = caso["tarea"]
    q = caso["pregunta"]
    llamadas = []

    if t == "T1":
        user = q + instruccion("investigatorSchema", modo_formato)
        llamadas.append({"etiqueta": "investigator_LLM", "mensajes": [{"role": "user", "content": user}],
                         "esquema": "investigatorSchema", "validacion": "esquema"})

    elif t == "T2":
        frags = fragmentos_archia(contexto_textos or [])
        ctx = "\n\n".join(frags) if frags else "(no se recupero contexto)"
        user = ("Answer the question using ONLY the retrieved context below. "
                "If the context is insufficient, say so. Cite the fragment numbers you used.\n\n"
                f"Retrieved context:\n{ctx}\n\nQuestion:\n{q}")
        llamadas.append({"etiqueta": "local_RAG_sintesis", "mensajes": [{"role": "user", "content": user}],
                         "esquema": None, "validacion": "texto", "n_fragmentos": len(frags)})

    elif t == "T3":
        # Textual de _structured_tactics_fallback, graph.py:155-163
        user = f"""Return exactly THREE tactics that best satisfy this ASR.
Output ONLY JSON (no prose).

ASR:
{q}

Primary quality attribute: (infer from the ASR)
Selected style: (none)"""
        user += instruccion("TACTICS_ARRAY_SCHEMA", modo_formato)
        llamadas.append({"etiqueta": "tactics", "mensajes": [{"role": "user", "content": user}],
                         "esquema": "TACTICS_ARRAY_SCHEMA", "validacion": "esquema"})

    elif t == "T4":
        # El evaluador de ArchIA invoca las tres tools, cada una con su prefijo (graph.py:1049-1068)
        for eje, pref in EVAL_PREFIJOS.items():
            user = f"{pref}\n\nUser input:\n{q}" + instruccion("evaluatorSchema", modo_formato)
            llamadas.append({"etiqueta": f"{eje}_tool", "mensajes": [{"role": "user", "content": user}],
                             "esquema": "evaluatorSchema", "validacion": "esquema"})

    elif t == "T5":
        llamadas.append({"etiqueta": "nl_to_mermaid",
                         "mensajes": [{"role": "system", "content": MERMAID_SYSTEM},
                                      {"role": "user", "content": q}],
                         "esquema": None, "validacion": "mermaid"})

    return llamadas
