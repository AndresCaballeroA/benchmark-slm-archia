# -*- coding: utf-8 -*-
"""S17, bloque A: modelos.json con los metadatos de cada modelo usado en el proyecto del que haya registro.
Fuentes (en este orden): /api/show de Ollama para los instalados hoy; manifiestos guardados del proyecto
(modelos_S12_api_show.json, modelos_borrados_S14.json, capacidad_S14/*__show.json, verificacion_27b.txt,
S16_final/barrido/*/estado_servidor.txt); y el registro público de Ollama (manifiesto y blob de licencia, sin
descargar pesos) para el digest de hoy y la primera línea no vacía de la licencia de los modelos ya borrados.
VRAM con contexto 8192: archivos de memoria medidos (medir_memoria.py o capacidad_s14.py); si no hay, "ollama ps".
Uso: ~/venv_slm/bin/python documentos_s17.py
"""
import glob
import io
import json
import os
import re

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
SAL = os.path.join(RES, "S17_estudios", "documentos", "modelos.json")
OLL = "http://127.0.0.1:11434"
REG = "https://registry.ollama.ai/v2/library"


def lj(p):
    return json.load(io.open(p, encoding="utf-8"))


def primera_linea(txt):
    for ln in (txt or "").splitlines():
        if ln.strip():
            return ln.strip()
    return None


def registro(etq):
    nombre, tag = (etq.split(":") + ["latest"])[:2]
    try:
        r = requests.get(f"{REG}/{nombre}/manifests/{tag}", timeout=30,
                         headers={"Accept": "application/vnd.docker.distribution.manifest.v2+json"})
        if r.status_code != 200:
            return {"error_registro": r.status_code}
        import hashlib
        dig = hashlib.sha256(r.content).hexdigest()
        man = r.json()
        lic = [l for l in man.get("layers", []) if l["mediaType"].endswith("license")]
        out = {"digest_registro_hoy": dig, "bytes_capas": sum(l.get("size", 0) for l in man.get("layers", []))}
        if lic:
            b = requests.get(f"{REG}/{nombre}/blobs/{lic[0]['digest']}", timeout=30)
            out["licencia_primera_linea"] = primera_linea(b.text) if b.status_code == 200 else None
            out["fuente_licencia"] = "registro de Ollama (blob de licencia del manifiesto)"
        return out
    except Exception as e:  # sin red: se deja constancia
        return {"error_registro": str(e)[:120]}


def vram():
    v = {}
    fuentes = [("corrida3-S10-memoria_modelos.json", "S10"), ("corrida4-S12-memoria_modelos.json", "S12"),
               ("corrida4-S12-memoria_fp16.json", "S12"), ("S16_final/test_final/memoria_modelos.json", "S16 test"),
               ("S16_final/test_final/memoria_q38_27b_techo.json", "S16 test")]
    for f, fase in fuentes:
        p = os.path.join(RES, f)
        if os.path.exists(p):
            for k, x in lj(p).items():
                if isinstance(x, dict) and "vram_gb" in x:
                    v.setdefault(k, {"vram_gb": x["vram_gb"], "pct_gpu": x.get("pct_gpu"), "contexto": x.get("contexto"),
                                     "fuente": f"resultados/{f}"})
    p = os.path.expanduser("~/paquete_S10/S14_optima/corrida5-optima-memoria_modelos.json")
    for k, x in lj(p).items():
        v.setdefault(k, {"vram_gb": x["vram_gb"], "pct_gpu": x["pct_gpu"], "contexto": x["contexto"],
                         "fuente": "S14_optima/corrida5-optima-memoria_modelos.json"})
    cap = lj(os.path.join(RES, "capacidad_S14", "capacidad.json"))
    for m in cap["modelos"]:
        if m.get("vram_gb") is not None:
            v.setdefault(m["modelo"], {"vram_gb": m["vram_gb"], "pct_gpu": m.get("pct_gpu"), "contexto": 8192,
                                       "fuente": "resultados/capacidad_S14/capacidad.json"})
    for est in glob.glob(os.path.join(RES, "S16_final", "barrido", "*", "dev-r1", "estado_servidor.txt")):
        t = io.open(est, encoding="utf-8").read()
        for m in re.finditer(r"^(\S+:\S+)\s+([0-9a-f]{12})\s+([\d.]+) GB\s+(\d+)% GPU\s+(\d+)", t, re.M):
            v.setdefault(m.group(1), {"vram_gb": float(m.group(3)), "pct_gpu": int(m.group(4)), "contexto": int(m.group(5)),
                                      "fuente": os.path.relpath(est, RES) + " (ollama ps, SIZE)"})
    return v


MODELOS = [
    # (etiqueta, fases, papel)
    ("qwen2.5:3b", "S8 a S10", "SLM del benchmark v1"),
    ("phi3.5:latest", "S8 a S10", "SLM del benchmark v1 (Q4_0 por defecto de Ollama)"),
    ("llama3.2:3b", "S8 a S10", "SLM del benchmark v1"),
    ("qwen2.5:3b-instruct-q8_0", "S12", "variante de cuantización"),
    ("qwen2.5:3b-instruct-fp16", "S12", "variante de cuantización (FP16)"),
    ("llama3.2:3b-instruct-q8_0", "S12", "variante de cuantización"),
    ("phi3.5:3.8b-mini-instruct-q4_K_M", "S12", "variante de cuantización"),
    ("phi3.5:3.8b-mini-instruct-q8_0", "S12", "variante de cuantización"),
    ("qwen2.5:7b-instruct-q4_K_M", "S12 a S17", "modelo del S14 (línea base óptima y pila_v2); traductor de L1"),
    ("llama3.1:8b-instruct-q4_K_M", "S12", "SLM de 8B"),
    ("mistral:7b-instruct-v0.3-q4_K_M", "S12", "SLM de 7B"),
    ("qwen2.5:14b-instruct-q4_K_M", "S14 capacidad", "techo local (curva de tamaño)"),
    ("gpt-oss:20b", "S14 capacidad", "techo local (curva de tamaño)"),
    ("mistral-small:24b", "S14 capacidad", "techo local; maestro candidato del ajuste fino"),
    ("qwen2.5:32b-instruct-q4_K_M", "S14 capacidad", "no cabe al 100% en la GPU"),
    ("qwen3.5:4b-q4_K_M", "S16 y S17", "alternativa del catálogo S6"),
    ("granite4.2:8b-q4_K_M", "S16 y S17", "recomendada (clase 8B con salvedad de 8.79B)"),
    ("qwen3.5:9b-q4_K_M", "S16 barrido", "justo fuera del catálogo (9B)"),
    ("qwen3.8:27b-q4_K_M", "S16", "techo local"),
    ("nomic-embed-text:latest", "S10 a S17", "embeddings locales (índice corregido, nivel sistema)"),
]
OTROS = [
    {"etiqueta": "Qwen/Qwen3-Embedding-0.6B", "tipo": "hugging_face", "papel": "descontaminación (coseno)", "licencia": "apache-2.0 (ficha de Hugging Face)"},
    {"etiqueta": "Qwen/Qwen3-Embedding-4B", "tipo": "hugging_face", "papel": "L1, recuperación densa", "licencia": "apache-2.0 (ficha de Hugging Face)"},
    {"etiqueta": "BAAI/bge-reranker-v2-m3", "tipo": "hugging_face", "papel": "L1, reordenador", "licencia": "apache-2.0 (ficha de Hugging Face)"},
    {"etiqueta": "Skywork/Skywork-Reward-V2-Qwen3-1.7B", "tipo": "hugging_face", "papel": "selector de L7 (Best-of-N)",
     "revision": "e51ea3e08fb81326c3b812a7ff0cb9cee83e59cc", "disco_gb": 3.44,
     "licencia": "apache-2.0 (resultados/modelos_borrados_S14.json)"},
    {"etiqueta": "gpt-5-mini", "tipo": "api_openai", "papel": "referencia (salidas guardadas del S10)", "licencia": "servicio comercial por API"},
    {"etiqueta": "gpt-5", "tipo": "api_openai", "papel": "juez J1 del S12 y evaluador de otra familia del S16 (126 llamadas)", "licencia": "servicio comercial por API"},
    {"etiqueta": "text-embedding-3-small", "tipo": "api_openai", "papel": "índice del S10 (fragmentos guardados)", "licencia": "servicio comercial por API"},
]


def main():
    reg_s12 = lj(os.path.join(RES, "modelos_S12_api_show.json"))
    bor = lj(os.path.join(RES, "modelos_borrados_S14.json"))
    meta = {m["nombre"]: m for m in bor["modelos"]}
    for k, x in reg_s12.items():
        meta.setdefault(k, {}).update({"digest": x["digest"], "tamano_bytes": x["bytes"], "cuantizacion": x["cuantizacion"],
                                       "parametros": x["parametros"]})
    instalados = {m["name"]: m for m in requests.get(f"{OLL}/api/tags", timeout=10).json()["models"]}
    vr = vram()
    salida = []
    for etq, fases, papel in MODELOS:
        e = {"etiqueta": etq, "tipo": "ollama", "fases": fases, "papel": papel, "instalado_hoy": etq in instalados}
        if etq in instalados:
            sh = requests.post(f"{OLL}/api/show", json={"model": etq}, timeout=30).json()
            d = sh.get("details", {})
            e.update({"digest": instalados[etq]["digest"], "parametros": d.get("parameter_size"),
                      "parametros_exactos": sh.get("model_info", {}).get("general.parameter_count"),
                      "cuantizacion": d.get("quantization_level"), "disco_gb": round(instalados[etq]["size"] / 1e9, 2),
                      "licencia_primera_linea": primera_linea(sh.get("license", "")),
                      "fuente_licencia": "/api/show (instalado)", "fuente_metadatos": "/api/show y /api/tags (24 nov 2026)"})
        else:
            m = meta.get(etq, {})
            e.update({"digest": m.get("digest"), "parametros": m.get("parametros"), "cuantizacion": m.get("cuantizacion"),
                      "disco_gb": round(m["tamano_bytes"] / 1e9, 2) if m.get("tamano_bytes") else None,
                      "fuente_metadatos": "resultados/modelos_borrados_S14.json o modelos_S12_api_show.json" if m else None})
            if etq == "qwen3.8:27b-q4_K_M":
                e.update({"digest": "25b843619e94 (corto)", "parametros": "27.3B", "parametros_exactos": 27320697856,
                          "cuantizacion": "Q4_K_M", "disco_gb": 17.0,
                          "fuente_metadatos": "resultados/S16_final/verificacion_27b.txt"})
            if etq == "qwen3.5:9b-q4_K_M":
                e.update({"digest": "56671c2ab938 (corto)", "cuantizacion": "Q4_K_M",
                          "fuente_metadatos": "resultados/S16_final/barrido/qwen3.5-9b-q4_K_M@sin/dev-r1/estado_servidor.txt"})
        r = registro(etq)
        if "licencia_primera_linea" not in e or not e.get("licencia_primera_linea"):
            e["licencia_primera_linea"] = r.get("licencia_primera_linea")
            e["fuente_licencia"] = r.get("fuente_licencia", "sin registro")
        e["digest_registro_hoy"] = r.get("digest_registro_hoy")
        if e.get("digest") and e["digest_registro_hoy"]:
            e["digest_igual_al_registro_hoy"] = e["digest_registro_hoy"].startswith(e["digest"].split(" ")[0])
        if e.get("disco_gb") is None and r.get("bytes_capas"):
            e["disco_gb"] = round(r["bytes_capas"] / 1e9, 2)
            e["fuente_disco"] = "suma de capas del manifiesto del registro"
        if "error_registro" in r:
            e["error_registro"] = r["error_registro"]
        v = vr.get(etq) or vr.get(etq.replace(":latest", ""))
        e["vram_gb_ctx8192"] = v["vram_gb"] if v and v.get("contexto") == 8192 else None
        e["vram_fuente"] = v["fuente"] if v else "sin medición registrada"
        if v and v.get("pct_gpu") is not None:
            e["pct_gpu"] = v["pct_gpu"]
        salida.append(e)
    out = {"generado_con": "arnes/documentos_s17.py", "fecha": "2026-11-24",
           "nota": ("Digest completo cuando hay registro; '(corto)' cuando solo se guardó el ID de 12 caracteres de ollama list. "
                    "Parámetros de Ollama (redondeados); Granite 4.2 8B tiene 8.79B y qwen3.5:4b 4.66B según Hugging Face "
                    "(CONTINUAR_AQUI, 6 nov). VRAM: memoria en GPU según Ollama con OLLAMA_CONTEXT_LENGTH=8192."),
           "modelos_ollama": salida, "otros_modelos": OTROS}
    json.dump(out, io.open(SAL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for e in salida:
        print(e["etiqueta"], e.get("digest", "")[:12] if e.get("digest") else None, e.get("parametros"), e.get("cuantizacion"),
              e.get("disco_gb"), e.get("vram_gb_ctx8192"), (e.get("licencia_primera_linea") or "")[:50],
              e.get("digest_igual_al_registro_hoy"))


if __name__ == "__main__":
    main()
