# -*- coding: utf-8 -*-
"""Backends de inferencia.

OpenAICompatible habla con cualquier servidor que implemente /v1/chat/completions
(Ollama, vLLM, llama.cpp server o la propia API de OpenAI). Se usa streaming para medir
el tiempo al primer token. Es la misma ruta de cliente que usaria el modelo de referencia,
de modo que la unica variable entre corridas es el modelo.

MockBackend no llama a ningun modelo: devuelve salidas deterministas, incluidos fallos
provocados, para probar el arnes completo sin GPU ni red.
"""
import json
import random
import time

import requests

from esquemas import para_response_format


class Respuesta:
    def __init__(self, texto="", ttft_ms=None, total_ms=None, tokens_entrada=None, tokens_salida=None,
                 tokens_estimados=False, error=None):
        self.texto = texto
        self.ttft_ms = ttft_ms
        self.total_ms = total_ms
        self.tokens_entrada = tokens_entrada
        self.tokens_salida = tokens_salida
        self.tokens_estimados = tokens_estimados
        self.error = error


def _estimar_tokens(texto):
    # Aproximacion de 4 caracteres por token; solo se usa si el servidor no reporta uso.
    return max(1, round(len(texto or "") / 4))


class OpenAICompatible:
    def __init__(self, base_url, modelo, api_key="no-requerida", timeout_s=180, temperatura=0.0,
                 semilla=42, max_tokens=1024, reasoning_effort=None):
        self.base_url = base_url.rstrip("/")
        if "localhost" in self.base_url:
            # En Windows, "localhost" intenta primero IPv6 y cae a IPv4 tras ~2 s: ese retraso
            # contaminaria cada medicion de tiempo al primer token. Se usa la IP directamente.
            self.base_url = self.base_url.replace("localhost", "127.0.0.1")
        self.sesion = requests.Session()  # reutiliza la conexion, como el cliente real de LangChain
        self.modelo = modelo
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.temperatura = temperatura
        self.semilla = semilla
        self.max_tokens = max_tokens
        # S12: esfuerzo de razonamiento (solo modelos de razonamiento de OpenAI); None = no se envia
        self.reasoning_effort = reasoning_effort
        # Ajustes aprendidos del servidor. La API de OpenAI rechaza con HTTP 400 algunos parametros
        # en modelos recientes (max_tokens en vez de max_completion_tokens, temperatura distinta de 1
        # en modelos de razonamiento, esquemas no estrictos con strict=true). Ollama los acepta todos.
        # Cada ajuste se aplica una vez, queda registrado en self.ajustes y se reporta en el CSV.
        self.ajustes = []

    def _cuerpo(self, mensajes, esquema, nombre_esquema):
        cuerpo = {"model": self.modelo, "messages": mensajes, "stream": True,
                  "stream_options": {"include_usage": True}}
        if "sin_temperatura" not in self.ajustes:
            cuerpo["temperature"] = self.temperatura
        if "sin_semilla" not in self.ajustes:
            cuerpo["seed"] = self.semilla
        clave = "max_completion_tokens" if "max_completion_tokens" in self.ajustes else "max_tokens"
        cuerpo[clave] = self.max_tokens
        if self.reasoning_effort and "sin_reasoning_effort" not in self.ajustes:
            cuerpo["reasoning_effort"] = self.reasoning_effort
        if esquema is not None:
            rf = para_response_format(esquema, nombre_esquema)
            if "esquema_no_estricto" in self.ajustes:
                rf["json_schema"]["strict"] = False
            cuerpo["response_format"] = rf
        return cuerpo

    def _aprender(self, texto_error):
        """Interpreta un HTTP 400 y decide un ajuste. Devuelve True si hay algo nuevo que probar."""
        t = (texto_error or "").lower()
        nuevo = None
        if "reasoning_effort" in t and "sin_reasoning_effort" not in self.ajustes:
            nuevo = "sin_reasoning_effort"
        elif "max_tokens" in t and "max_completion_tokens" not in self.ajustes:
            nuevo = "max_completion_tokens"
        elif "temperature" in t and "sin_temperatura" not in self.ajustes:
            nuevo = "sin_temperatura"
        elif "seed" in t and "sin_semilla" not in self.ajustes:
            nuevo = "sin_semilla"
        elif ("schema" in t or "response_format" in t or "strict" in t) and "esquema_no_estricto" not in self.ajustes:
            nuevo = "esquema_no_estricto"
        if nuevo:
            self.ajustes.append(nuevo)
            return True
        return False

    def completar(self, mensajes, esquema=None, nombre_esquema="respuesta"):
        for _ in range(5):
            r = self._completar_una(mensajes, esquema, nombre_esquema)
            if r.error and r.error.startswith("http_400") and self._aprender(r.error):
                continue
            return r
        return r

    def _completar_una(self, mensajes, esquema, nombre_esquema):
        cuerpo = self._cuerpo(mensajes, esquema, nombre_esquema)

        cab = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        t0 = time.perf_counter()
        ttft = None
        partes = []
        uso = None
        try:
            with self.sesion.post(f"{self.base_url}/chat/completions", json=cuerpo, headers=cab,
                               stream=True, timeout=self.timeout_s) as r:
                if r.status_code != 200:
                    return Respuesta(error=f"http_{r.status_code}: {r.text[:400]}",
                                     total_ms=(time.perf_counter() - t0) * 1000)
                # El servidor no declara charset en el streaming y requests asumiria Latin-1,
                # lo que corrompe el texto en espanol. La API compatible con OpenAI es siempre UTF-8.
                r.encoding = "utf-8"
                for linea in r.iter_lines(decode_unicode=True):
                    if not linea or not linea.startswith("data:"):
                        continue
                    dato = linea[5:].strip()
                    if dato == "[DONE]":
                        break
                    try:
                        ev = json.loads(dato)
                    except json.JSONDecodeError:
                        continue
                    if ev.get("usage"):
                        uso = ev["usage"]
                    for ch in ev.get("choices") or []:
                        delta = (ch.get("delta") or {}).get("content")
                        if delta:
                            if ttft is None:
                                ttft = (time.perf_counter() - t0) * 1000
                            partes.append(delta)
        except requests.Timeout:
            return Respuesta(error="timeout", total_ms=(time.perf_counter() - t0) * 1000)
        except requests.RequestException as e:
            return Respuesta(error=f"conexion: {e}", total_ms=(time.perf_counter() - t0) * 1000)

        texto = "".join(partes)
        total = (time.perf_counter() - t0) * 1000
        if uso:
            r = Respuesta(texto, ttft, total, uso.get("prompt_tokens"), uso.get("completion_tokens"))
            # S12: tokens de entrada en cache y de razonamiento, para el costo real del juez
            r.tokens_cache = (uso.get("prompt_tokens_details") or {}).get("cached_tokens")
            r.tokens_razonamiento = (uso.get("completion_tokens_details") or {}).get("reasoning_tokens")
            return r
        entrada = sum(_estimar_tokens(m.get("content", "")) for m in mensajes)
        return Respuesta(texto, ttft, total, entrada, _estimar_tokens(texto), tokens_estimados=True)


class MockBackend:
    """Backend simulado para validar el arnes sin modelos.

    Con tasa_fallo > 0 provoca, de forma reproducible, los fallos que el arnes debe detectar:
    JSON envuelto en texto, JSON invalido y campo requerido faltante.
    """

    def __init__(self, modelo="mock", tasa_fallo=0.25, semilla=7):
        self.modelo = modelo
        self.tasa_fallo = tasa_fallo
        self.rng = random.Random(semilla)

    def _valido(self, nombre_esquema):
        if nombre_esquema == "investigatorSchema":
            return {"definition": "d", "useCases": "u", "examples": "e"}
        if nombre_esquema == "evaluatorSchema":
            return {"positiveAspects": "p", "negativeAspects": "n", "suggestions": "s"}
        if nombre_esquema == "ClassifyOut":
            return {"language": "en", "intent": "architecture", "use_rag": True}
        if nombre_esquema == "TACTICS_ARRAY_SCHEMA":
            return [{"name": f"t{i}", "rationale": "r", "categories": ["c"], "success_probability": 0.7, "rank": i}
                    for i in (1, 2, 3)]
        return None

    def completar(self, mensajes, esquema=None, nombre_esquema=None):
        time.sleep(0.01)
        nombre = nombre_esquema
        ttft, total = 40 + self.rng.random() * 30, 200 + self.rng.random() * 300
        if nombre is None:  # tareas de texto o diagrama
            ultimo = mensajes[-1]["content"].lower()
            texto = "classDiagram\n  class Creator\n  class Product" if "diagram" in ultimo else "Respuesta [1]."
            return Respuesta(texto, ttft, total, 120, 40)
        dato = self._valido(nombre)
        dado = self.rng.random()
        if dado < self.tasa_fallo / 3:
            texto = "Here is the JSON you asked for:\n```json\n" + json.dumps(dato) + "\n```"
        elif dado < 2 * self.tasa_fallo / 3:
            texto = json.dumps(dato)[:-3]
        elif dado < self.tasa_fallo:
            if isinstance(dato, dict):
                dato = dict(list(dato.items())[:-1])
            else:
                dato = dato[:2]
            texto = json.dumps(dato)
        else:
            texto = json.dumps(dato)
        return Respuesta(texto, ttft, total, 150, 60)
