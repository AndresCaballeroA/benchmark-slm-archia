# Benchmark de Small Language Models para ArchIA

Software del proyecto de grado *Small Language Models para asistencia en arquitectura de software: benchmark y framework
de selección de modelo para ArchIA* (Universidad de los Andes, Departamento de Ingeniería de Sistemas y Computación,
2026-2). Autor: Andrés Camilo Caballero Ayala. Asesor: Darío Ernesto Correal Torres. Coasesores: Bancolombia,
Estrategia e Innovación de TI, Línea 01.

El repositorio contiene el arnés que mide modelos de lenguaje locales (servidos con Ollama) frente a las exigencias
reales de ArchIA, los conjuntos de evaluación, las configuraciones congeladas, los parches a una copia aislada de
ArchIA para el nivel sistema y todos los resultados con los que se escribió la tesis. La guía de instalación paso a
paso está en [INSTALACION.md](INSTALACION.md).

## Resultado central

Test congelado de 21 casos (T1 a T4), calidad de 0 a 5 como mediana de tres evaluadores de IA ciegos por eje:

| Configuración | Calidad |
|---|---|
| Línea base local (Qwen2.5 7B, configuración óptima del S12) | 2.14 |
| Final del S14 (Qwen2.5 7B con recuperación L1 y contexto L2) | 3.17 |
| Qwen3.5 4B (alternativa) | 3.44 |
| **Granite 4.2 8B (recomendada)** | **3.71** |
| Qwen3.8 27B (techo local) | 4.02 |
| gpt-5-mini por API (referencia) | 4.05 |

En 32 casos nuevos y sellados (holdout del S17) la recomendada obtiene 3.54, con el mismo orden de modelos. Detalle,
intervalos de confianza y nivel sistema en `resultados/S16_final/RESULTADOS_S16.md` y
`resultados/S17_estudios/RESULTADOS_S17.md`.

## Estructura

| Carpeta | Contenido |
|---|---|
| `arnes/` | Código en Python: cliente del servidor de modelos, runner, palancas (`correr_s14.py`), recuperación L1 (`rag_s14.py`, `servicio_rag_s14.py`), hojas ciegas, análisis e informes por etapa (`informe_s14.py`, `informe_s16.py`, `informe_s17.py`), proxy de medición del nivel sistema (`proxy_archia.py`) y `extraer_corpus.py`. `arnes/README.md` documenta el diseño original del arnés (S8). |
| `conjunto_evaluacion/` | Casos (`casos.jsonl`; el test congelado es `casos_sin_T5.jsonl`, 21 casos), rúbrica de calidad (`rubrica.md`) y verificación de los casos. |
| `resultados/S14_mejora/` | Dev de 40 casos (`dev/dev.jsonl`), palancas L1 a L7, recuperación (`recuperacion/config_l1.json`) y test del S14. |
| `resultados/S14_optima/` | Repeticiones de la línea base (configuración óptima del S12). |
| `resultados/S16_final/` | Barrido de modelos recientes, finalistas, test final, control con gpt-5, nivel sistema, decisiones prerregistradas e informe. |
| `resultados/S17_estudios/` | Holdout fresco, encogimiento dev frente a test, paráfrasis, fugas, palancas de T1, perturbaciones de los evaluadores, fusión de mensajes en ArchIA y concurrencia. |
| `archia/` | Parches a la copia aislada de ArchIA, en orden de aplicación: `parches_archia_optima.diff` (S12), `parches_archia_s14.diff`, `parche_archia_s16.diff`, `parche_archia_s17_fusion.diff`. |
| `lanzadores/` | Scripts de shell con los que se lanzaron las corridas en la máquina del proyecto (S14, S16 y S17). |
| `requirements/` | Dependencias congeladas de los tres entornos de Python. |
| `docs/` | Entorno de ejecución medido (`entorno.md`) y bitácoras de trabajo. |

## Qué no incluye

- **El corpus.** Son seis libros de arquitectura de software con derechos de autor (los PDF que indexa ArchIA). Se
  reconstruye con `arnes/extraer_corpus.py` desde la carpeta `back/docs` de ArchIA. Por la misma razón, en los
  archivos de resultados los prompts con fragmentos del corpus y las respuestas que reproducen pasajes extensos se
  reemplazaron por una marca `[omitido en la copia pública: ...]`; las cifras no cambian.
- **Pesos de modelos y claves.** Los modelos se descargan con Ollama o Hugging Face (ver la guía). Ninguna corrida
  local necesita clave de API; solo la referencia gpt-5-mini y el control con gpt-5 usaron la API de OpenAI.

## Sobre los evaluadores

La calidad la calificaron evaluadores de IA (instancias de Claude) sobre hojas ciegas: sin nombre del modelo, en orden
aleatorio y con la llave en un archivo aparte; tres por ítem y mediana por eje. Las instrucciones están en
`resultados/S16_final/instruccion_evaluador_s16.md` y `resultados/S17_estudios/instruccion_evaluador_s17.md`, y la
rúbrica en `conjunto_evaluacion/rubrica.md`. El control con un evaluador de otra familia (gpt-5) está en
`arnes/evaluador_gpt_s16.py` y `resultados/S16_final/test_final/calif_gpt/`.
