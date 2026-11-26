# -*- coding: utf-8 -*-
"""Esquemas de salida estructurada de ArchIA, copiados textualmente de back/src/graph.py,
y un validador minimo sin dependencias externas.

El benchmark tiene que exigir a cada modelo exactamente lo mismo que exige ArchIA en
produccion; por eso estos esquemas no se redisenan, se copian.
"""

# graph.py:830  (tool LLM del nodo investigator)
INVESTIGATOR_SCHEMA = {
    "title": "InvestigatorResponse",
    "description": "Response from the investigator indicating the definition, use cases, and examples of the concept.",
    "type": "object",
    "properties": {
        "definition": {"type": "string"},
        "useCases": {"type": "string"},
        "examples": {"type": "string"},
    },
    "required": ["definition", "useCases", "examples"],
}

# graph.py:813  (theory_tool, viability_tool, needs_tool)
EVALUATOR_SCHEMA = {
    "title": "EvaluatorResponse",
    "description": "Response from the evaluator indicating the positive and negative aspects of the user's idea.",
    "type": "object",
    "properties": {
        "positiveAspects": {"type": "string"},
        "negativeAspects": {"type": "string"},
        "suggestions": {"type": "string"},
    },
    "required": ["positiveAspects", "negativeAspects", "suggestions"],
}

# graph.py:781  (supervisor_node)
SUPERVISOR_SCHEMA = {
    "title": "SupervisorResponse",
    "description": "Response from the supervisor indicating the next node and the setup question.",
    "type": "object",
    "properties": {
        "localQuestion": {"type": "string", "description": "What is the question for the worker node?"},
        "nextNode": {
            "type": "string",
            "description": "The next node to act.",
            "enum": ["investigator", "creator", "evaluator", "unifier", "asr", "diagram_agent", "tactics", "style"],
        },
    },
    "required": ["localQuestion", "nextNode"],
}

# graph.py:2517  ClassifyOut es un TypedDict; este es su equivalente exacto en JSON Schema.
# Es el PRIMER nodo del grafo y NO tiene try/except (graph.py:2534).
CLASSIFY_SCHEMA = {
    "title": "ClassifyOut",
    "type": "object",
    "properties": {
        "language": {"type": "string", "enum": ["en", "es"]},
        "intent": {
            "type": "string",
            "enum": ["greeting", "smalltalk", "architecture", "diagram", "asr", "tactics", "style", "other"],
        },
        "use_rag": {"type": "boolean"},
    },
    "required": ["language", "intent", "use_rag"],
}

# graph.py:130-152  (tactics_node y su fallback)
TACTIC_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "purpose": {"type": "string"},
        "rationale": {"type": "string"},
        "risks": {"type": "array", "items": {"type": "string"}},
        "tradeoffs": {"type": "array", "items": {"type": "string"}},
        "categories": {"type": "array", "items": {"type": "string"}},
        "traces_to_asr": {"type": "string"},
        "expected_effect": {"type": "string"},
        "success_probability": {"type": "number"},
        "rank": {"type": "integer"},
    },
    "required": ["name", "rationale", "categories", "success_probability", "rank"],
}
TACTICS_ARRAY_SCHEMA = {"type": "array", "minItems": 3, "maxItems": 3, "items": TACTIC_ITEM_SCHEMA}

POR_NOMBRE = {
    "investigatorSchema": INVESTIGATOR_SCHEMA,
    "evaluatorSchema": EVALUATOR_SCHEMA,
    "supervisorSchema": SUPERVISOR_SCHEMA,
    "ClassifyOut": CLASSIFY_SCHEMA,
    "TACTICS_ARRAY_SCHEMA": TACTICS_ARRAY_SCHEMA,
}


# ------------------------------------------------------------------ validador
_TIPOS = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
}


def validar(dato, esquema, ruta="$"):
    """Devuelve la lista de violaciones (vacia si el dato cumple el esquema).

    Cubre exactamente lo que usan los esquemas de ArchIA: type, properties, required,
    enum, items, minItems y maxItems.
    """
    errores = []
    t = esquema.get("type")
    if t == "number":
        if isinstance(dato, bool) or not isinstance(dato, (int, float)):
            return [f"{ruta}: se esperaba number"]
    elif t == "integer":
        if isinstance(dato, bool) or not (isinstance(dato, int) or (isinstance(dato, float) and dato.is_integer())):
            return [f"{ruta}: se esperaba integer"]
    elif t in _TIPOS:
        if not isinstance(dato, _TIPOS[t]):
            return [f"{ruta}: se esperaba {t}, llego {type(dato).__name__}"]

    if "enum" in esquema and dato not in esquema["enum"]:
        errores.append(f"{ruta}: valor {dato!r} fuera del enum")

    if t == "object":
        for campo in esquema.get("required", []):
            if campo not in dato:
                errores.append(f"{ruta}.{campo}: falta campo requerido")
        for campo, sub in esquema.get("properties", {}).items():
            if campo in dato:
                errores.extend(validar(dato[campo], sub, f"{ruta}.{campo}"))

    if t == "array":
        if "minItems" in esquema and len(dato) < esquema["minItems"]:
            errores.append(f"{ruta}: {len(dato)} elementos, minimo {esquema['minItems']}")
        if "maxItems" in esquema and len(dato) > esquema["maxItems"]:
            errores.append(f"{ruta}: {len(dato)} elementos, maximo {esquema['maxItems']}")
        if "items" in esquema:
            for i, el in enumerate(dato):
                errores.extend(validar(el, esquema["items"], f"{ruta}[{i}]"))
    return errores


def para_response_format(esquema, nombre):
    """Envuelve un esquema en el formato response_format de la API compatible con OpenAI."""
    # La API exige un objeto en la raiz; un arreglo raiz (tacticas) se envuelve en {"items": [...]}.
    if esquema.get("type") == "array":
        esquema = {"type": "object", "properties": {"items": esquema}, "required": ["items"]}
    limpio = {k: v for k, v in esquema.items() if k not in ("title", "description")}
    return {"type": "json_schema", "json_schema": {"name": nombre, "schema": limpio, "strict": True}}
