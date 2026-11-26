# Resultados del S16: cierre del benchmark y configuración recomendada

Fecha: 23 de noviembre de 2026 (hora de Colombia). Servidor: Ollama 0.40.2 en una NVIDIA L40 de 24 GB, contexto 8192 fijado en el servidor, un modelo a la vez, temperatura 0. Llamadas a APIs de pago: 126 (evaluador gpt-5 autorizado por el autor, USD 1.19; todo lo demás local).

## 0. Resumen

- Configuración recomendada: **Granite 4.2 8B** (granite4.2:8b-q4_K_M, Apache-2.0) con la combinación del S16 (L1 + L2 en T1 y T2 + L2c en T1 + L3 en T4 + L9 + L10, modo descrito, sin razonamiento). Tamaño exacto: 8.79 mil millones de parámetros, 0.79 por encima del límite de 8B del catálogo S6: se presenta como clase 8B con esa salvedad.
- En el test congelado (21 casos, 3 evaluadores ciegos, mediana por eje) la recomendada obtiene 3.71 (corrección 3.86, viabilidad 3.67, alineación 3.62): cumple el umbral de calidad del S6. Frente a la línea base: +1.57 (IC95 1.16 a 1.97; n=21); frente a la final del S14: +0.54 (IC95 0.22 a 0.86; n=21); frente a gpt-5-mini: -0.33 (IC95 -0.54 a -0.11; n=21).
- Cierra el 82% de la brecha entre la línea base (2.14) y gpt-5-mini (4.05); la final del S14 quedaba en 3.17.
- Alternativa dentro del catálogo estricto (qwen3.5 4B, 4.66B): 3.44, no cumple el umbral de calidad; recomendada menos alternativa +0.27 (IC95 -0.08 a 0.64; n=21).
- Techo local (qwen3.8 27B, fuera del catálogo): 4.02; recomendada menos techo -0.30 (IC95 -0.52 a -0.06; n=21).
- Control con un evaluador de otra familia (gpt-5, una vez, autorizado por el autor): kappa frente a la mediana de los evaluadores Claude corrección 0.88, viabilidad 0.87, alineación 0.91; mismo orden de las seis configuraciones (Spearman 1.00); la recomendada queda en 3.83 y cumple el umbral (sección 5b).

| Criterio del S6 | Umbral | Recomendada (Granite 4.2 8B) | Cumple |
|---|---|---|---|
| Calidad media | 3.5 o más | 3.71 | sí |
| Ningún eje bajo 3.0 | 3.0 | corrección 3.86, viabilidad 3.67, alineación 3.62 | sí |
| Validez al primer intento | 98.5% o más | 100.0% (138 de 138, 3 repeticiones) | sí |
| Tasa de fallos (arnés, 3 repeticiones) | 10% o menos | 0.0% (0 de 156) | sí |
| Latencia p95 de punta a punta (ArchIA) | hasta 113.13 s (1.5 × 75.42 s) | 44.58 s (0.59 veces la referencia) | sí |
| Fallos en el nivel sistema (ArchIA) | 10% o menos | 2 de 21 consultas con error (9.5%); 2 de 102 llamadas al modelo fallidas | sí, en el límite |
| Costo | 50% o menos del de la API | 0 (local, sin API) | sí |
| Memoria en GPU (no es umbral del S6; la máquina tiene 24 GB) | 24 GB | modelo 6.68 GB en Ollama (contexto 8192, 100% GPU); 20.79 GiB en total en el nivel sistema: Granite para el chat, qwen2.5 7B como traductor de consultas de L1, embeddings Qwen3-Embedding-4B y reordenador bge | sí |

## 1. Método

- Test congelado: 21 casos de `casos_sin_T5.jsonl` (SHA-256 3aa6c39be3a4aa84…, igual que en el S14), sin uso para elegir nada. Dev de 40 casos (SHA-256 11361a235e576e5d…), el mismo del S14.
- Calidad: subagentes de Claude ciegos que solo ven la rúbrica y los ítems mezclados, con la llave aparte (`hoja_ciega_s14.py`; T4 = un ítem con sus tres salidas). Dev: 1 evaluador por ítem. Test: 3 evaluadores independientes por ítem y mediana por eje. Instrucción: `resultados/S16_final/instruccion_evaluador_s16.md`.
- Comparaciones pareadas por caso con IC95 bootstrap percentil (10000 remuestreos), `comparar_s14.py` y `final_s14.py`.
- Todas las decisiones se registraron con fecha antes del test (sección 4). Arranque en frío antes de cada repetición.

## 2. Barrido de modelos en el dev (pila_v1, sin razonamiento)

Hoja: calif_barrido1/ (200 ítems, 5 configuraciones, misma hoja). Pila: pila_v1 (L1 + L2 en T1 y T2 + L3 en T4), sin razonamiento (reasoning_effort none), descrito, contexto 8192.

| Modelo | Parámetros (HF) | Media | T1 | T2 | T3 | T4 | Validez | Consulta p95 (s) | Frente a qwen2.5 7B |
|---|---|---|---|---|---|---|---|---|---|
| qwen2.5 7B (final del S14) | 7.62 | 3.41 | 3.40 | 4.13 | 3.10 | 3.00 | 98.9% | 6.90 | base |
| qwen3.5 4B | 4.66 | 3.71 | 3.40 | 4.53 | 3.40 | 3.50 | 92.2% | 15.66 | +0.30 (IC95 0.12 a 0.48; n=40) |
| qwen3.5 9B | 9.65 | 3.85 | 3.50 | 4.73 | 3.53 | 3.63 | 86.7% | 18.91 | +0.44 (IC95 0.23 a 0.65; n=40) |
| Granite 4.2 8B | 8.79 | 4.00 | 2.97 | 4.47 | 4.10 | 4.47 | 95.6% | 24.70 | +0.59 (IC95 0.23 a 0.93; n=40) |
| qwen3.8 27B | 27.78 | 4.08 | 3.03 | 4.80 | 4.37 | 4.10 | 100.0% | 53.46 | +0.67 (IC95 0.31 a 0.98; n=40) |

Variantes de Granite en el dev (hoja `calif_barrido2/`): con L2c en T1, 4.22 (T1 3.87); en modo guiado (json_schema) la calidad baja (ver sección 3).

- Granite 4.2 8B (catálogo S6, Apache-2.0) sube la media del dev de 3.41 a 4.00 (+0.59, IC95 0.23 a 0.93); T3 +1.00 y T4 +1.47 frente a qwen2.5 7B.
- La caída de Granite en T1 (2.97) viene de 2 de 10 casos fuera del corpus (D-T1-07 Circuit Breaker, D-T1-10 Strangler Fig): obedece la instrucción de L2 ('di que el material no lo cubre') y no responde (0 en los tres ejes). Se prueba L2c en T1: decirlo en una frase y responder con conocimiento general.
- Validez al primer intento en descrito bajo 98.5% en los modelos nuevos pequeños (qwen3.5 4B 92.2%, Granite 8B 95.6%, qwen3.5 9B 86.7%); qwen3.8 27B 100%. Se prueba el modo guiado (json_schema), que es el que usa ArchIA (with_structured_output).
- Con razonamiento (qwen3.5 4B, humo de 4 casos) la consulta p95 llega a 86 s en el arnés: se deja para los finalistas.

## 3. Palancas nuevas del S16

- **L2c**: En T1, si el libro no cubre la pregunta, decirlo en una frase y responder con conocimiento general sin atribuirlo a los libros (en T2 se mantiene la abstención). Efecto: Granite en T1 +0.93 (IC95 0.17 a 1.90; n=10); 27B en T1 +0.90 (IC95 -0.07 a 2.13; n=10). Decisión: se queda en T1 (Granite y 27B).
- **modo guiado (json_schema)**: Salida restringida por el servidor con el esquema (lo que hace with_structured_output de ArchIA). Efecto: Granite -0.33 (IC95 -0.47 a -0.21; n=40); validez 93.3% (descrito 95.6%). Decisión: se descarta: baja la calidad en las 4 tareas y no sube la validez (en T4 una lista enumerada dentro de un campo llegó al tope de 2048 tokens).
- **L9**: Refuerzo de formato al final de cada llamada con esquema (saltos de línea como \n dentro de strings, todas las claves, exactamente 3 objetos cuando se piden 3). Efecto: Validez de Granite en el dev de 95.6% a 96.7%. Decisión: se quedan (regla prerregistrada, sección 4).
- **L10**: En T3, el mismo posproceso determinista de ArchIA (utils/json_helpers.py: extract_json_array y normalize_tactics_json, top 3) antes de validar; la respuesta guardada es la normalizada. Efecto: Validez de Granite en el dev de 96.7% a 97.8%. Decisión: se quedan (regla prerregistrada, sección 4).
- Calidad de L9 y L10 juntas (Granite, misma hoja de finalistas): media -0.06 (IC95 -0.18 a 0.07; n=40); corrección +0.03, viabilidad -0.17, alineación -0.03; validez de 95.6% a 97.8%. Decisión: **se quedan**.

## 4. Finalistas en el dev y decisiones prerregistradas

Hoja única de finalistas: 160 ítems, 1 evaluador por ítem (`calif_finalistas/`).

| Configuración | Media | Corrección | Viabilidad | Alineación | T1 | T2 | T3 | T4 | Validez | Fallos finales | Reintentos | Consulta p95 (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Granite 4.2 8B con L2c (sin L9 ni L10) | 4.12 | 4.12 | 4.08 | 4.17 | 3.93 | 4.30 | 3.93 | 4.33 | 95.6% | 0 | 4 | 24.46 |
| Granite 4.2 8B con la combinación del S16 | 4.07 | 4.15 | 3.90 | 4.15 | 3.97 | 4.33 | 3.77 | 4.20 | 97.8% | 0 | 2 | 24.77 |
| qwen3.5 4B con la combinación del S16 | 3.52 | 3.60 | 3.42 | 3.52 | 3.13 | 4.50 | 3.23 | 3.20 | 98.9% | 0 | 1 | 13.06 |
| qwen3.8 27B con la combinación del S16 | 4.33 | 4.42 | 4.28 | 4.28 | 3.87 | 4.77 | 4.43 | 4.23 | 100.0% | 0 | 0 | 53.80 |

- Granite 4.2 8B con la combinación del S16 menos Granite 4.2 8B con L2c (sin L9 ni L10): -0.06 (IC95 -0.18 a 0.07; n=40); ejes corrección +0.03, viabilidad -0.17, alineación -0.03.
- qwen3.5 4B con la combinación del S16 menos Granite 4.2 8B con la combinación del S16: -0.55 (IC95 -0.81 a -0.27; n=40); ejes corrección -0.55, viabilidad -0.47, alineación -0.62.
- qwen3.8 27B con la combinación del S16 menos Granite 4.2 8B con la combinación del S16: +0.26 (IC95 0.06 a 0.47; n=40); ejes corrección +0.28, viabilidad +0.38, alineación +0.12.
- qwen3.5 4B con la combinación del S16 menos Granite 4.2 8B con L2c (sin L9 ni L10): -0.61 (IC95 -0.87 a -0.33; n=40); ejes corrección -0.53, viabilidad -0.65, alineación -0.65.
- qwen3.8 27B con la combinación del S16 menos Granite 4.2 8B con L2c (sin L9 ni L10): +0.20 (IC95 0.01 a 0.42; n=40); ejes corrección +0.30, viabilidad +0.20, alineación +0.10.
- El ancla Granite con L2c dio 4.125 en esta hoja (160 ítems, 6 evaluadores, 1 por ítem) y 4.233 en calif_barrido2: la diferencia es ruido de evaluador y de hoja. Las comparaciones válidas son las de la misma hoja.

Decisiones registradas el 2026-11-22 23:28 UTC (18:28 del 22 de noviembre, hora de Colombia), antes de correr el test congelado del S16 (`decisiones_S16.json`, sección `prerregistro_cierre`; configuraciones congeladas con el hash del código en `config_final_S16.json`):

- Regla de L9 y L10: L9 y L10 se quedan si suben la validez al primer intento sin bajar la calidad más de 0.2 en ningún eje (Granite con la combinación del S16 frente a Granite con L2c, en el dev). Resultado: se quedan.
- Recomendada: granite4.2:8b-q4_K_M. Parámetros: 8.79 mil millones (Hugging Face, IBM Granite 4.2 8B); 0.79 por encima del límite de 8B del catálogo S6. Palancas: L1, L2 en T1 y T2, L2c en T1, L3 en T4, L9, L10. Modo: descrito, sin razonamiento (reasoning_effort none), contexto 8192, tope 2048 tokens. Etiqueta del test: `granite_rec`.
- Alternativa: qwen3.5:4b-q4_K_M. Parámetros: 4.66 mil millones (Hugging Face); dentro del catálogo S6 (1 a 8B). Palancas: L1, L2 en T1 y T2, L2c en T1, L3 en T4, L9, L10. Modo: descrito, sin razonamiento (reasoning_effort none), contexto 8192, tope 2048 tokens. Etiqueta del test: `q35_4b_alt`.
- Techo local: qwen3.8:27b-q4_K_M. Parámetros: 27.3 mil millones (/api/show: 27320697856); muy fuera del catálogo S6, solo referencia de techo. Palancas: L1, L2 en T1 y T2, L2c en T1, L3 en T4, L9, L10. Modo: descrito, sin razonamiento, contexto 8192, tope 2048 tokens; precarga del modelo antes del runner (la carga desde el disco tarda de 3 a 5 min y el calentamiento del runner corta a 180 s). Etiqueta del test: `q38_27b_techo`.
- Ajuste fino: No se hace: la condición era que el modelo elegido quedara bajo 3.5 en el dev, y Granite con L2c dio 4.23. El pipeline queda como trabajo futuro (ft/ESTADO_FT.md).
- Orden: Todas las decisiones se registraron antes de correr el test de Granite y del 4B. El test del techo 27B arrancó antes, a las 23:23 UTC (18:23 hora de Colombia), con su propio prerregistro (prerregistro_techo_27b, 23:23 UTC), porque su configuración no dependía de esta calificación; su salida no se miró para ninguna decisión. Código con los mismos hashes en ambos.

## 5. Test final (21 casos, 3 evaluadores ciegos, mediana por eje)

Acuerdo entre evaluadores (kappa ponderada cuadrática, media de los pares): corrección 0.96, viabilidad 0.96, alineación 0.98. Una sola hoja de 126 ítems con las seis configuraciones (misma escala).

| Configuración | Media | Corrección | Viabilidad | Alineación | Cumple calidad S6 |
|---|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 2.14 | 2.38 | 2.19 | 1.86 | no |
| Final del S14 (qwen2.5 7B, pila_v2) | 3.17 | 3.67 | 3.00 | 2.86 | no |
| Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.71 | 3.86 | 3.67 | 3.62 | sí |
| Alternativa S16 (qwen3.5 4B, combinación del S16) | 3.44 | 3.48 | 3.48 | 3.38 | no |
| Techo local (qwen3.8 27B, combinación del S16) | 4.02 | 4.19 | 4.00 | 3.86 | sí |
| gpt-5-mini (referencia, S10) | 4.05 | 4.19 | 4.19 | 3.76 | sí |

Por tarea (media de los tres ejes; entre paréntesis, el eje más bajo; ✓ = cumple el umbral de calidad del S6 en esa tarea):

| Configuración | T1 | T2 | T3 | T4 |
|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 1.28 (alineación 0.83) | 2.72 (alineación 2.33) | 2.50 (viabilidad 2.25) | 2.20 (alineación 1.80) |
| Final del S14 (qwen2.5 7B, pila_v2) | 2.89 (alineación 2.50) | 3.83 (alineación 3.17) ✓ | 2.83 (corrección 2.75) | 3.00 (alineación 2.80) |
| Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.17 (viabilidad 2.83) | 3.61 (alineación 3.17) ✓ | 4.08 (corrección 3.50) ✓ | 4.20 (corrección 3.80) ✓ |
| Alternativa S16 (qwen3.5 4B, combinación del S16) | 2.89 (viabilidad 2.50) | 4.22 (alineación 3.83) ✓ | 2.75 (corrección 2.50) | 3.73 (corrección 3.20) ✓ |
| Techo local (qwen3.8 27B, combinación del S16) | 3.28 (viabilidad 2.83) | 4.33 (viabilidad 4.17) ✓ | 4.58 (corrección 4.25) ✓ | 4.07 (corrección 3.80) ✓ |
| gpt-5-mini (referencia, S10) | 3.28 (alineación 3.00) | 3.89 (alineación 3.33) ✓ | 4.58 (corrección 4.25) ✓ | 4.73 (corrección 4.60) ✓ |

Diferencias pareadas por caso (media de los tres ejes):

- Recomendada menos línea base: +1.57 (IC95 1.16 a 1.97; n=21); por tarea: T1 +1.89, T2 +0.89, T3 +1.58, T4 +2.00.
- Recomendada menos final del S14: +0.54 (IC95 0.22 a 0.86; n=21); por tarea: T1 +0.28, T2 -0.22, T3 +1.25, T4 +1.20.
- Recomendada menos gpt-5-mini: -0.33 (IC95 -0.54 a -0.11; n=21); por tarea: T1 -0.11, T2 -0.28, T3 -0.50, T4 -0.53.
- Recomendada menos alternativa (4B): +0.27 (IC95 -0.08 a 0.64; n=21); por tarea: T1 +0.28, T2 -0.61, T3 +1.33, T4 +0.47.
- Recomendada menos techo (27B): -0.30 (IC95 -0.52 a -0.06; n=21); por tarea: T1 -0.11, T2 -0.72, T3 -0.50, T4 +0.13.
- Final del S14 menos línea base: +1.03 (IC95 0.64 a 1.48; n=21); por tarea: T1 +1.61, T2 +1.11, T3 +0.33, T4 +0.80.
- Alternativa menos línea base: +1.30 (IC95 0.86 a 1.75; n=21); por tarea: T1 +1.61, T2 +1.50, T3 +0.25, T4 +1.53.
- Techo menos línea base: +1.87 (IC95 1.44 a 2.29; n=21); por tarea: T1 +2.00, T2 +1.61, T3 +2.08, T4 +1.87.
- gpt-5-mini menos línea base: +1.91 (IC95 1.46 a 2.32; n=21); por tarea: T1 +2.00, T2 +1.17, T3 +2.08, T4 +2.53.
- Alternativa menos recomendada: -0.27 (IC95 -0.64 a 0.08; n=21).

Validez, fallos y latencia del arnés (3 repeticiones desde arranque en frío; latencia de consulta = suma de las llamadas del caso, sin la recuperación; primer token en ms):

| Configuración | Validez al primer intento | Fallos finales | Llamada p50 / p95 (s) | Consulta p50 / p95 (s) por repetición | Primer token p50 (ms) | Memoria en GPU |
|---|---|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 137 de 138 (99.3%) | 1 de 156 | 0.93 / 4.48, 0.95 / 4.36, 0.94 / 4.35 | 2.24 / 6.92, 1.89 / 6.46, 1.95 / 6.49 | 57, 57, 49 | ver S14 |
| Final del S14 (qwen2.5 7B, pila_v2) | 138 de 138 (100.0%) | 0 de 156 | 2.63 / 21.37, 2.76 / 21.67, 2.63 / 21.51 | 11.29 / 31.06, 11.38 / 30.39, 11.32 / 31.12 | 100, 98, 84 | ver S14 |
| Recomendada S16 (Granite 4.2 8B, combinación del S16) | 138 de 138 (100.0%) | 0 de 156 | 2.94 / 12.55, 2.90 / 12.46, 2.87 / 12.46 | 8.20 / 23.55, 8.15 / 23.45, 8.15 / 23.49 | 244, 246, 236 | 6.68 GB (100% GPU) |
| Alternativa S16 (qwen3.5 4B, combinación del S16) | 135 de 138 (97.8%) | 0 de 156 | 2.07 / 5.03, 2.08 / 5.17, 2.07 / 5.05 | 4.91 / 11.87, 4.84 / 11.84, 4.92 / 11.88 | 253, 239, 272 | 3.34 GB (100% GPU) |
| Techo local (qwen3.8 27B, combinación del S16) | 138 de 138 (100.0%) | 0 de 156 | 10.34 / 28.50, 10.33 / 28.46, 10.39 / 28.40 | 20.48 / 58.42, 20.47 / 58.39, 20.26 / 58.53 | 854, 863, 894 | 17.05 GB (100% GPU) |

Las repeticiones de la línea base y de la final del S14 son las del S14 (misma máquina y servidor); gpt-5-mini no tiene repeticiones nuevas (salidas guardadas del S10). Digests verificados antes del test (los mismos del dev):

- granite4.2:8b-q4_K_M: ID f586c02fdecd (en el dev: f586c02fdecd) IGUAL: es el mismo modelo
- qwen3.5:4b-q4_K_M: ID d8b0f5e9760c (en el dev: d8b0f5e9760c) IGUAL: es el mismo modelo
- Nota: Ollama informa 4.2B para qwen3.5:4b (`/api/show`) y Hugging Face 4.66B; para el 27B, 27.3B (`/api/show`) y 27.78B (Hugging Face). Se usan las cifras de Hugging Face para el catálogo S6.

## 5b. Control con un evaluador de otra familia (gpt-5)

Autorizado por el autor el 22 de noviembre en la noche (tope USD 5). gpt-5 (gpt-5-2025-08-07), reasoning_effort low, json_schema estricto, una llamada por ítem; misma instrucción y misma rúbrica que los evaluadores Claude, sobre la misma hoja ciega (126 ítems; prompt en `test_final/calif_gpt/prompt_sistema.txt`). 126 llamadas, USD 1.19. Sus notas no entran en la mediana del test: es un control de la limitación principal (evaluadores de una sola familia).

| Eje | Kappa frente a la mediana Claude | Kappa frente a A, B, C | Acuerdo exacto | Diferencia absoluta media | Sesgo (gpt-5 menos Claude) |
|---|---|---|---|---|---|
| corrección | 0.88 | 0.87, 0.89, 0.87 | 66.7% | 0.37 | +0.23 |
| viabilidad | 0.87 | 0.85, 0.85, 0.86 | 66.7% | 0.36 | +0.16 |
| alineación | 0.91 | 0.91, 0.91, 0.90 | 69.8% | 0.33 | -0.15 |

| Configuración | Media gpt-5 | Media Claude (mediana) | gpt-5 menos Claude | Cumple calidad S6 con gpt-5 |
|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 2.41 | 2.14 | +0.27 | no |
| Final del S14 (qwen2.5 7B, pila_v2) | 3.13 | 3.17 | -0.05 | no |
| Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.83 | 3.71 | +0.11 | sí |
| Alternativa S16 (qwen3.5 4B, combinación del S16) | 3.48 | 3.44 | +0.03 | no |
| Techo local (qwen3.8 27B, combinación del S16) | 4.05 | 4.02 | +0.03 | sí |
| gpt-5-mini (referencia, S10) | 4.13 | 4.05 | +0.08 | sí |

- Orden de las configuraciones: idéntico con ambas familias (Spearman 1.00).
- Recomendada menos línea base: con gpt-5 +1.41 (IC95 1.00 a 1.82; n=21); con Claude +1.57 (IC95 1.16 a 1.97; n=21).
- Recomendada menos final del S14: con gpt-5 +0.70 (IC95 0.40 a 1.02; n=21); con Claude +0.54 (IC95 0.22 a 0.86; n=21).
- Recomendada menos gpt-5-mini: con gpt-5 -0.30 (IC95 -0.64 a 0.05; n=21); con Claude -0.33 (IC95 -0.54 a -0.11; n=21) (la significancia cambia entre familias).
- Recomendada menos alternativa (4B): con gpt-5 +0.35 (IC95 0.03 a 0.70; n=21); con Claude +0.27 (IC95 -0.08 a 0.64; n=21) (la significancia cambia entre familias).
- Recomendada menos techo (27B): con gpt-5 -0.22 (IC95 -0.48 a 0.02; n=21); con Claude -0.30 (IC95 -0.52 a -0.06; n=21) (la significancia cambia entre familias).
- gpt-5-mini menos línea base: con gpt-5 +1.71 (IC95 1.29 a 2.14; n=21); con Claude +1.91 (IC95 1.46 a 2.32; n=21).
- gpt-5 es de la misma familia que gpt-5-mini; su sesgo frente a la mediana Claude en gpt-5-mini (+0.08) no es mayor que en la recomendada (+0.11).

## 5c. Métricas por tarea de las configuraciones locales del S16

Calidad: mediana de los 3 evaluadores Claude por eje (una repetición por caso); gpt-5: media de los tres ejes con el evaluador de control. Validez (incluye el clasificador), fallos finales y latencia de consulta: las 3 repeticiones del arnés, misma GPU. Archivo: `test_final/metricas_por_tarea_s16.json` (`por_tarea_s16.py`).

| Tarea | Configuración | Corrección | Viabilidad | Alineación | Media | Media gpt-5 | Cumple calidad S6 | Validez al primer intento | Fallos finales | Consulta p50 / p95 (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 (6 casos) | Techo local (qwen3.8 27B, combinación del S16) | 4.00 | 2.83 | 3.00 | 3.28 | 3.61 | no | 36 de 36 | 0 | 10.88 / 20.47 |
| T1 (6 casos) | Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.67 | 2.83 | 3.00 | 3.17 | 3.28 | no | 36 de 36 | 0 | 3.76 / 6.76 |
| T1 (6 casos) | Alternativa S16 (qwen3.5 4B, combinación del S16) | 3.33 | 2.50 | 2.83 | 2.89 | 3.00 | no | 36 de 36 | 0 | 2.29 / 2.79 |
| T2 (6 casos) | Techo local (qwen3.8 27B, combinación del S16) | 4.67 | 4.17 | 4.17 | 4.33 | 4.44 | sí | 18 de 18 | 0 | 12.23 / 25.04 |
| T2 (6 casos) | Recomendada S16 (Granite 4.2 8B, combinación del S16) | 4.33 | 3.33 | 3.17 | 3.61 | 4.22 | sí | 18 de 18 | 0 | 9.80 / 18.05 |
| T2 (6 casos) | Alternativa S16 (qwen3.5 4B, combinación del S16) | 4.50 | 4.33 | 3.83 | 4.22 | 4.22 | sí | 18 de 18 | 0 | 4.71 / 8.16 |
| T3 (4 casos) | Techo local (qwen3.8 27B, combinación del S16) | 4.25 | 4.75 | 4.75 | 4.58 | 4.25 | sí | 24 de 24 | 0 | 32.14 / 37.72 |
| T3 (4 casos) | Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.50 | 4.25 | 4.50 | 4.08 | 3.75 | sí | 24 de 24 | 0 | 9.94 / 13.33 |
| T3 (4 casos) | Alternativa S16 (qwen3.5 4B, combinación del S16) | 2.50 | 2.75 | 3.00 | 2.75 | 2.75 | no | 21 de 24 | 0 | 5.45 / 5.60 |
| T4 (5 casos) | Techo local (qwen3.8 27B, combinación del S16) | 3.80 | 4.60 | 3.80 | 4.07 | 3.93 | sí | 60 de 60 | 0 | 51.91 / 64.10 |
| T4 (5 casos) | Recomendada S16 (Granite 4.2 8B, combinación del S16) | 3.80 | 4.60 | 4.20 | 4.20 | 4.07 | sí | 60 de 60 | 0 | 18.84 / 29.55 |
| T4 (5 casos) | Alternativa S16 (qwen3.5 4B, combinación del S16) | 3.20 | 4.20 | 3.80 | 3.73 | 3.73 | sí | 60 de 60 | 0 | 11.72 / 12.47 |

- Calidad: mediana de los 3 evaluadores Claude por eje, una repetición por caso (r1), como en el test. media_gpt5: media de los tres ejes con el evaluador gpt-5 (control). Validez, fallos y latencia: las 3 repeticiones del arnés; la validez incluye el clasificador. Con 4 a 6 casos por tarea, las diferencias por tarea entre configuraciones no tienen IC95 y se leen como tendencia.

## 6. Nivel sistema (ArchIA completo, copia aislada `~/archia_s14`, 21 consultas)

| Variante | p50 (s) | p95 (s) | Máximo (s) | Con error | Llamadas al modelo por consulta | Llamadas fallidas | Respuestas vacías |
|---|---|---|---|---|---|---|---|
| optima_S14 (sin la pila) (S14, qwen2.5 7B) | 10.42 | 12.97 | 19.04 | 0 | 3.76 | 0 | 0 |
| pila_v1 (S14, qwen2.5 7B) | 11.98 | 27.64 | 49.41 | 1 | 3.95 | 0 | 1 |
| pila_v2 (S14, qwen2.5 7B) | 42.79 | 53.49 | 123.12 | 0 | 6.38 | 0 | 0 |
| granite_rec (S16, Granite 4.2 8B) | 23.18 | 44.58 | 64.24 | 2 | 4.86 | 2 | 2 |

- Proxy de granite_rec: 102 llamadas de chat (31 con herramientas, 49 con json_schema), 2 errores HTTP, 0 hacia OpenAI.
- Memoria en GPU al terminar (granite_rec): 20.79 GiB en total (nvidia-smi); en Ollama: granite4.2:8b-q4_K_M 6.68 GB, qwen2.5:7b-instruct-q4_K_M 5.13 GB.
- Errores de granite_rec (2 de 21 consultas: T4-04, T4-05): Ollama respondió 400 con "Cannot have 2 or more assistant messages at the end of the list.". Ocurre en el agente evaluador de T4 (`create_react_agent` con theory_tool, viability_tool y needs_tool): ArchIA le pasa `[SystemMessage] + state["messages"]`, que acumula como mensajes del asistente las salidas de nodos anteriores, y la plantilla de chat de Granite 4.2 en Ollama 0.40.2 rechaza dos mensajes del asistente seguidos al final; la de qwen2.5 7B los aceptaba (0 errores de este tipo en el S14). Es una incompatibilidad del grafo con la plantilla del modelo, no un fallo de formato: el resto de T4 respondió.
- Servicio de recuperación (L1) en granite_rec: 28 consultas, p50 0.15 s, máximo 38.47 s (2 sobre 10 s; la más lenta: "What is a proxy used for in software architecture?"). L1 traduce cada consulta al inglés con qwen2.5:7b-instruct-q4_K_M antes del BM25 (diseño del S14), así que el despliegue de la recomendada carga dos modelos de lenguaje en Ollama (Granite para el chat y qwen2.5 7B para la traducción); la primera traducción incluye la carga del 7B. En el arnés esto no se ve: los contextos de L1 del test están precalculados.
- Referencia del S10 (gpt-5-mini por API, sin T5): p95 de punta a punta 75.42 s; tope del S6: 113.13 s.
- Montaje: `~/logs/S16_final/sistema_s16.sh`. Modelo por `ROS_LG_LLM_MODEL`, sin razonamiento por `S16_EXTRA_BODY` (parche en `llm_factory.py`, `parche_archia_s16.diff`, verificado en `sistema/verificacion_parche_s16.txt`), tope de 2048 tokens como `max_tokens` por `extra_body` (parche del S14). Palancas montadas en el grafo: L1 y L2 (servicio de recuperación local), L3 en T4 y L10 (posproceso de tácticas propio de ArchIA). No se montan L2c ni L9: el grafo no separa T1 de T2 en `local_RAG` y pide la salida estructurada en modo guiado (`with_structured_output`, json_schema), donde L9 (refuerzo del modo descrito) no aplica. El modelo declara herramientas (`tools`) en `/api/show`.

## 7. Ajuste fino

- No se hace: la condición era que el modelo elegido quedara bajo 3.5 en el dev, y Granite con L2c dio 4.23. El pipeline queda como trabajo futuro (ft/ESTADO_FT.md).

## 8. Llamadas a APIs de pago

126 llamadas a gpt-5 (gpt-5-2025-08-07), 126 con respuesta, USD 1.19, autorizadas por el autor, 22 nov 2026 en la noche: gpt-5 como evaluador ciego de otra familia sobre la hoja del test, tope USD 5 (registro: `test_final/calif_gpt/registro_llamadas.jsonl`, sin la clave). La clave no aparece en ningún archivo de resultados, logs ni código (0 archivos la contienen; vive solo en ~/.clave_openai con permisos 600). Fuera de ese control, todo el cierre es local:

0 llamadas de pago en el resto. Se revisaron 149 archivos nuevos de logs y resultados del cierre (desde el 22 de noviembre, 15:00 hora de Colombia): 0 registros (logs, jsonl, csv, txt, json) mencionan api.openai.com y 1 documento lo cita como texto (`logs/S16_final/CONTINUAR_AQUI.antes_cierre_22nov.md`: el comando del juez del S10, copiado en el respaldo del traspaso; no es una llamada); el proxy del nivel sistema registró 0 peticiones hacia OpenAI; las respuestas de gpt-5-mini son las guardadas del S10.

## 9. Hallazgos y limitaciones

- Cambiar qwen2.5 7B por Granite 4.2 8B (con la combinación del S16 en lugar de la pila_v2) sube la calidad en el test +0.54 frente a la final del S14, sobre todo en T3 y T4 (+1.25 y +1.20), las tareas que no mejoraron en el S14.
- T1 no cumple el umbral en ningún modelo, tampoco en gpt-5-mini (3.28); la recomendada queda en 3.17.
- gpt-5-mini sigue por encima de la recomendada (-0.33 (IC95 -0.54 a -0.11; n=21)); el techo local de 27B queda a su nivel (4.02 frente a 4.05) a costa de 17 GB de GPU y 2.5 veces la consulta p95 de Granite en el arnés.
- Con gpt-5 como evaluador, la brecha de la recomendada con gpt-5-mini (-0.30 (IC95 -0.64 a 0.05; n=21)) y con el 27B (-0.22 (IC95 -0.48 a 0.02; n=21)) no es significativa, y la ventaja sobre el 4B sí (+0.35 (IC95 0.03 a 0.70; n=21)): esas tres comparaciones dependen del evaluador y deben leerse como diferencias pequeñas; las demás (frente a la línea base y a la final del S14) se sostienen con ambas familias.
- La alternativa de 4B no alcanza el umbral global (media 3.44) pero la diferencia con la recomendada no es significativa en el test (+0.27 (IC95 -0.08 a 0.64; n=21)); en el dev sí lo fue (4B menos Granite -0.55 (IC95 -0.81 a -0.27; n=40)).
- Limitaciones: los evaluadores del test son instancias del mismo modelo (Claude) con la misma rúbrica; la kappa tan alta mide consistencia del criterio, no la independencia de evaluadores humanos. El control con gpt-5 (otra familia, sección 5b) da el mismo orden y los mismos veredictos del S6, con kappa menor pero alta; sigue sin haber calificación humana experta. El dev lo redactó Claude (solo evaluación). El test tiene 21 casos (4 a 6 por tarea), así que los IC95 son anchos. Granite 4.2 8B tiene 8.79B parámetros (fuera del límite de 8B por 0.79B). La generación no es determinista entre arranques en frío; se reportan 3 repeticiones del arnés y la calidad se calificó sobre la primera. Las respuestas de gpt-5-mini son las del S10 (descrito, r1), sin volver a correrlo. El nivel sistema es una sola corrida de 21 consultas y no monta L2c ni L9; sus 2 errores (T4) vienen de la plantilla de chat de Granite en Ollama frente al historial del agente evaluador de ArchIA, y podrían evitarse fusionando los mensajes del asistente consecutivos antes de llamar al modelo (no se probó).
