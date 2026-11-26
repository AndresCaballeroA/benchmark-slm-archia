# Arnés de medición del benchmark de SLM sobre ArchIA

Mide modelos de lenguaje pequeños ejecutados localmente frente a las exigencias reales de ArchIA:
los mismos esquemas de salida estructurada y los mismos prompts que usa `back/src/graph.py`.

Solo depende de la biblioteca estándar de Python, `requests` y `pandas`. No requiere LangChain.

## Archivos

| Archivo | Qué hace |
|---|---|
| `esquemas.py` | Los 5 esquemas de ArchIA copiados textualmente de `graph.py` y un validador sin dependencias |
| `prompts.py` | Prompts por tarea. Los que en ArchIA son constantes (`MERMAID_SYSTEM`, prefijos del evaluador) se extraen de `graph.py` con `ast`; el del clasificador es copia textual |
| `backends.py` | Cliente para cualquier servidor compatible con la API de OpenAI, con streaming para medir tiempo al primer token; y `MockBackend` para probar sin modelos |
| `runner.py` | Corre el conjunto contra una configuración y escribe un CSV, una fila por llamada |
| `orquestador.py` | Corre la matriz de configuraciones, una a la vez, descargando cada modelo de la GPU antes del siguiente |
| `resumen.py` | Agrega una corrida: validez de formato, proyección p³ y p⁷, clasificador, latencia, memoria, fallos |
| `juez.py` | Juez automático con la rúbrica. Implementado, se activa en S9 con un modelo de referencia por API |
| `experimento_recorte.py` | Experimento: mismas paginas correctas con el recorte de ArchIA frente a paginas completas |
| `experimento_presupuesto.py` | Puntos intermedios de la curva de contexto: 2 fragmentos de 1000 y de 2000 caracteres |
| `config_mejoras.json` | Corrida 2: modo descrito con reintento que devuelve el error, y guiado con salida de 2048 tokens |
| `correr_mejoras.ps1` | Corre en orden el experimento de presupuesto, la corrida 2 y su resumen |
| `medir_memoria.py` | Memoria exacta de cada modelo en GPU segun Ollama, y su arranque en frio |
| `conteo_corpus.py` | Conteo aproximado de fragmentos del indice hoy frente a la version corregida, sin embeddings |
| `config.json` | Matriz de la corrida: modelos, modos de formato, contexto, reintentos |

## Qué mide por cada caso

1. **Prueba del clasificador.** La pregunta pasa por el prompt textual de `classifier_node` y se valida contra `ClassifyOut`. Es el primer nodo del grafo y en ArchIA no tiene manejo de errores (`graph.py:2534`): si el modelo falla aquí, se cae la petición completa. Además de la validez, se mide si acierta el idioma, la intención y `use_rag`.
2. **Prueba de la tarea**, con las llamadas que ArchIA haría:
   - T1 conceptos: `investigatorSchema`
   - T2 consulta sobre el corpus: síntesis con 2 fragmentos de 400 caracteres, el mismo recorte que `local_RAG`
   - T3 tácticas: `TACTICS_ARRAY_SCHEMA`, exactamente tres tácticas
   - T4 evaluación: las tres tools del evaluador, cada una con `evaluatorSchema`
   - T5 diagramas: Mermaid con el `MERMAID_SYSTEM` de ArchIA, con validación sintáctica ligera

## Tres modos de formato

- **`libre`**: el JSON Schema viaja pegado en el prompt. Mide la capacidad del modelo de seguirlo.
- **`descrito`**: los campos se describen en prosa, como hace el prompt del clasificador de ArchIA (`graph.py:2524`). Con `--retro`, el reintento le devuelve al modelo su salida y el error de validación. Nació del diagnóstico de la corrida 1: 24 de los 33 fallos libres eran el modelo devolviendo el esquema en lugar de llenarlo, mientras el clasificador, con sus campos en prosa, fue válido siempre.
- **`json_schema`**: se envía `response_format` con el esquema, es decir decodificación guiada por el servidor. Mide lo que garantiza la pila de servicio.

La diferencia entre los modos es un resultado en sí mismo: dice cuánto del problema de formato resuelve el prompt, cuánto la infraestructura y cuánto depende del modelo. Los tres validan contra el mismo esquema.

## Uso

```bash
# 1. Servidor: Ollama con ventana de contexto explicita
$env:OLLAMA_CONTEXT_LENGTH = "8192"; ollama serve

# 2. Prueba sin modelos
python runner.py --casos ../conjunto_evaluacion/casos.jsonl --backend mock --modelo mock --salida ../resultados/prueba/mock.csv

# 3. Corrida completa
python orquestador.py --config config.json --id-corrida corrida1
python orquestador.py --config config_mejoras.json --id-corrida corrida2

# 4. Resumen
python resumen.py --dir ../resultados/corrida1

# 5. Experimentos de contexto (recuperacion oraculo en T2)
python experimento_recorte.py --modelos qwen2.5:3b phi3.5 llama3.2:3b
python experimento_presupuesto.py --modelos qwen2.5:3b phi3.5 llama3.2:3b
```

Resultados en `resultados/`: `corrida1-20260924` (libre y guiado, 1024 tokens), `corrida2-20260925` (descrito y guiado, 2048 tokens), `experimento_recorte` y `experimento_presupuesto` (cada uno con su `clasificacion_manual.csv`), y `corrida1-20260924/arquitectura_modelos.json` con la caché de contexto teórica de cada modelo.

## Decisiones de medición

- **Usar `127.0.0.1`, nunca `localhost`.** En Windows, `localhost` intenta primero IPv6 y cae a IPv4 tras unos 2 segundos. En la primera prueba eso sumó 2044 ms a cada petición y habría inflado todas las cifras de latencia; con la IP directa la conexión tarda 1 ms. El backend lo corrige solo.
- **Calentamiento antes de medir.** El primer caso de cada modelo no carga el tiempo de subir el modelo a la GPU. Ese tiempo se registra aparte en `calentamiento_ms`.
- **Contexto explícito de 8192 tokens.** Evita el truncamiento silencioso que produce el valor por defecto.
- **Temperatura 0 y semilla fija.**
- **Un modelo a la vez.** Correr modelos en paralelo en la misma GPU contaminaría la latencia y la memoria.
- **La latencia se mide aquí, en hardware local controlado.** Las GPU del clúster del Departamento son compartidas y no sirven para medir tiempos reproducibles.
- **Recuperación oráculo en T2.** El contexto se arma con las páginas que el caso cita, con el recorte de ArchIA. La recuperación real del índice de ArchIA se mide a nivel sistema en S9 y S10.

## Pendientes para S9

- Fijar la misma variante de cuantización para todos los modelos. En la primera corrida se usó la que Ollama descarga por defecto: Q4_K_M para Qwen y Llama, Q4_0 para Phi.
- Guardar la salida completa de cada llamada en un archivo aparte; hoy el CSV conserva 300 caracteres, suficiente para diagnóstico pero no para que el juez califique.
- Activar `juez.py` con un modelo de referencia por API y validarlo contra calificación experta.
- Nivel sistema: correr el grafo completo de ArchIA con `ROS_LG_LLM_PROVIDER=openai` y `OPENAI_BASE_URL` apuntando al servidor local, conmutando el modelo con `ROS_LG_LLM_MODEL` (nunca `OLLAMA_MODEL`, que también lee `diagram_nl.py`).
