# -*- coding: utf-8 -*-
"""Corre el conjunto de evaluacion contra UNA configuracion de modelo y escribe un CSV.

Por cada caso ejecuta dos pruebas:
  1. clasificador: la pregunta pasa por el prompt textual de classifier_node y se valida
     contra ClassifyOut. Mide el primer nodo del grafo, que en ArchIA no tiene try/except.
  2. tarea: la llamada o llamadas que ArchIA haria para ese tipo de tarea.

Uso:
  python runner.py --casos ../conjunto_evaluacion/casos.jsonl --backend openai \
      --base-url http://localhost:11434/v1 --modelo qwen2.5:3b --modo-formato libre \
      --salida ../resultados/corrida/qwen2.5-3b_libre.csv
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import subprocess
import threading
import time

import requests

import prompts
from backends import MockBackend, OpenAICompatible
from esquemas import POR_NOMBRE, validar

COLUMNAS = [
    "id_corrida", "marca_tiempo", "modelo", "cuantizacion", "tamano_param", "servidor_version", "num_ctx",
    "hardware", "prueba", "etiqueta_llamada", "id_tarea", "id_caso", "idioma", "cobertura", "modo_formato",
    "version_prompt", "fuente_prompts", "config_recuperacion", "n_fragmentos",
    "tokens_entrada", "tokens_salida", "tokens_estimados", "ttft_ms", "total_ms", "tokens_por_s",
    "exito_primer_intento", "exito_esquema", "requirio_extraccion", "reintentos", "categoria_fallo",
    "errores_esquema", "clasif_idioma_ok", "clasif_intencion_ok", "clasif_rag_ok", "observacion",
    "memoria_pico_mb", "calentamiento_ms", "salida_recortada",
]


# ------------------------------------------------------------------ VRAM
class MuestreadorVRAM(threading.Thread):
    """Muestrea memory.used de nvidia-smi cada 0.5 s y conserva el pico."""

    def __init__(self, intervalo=0.5):
        super().__init__(daemon=True)
        self.intervalo = intervalo
        self.pico = None
        self._parar = threading.Event()

    def run(self):
        while not self._parar.is_set():
            try:
                out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                     capture_output=True, text=True, timeout=5).stdout.strip().splitlines()
                v = max(int(x) for x in out if x.strip().isdigit())
                self.pico = v if self.pico is None else max(self.pico, v)
            except Exception:
                pass
            self._parar.wait(self.intervalo)

    def parar(self):
        self._parar.set()


def hardware():
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=5).stdout.strip() or "sin GPU"
    except Exception:
        return "sin GPU"


def metadatos_ollama(base_url, modelo):
    """Version del servidor, cuantizacion y tamano del modelo, si el servidor es Ollama."""
    raiz = base_url.rstrip("/").replace("localhost", "127.0.0.1")
    raiz = raiz[:-3] if raiz.endswith("/v1") else raiz
    info = {"servidor_version": "", "cuantizacion": "", "tamano_param": ""}
    try:
        info["servidor_version"] = "ollama " + requests.get(f"{raiz}/api/version", timeout=5).json().get("version", "")
        d = requests.post(f"{raiz}/api/show", json={"model": modelo}, timeout=10).json().get("details", {})
        info["cuantizacion"] = d.get("quantization_level", "")
        info["tamano_param"] = d.get("parameter_size", "")
    except Exception:
        pass
    return info


# ------------------------------------------------------------------ parseo y validacion
def extraer_json(texto):
    """Devuelve (dato, requirio_extraccion). Primero intenta el texto tal cual."""
    s = (texto or "").strip()
    try:
        return json.loads(s), False
    except (json.JSONDecodeError, ValueError):
        pass
    m = re.search(r"```(?:json)?\s*(.*?)```", s, flags=re.S | re.I)
    if m:
        try:
            return json.loads(m.group(1).strip()), True
        except (json.JSONDecodeError, ValueError):
            pass
    for abre, cierra in (("{", "}"), ("[", "]")):
        i, j = s.find(abre), s.rfind(cierra)
        if i != -1 and j > i:
            try:
                return json.loads(s[i:j + 1]), True
            except (json.JSONDecodeError, ValueError):
                pass
    return None, False


TIPOS_MERMAID = ("classdiagram", "sequencediagram", "flowchart", "graph", "statediagram", "erdiagram", "c4",
                 "journey", "gantt", "pie", "mindmap", "architecture", "block", "deploymentdiagram")


def evaluar_salida(texto, validacion, nombre_esquema, modo_formato):
    """Devuelve (exito, requirio_extraccion, categoria_fallo, errores, dato)."""
    if not (texto or "").strip():
        return False, False, "vacio", "", None
    if validacion == "texto":
        return True, False, "", "", None
    if validacion == "mermaid":
        m = re.search(r"```(?:mermaid)?\s*(.*?)```", texto, flags=re.S | re.I)
        cuerpo = m.group(1) if m else texto
        primera = next((ln.strip() for ln in cuerpo.splitlines() if ln.strip() and not ln.strip().startswith("%%")), "")
        ok = primera.lower().replace(" ", "").startswith(TIPOS_MERMAID)
        return ok, bool(m), "" if ok else "mermaid_invalido", "" if ok else f"primera linea: {primera[:60]}", None

    dato, extraido = extraer_json(texto)
    if dato is None:
        return False, False, "json_invalido", "", None
    # En modo json_schema el arreglo de tacticas llega envuelto en {"items": [...]}
    if nombre_esquema == "TACTICS_ARRAY_SCHEMA" and isinstance(dato, dict) and "items" in dato:
        dato = dato["items"]
    errores = validar(dato, POR_NOMBRE[nombre_esquema])
    if errores:
        return False, extraido, "fuera_de_esquema", " | ".join(errores[:4]), dato
    return True, extraido, "", "", dato


def mensaje_correccion(texto, categoria, errores):
    """Reintento con retroalimentacion: el modelo ve su salida y por que no valido."""
    if categoria == "json_invalido":
        motivo = "it is not valid JSON (it may have been cut off: answer more briefly)"
    elif categoria == "vacio":
        motivo = "it was empty"
    else:
        motivo = f"it does not match the required structure ({errores or categoria})"
    return [{"role": "assistant", "content": (texto or "")[:3000]},
            {"role": "user", "content": f"That output is not valid: {motivo}. Reply again with ONLY the corrected JSON value, "
                                        "filled with your actual answer. Do not return a schema. No prose, no markdown fences."}]


def llamar_con_reintentos(backend, llamada, modo_formato, reintentos_max, retro=False):
    nombre = llamada["esquema"]
    esquema = POR_NOMBRE[nombre] if (nombre and modo_formato == "json_schema") else None
    intentos, primera = 0, None
    mensajes = llamada["mensajes"]
    while True:
        resp = backend.completar(mensajes, esquema=esquema, nombre_esquema=nombre)
        if resp.error:
            ok, extr, cat, errs, dato = False, False, ("timeout" if resp.error == "timeout" else "error_servidor"), resp.error[:200], None
        else:
            ok, extr, cat, errs, dato = evaluar_salida(resp.texto, llamada["validacion"], nombre, modo_formato)
        if primera is None:
            primera = ok
        if ok or intentos >= reintentos_max or llamada["validacion"] == "texto":
            return resp, ok, primera, extr, cat, errs, dato, intentos
        intentos += 1
        if retro and llamada["validacion"] == "esquema" and not resp.error:
            mensajes = llamada["mensajes"] + mensaje_correccion(resp.texto, cat, errs)


# ------------------------------------------------------------------ corpus (recuperacion oraculo)
def textos_citados(caso, corpus_dir):
    out = []
    for f in caso.get("fuentes") or []:
        for p in f.get("paginas") or []:
            ruta = os.path.join(corpus_dir, f["libro"], f"p{int(p):04d}.txt")
            if os.path.exists(ruta):
                out.append(io.open(ruta, encoding="utf-8").read())
    return out


# ------------------------------------------------------------------ principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", required=True)
    ap.add_argument("--backend", choices=["openai", "mock"], default="openai")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--modo-formato", choices=["libre", "descrito", "json_schema"], default="libre")
    ap.add_argument("--retro", action="store_true", help="el reintento incluye la salida fallida y el error de validacion")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--id-corrida", default=dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--corpus", default=os.environ.get("CORPUS_DIR", ""))
    ap.add_argument("--num-ctx", default=os.environ.get("OLLAMA_CONTEXT_LENGTH", "desconocido"))
    ap.add_argument("--reintentos", type=int, default=1)
    ap.add_argument("--limite", type=int, default=0, help="solo los primeros N casos, para pruebas")
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--api-key-env", default="",
                    help="nombre de la variable de entorno con la clave (p. ej. OPENAI_API_KEY); la clave nunca se imprime")
    a = ap.parse_args()

    casos = [json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()]
    if a.limite:
        casos = casos[:a.limite]

    if a.backend == "mock":
        backend = MockBackend(modelo=a.modelo)
        meta = {"servidor_version": "mock", "cuantizacion": "n/a", "tamano_param": "n/a"}
    else:
        clave = os.environ.get(a.api_key_env, "") if a.api_key_env else "no-requerida"
        if a.api_key_env and not clave:
            raise SystemExit(f"La variable de entorno {a.api_key_env} esta vacia")
        backend = OpenAICompatible(a.base_url, a.modelo, api_key=clave, max_tokens=a.max_tokens)
        meta = metadatos_ollama(a.base_url, a.modelo)
        if "11434" not in a.base_url:
            meta["servidor_version"] = meta.get("servidor_version") or a.base_url.split("/")[2]

    hw = hardware()
    vram = MuestreadorVRAM()
    vram.start()

    # Calentamiento: carga el modelo en la GPU antes de medir, para que el primer caso no
    # cargue el tiempo de arranque en frio. Ese tiempo se registra aparte.
    calentamiento = ""
    if a.backend == "openai":
        r0 = backend.completar([{"role": "user", "content": "Reply with the single word: ok"}])
        calentamiento = round(r0.total_ms, 1) if r0.total_ms else ""
        print(f"  calentamiento {a.modelo}: {calentamiento} ms" + (f" (error: {r0.error})" if r0.error else ""), flush=True)
        if r0.error:
            vram.parar()
            raise SystemExit(f"El servidor no respondio para {a.modelo}: {r0.error}")
    meta["calentamiento_ms"] = calentamiento
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
    filas = 0
    t_ini = time.perf_counter()

    ruta_resp = os.path.splitext(a.salida)[0] + ".respuestas.jsonl"
    fresp = io.open(ruta_resp, "w", encoding="utf-8")

    with io.open(a.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()

        def fila(prueba, llamada, caso, resp, ok, primera, extr, cat, errs, intentos, extra=None):
            nonlocal filas
            tps = ""
            if resp.tokens_salida and resp.total_ms and resp.ttft_ms and resp.total_ms > resp.ttft_ms:
                tps = round(resp.tokens_salida / ((resp.total_ms - resp.ttft_ms) / 1000), 2)
            base = {
                "id_corrida": a.id_corrida, "marca_tiempo": dt.datetime.now().isoformat(timespec="seconds"),
                "modelo": a.modelo, "num_ctx": a.num_ctx, "hardware": hw, **meta,
                "prueba": prueba, "etiqueta_llamada": llamada["etiqueta"], "id_tarea": caso["tarea"],
                "id_caso": caso["id"], "idioma": caso["idioma"], "cobertura": caso.get("cobertura", ""),
                "modo_formato": a.modo_formato,
                "version_prompt": f"{llamada['etiqueta']}_{prompts.VERSION}_{a.modo_formato}" + ("_retro" if a.retro else ""),
                "fuente_prompts": prompts.FUENTE_PROMPTS,
                "config_recuperacion": "oraculo_recorte_archia" if llamada["validacion"] == "texto" else "n/a",
                "n_fragmentos": llamada.get("n_fragmentos", ""),
                "tokens_entrada": resp.tokens_entrada, "tokens_salida": resp.tokens_salida,
                "tokens_estimados": resp.tokens_estimados,
                "ttft_ms": round(resp.ttft_ms, 1) if resp.ttft_ms else "",
                "total_ms": round(resp.total_ms, 1) if resp.total_ms else "", "tokens_por_s": tps,
                "exito_primer_intento": primera if llamada["validacion"] != "texto" else "",
                "exito_esquema": ok if llamada["validacion"] != "texto" else "",
                "requirio_extraccion": extr, "reintentos": intentos, "categoria_fallo": cat,
                "errores_esquema": errs, "memoria_pico_mb": vram.pico or "",
                "salida_recortada": (resp.texto or "")[:300].replace("\n", " "),
            }
            base.update(extra or {})
            w.writerow(base)
            fh.flush()
            # Salida completa, necesaria para que el juez califique calidad (el CSV solo guarda 300 caracteres)
            usuario = next((m["content"] for m in reversed(llamada["mensajes"]) if m["role"] == "user"), "")
            fresp.write(json.dumps({
                "id_corrida": a.id_corrida, "modelo": a.modelo, "modo_formato": a.modo_formato, "prueba": prueba,
                "etiqueta_llamada": llamada["etiqueta"], "id_caso": caso["id"], "id_tarea": caso["tarea"],
                "idioma": caso["idioma"], "cobertura": caso.get("cobertura", ""),
                "exito_esquema": ok if llamada["validacion"] != "texto" else None,
                "ajustes_servidor": list(getattr(backend, "ajustes", [])),
                "prompt_usuario": usuario if llamada["validacion"] == "texto" else None,
                "salida": resp.texto or "", "error": resp.error,
            }, ensure_ascii=False) + chr(10))
            fresp.flush()
            filas += 1

        for n, caso in enumerate(casos, 1):
            # 1) clasificador
            llam = {"etiqueta": "classifier", "mensajes": [{"role": "user", "content": prompts.clasificador(caso["pregunta"])}],
                    "esquema": "ClassifyOut", "validacion": "esquema"}
            resp, ok, primera, extr, cat, errs, dato, intentos = llamar_con_reintentos(backend, llam, a.modo_formato, 0)
            extra = {}
            if ok and isinstance(dato, dict):
                extra = {
                    "clasif_idioma_ok": dato.get("language") == caso["idioma"],
                    "clasif_intencion_ok": dato.get("intent") in prompts.INTENCION_ESPERADA.get(caso["tarea"], set()),
                    "clasif_rag_ok": dato.get("use_rag") is True,
                }
            fila("clasificador", llam, caso, resp, ok, primera, extr, cat, errs, intentos, extra)

            # 2) tarea
            ctx = textos_citados(caso, a.corpus) if caso["tarea"] == "T2" and a.corpus else []
            for llam in prompts.construir_llamadas(caso, a.modo_formato, ctx):
                resp, ok, primera, extr, cat, errs, dato, intentos = llamar_con_reintentos(
                    backend, llam, a.modo_formato, a.reintentos, retro=a.retro)
                obs = ""
                if llam["validacion"] == "texto":
                    obs = "cita_fragmento" if re.search(r"\[\d\]", resp.texto or "") else "sin_cita"
                fila("tarea", llam, caso, resp, ok, primera, extr, cat, errs, intentos, {"observacion": obs})

            print(f"  [{a.modelo} | {a.modo_formato}] caso {n}/{len(casos)} {caso['id']} listo", flush=True)

    vram.parar()
    fresp.close()
    print(f"OK {filas} filas en {time.perf_counter() - t_ini:.1f} s  ->  {a.salida}", flush=True)


if __name__ == "__main__":
    main()
