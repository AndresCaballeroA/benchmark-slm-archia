# -*- coding: utf-8 -*-
"""Analisis v1 consolidado del benchmark (checkpoint S10).

Junta las tres repeticiones de la corrida 3 (resultados/corrida3-S10-r1..r3), con los tres SLM y el
LLM de referencia, y produce las tablas que usan la presentacion y el informe. Toda cifra que se
presente sale de los archivos que escribe este script.

Entradas por repeticion:
  <modelo>__<modo>.csv               una fila por llamada (runner.py)
  <modelo>__<modo>.respuestas.jsonl  salida completa de cada llamada
  calificaciones.csv                 juez de calidad (juez.py); se usa la ultima calificacion valida por clave

Salidas en resultados/analisis_v1/:
  analisis_v1.json        todo lo calculado, con las definiciones operacionales
  tablas/*.csv            una tabla por familia de metricas
  resumen_v1.md           lectura rapida

Definiciones (iguales al S8 cuando la metrica ya existia):
  - Validez al primer intento: proporcion de llamadas validadas (clasificador, T1, T3, T4 y T5) cuya
    salida cumple el esquema (o es Mermaid con palabra clave valida) sin reintento. 54 por configuracion.
  - Calidad: promedio de los tres ejes de la rubrica (0 a 5) sobre las 35 respuestas de tarea por
    configuracion y repeticion. Una salida vacia cuenta 0 (rubrica: sin contenido evaluable).
  - Tasa total de fallos: proporcion de las 60 llamadas por configuracion cuyo resultado final falla
    (fuera de esquema, JSON invalido, no termina, Mermaid invalido, vacia o valida pero vacia).
    El rechazo por falta de contexto en T2 se reporta aparte: con el recorte de ArchIA puede ser la
    respuesta correcta.
  - Latencia por consulta: suma del tiempo de las llamadas de un caso (clasificador mas tarea), que es
    lo que ArchIA encadena para responder. Solo intento final: el CSV no guarda el tiempo del intento
    fallido, asi que en casos con reintento es una cota inferior.

Uso: python analisis_v1.py
"""
import glob
import io
import json
import os
import re
from collections import Counter, defaultdict

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
CASOS = os.path.normpath(os.path.join(AQUI, "..", "conjunto_evaluacion", "casos.jsonl"))
SALIDA = os.path.join(RES, "analisis_v1")

REF = "gpt-5-mini"
SLM = ["qwen2.5:3b", "phi3.5", "llama3.2:3b"]
MODELOS = SLM + [REF]
MODOS = ["descrito", "json_schema"]
TAREAS = ["T1", "T2", "T3", "T4", "T5"]
EJES = ["correccion_teorica", "viabilidad", "alineacion"]
COBERTURAS = ["indexado", "no_indexado", "fuera_de_corpus"]
MAX_TOKENS = {REF: 8000}  # los SLM corren con 2048 (config_mejoras.json)
MAX_TOKENS_SLM = 2048
PRECIO_REF = (0.25, 2.00)  # USD por millon de tokens de entrada y de salida de gpt-5-mini

UMBRAL = {"validez": 0.985, "validez_deseable": 0.995, "calidad": 3.5, "calidad_eje": 3.0, "calidad_deseable": 4.0,
          "latencia_x_ref": 1.5, "costo_frac_api": 0.5, "memoria_gb": 24, "memoria_gb_deseable": 16,
          "fallos": 0.10, "fallos_deseable": 0.05}

PATRONES_RECHAZO = re.compile(
    r"(does not contain|doesn't contain|do not contain|not contain any|no (specific |relevant )?information|"
    r"cannot answer|can't answer|unable to answer|insufficient|not enough information|"
    r"no contiene|no proporciona|no puedo responder|no es posible responder|insuficiente|no hay informaci)",
    re.I)
TIPOS_MERMAID = r"(classDiagram|sequenceDiagram|stateDiagram-v2|stateDiagram|flowchart|graph|erDiagram)\b"
TITULOS_ESQUEMA = {"InvestigatorResponse", "EvaluatorResponse", "SupervisorResponse", "ClassifyOut"}


# ------------------------------------------------------------------ utilidades
def b(x):
    return str(x).strip().lower() == "true"


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def r4(x):
    return None if x is None or pd.isna(x) else round(float(x), 4)


def r2(x):
    return None if x is None or pd.isna(x) else round(float(x), 2)


def stats(valores):
    """media, desviacion estandar muestral, minimo y maximo entre repeticiones."""
    v = [float(x) for x in valores if x is not None and not pd.isna(x)]
    if not v:
        return {"media": None, "de": None, "min": None, "max": None, "n_rep": 0}
    s = pd.Series(v)
    return {"media": r4(s.mean()), "de": r4(s.std(ddof=1)) if len(v) > 1 else 0.0,
            "min": r4(s.min()), "max": r4(s.max()), "n_rep": len(v)}


def tipo_pedido(pregunta):
    q = pregunta.lower()
    if "estado" in q or "state" in q:
        return {"stateDiagram", "stateDiagram-v2"}, "estados"
    if "secuencia" in q or "sequence" in q:
        return {"sequenceDiagram"}, "secuencia"
    if "clase" in q or "class" in q:
        return {"classDiagram"}, "clases"
    return {"graph", "flowchart"}, "despliegue"


def tipo_declarado(texto):
    t = (texto or "").strip()
    m = re.search(r"```\s*(mermaid)?\s*", t)
    cuerpo = t[m.end():] if m else t
    mm = re.match(r"\s*" + TIPOS_MERMAID, cuerpo)
    return mm.group(1) if mm else None


def parsear_json(texto):
    s = (texto or "").strip()
    for intento in (s, re.sub(r"^```(?:json)?\s*|\s*```$", "", s)):
        try:
            return json.loads(intento)
        except (json.JSONDecodeError, ValueError):
            pass
    for abre, cierra in (("{", "}"), ("[", "]")):
        i, j = s.find(abre), s.rfind(cierra)
        if i != -1 and j > i:
            try:
                return json.loads(s[i:j + 1])
            except (json.JSONDecodeError, ValueError):
                pass
    return None


def cadenas(dato):
    if isinstance(dato, str):
        yield dato
    elif isinstance(dato, dict):
        for v in dato.values():
            yield from cadenas(v)
    elif isinstance(dato, list):
        for v in dato:
            yield from cadenas(v)


CAMPOS_TEXTO = {"definition", "useCases", "examples", "positiveAspects", "negativeAspects", "suggestions",
                "name", "rationale"}


def valido_pero_vacio(salida):
    """Salida estructurada valida cuyo contenido es relleno: algun campo de texto libre de las tareas
    (definicion, aspectos, sugerencias, nombre o justificacion de la tactica) con menos de 3 caracteres
    alfanumericos, por ejemplo ":" o "d". No aplica al clasificador, cuyos campos son enumeraciones."""
    d = parsear_json(salida)
    if d is None:
        return False
    if isinstance(d, dict) and set(d) == {"items"}:
        d = d["items"]
    objetos = d if isinstance(d, list) else [d]
    textos = [v for o in objetos if isinstance(o, dict) for k, v in o.items() if k in CAMPOS_TEXTO and isinstance(v, str)]
    return bool(textos) and any(len(re.sub(r"[^0-9A-Za-zÁÉÍÓÚáéíóúÑñ]", "", t)) < 3 for t in textos)


def subtipo_fallo(fila, salida, max_tokens):
    """Taxonomia fina de un fallo de formato, a partir de la salida final completa."""
    cat = fila["categoria_fallo"]
    err = fila["errores_esquema"] or ""
    if cat in ("timeout", "error_servidor"):
        return "error de servidor o tiempo agotado"
    if cat == "vacio":
        return "salida vacía"
    tok = num(fila["tokens_salida"]) or 0
    if cat == "mermaid_invalido":
        return "no termina: llega al tope de tokens" if tok >= 0.98 * max_tokens else "Mermaid sin palabra clave válida"
    if cat == "json_invalido":
        if tok >= 0.98 * max_tokens:
            return "no termina: llega al tope de tokens"
        return "JSON inválido"
    d = parsear_json(salida)
    if isinstance(d, dict):
        claves = set(d)
        if claves & {"properties", "$schema"} or (d.get("type") in ("object", "array") and "properties" in str(d)):
            return "devuelve el esquema en vez de llenarlo"
        if len(claves) == 1 and (next(iter(claves)) in TITULOS_ESQUEMA or isinstance(next(iter(d.values())), (dict, list))):
            return "anida la respuesta bajo una clave"
    if "falta campo requerido" in err:
        return "omite un campo requerido"
    if "se esperaba" in err:
        return "tipo de dato incorrecto"
    if "elementos" in err:
        return "número de elementos distinto al pedido"
    return "otro fuera de esquema"


# ------------------------------------------------------------------ carga
EXCLUIDOS = []


CLASIF_T2 = {}


def cargar_clasificacion_t2():
    f = os.path.join(SALIDA, "clasificacion_t2_benchmark.csv")
    if os.path.exists(f):
        for _, r in pd.read_csv(f, dtype=str, keep_default_na=False).iterrows():
            CLASIF_T2[(r["id_corrida"], r["modelo"], r["condicion"], r["id_caso"])] = r["clasificacion"]


def cargar():
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(CASOS, encoding="utf-8") if l.strip()}
    reps = sorted(d for d in glob.glob(os.path.join(RES, "corrida3-S10-r*")) if os.path.isdir(d))
    filas, cal = [], []
    for d in reps:
        rep = os.path.basename(d).split("-")[-1]
        for f in sorted(glob.glob(os.path.join(d, "*__*.csv"))):
            m = re.match(r"^(.+)__(descrito|json_schema)\.csv$", os.path.basename(f))
            if not m:
                continue
            df = pd.read_csv(f, dtype=str, keep_default_na=False)
            resp = [json.loads(l) for l in io.open(f[:-4] + ".respuestas.jsonl", encoding="utf-8") if l.strip()]
            if len(resp) != len(df):
                raise SystemExit(f"{f}: {len(df)} filas en CSV y {len(resp)} en JSONL")
            df["salida"] = [r["salida"] for r in resp]
            df["prompt_usuario"] = [r.get("prompt_usuario") or "" for r in resp]
            df["ajustes_servidor"] = [",".join(r.get("ajustes_servidor") or []) for r in resp]
            df["rep"] = rep
            if len(df) != 60 or df["id_caso"].nunique() != 25:
                # repeticion incompleta (corrida interrumpida o en curso): no entra al analisis
                EXCLUIDOS.append({"archivo": os.path.relpath(f, RES), "filas": int(len(df)),
                                  "casos": int(df["id_caso"].nunique())})
                continue
            filas.append(df)
        fc = os.path.join(d, "calificaciones.csv")
        if os.path.exists(fc):
            c = pd.read_csv(fc, dtype=str, keep_default_na=False)
            c = c[c["error"] == ""].drop_duplicates("clave", keep="last").copy()
            c["rep"] = rep
            cal.append(c)
    df = pd.concat(filas, ignore_index=True)
    cal = pd.concat(cal, ignore_index=True) if cal else pd.DataFrame()
    return casos, [os.path.basename(r).split("-")[-1] for r in reps], df, cal


# ------------------------------------------------------------------ metricas por (modelo, modo, rep)
def validez(g):
    est = g[g["exito_primer_intento"].str.lower().isin(["true", "false"])]
    out = {"n_validadas": int(len(est)),
           "p_primer_intento": r4(est["exito_primer_intento"].map(b).mean()) if len(est) else None,
           "p_tras_reintento": r4(est["exito_esquema"].map(b).mean()) if len(est) else None}
    for t in ["T1", "T3", "T4", "T5"]:
        s = est[(est["id_tarea"] == t) & (est["prueba"] == "tarea")]
        out[f"p_{t}"] = r4(s["exito_primer_intento"].map(b).mean()) if len(s) else None
    cl = g[g["prueba"] == "clasificador"]
    ok = cl[cl["exito_esquema"].map(b)]
    out.update({"clasif_esquema": r4(cl["exito_esquema"].map(b).mean()),
                "clasif_idioma": r4(ok["clasif_idioma_ok"].map(b).mean()) if len(ok) else None,
                "clasif_intencion": r4(ok["clasif_intencion_ok"].map(b).mean()) if len(ok) else None,
                "clasif_rag": r4(ok["clasif_rag_ok"].map(b).mean()) if len(ok) else None})
    return out


def latencia(g):
    """Latencias por llamada y por consulta. Para la referencia (API), el tiempo al primer token es sobre
    todo razonamiento del modelo mas red; tokens/s, memoria y hardware no aplican y quedan en None."""
    api = g["modelo"].iloc[0] == REF
    tot = pd.to_numeric(g["total_ms"], errors="coerce").dropna()
    ttft = pd.to_numeric(g["ttft_ms"], errors="coerce").dropna()
    tps = pd.to_numeric(g["tokens_por_s"], errors="coerce").dropna()
    # min_count=1: un caso con alguna llamada sin tiempo queda NaN en vez de acortarse en silencio
    t = pd.to_numeric(g["total_ms"], errors="coerce")
    por_caso = (t.groupby(g["id_caso"]).sum(min_count=1).where(t.isna().groupby(g["id_caso"]).sum() == 0) / 1000).dropna()
    tok = pd.to_numeric(g["tokens_salida"], errors="coerce")
    tps_total = (tok / (t / 1000)).replace([float("inf")], pd.NA).dropna()
    return {"ttft_p50_ms": r2(ttft.quantile(.5)), "ttft_p95_ms": r2(ttft.quantile(.95)),
            "llamada_p50_s": r4(tot.quantile(.5) / 1000), "llamada_p95_s": r4(tot.quantile(.95) / 1000),
            "consulta_p50_s": r4(por_caso.quantile(.5)), "consulta_p95_s": r4(por_caso.quantile(.95)),
            "consulta_media_s": r4(por_caso.mean()),
            "tokens_por_s": None if api else r2(tps.median()),
            "tokens_por_s_total": r2(tps_total.median()),
            "vram_pico_mb": None if api else r2(pd.to_numeric(g["memoria_pico_mb"], errors="coerce").max()),
            "calentamiento_ms": r2(num(g["calentamiento_ms"].iloc[0]))}


def costo_ref(g):
    ti = pd.to_numeric(g["tokens_entrada"], errors="coerce").fillna(0)
    to = pd.to_numeric(g["tokens_salida"], errors="coerce").fillna(0)
    re_ = pd.to_numeric(g["reintentos"], errors="coerce").fillna(0)
    usd = ti / 1e6 * PRECIO_REF[0] + to / 1e6 * PRECIO_REF[1]
    usd_cota = usd * (1 + re_)
    por_caso = usd.groupby(g["id_caso"]).sum()
    por_caso_cota = usd_cota.groupby(g["id_caso"]).sum()
    return {"usd_por_1000_consultas": r4(por_caso.mean() * 1000),
            "usd_por_1000_consultas_cota": r4(por_caso_cota.mean() * 1000),
            "tokens_entrada_por_consulta": r2(ti.groupby(g["id_caso"]).sum().mean()),
            "tokens_salida_por_consulta": r2(to.groupby(g["id_caso"]).sum().mean())}


def fallos(g, max_tokens, casos):
    """Fallos finales (con la salida completa) y su taxonomia, sobre las 60 llamadas.

    T5 se juzga con la palabra clave estricta de Mermaid (mayusculas exactas), mas exigente que el
    chequeo ligero del runner, que acepta por ejemplo "class Diagram {". Un diagrama valido pero de
    otro tipo es un error de contenido: va en la taxonomia pero no en la tasa de fallos de formato."""
    cnt, contenido = Counter(), Counter()
    n_final = 0
    corregidos = 0
    for _, f in g.iterrows():
        validada = f["exito_primer_intento"].lower() in ("true", "false")
        if validada and not b(f["exito_primer_intento"]) and b(f["exito_esquema"]):
            corregidos += 1
        falla = False
        tok = num(f["tokens_salida"]) or 0
        if f["prueba"] == "tarea" and f["id_tarea"] == "T5":
            d = tipo_declarado(f["salida"])
            if not (f["salida"] or "").strip():
                cnt["salida vacía"] += 1
                falla = True
            elif tok >= 0.98 * max_tokens:
                # llega al tope sin terminar (por ejemplo, repite aristas sin fin): no termina, aunque empiece bien
                cnt["no termina: llega al tope de tokens"] += 1
                falla = True
            elif d is None:
                cnt["no termina: llega al tope de tokens" if tok >= 0.98 * max_tokens
                    else "Mermaid sin palabra clave válida"] += 1
                falla = True
            elif d not in tipo_pedido(casos[f["id_caso"]]["pregunta"])[0]:
                contenido["diagrama de otro tipo que el pedido (el prompt de ArchIA exige graph LR)"] += 1
        elif validada and not b(f["exito_esquema"]):
            cnt[subtipo_fallo(f, f["salida"], max_tokens)] += 1
            falla = True
        elif f["prueba"] == "tarea" and f["id_tarea"] == "T2" and not (f["salida"] or "").strip():
            cnt["salida vacía"] += 1
            falla = True
        elif (validada and b(f["exito_esquema"]) and f["prueba"] == "tarea" and f["id_tarea"] in ("T1", "T3", "T4")
              and valido_pero_vacio(f["salida"])):
            cnt["válida pero vacía (relleno)"] += 1
            falla = True
        n_final += falla
    t2 = g[(g["prueba"] == "tarea") & (g["id_tarea"] == "T2")]
    claves = list(zip(t2["id_corrida"], t2["modelo"], t2["modo_formato"], t2["id_caso"]))
    if CLASIF_T2 and all(k in CLASIF_T2 for k in claves):
        cats = Counter(CLASIF_T2[k] for k in claves)
        rechazos, reservas, fuente = cats.get("rechaza", 0), cats.get("con_reservas", 0), "clasificacion"
    else:
        rechazos = int(sum(bool(PATRONES_RECHAZO.search((s or "")[:400])) for s in t2["salida"]))
        reservas, fuente = None, "expresion_regular"
    if rechazos:
        contenido["rechazo por falta de contexto (T2)"] += rechazos
    return {"n_llamadas": int(len(g)), "n_fallos_finales": int(n_final),
            "tasa_fallos": r4(n_final / len(g)) if len(g) else None,
            "corregidos_por_reintento": int(corregidos), "taxonomia": dict(cnt), "taxonomia_contenido": dict(contenido),
            "t2_rechazos": rechazos, "t2_con_reservas": reservas, "t2_fuente_rechazo": fuente, "t2_n": int(len(t2)),
            "t2_cita_fragmento": int((t2["observacion"] == "cita_fragmento").sum())}


def mermaid(g, casos):
    """T5 con tres lecturas: palabra clave estricta, tipo pedido por el usuario y regla del prompt de
    sistema de ArchIA (MERMAID_SYSTEM exige que la primera linea sea siempre "graph LR" y prohibe las
    cercas ```). La regla y el tipo pedido chocan cuando se pide un diagrama de clases, secuencia o estados."""
    t5 = g[(g["prueba"] == "tarea") & (g["id_tarea"] == "T5")]
    validos = pedidos = regla = 0
    for _, f in t5.iterrows():
        d = tipo_declarado(f["salida"])
        validos += d is not None
        pedidos += d in tipo_pedido(casos[f["id_caso"]]["pregunta"])[0]
        primera = next((ln.strip() for ln in (f["salida"] or "").splitlines() if ln.strip()), "")
        regla += primera == "graph LR" and "```" not in (f["salida"] or "")
    return {"t5_n": int(len(t5)), "t5_palabra_clave_valida": int(validos), "t5_tipo_pedido": int(pedidos),
            "t5_regla_graph_lr": int(regla)}


# ------------------------------------------------------------------ calidad
def tabla_calidad(df, cal):
    """Una fila por respuesta de tarea con sus tres ejes; las vacias valen 0."""
    t = df[df["prueba"] == "tarea"].copy()
    t["clave"] = t["id_corrida"] + "|" + t["modelo"] + "|" + t["modo_formato"] + "|" + t["id_caso"] + "|" + t["etiqueta_llamada"]
    JUST = ["justificacion_correccion", "justificacion_viabilidad", "justificacion_alineacion"]
    c = cal.set_index("clave")[EJES + ["puntaje"] + JUST] if len(cal) else pd.DataFrame(columns=EJES + ["puntaje"] + JUST)
    t = t.join(c, on="clave")
    vacia = t["salida"].str.strip() == ""
    for e in EJES + ["puntaje"]:
        t[e] = pd.to_numeric(t[e], errors="coerce")
    grupo = t["modelo"] + "|" + t["modo_formato"] + "|" + t["rep"]
    con_juez = t["puntaje"].notna().groupby(grupo).transform("any")
    for e in EJES + ["puntaje"]:
        t.loc[vacia & con_juez, e] = 0.0
    t["vacia"] = vacia
    t["calificada"] = t["puntaje"].notna()
    # una (modelo, modo, rep) es completa si todas sus respuestas de tarea tienen puntaje
    t["grupo_completo"] = t["calificada"].groupby(grupo).transform("all")
    return t


def resumen_calidad(t):
    g = t[t["calificada"]]
    out = {"n": int(len(t)), "n_calificadas": int(len(g)), "n_vacias": int(t["vacia"].sum()),
           "completa": bool(len(t) and len(g) == len(t))}
    for e in EJES + ["puntaje"]:
        out[e] = r4(g[e].mean()) if len(g) else None
    return out


def acepta_calidad(q):
    if q.get("puntaje") is None:
        return None
    return bool(q["puntaje"] >= UMBRAL["calidad"] and all((q[e] or 0) >= UMBRAL["calidad_eje"] for e in EJES))


# ------------------------------------------------------------------ variabilidad
def identicas(df, n_reps):
    """Proporcion de llamadas con salida identica en TODAS las repeticiones, por configuracion,
    separada en clasificador y tarea."""
    out = {}
    piv = df.assign(k=df["id_caso"] + "|" + df["etiqueta_llamada"] + "|" + df["prueba"])
    for (m, modo), g in piv.groupby(["modelo", "modo_formato"]):
        fila = {}
        for nombre, sub in (("total", g), ("tarea", g[g["prueba"] == "tarea"]), ("clasificador", g[g["prueba"] == "clasificador"])):
            por_k = sub.groupby("k").agg(n=("salida", "size"), distintas=("salida", "nunique"))
            por_k = por_k[por_k["n"] == n_reps]
            fila[nombre] = r4((por_k["distintas"] == 1).mean()) if len(por_k) else None
        out[f"{m} / {modo}"] = fila
    return out


def ruido_juez(t):
    """Variacion del juez al recalificar exactamente la misma respuesta (salida identica en varias
    repeticiones completas). Mide la inestabilidad del juez, que corre con temperatura 1."""
    difs, n, distintas = [], 0, 0
    base = t[t["calificada"] & ~t["vacia"] & t["grupo_completo"]]
    for _, g in base.groupby(["modelo", "modo_formato", "id_caso", "etiqueta_llamada"]):
        if len(g) > 1 and g["salida"].nunique() == 1:
            p = g["puntaje"].tolist()
            difs += [abs(a - b_) for i, a in enumerate(p) for b_ in p[i + 1:]]
            n += 1
            distintas += len(set(p)) > 1
    return {"respuestas_identicas_recalificadas": n, "dif_abs_media_puntaje": r4(sum(difs) / len(difs)) if difs else None,
            "max_dif": r4(max(difs)) if difs else None,
            "fraccion_con_puntaje_distinto": r4(distintas / n) if n else None}


# ------------------------------------------------------------------ fuentes adicionales (si existen)
def leer_json(ruta, defecto=None):
    return json.load(io.open(ruta, encoding="utf-8")) if os.path.exists(ruta) else defecto


def linea_base_s8():
    """Validez del S8 (corrida 2, RTX 4060, Ollama 0.34.4) para comparar con el mismo modo."""
    d = leer_json(os.path.join(RES, "corrida2-20260925", "resumen.json"), {})
    return {k: {"p_primer_intento": v.get("p_primer_intento"), "p_tras_reintentos": v.get("p_tras_reintentos"),
                "clasif_acc_intencion": v.get("clasif_acc_intencion"), "total_p50_ms": v.get("total_p50_ms"),
                "total_p95_ms": v.get("total_p95_ms"), "ttft_p50_ms": v.get("ttft_p50_ms"),
                "tokens_por_s_mediana": v.get("tokens_por_s_mediana"), "vram_pico_mb": v.get("vram_pico_mb")}
            for k, v in d.items()}


def experimento_indice(casos, carpeta="indice_S10"):
    """Indice reconstruido (arnes/experimento_indice.py): conteos, recuperacion y rechazo en T2.
    indice_S10 usa text-embedding-3-small (como ArchIA); indice_S10_local, embeddings de Ollama."""
    base = os.path.join(RES, carpeta)
    idx = leer_json(os.path.join(base, "indice.json"))
    if not idx:
        return None
    filas = []
    for f in glob.glob(os.path.join(base, "*__t2.csv")):
        filas.append(pd.read_csv(f, dtype=str, keep_default_na=False))
    out = {"embeddings": idx.get("embeddings"),
           "conteo": {"por_libro": idx["por_libro"], "hoy": idx["hoy"], "corregido": idx["corregido"]},
           "tokens_embeddings": idx.get("tokens_embeddings"), "recuperacion": {}}
    for cond, rc in idx["recuperacion"].items():
        con_citas = [r for r in rc.values() if r["acierto_top2"] is not None]
        out["recuperacion"][cond] = {
            "casos": len(rc), "casos_con_paginas_citadas": len(con_citas),
            "acierto_top2": sum(1 for r in con_citas if r["acierto_top2"]),
            "acierto_top8": sum(1 for r in con_citas if r["acierto_top8"]),
            "top2_mismo_fragmento": sum(1 for r in rc.values() if r["top2_mismo_fragmento"]),
            "caracteres_contexto_medio": r2(sum(r["caracteres_contexto"] for r in rc.values()) / max(1, len(rc)))}
    if filas:
        df = pd.concat(filas, ignore_index=True)
        # filas cuya llamada fallo por la API (salida vacia sin tokens): no cuentan como rechazo ni como respuesta
        df["fallo_api"] = (df["salida_recortada"].str.strip() == "") & (df["tokens_salida"].astype(str).str.strip().isin(["", "None"]))
        out["filas_fallo_api"] = {m: int(g["fallo_api"].sum()) for m, g in df.groupby("modelo")}
        df = df[~df["fallo_api"]]
        manual = leer_json(os.path.join(base, "clasificacion_t2.json"), {})
        rech = {}
        for (m, cond), g in df.groupby(["modelo", "condicion"]):
            heur = g["rechaza_heuristica"].map(b)
            rech[f"{m} | {cond}"] = {"n": int(len(g)), "rechazos_heuristica": int(heur.sum()),
                                     "tasa_rechazo_heuristica": r4(heur.mean()),
                                     "cita_fragmento": int(g["cita_fragmento"].map(b).sum()),
                                     "por_rep": {rep: int(x["rechaza_heuristica"].map(b).sum())
                                                 for rep, x in g.groupby("id_corrida")}}
        out["rechazo_t2"] = rech
        out["clasificacion_manual"] = manual or None
        cal = os.path.join(base, "calificaciones.csv")
        if os.path.exists(cal):
            c = pd.read_csv(cal, dtype=str, keep_default_na=False)
            c = c[c["error"] == ""].drop_duplicates("clave", keep="last")
            for e in EJES + ["puntaje"]:
                c[e] = pd.to_numeric(c[e], errors="coerce")
            out["calidad_t2"] = {f"{m} | {cond}": {"n": int(len(g)), **{e: r4(g[e].mean()) for e in EJES + ["puntaje"]}}
                                 for (m, cond), g in c.groupby(["modelo", "modo_formato"])}
    return out


def nivel_sistema():
    """ArchIA completo en copia aislada (arnes/sistema_archia.py + proxy_archia.py)."""
    base = os.path.join(RES, "sistema_S10")
    fs = sorted(glob.glob(os.path.join(base, "*__sistema*_r*.csv")))
    if not fs:
        return None
    partes, en_curso = [], []
    for f in fs:
        try:
            x = pd.read_csv(f, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError:
            en_curso.append({"archivo": os.path.basename(f), "consultas": 0})
            continue
        if len(x) < 25:  # corrida en marcha o cortada: no entra a los agregados
            en_curso.append({"archivo": os.path.basename(f), "consultas": int(len(x))})
            continue
        m_ = re.search(r"__sistema(?:-([A-Za-z0-9_]+))?_r\d+\.csv$", f)
        x["variante"] = (m_.group(1) if m_ and m_.group(1) else "emb_local")
        partes.append(x)
    if not partes:
        return {"modelos": {}, "variantes": {}, "en_curso": en_curso}
    df = pd.concat(partes, ignore_index=True)
    for c in ("latencia_s", "llamadas_chat", "llamadas_chat_fallidas", "llamadas_estructuradas", "llamadas_embeddings",
              "tokens_entrada", "tokens_salida", "ms_modelo"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # Carga en frio: la primera consulta de una corrida puede incluir la carga del modelo en la GPU (el arnes la separa
    # con su calentamiento). Si tarda mas de 3 veces la mediana de las demas, sale de las latencias y se reporta aparte.
    df["carga_en_frio"] = False
    cargas = []
    for (m, var, rep), g in df.groupby(["modelo", "variante", "rep"]):
        primera = g.index[0]
        resto = g["latencia_s"].iloc[1:]
        if len(resto) and g.loc[primera, "latencia_s"] > 3 * resto.median():
            df.loc[primera, "carga_en_frio"] = True
            cargas.append({"modelo": m, "variante": var, "rep": rep, "caso": g.loc[primera, "id_caso"],
                           "latencia_s": r4(g.loc[primera, "latencia_s"])})
    out, variantes = {}, {}
    for (m, var), g in df.groupby(["modelo", "variante"]):
        ok = g["http"] == "200"
        # latencia de punta a punta sobre las consultas con respuesta (HTTP 200), sin la carga en frio;
        # una consulta que falla rapido no es una respuesta y se cuenta aparte como error
        lat = g.loc[(~g["carga_en_frio"]) & ok, "latencia_s"]
        destino = out if var == "emb_local" else variantes.setdefault(var, {})
        destino[m] = {"repeticiones": sorted(g["rep"].unique().tolist()), "consultas": int(len(g)),
                  "http_200": int(ok.sum()), "respuestas_vacias": int((g["respuesta_vacia"] == "True").sum()),
                  "con_error": int((g["error"].str.strip() != "").sum()),
                  "latencia_p50_s": r4(lat.quantile(.5)), "latencia_p95_s": r4(lat.quantile(.95)),
                  "latencia_media_s": r4(lat.mean()), "latencia_max_s": r4(lat.max()),
                  "llamadas_por_consulta_media": r4(g["llamadas_chat"].mean()),
                  "llamadas_por_consulta_min": int(g["llamadas_chat"].min()), "llamadas_por_consulta_max": int(g["llamadas_chat"].max()),
                  "llamadas_fallidas_total": int(g["llamadas_chat_fallidas"].sum()),
                  "consultas_con_llamada_fallida": int((g["llamadas_chat_fallidas"] > 0).sum()),
                  "llamadas_estructuradas_media": r4(g["llamadas_estructuradas"].mean()),
                  "embeddings_por_consulta_media": r4(g["llamadas_embeddings"].mean()),
                  "fraccion_tiempo_en_modelo": r4((g["ms_modelo"] / 1000).sum() / lat.sum()) if lat.sum() else None,
                  "por_tarea_latencia_p50_s": {t: r4(x["latencia_s"].quantile(.5)) for t, x in g.groupby("tarea")},
                  "por_tarea_llamadas_media": {t: r4(x["llamadas_chat"].mean()) for t, x in g.groupby("tarea")},
                  "de_latencia_media_entre_rep": stats([x["latencia_s"].mean() for _, x in g.groupby("rep")])["de"],
                  # consultas de mas de 60 s (sin la carga en frio): en los SLM son generaciones sin tope (ArchIA no fija max_tokens)
                  "consultas_mas_de_60s": int((lat > 60).sum()),
                  "casos_mas_de_60s": sorted(set(g.loc[lat.index][lat > 60]["id_caso"])),
                  "consultas_para_latencia": int(len(lat)),
                  "tasa_error": r4((~ok).mean())}
    return {"modelos": out, "variantes": variantes, "en_curso": en_curso, "cargas_en_frio_excluidas": cargas,
            "embeddings": "nomic-embed-text (Ollama), índice construido con build_vectorstore.py de ArchIA",
            "embeddings_variantes": {"emb_openai": "text-embedding-3-small por la API (los de producción), índice construido con build_vectorstore.py de ArchIA"},
            "nota": "copia aislada de ArchIA en ~/archia_benchmark, puerto 18010; proxy de medición en 18080"}


def juez_incompleto(cal, df):
    """Cobertura del juez por repeticion y configuracion (la cuenta de la API se desactivo durante r3)."""
    t = df[df["prueba"] == "tarea"]
    out = {}
    for (m, modo, rep), g in t.groupby(["modelo", "modo_formato", "rep"]):
        n_cal = int(((cal["modelo"] == m) & (cal["modo_formato"] == modo) & (cal["rep"] == rep)).sum()) if len(cal) else 0
        out[f"{m} / {modo} / {rep}"] = {"respuestas": int(len(g)), "calificadas": n_cal}
    return out


PRECIOS_API = {"gpt-5-mini": (0.25, 2.00), "gpt-5": (1.25, 10.00), "text-embedding-3-small": (0.02, 0.0)}
PRUEBAS_HUMO = "/tmp/claude-1000/-home-jovyan/353a5cfa-a0b6-4c8d-9754-c504f68061ea/scratchpad/prueba_ref"


def gasto_api():
    """Gasto de API de la noche, desde los tokens que reporta la API en cada archivo.
    Solo intento final en el runner (el primer intento de una llamada con reintento no queda registrado)."""
    filas = []

    def suma(origen, modelo, ti, to, n):
        p_in, p_out = PRECIOS_API[modelo]
        filas.append({"origen": origen, "modelo": modelo, "llamadas": int(n), "tokens_entrada": int(ti),
                      "tokens_salida": int(to), "usd": ti / 1e6 * p_in + to / 1e6 * p_out})

    for d in sorted(glob.glob(os.path.join(RES, "corrida3-S10-r*"))) + [PRUEBAS_HUMO]:
        nombre = os.path.basename(d) if d != PRUEBAS_HUMO else "pruebas_de_humo"
        for f in glob.glob(os.path.join(d, "*.csv")):
            x = pd.read_csv(f, dtype=str, keep_default_na=False)
            if "tokens_entrada" in x and len(x) and x["modelo"].iloc[0] in PRECIOS_API:
                suma(f"{nombre}/referencia", x["modelo"].iloc[0], pd.to_numeric(x["tokens_entrada"], errors="coerce").fillna(0).sum(),
                     pd.to_numeric(x["tokens_salida"], errors="coerce").fillna(0).sum(), len(x))
            if "juez_tokens_entrada" in x:
                for m, g in x.groupby("juez_modelo"):
                    if m in PRECIOS_API:
                        suma(f"{nombre}/juez", m, pd.to_numeric(g["juez_tokens_entrada"], errors="coerce").fillna(0).sum(),
                             pd.to_numeric(g["juez_tokens_salida"], errors="coerce").fillna(0).sum(), len(g))
    for carpeta in ("indice_S10", "indice_S10_local"):
        base = os.path.join(RES, carpeta)
        for f in glob.glob(os.path.join(base, "gpt-*__t2.csv")):
            x = pd.read_csv(f, dtype=str, keep_default_na=False)
            suma(f"{carpeta}/referencia_t2", x["modelo"].iloc[0], pd.to_numeric(x["tokens_entrada"], errors="coerce").fillna(0).sum(),
                 pd.to_numeric(x["tokens_salida"], errors="coerce").fillna(0).sum(), len(x))
        fc = os.path.join(base, "calificaciones.csv")
        if os.path.exists(fc):
            x = pd.read_csv(fc, dtype=str, keep_default_na=False)
            for m, g in x.groupby("juez_modelo"):
                if m in PRECIOS_API:
                    suma(f"{carpeta}/juez", m, pd.to_numeric(g["juez_tokens_entrada"], errors="coerce").fillna(0).sum(),
                         pd.to_numeric(g["juez_tokens_salida"], errors="coerce").fillna(0).sum(), len(g))
        idx = leer_json(os.path.join(base, "indice.json"), {})
        te = idx.get("tokens_embeddings") or {}
        if idx.get("embeddings") == "text-embedding-3-small" and (te.get("fragmentos") or te.get("consultas")):
            suma(f"{carpeta}/embeddings", "text-embedding-3-small", (te.get("fragmentos") or 0) + (te.get("consultas") or 0), 0, 1)
    for f in glob.glob(os.path.join(RES, "sistema_S10", "proxy*.jsonl")):
        por = defaultdict(lambda: [0, 0, 0])
        for l in io.open(f, encoding="utf-8"):
            try:
                d = json.loads(l)
            except json.JSONDecodeError:
                continue
            if d.get("destino") == "openai" and d.get("modelo") in PRECIOS_API:
                v = por[d["modelo"]]
                v[0] += d.get("tokens_entrada") or 0
                v[1] += d.get("tokens_salida") or 0
                v[2] += 1
        for m, (ti, to, n) in por.items():
            suma(f"sistema_S10/{os.path.basename(f)}", m, ti, to, n)
    df = pd.DataFrame(filas)
    if df.empty:
        return None
    por_modelo = df.groupby("modelo")[["llamadas", "tokens_entrada", "tokens_salida", "usd"]].sum()
    return {"precios_usd_por_millon": {k: {"entrada": v[0], "salida": v[1]} for k, v in PRECIOS_API.items()},
            "por_origen": [{**r, "usd": round(r["usd"], 4)} for r in filas],
            "por_modelo": {m: {"llamadas": int(r["llamadas"]), "tokens_entrada": int(r["tokens_entrada"]),
                               "tokens_salida": int(r["tokens_salida"]), "usd": round(float(r["usd"]), 4)}
                           for m, r in por_modelo.iterrows()},
            "total": {"llamadas": int(df["llamadas"].sum()), "tokens_entrada": int(df["tokens_entrada"].sum()),
                      "tokens_salida": int(df["tokens_salida"].sum()), "usd_registrado": round(float(df["usd"].sum()), 4)},
            "tope_usd": 25.0,
            "nota": "La cuenta de la API se desactivó por facturación a las 05:34 UTC (00:34 en Colombia) y se recargó a las 05:48 UTC; las llamadas rechazadas no generan costo."}


def ejemplos(df, t, casos):
    """Fragmentos textuales reales por modelo, para la presentacion. Repeticion 1, salvo que se indique."""
    def fila(m, modo, caso, etiqueta=None, prueba="tarea", rep="r1"):
        g = df[(df["modelo"] == m) & (df["modo_formato"] == modo) & (df["id_caso"] == caso) &
               (df["prueba"] == prueba) & (df["rep"] == rep)]
        if etiqueta:
            g = g[g["etiqueta_llamada"] == etiqueta]
        return g.iloc[0] if len(g) else None

    def nota(m, modo, caso, etiqueta, rep="r1"):
        g = t[(t["modelo"] == m) & (t["modo_formato"] == modo) & (t["id_caso"] == caso) &
              (t["etiqueta_llamada"] == etiqueta) & (t["rep"] == rep)]
        if not len(g) or pd.isna(g.iloc[0]["puntaje"]):
            return None
        x = g.iloc[0]
        return {e: (None if pd.isna(x[e]) else float(x[e])) for e in EJES + ["puntaje"]}

    out = {}
    # 1. clasificador: el caso con mas desacuerdo de intencion entre modelos (modo descrito)
    cl = df[(df["prueba"] == "clasificador") & (df["modo_formato"] == "descrito") & (df["rep"] == "r1")].copy()
    cl["intent"] = cl["salida"].map(lambda s: (parsear_json(s) or {}).get("intent") if isinstance(parsear_json(s), dict) else None)
    mejor = max(cl["id_caso"].unique(), key=lambda c: (cl[cl["id_caso"] == c]["intent"].nunique(), c))
    out["clasificador"] = {"caso": mejor, "pregunta": casos[mejor]["pregunta"],
                           "esperada": sorted(__import__("prompts").INTENCION_ESPERADA[casos[mejor]["tarea"]]),
                           "por_modelo": {m: (cl[(cl["id_caso"] == mejor) & (cl["modelo"] == m)]["intent"].tolist() or [None])[0]
                                          for m in MODELOS}}

    def bloque(nombre, caso, etiqueta, campo=None, modo="descrito", n=220):
        res = {"caso": caso, "pregunta": casos[caso]["pregunta"], "modo": modo, "por_modelo": {}}
        for m in MODELOS:
            f = fila(m, modo, caso, etiqueta)
            if f is None:
                continue
            texto = f["salida"]
            d = parsear_json(texto)
            if campo and isinstance(d, dict) and set(d) == {"items"}:
                d = d["items"]
            if campo == "tacticas" and isinstance(d, list):
                frag = " | ".join(str(x.get("name", "")) for x in d if isinstance(x, dict))
            elif campo and isinstance(d, dict):
                frag = str(d.get(campo, ""))
            else:
                frag = texto
            res["por_modelo"][m] = {"fragmento": " ".join(frag.split())[:n], "largo": len(texto),
                                    "valida": f["exito_esquema"], "valida_1er_intento": f["exito_primer_intento"],
                                    "categoria_fallo": f["categoria_fallo"], "errores": f["errores_esquema"],
                                    "tokens_salida": f["tokens_salida"], "total_ms": f["total_ms"],
                                    "calidad": nota(m, modo, caso, etiqueta)}
        out[nombre] = res

    bloque("t1_concepto", "T1-01", "investigator_LLM", "definition")
    bloque("t1_concepto_json_schema", "T1-01", "investigator_LLM", "definition", modo="json_schema")
    bloque("t2_corpus", "T2-03", "local_RAG_sintesis")
    bloque("t3_tacticas", "T3-01", "tactics", "tacticas")
    bloque("t4_evaluacion", "T4-01", "theory_tool", "negativeAspects")
    bloque("t5_diagrama", "T5-01", "nl_to_mermaid", n=260)
    for nombre in ("t5_diagrama",):
        for m, v in out[nombre]["por_modelo"].items():
            f = fila(m, "descrito", "T5-01", "nl_to_mermaid")
            v["tipo_declarado"] = tipo_declarado(f["salida"]) if f is not None else None
    out["t5_diagrama"]["tipo_pedido"] = tipo_pedido(casos["T5-01"]["pregunta"])[1]

    # 3. un ejemplo real de cada modo de falla (primera aparicion, repeticion 1 si existe)
    fallas = {}
    for _, f in df[df["exito_esquema"].str.lower() == "false"].sort_values(["rep", "modelo"]).iterrows():
        mt = MAX_TOKENS.get(f["modelo"], MAX_TOKENS_SLM)
        tipo = subtipo_fallo(f, f["salida"], mt)
        if tipo not in fallas:
            fallas[tipo] = {"modelo": f["modelo"], "modo": f["modo_formato"], "rep": f["rep"], "caso": f["id_caso"],
                            "llamada": f["etiqueta_llamada"], "errores": f["errores_esquema"],
                            "tokens_salida": f["tokens_salida"], "inicio": " ".join((f["salida"] or "").split())[:200],
                            "final": " ".join((f["salida"] or "").split())[-120:]}
    for _, f in df[(df["prueba"] == "tarea") & df["id_tarea"].isin(["T1", "T3", "T4"]) &
                   (df["exito_esquema"].str.lower() == "true")].sort_values(["rep", "modelo"]).iterrows():
        if valido_pero_vacio(f["salida"]):
            fallas["válida pero vacía (relleno)"] = {"modelo": f["modelo"], "modo": f["modo_formato"], "rep": f["rep"],
                                                    "caso": f["id_caso"], "llamada": f["etiqueta_llamada"],
                                                    "inicio": " ".join((f["salida"] or "").split())[:200]}
            break
    t2 = df[(df["prueba"] == "tarea") & (df["id_tarea"] == "T2")]
    for _, f in t2.sort_values(["rep", "modelo"]).iterrows():
        if PATRONES_RECHAZO.search((f["salida"] or "")[:400]):
            fallas["rechazo por falta de contexto (T2)"] = {"modelo": f["modelo"], "modo": f["modo_formato"], "rep": f["rep"],
                                                           "caso": f["id_caso"], "inicio": " ".join((f["salida"] or "").split())[:200]}
            break
    out["modos_de_falla"] = fallas

    # 4. ejemplo de calificacion del juez: el mismo caso, los cuatro modelos, con sus justificaciones
    for caso, et, nombre in (("T1-01", "investigator_LLM", "juez_t1_01"), ("T3-01", "tactics", "juez_t3_01")):
        jc = {"caso": caso, "pregunta": casos[caso]["pregunta"], "puntos_clave": casos[caso]["puntos_clave"],
              "por_modelo": {}}
        for m in MODELOS:
            g = t[(t["modelo"] == m) & (t["modo_formato"] == "descrito") & (t["id_caso"] == caso) &
                  (t["etiqueta_llamada"] == et) & (t["rep"] == "r1")]
            if len(g) and not pd.isna(g.iloc[0]["puntaje"]):
                x = g.iloc[0]
                jc["por_modelo"][m] = {**{e: float(x[e]) for e in EJES + ["puntaje"]},
                                       **{j: x[j] for j in ("justificacion_correccion", "justificacion_viabilidad",
                                                            "justificacion_alineacion")}}
        out[nombre] = jc
    return out


# ------------------------------------------------------------------ principal
def main():
    casos, reps, df, cal = cargar()
    cargar_clasificacion_t2()
    os.makedirs(os.path.join(SALIDA, "tablas"), exist_ok=True)
    df["cobertura"] = df["id_caso"].map(lambda c: casos[c]["cobertura"])

    por_rep = defaultdict(dict)  # (m, modo) -> rep -> metricas
    for (m, modo, rep), g in df.groupby(["modelo", "modo_formato", "rep"]):
        mt = MAX_TOKENS.get(m, MAX_TOKENS_SLM)
        met = {**validez(g), **latencia(g), **fallos(g, mt, casos), **mermaid(g, casos)}
        if m == REF:
            met.update(costo_ref(g))
        met["ajustes_servidor"] = sorted({a for s in g["ajustes_servidor"] for a in s.split(",") if a})
        met["hardware"] = "API de OpenAI (no aplica)" if m == REF else g["hardware"].iloc[0]
        met["servidor"] = g["servidor_version"].iloc[0]
        met["cuantizacion"] = g["cuantizacion"].iloc[0]
        met["tamano_param"] = g["tamano_param"].iloc[0]
        por_rep[(m, modo)][rep] = met

    t = tabla_calidad(df, cal)
    for (m, modo, rep), g in t.groupby(["modelo", "modo_formato", "rep"]):
        por_rep[(m, modo)][rep]["calidad"] = resumen_calidad(g)
        if len(g) and g["calificada"].all():
            # cada caso pesa lo mismo: T4 tiene 3 llamadas por caso y en el promedio por llamada pesa 43%
            pc = g.groupby("id_caso")[EJES + ["puntaje"]].mean()
            por_rep[(m, modo)][rep]["calidad_caso"] = {e: r4(pc[e].mean()) for e in EJES + ["puntaje"]}

    # --- agregado entre repeticiones
    CLAVES = ["p_primer_intento", "p_tras_reintento", "p_T1", "p_T3", "p_T4", "p_T5", "clasif_esquema", "clasif_idioma",
              "clasif_intencion", "clasif_rag", "ttft_p50_ms", "ttft_p95_ms", "llamada_p50_s", "llamada_p95_s",
              "consulta_p50_s", "consulta_p95_s", "consulta_media_s", "tokens_por_s", "tokens_por_s_total", "vram_pico_mb", "tasa_fallos",
              "n_fallos_finales", "corregidos_por_reintento", "t2_rechazos", "t2_con_reservas", "t2_cita_fragmento",
              "t5_palabra_clave_valida", "t5_tipo_pedido", "t5_regla_graph_lr", "usd_por_1000_consultas", "usd_por_1000_consultas_cota",
              "tokens_entrada_por_consulta", "tokens_salida_por_consulta"]
    config = {}
    for (m, modo), rr in por_rep.items():
        agg = {k: stats([rr[r].get(k) for r in reps if r in rr]) for k in CLAVES if any(k in rr[r] for r in rr)}
        for e in EJES + ["puntaje"]:
            # solo repeticiones con todas sus respuestas calificadas
            agg[f"calidad_{e}"] = stats([rr[r]["calidad"].get(e) for r in reps
                                         if r in rr and rr[r].get("calidad", {}).get("completa")])
        for e in EJES + ["puntaje"]:
            agg[f"calidad_caso_{e}"] = stats([rr[r]["calidad_caso"].get(e) for r in reps
                                              if r in rr and "calidad_caso" in rr[r]])
        tax, tax_c = Counter(), Counter()
        for r in rr.values():
            tax.update(r["taxonomia"])
            tax_c.update(r["taxonomia_contenido"])
        p1 = agg["p_primer_intento"]["media"]
        # Intervalo de Wilson del 95%. Si las salidas son identicas en todas las repeticiones (SLM con temperatura 0),
        # las repeticiones no son muestras independientes: n = 54 llamadas de una repeticion. Si no, se juntan.
        gm = df[(df["modelo"] == m) & (df["modo_formato"] == modo)]
        estm = gm[gm["exito_primer_intento"].str.lower().isin(["true", "false"])]
        reps_m = sorted(estm["rep"].unique())
        ident = estm.groupby(["id_caso", "etiqueta_llamada", "prueba"])["salida"].nunique().max() == 1 if len(reps_m) > 1 else True
        base_w = estm[estm["rep"] == reps_m[0]] if ident else estm
        k_w, n_w = int(base_w["exito_primer_intento"].map(b).sum()), int(len(base_w))
        if n_w:
            z = 1.959964
            ph = k_w / n_w
            centro = (ph + z * z / (2 * n_w)) / (1 + z * z / n_w)
            margen = z * ((ph * (1 - ph) / n_w + z * z / (4 * n_w * n_w)) ** 0.5) / (1 + z * z / n_w)
            agg["p_primer_intento_wilson"] = {"exitos": k_w, "n": n_w, "repeticiones_identicas": bool(ident),
                                              "ic95": [r4(centro - margen), r4(min(1.0, centro + margen))]}
        agg["p3_proyectado"] = r4(p1 ** 3) if p1 is not None else None
        agg["p7_proyectado"] = r4(p1 ** 7) if p1 is not None else None
        agg["taxonomia_total_3_rep"] = dict(tax)
        agg["taxonomia_contenido_3_rep"] = dict(tax_c)
        agg["n_llamadas_3_rep"] = sum(r["n_llamadas"] for r in rr.values())
        agg["n_validadas_por_rep"] = next(iter(rr.values()))["n_validadas"]
        agg["t5_n_por_rep"] = next(iter(rr.values()))["t5_n"]
        agg["t2_n_por_rep"] = next(iter(rr.values()))["t2_n"]
        agg["repeticiones"] = sorted(rr)
        agg["ajustes_servidor"] = sorted({a for r in rr.values() for a in r["ajustes_servidor"]})
        for k in ("hardware", "servidor", "cuantizacion", "tamano_param"):
            agg[k] = next(iter(rr.values()))[k]
        n_cal = sum(r.get("calidad", {}).get("n_calificadas", 0) for r in rr.values())
        agg["calidad_n_calificadas"] = n_cal
        agg["calidad_n_vacias"] = sum(r.get("calidad", {}).get("n_vacias", 0) for r in rr.values())
        agg["calidad_n_total"] = sum(r.get("calidad", {}).get("n", 0) for r in rr.values())
        config[f"{m} / {modo}"] = {"modelo": m, "modo": modo, "agregado": agg, "por_repeticion": rr}

    # --- calidad por tarea y por cobertura (las tres repeticiones juntas) y por repeticion para la variabilidad
    tc = t[t["grupo_completo"]]  # solo repeticiones completamente calificadas

    def cal_grupo(campo, valores):
        out = {}
        for (m, modo), g in tc.groupby(["modelo", "modo_formato"]):
            fila = {}
            for v in valores:
                s = g[g[campo] == v]
                q = resumen_calidad(s)
                q["acepta"] = acepta_calidad(q)
                q["de_entre_rep"] = stats([resumen_calidad(x).get("puntaje") for _, x in s.groupby("rep")])["de"]
                fila[v] = q
            out[f"{m} / {modo}"] = fila
        return out

    calidad_tarea = cal_grupo("id_tarea", TAREAS)
    calidad_cobertura = cal_grupo("cobertura", COBERTURAS)
    calidad_tarea_cobertura = {}
    for (m, modo), g in tc.groupby(["modelo", "modo_formato"]):
        calidad_tarea_cobertura[f"{m} / {modo}"] = {
            f"{tt}|{cb}": resumen_calidad(g[(g["id_tarea"] == tt) & (g["cobertura"] == cb)])
            for tt in TAREAS for cb in COBERTURAS if len(g[(g["id_tarea"] == tt) & (g["cobertura"] == cb)])}

    # --- comparacion con la referencia, por tarea (mismo modo)
    comparacion = {}
    for modo in MODOS:
        ref = calidad_tarea.get(f"{REF} / {modo}", {})
        for m in SLM:
            k = f"{m} / {modo}"
            if k not in calidad_tarea:
                continue
            comparacion[k] = {}
            for tt in TAREAS:
                s, rf = calidad_tarea[k][tt].get("puntaje"), ref.get(tt, {}).get("puntaje")
                comparacion[k][tt] = {"slm": s, "ref": rf, "pct_de_ref": r4(s / rf) if s is not None and rf else None,
                                      "dif": r4(s - rf) if s is not None and rf is not None else None,
                                      "slm_acepta": calidad_tarea[k][tt]["acepta"]}

    # --- umbrales S6 por configuracion SLM
    umbrales = {}
    for modo in MODOS:
        rk = f"{REF} / {modo}"
        ref = config.get(rk, {}).get("agregado", {})
        for m in SLM:
            k = f"{m} / {modo}"
            if k not in config:
                continue
            a = config[k]["agregado"]
            q = {e: a[f"calidad_{e}"]["media"] for e in EJES + ["puntaje"]}
            lat_slm, lat_ref = a["consulta_p95_s"]["media"], ref.get("consulta_p95_s", {}).get("media")
            usd_ref = ref.get("usd_por_1000_consultas", {}).get("media")
            horas_gpu = (a["consulta_media_s"]["media"] or 0) * 1000 / 3600
            umbrales[k] = {
                "calidad": {"valor": q["puntaje"], "ejes": {e: q[e] for e in EJES}, "cumple": acepta_calidad(q)},
                "validez": {"valor": a["p_primer_intento"]["media"],
                            "cumple": None if a["p_primer_intento"]["media"] is None else a["p_primer_intento"]["media"] >= UMBRAL["validez"]},
                "latencia_consulta_p95": {"slm_s": lat_slm, "ref_s": lat_ref,
                                          "razon": r4(lat_slm / lat_ref) if lat_slm and lat_ref else None,
                                          "cumple": None if not (lat_slm and lat_ref) else lat_slm <= UMBRAL["latencia_x_ref"] * lat_ref,
                                          "nota": "SLM en GPU local L40 frente a API por red: no es el mismo hardware ni incluye el grafo"},
                "costo": {"ref_usd_por_1000": usd_ref, "gpu_horas_por_1000": r4(horas_gpu),
                          "precio_max_hora_gpu_usd": r4(UMBRAL["costo_frac_api"] * usd_ref / horas_gpu) if usd_ref and horas_gpu else None,
                          "nota": "cumple si la hora de GPU amortizada cuesta menos que precio_max_hora_gpu_usd (uso secuencial, un flujo)"},
                "fallos": {"valor": a["tasa_fallos"]["media"],
                           "cumple": None if a["tasa_fallos"]["media"] is None else a["tasa_fallos"]["media"] <= UMBRAL["fallos"]},
            }

    IDENT = identicas(df, len(reps))
    res = {
        "generado_con": "arnes/analisis_v1.py",
        "repeticiones": reps,
        "n_llamadas_total": int(len(df)),
        "n_llamadas_por_modelo": {m: int((df["modelo"] == m).sum()) for m in MODELOS},
        "n_calificaciones_juez": int(len(cal)),
        "umbrales_S6": UMBRAL,
        "precio_ref_usd_por_millon": {"entrada": PRECIO_REF[0], "salida": PRECIO_REF[1]},
        "configuraciones": config,
        "calidad_por_tarea": calidad_tarea,
        "calidad_por_cobertura": calidad_cobertura,
        "calidad_por_tarea_y_cobertura": calidad_tarea_cobertura,
        "comparacion_con_referencia": comparacion,
        "umbrales_por_configuracion": umbrales,
        "variabilidad": {"salidas_identicas_entre_rep": {k: v["total"] for k, v in IDENT.items()},
                         "salidas_identicas_detalle": IDENT, "ruido_juez": ruido_juez(t)},
        "linea_base_S8": linea_base_s8(),
        "memoria_ollama_S10": leer_json(os.path.join(RES, "corrida3-S10-memoria_modelos.json")),
        "memoria_ollama_S8": leer_json(os.path.join(RES, "corrida1-20260924", "memoria_modelos.json")),
        "validacion_juez": leer_json(os.path.join(RES, "corrida3-S10-r1", "validacion_juez.json")),
        "indice_S10": experimento_indice(casos),
        "indice_S10_local": experimento_indice(casos, "indice_S10_local"),
        "t2_clasificacion_manual_benchmark": leer_json(os.path.join(SALIDA, "clasificacion_t2_benchmark.json")),
        "juez_r3_incompleto": juez_incompleto(cal, df),
        "sistema_S10": nivel_sistema(),
        "mermaid_render": leer_json(os.path.join(RES, "mermaid_S10", "resumen.json")),
        "archivos_excluidos_por_incompletos": EXCLUIDOS,
        "gasto_api_noche": gasto_api(),
    }
    io.open(os.path.join(SALIDA, "ejemplos.json"), "w", encoding="utf-8").write(
        json.dumps(ejemplos(df, t, casos), ensure_ascii=False, indent=2, default=str))
    io.open(os.path.join(SALIDA, "analisis_v1.json"), "w", encoding="utf-8").write(
        json.dumps(res, ensure_ascii=False, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    # --- tablas planas
    filas = []
    for k, c in config.items():
        a = c["agregado"]
        fila = {"configuracion": k}
        for clave, v in a.items():
            if isinstance(v, dict) and "media" in v:
                fila[f"{clave}_media"], fila[f"{clave}_de"] = v["media"], v["de"]
        filas.append(fila)
    pd.DataFrame(filas).to_csv(os.path.join(SALIDA, "tablas", "por_configuracion.csv"), index=False)
    t.drop(columns=["prompt_usuario"]).to_csv(os.path.join(SALIDA, "tablas", "respuestas_calificadas.csv"), index=False)
    pd.DataFrame([{"configuracion": k, "tarea": tt, **v} for k, d in calidad_tarea.items() for tt, v in d.items()]).to_csv(
        os.path.join(SALIDA, "tablas", "calidad_por_tarea.csv"), index=False)
    pd.DataFrame([{"configuracion": k, "cobertura": cb, **v} for k, d in calidad_cobertura.items() for cb, v in d.items()]).to_csv(
        os.path.join(SALIDA, "tablas", "calidad_por_cobertura.csv"), index=False)
    pd.DataFrame([{"configuracion": k, "tipo": tipo, "categoria": cat, "n_3_rep": n} for k, c in config.items()
                  for tipo, clave in (("formato", "taxonomia_total_3_rep"), ("contenido", "taxonomia_contenido_3_rep"))
                  for cat, n in c["agregado"][clave].items()]).to_csv(
        os.path.join(SALIDA, "tablas", "taxonomia_fallos.csv"), index=False)

    # --- variabilidad: cada metrica por configuracion y repeticion, con media y DE
    METRICAS_VAR = ["p_primer_intento", "p_tras_reintento", "clasif_intencion", "tasa_fallos", "ttft_p50_ms",
                    "llamada_p50_s", "llamada_p95_s", "consulta_p50_s", "consulta_p95_s", "tokens_por_s_total"]
    fv = []
    for k, c in sorted(config.items()):
        for rep in reps:
            r = c["por_repeticion"].get(rep)
            if not r:
                continue
            fv.append({"configuracion": k, "repeticion": rep, **{m: r.get(m) for m in METRICAS_VAR},
                       "calidad_puntaje": (r.get("calidad") or {}).get("puntaje") if (r.get("calidad") or {}).get("completa") else None,
                       "calidad_caso_puntaje": (r.get("calidad_caso") or {}).get("puntaje")})
        a = c["agregado"]
        for est in ("media", "de"):
            fv.append({"configuracion": k, "repeticion": est, **{m: a.get(m, {}).get(est) for m in METRICAS_VAR},
                       "calidad_puntaje": a["calidad_puntaje"][est], "calidad_caso_puntaje": a["calidad_caso_puntaje"][est]})
    pd.DataFrame(fv).to_csv(os.path.join(SALIDA, "S10_variabilidad.csv"), index=False)

    # --- gasto de API legible (resultados/gasto_api.md)
    g = res.get("gasto_api_noche")
    if g:
        L2 = ["# Gasto de API de la noche del S10 (generado por arnes/analisis_v1.py)", "",
              f"Total registrado: **{g['total']['usd_registrado']:.2f} USD** de un tope autorizado de {g['tope_usd']:.0f} USD, "
              f"en {g['total']['llamadas']} llamadas ({g['total']['tokens_entrada']} tokens de entrada y "
              f"{g['total']['tokens_salida']} de salida). Precios públicos por millón de tokens: " +
              "; ".join(f"{m} {v['entrada']} de entrada y {v['salida']} de salida" for m, v in g["precios_usd_por_millon"].items()) + ".", "",
              "| Modelo | Llamadas | Tokens de entrada | Tokens de salida | USD |", "|---|---|---|---|---|"]
        for m, v in g["por_modelo"].items():
            L2.append(f"| {m} | {v['llamadas']} | {v['tokens_entrada']} | {v['tokens_salida']} | {v['usd']:.2f} |")
        L2 += ["", "| Origen | Modelo | Llamadas | USD |", "|---|---|---|---|"]
        for r in g["por_origen"]:
            L2.append(f"| {r['origen']} | {r['modelo']} | {r['llamadas']} | {r['usd']:.4f} |")
        L2 += ["", "## Eventos", "",
               "- 00:34 (hora de Colombia): la API empezó a responder HTTP 429 `billing_not_active` (cuenta sin facturación activa) "
               "durante el juez de la repetición 3 y la T2 de la referencia sobre el índice local. No es un error de los modelos: "
               "esas llamadas no se ejecutaron y se recalificaron o repitieron completas tras la recarga.",
               "- 00:49: tras la recarga de saldo hecha por Andrés, la API volvió a aceptar llamadas y se completó todo lo pendiente.",
               "- Las llamadas rechazadas por facturación no generan costo y no entran en ningún denominador.",
               "- Las cifras salen de los tokens que reporta la API en cada archivo de resultados. El runner guarda solo el intento final "
               "de cada llamada, así que el primer intento de las llamadas con reintento no está sumado (subestimación pequeña)."]
        io.open(os.path.join(RES, "gasto_api.md"), "w", encoding="utf-8").write("\n".join(L2) + "\n")

    # --- resumen legible
    L = ["# Análisis v1 (generado por arnes/analisis_v1.py)", "",
         f"Repeticiones: {', '.join(reps)}. Llamadas: {len(df)}. Calificaciones del juez válidas: {len(cal)}.", "",
         "| Configuración | Validez 1er intento (media ± DE) | Tras reintento | Calidad (0 a 5) | Fallos finales | Consulta p95 (s) |",
         "|---|---|---|---|---|---|"]
    for k, c in sorted(config.items()):
        a = c["agregado"]
        def ms_(x, pct=True):
            if x["media"] is None:
                return "n/d"
            return f"{x['media'] * 100:.1f}% ± {x['de'] * 100:.1f}" if pct else f"{x['media']:.2f} ± {x['de']:.2f}"
        L.append(f"| {k} | {ms_(a['p_primer_intento'])} | {ms_(a['p_tras_reintento'])} | {ms_(a['calidad_puntaje'], False)} | "
                 f"{ms_(a['tasa_fallos'])} | {ms_(a['consulta_p95_s'], False)} |")
    io.open(os.path.join(SALIDA, "resumen_v1.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("->", SALIDA)


if __name__ == "__main__":
    main()
