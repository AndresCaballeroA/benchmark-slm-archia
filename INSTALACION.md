# Guía de instalación y dependencias

Esta guía monta el entorno con el que se midieron los resultados de la tesis y explica cómo volver a correrlos. Las
versiones son las registradas en la máquina del proyecto el 24 de noviembre de 2026 (`docs/entorno.md`).

## 1. Requisitos

| Componente | Usado en el proyecto | Mínimo práctico |
|---|---|---|
| GPU | vGPU NVIDIA L40-24C de 24 GB (driver 550.144.03, CUDA 12.4), clúster de GPU del Departamento | 24 GB de VRAM para el sistema completo con Granite 4.2 8B; 8 GB bastan para correr solo el arnés con Granite |
| CPU y RAM | 8 vCPU x86_64, 24 GB de RAM | igual |
| Disco | 50 GB de cuota | unos 25 GB para los modelos principales y los entornos |
| Sistema operativo | Ubuntu 22.04.3 LTS | Linux con driver NVIDIA reciente |
| Servidor de modelos | Ollama 0.40.2 | la misma versión, para reproducir las cifras |
| Python | 3.10.12 (arnés) y 3.12.15 (recuperación y ArchIA) | las mismas versiones menores |

No se necesita ninguna clave de API para las corridas locales.

## 2. Ollama y modelos

Instala Ollama 0.40.2 (en el proyecto quedó en espacio de usuario, en `~/ollama/bin/ollama`, sin sudo) y arráncalo
con estas variables:

```bash
export OLLAMA_HOST=127.0.0.1:11434      # usar 127.0.0.1, no localhost (evita la espera por IPv6)
export OLLAMA_CONTEXT_LENGTH=8192       # ventana explícita: evita el truncamiento silencioso
export OLLAMA_MAX_LOADED_MODELS=1       # un modelo a la vez para no contaminar latencia y memoria
export OLLAMA_NUM_PARALLEL=1            # 4 solo en el estudio de concurrencia del S17
ollama serve
```

Descarga los modelos y confirma los digests (los 12 primeros caracteres que muestra `ollama list`):

| Modelo | Papel | Digest |
|---|---|---|
| `granite4.2:8b-q4_K_M` | recomendado | `f586c02fdecd` |
| `qwen3.5:4b-q4_K_M` | alternativa | `d8b0f5e9760c` |
| `qwen3.8:27b-q4_K_M` | techo local (17 GB de VRAM) | `25b843619e94` |
| `qwen2.5:7b-instruct-q4_K_M` | línea base, final del S14 y traductor de consultas de L1 | `845dbda0ea48` |
| `nomic-embed-text` | embeddings locales del nivel sistema | `0a109f422b47` |

```bash
ollama pull granite4.2:8b-q4_K_M
ollama pull qwen2.5:7b-instruct-q4_K_M
ollama pull nomic-embed-text
```

La lista completa de los modelos medidos desde el S8, con digests, licencias y memoria, está en
`resultados/S17_estudios/documentos/modelos.json`.

## 3. Entornos de Python

Son tres entornos separados, porque la recuperación y ArchIA traen dependencias pesadas que el arnés no necesita.

```bash
# arnés, hojas ciegas y análisis
python3.10 -m venv ~/venv_slm && ~/venv_slm/bin/pip install -r requirements/arnes.txt

# recuperación L1 (embeddings, BM25, reordenador) y descontaminación; torch con ruedas CUDA 12.6
python3.12 -m venv ~/rag312 && ~/rag312/bin/pip install -r requirements/recuperacion.txt \
    --extra-index-url https://download.pytorch.org/whl/cu126

# nivel sistema: la copia aislada de ArchIA
python3.12 -m venv ~/venv_archia && ~/venv_archia/bin/pip install -r requirements/archia.txt
```

Los modelos de Hugging Face de la recuperación se descargan solos la primera vez (`HF_HOME=~/hf`):
`Qwen/Qwen3-Embedding-4B` (recuperación densa), `BAAI/bge-reranker-v2-m3` (reordenador) y `Qwen/Qwen3-Embedding-0.6B`
(descontaminación).

## 4. Corpus

El corpus son los seis PDF que indexa ArchIA, en la carpeta `back/docs` de su repositorio. Se extrae una página por
archivo, sin publicarlo:

```bash
~/rag312/bin/pip install pypdf
cd arnes && ~/rag312/bin/python extraer_corpus.py --docs <ruta a ArchIA>/back/docs
```

Queda en `corpus/<LIBRO>/pNNNN.txt` (SAIP, EVAL, SSA18, SSA20, SSA21 y SSA25), que es lo que citan los casos.

## 5. Prueba sin modelos

```bash
cd arnes
~/venv_slm/bin/python runner.py --casos ../conjunto_evaluacion/casos.jsonl --backend mock --modelo mock \
    --salida ../resultados/prueba/mock.csv
```

## 6. Volver a generar las cifras de la tesis

No hace falta GPU: los informes se recalculan desde los archivos de resultados.

```bash
cd arnes
~/venv_slm/bin/python informe_s16.py     # resultados/S16_final/RESULTADOS_S16.md y analisis_s16.json
~/venv_slm/bin/python por_tarea_s16.py   # calidad, validez y latencia por tarea del test del S16
~/venv_slm/bin/python informe_s17.py     # resultados/S17_estudios/RESULTADOS_S17.md y analisis_s17.json
```

## 7. Correr la configuración recomendada sobre el test

1. Traducir las consultas y armar los contextos de L1 (recuperación local, sin API):

   ```bash
   cd arnes
   export HF_HOME=~/hf
   ~/rag312/bin/python rag_s14.py traducir --casos ../conjunto_evaluacion/casos_sin_T5.jsonl
   ~/rag312/bin/python rag_s14.py contextos --casos ../conjunto_evaluacion/casos_sin_T5.jsonl \
       --config ../resultados/S14_mejora/recuperacion/config_l1.json --salida ../resultados/mi_test/contextos_L1_test.json
   ```

2. Copiar `resultados/S16_final/test_final/cfg_granite_rec.json`, cambiar su campo `contextos` por la ruta del paso
   anterior y correr:

   ```bash
   ~/venv_slm/bin/python correr_s14.py --config ../resultados/mi_test/cfg_granite_rec.json \
       --casos ../conjunto_evaluacion/casos_sin_T5.jsonl --salida-dir ../resultados/mi_test/granite_rec-r1
   ```

3. La salida trae, por llamada, validez del formato, reintentos y latencia (CSV) y las respuestas
   (`*.respuestas.jsonl`). La calidad se califica sobre una hoja ciega (`hoja_ciega_modelo.py`) con la instrucción y
   la rúbrica de la sección "Sobre los evaluadores" del README; el lanzador `lanzadores/S16/analisis_test_s16.sh`
   muestra el orden exacto que se siguió.

## 8. Nivel sistema: ArchIA completo con un modelo local

1. Copiar ArchIA a una carpeta aislada (nunca la instancia en producción) y aplicar los cuatro parches en orden con
   el script incluido (probado sobre la copia de ArchIA usada en el proyecto: los cuatro aplican sin conflictos):

   ```bash
   bash archia/aplicar_parches.sh <copia de ArchIA, la carpeta que contiene back/>
   ```

   | Orden | Parche | Archivos de ArchIA que cambia |
   |---|---|---|
   | 1 | `parches_archia_optima.diff` (S12) | `back/build_vectorstore.py` (indexa los 6 PDF con títulos correctos), `back/src/graph.py`, `back/src/services/llm_factory.py` |
   | 2 | `parches_archia_s14.diff` | `back/src/graph.py`, `back/src/rag_agent.py`, `back/src/services/llm_factory.py` |
   | 3 | `parche_archia_s16.diff` | `back/src/services/llm_factory.py` |
   | 4 | `parche_archia_s17_fusion.diff` | `back/src/graph.py` |

   Los parches agregan, entre otras cosas, el modelo por variable de entorno (`ROS_LG_LLM_MODEL`), los prompts y la
   recuperación del S14 por servicio, el envío de parámetros extra al servidor (`S16_EXTRA_BODY`) y la fusión de
   mensajes consecutivos del asistente en el evaluador (`S17_FUSIONAR_ASISTENTE=1`), que eliminó los errores de T4.

2. Arrancar, en este orden: Ollama; el servicio de recuperación (`servicio_rag_s14.py`, puerto 18090); el proxy de
   medición (`proxy_archia.py`, puerto 18084, con `--embeddings-local nomic-embed-text` para no llamar a ninguna API);
   y ArchIA con `uvicorn src.main:app` y las variables de `lanzadores/S14/archia_env_s14.sh` más
   `ROS_LG_LLM_MODEL=granite4.2:8b-q4_K_M`, `S16_EXTRA_BODY='{"reasoning_effort": "none"}'` y
   `S17_FUSIONAR_ASISTENTE=1`. `OPENAI_API_KEY` va con un valor ficticio (`sin-clave`).

3. Correr las consultas con `sistema_archia.py`. El lanzador completo, con los tiempos de espera y la limpieza de
   procesos, es `lanzadores/S17/sistema_s17.sh`.

## 9. Problemas conocidos

- **`localhost` en Windows** suma unos 2 s por petición (intenta IPv6 primero); usar `127.0.0.1`.
- **CUDA de la rueda mayor que la del driver** (12.6 frente a 12.4): funciona por la compatibilidad menor de CUDA 12.
- **GPU compartida.** En el clúster las GPU son compartidas: las latencias son comparables dentro de una corrida, no
  entre máquinas.
- **`pkill -f` con un patrón que aparece en el propio comando** mata el shell que lo lanza; los lanzadores filtran
  con `ps` y `grep "[x]..."`.
