# Resultados del S14: mejora máxima del mejor modelo local

Fecha: 6 de noviembre de 2026. Modelo: qwen2.5:7b-instruct-q4_K_M (Qwen2.5-7B-Instruct, Apache-2.0). Llamadas a APIs de pago: 0.

## 0. Resumen

- La configuración final (pila_v2) sube la calidad en el test de 2.19 a 3.21 (diferencia pareada +1.02, IC95 0.59 a 1.46, n=21 casos). Cierra 53% de la brecha con gpt-5-mini (4.09).
- **No alcanza el umbral global del S6**: media 3.21 (umbral 3.5) y alineación 2.86 (umbral 3.0 por eje). Lo cumple en T2; en T2 queda a -0.06 de gpt-5-mini.

| Criterio del S6 | Umbral | Configuración final | Cumple |
|---|---|---|---|
| Calidad media | 3.5 o más | 3.21 | no |
| Ningún eje bajo 3.0 | 3.0 | corrección 3.71, viabilidad 3.05, alineación 2.86 | no |
| Validez al primer intento | 98.5% o más | 100.0% (138 de 138, 3 repeticiones) | sí |
| Tasa de fallos | 10% o menos | 0.0% (0 de 156) | sí |
| Latencia p95 de punta a punta (ArchIA) | hasta 113.13 s (1.5 × 75.42 s) | 53.49 s (0.71 veces la referencia) | sí |
| Costo | 50% o menos del de la API | 0 (local, sin API) | sí |
| Memoria en GPU (no es umbral del S6; tope de la máquina 24 GB) | 24 GB | 17.7 GiB en total durante el nivel sistema (chat 7B 5.1 GB en Ollama, embeddings, reordenador y selector en el servicio local) | sí |

## 1. Meta y método

- Meta: llevar un único modelo local al umbral de calidad de la especificación S6 (promedio de 3.5 o más y ningún eje bajo 3.0) sin romper validez (98.5% o más), fallos (10% o menos) ni latencia (p95 de punta a punta hasta 1.5 veces la referencia, 113.13 s), con técnicas gratuitas y sin cambiar de modelo.
- Test congelado: los 21 casos de `casos_sin_T5.jsonl` (SHA-256 en `test_congelado.sha256`), sin uso para ajustar nada. Dev nuevo de 40 casos (10 por tarea, 20 en español), descontaminado contra el test (0 descartados).
- Cada palanca se midió en el dev contra la configuración vigente, de forma pareada, con un evaluador ciego por ítem e IC95 bootstrap. Se queda si sube la media sin bajar más de 0.2 en ningún eje ni romper validez o latencia.
- Test final: 3 evaluadores ciegos independientes (subagentes de Claude) por ítem, mediana por eje, en una sola hoja ciega que mezcla la línea base, la pila sin L7, la configuración final y gpt-5-mini (misma escala). Estas notas no se comparan con las del juez J1 del S12.

## 2. Test final (21 casos, 3 evaluadores ciegos)

Acuerdo entre evaluadores (kappa ponderada cuadrática, media de los pares): corrección 0.97, viabilidad 0.95, alineación 0.98.

| Configuración | Media | Corrección | Viabilidad | Alineación | Cumple calidad S6 |
|---|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 2.19 | 2.43 | 2.29 | 1.86 | no |
| Pila sin L7 (pila_v1) | 3.11 | 3.62 | 3.00 | 2.71 | no |
| Configuración final (pila_v2) | 3.21 | 3.71 | 3.05 | 2.86 | no |
| gpt-5-mini (referencia, S10) | 4.09 | 4.29 | 4.19 | 3.81 | sí |

Por tarea (media de los tres ejes; entre paréntesis, el eje más bajo):

| Configuración | T1 | T2 | T3 | T4 |
|---|---|---|---|---|
| Línea base óptima (S14_optima r1) | 1.17 (alineación 0.83) | 2.61 (alineación 2.17) | 2.83 (corrección 2.75) | 2.40 (alineación 1.80) |
| Pila sin L7 (pila_v1) | 2.67 (viabilidad 2.33) | 3.94 (alineación 3.17) ✓ | 2.75 (viabilidad 2.50) | 2.93 (alineación 2.40) |
| Configuración final (pila_v2) | 2.89 (viabilidad 2.33) | 3.89 (alineación 3.17) ✓ | 2.83 (corrección 2.75) | 3.07 (alineación 2.60) |
| gpt-5-mini (referencia, S10) | 3.28 (alineación 3.00) | 3.94 (alineación 3.50) ✓ | 4.67 (corrección 4.50) ✓ | 4.80 (alineación 4.60) ✓ |

✓ = cumple el umbral de calidad del S6 en esa tarea (media de 3.5 o más y ningún eje bajo 3.0).

Diferencias pareadas por caso (media de los tres ejes):

- pila_v2 menos optima_r1: +1.02 (IC95 0.59 a 1.46; n=21); por tarea: T1 +1.72, T2 +1.28, T3 +0.00, T4 +0.67.
- pila_v2 menos gpt-5-mini: -0.89 (IC95 -1.32 a -0.46; n=21); por tarea: T1 -0.39, T2 -0.06, T3 -1.83, T4 -1.73.
- gpt-5-mini menos optima_r1: +1.91 (IC95 1.46 a 2.33; n=21); por tarea: T1 +2.11, T2 +1.33, T3 +1.83, T4 +2.40.
- pila_v1 menos optima_r1: +0.92 (IC95 0.48 a 1.41; n=21); por tarea: T1 +1.50, T2 +1.33, T3 -0.08, T4 +0.53.
- pila_v2 menos pila_v1: +0.10 (IC95 -0.05 a 0.27; n=21); por tarea: T1 +0.22, T2 -0.06, T3 +0.08, T4 +0.13.

Validez, fallos y latencia del arnés (3 repeticiones desde arranque en frío; latencia de consulta = suma de las llamadas del caso, sin la recuperación):

| Configuración | Validez al primer intento | Fallos finales | Consulta p95 (s) por repetición |
|---|---|---|---|
| Configuración final (pila_v2) | 138 de 138 (100.0%) | 0 de 156 | 31.06, 30.39, 31.12 |
| Pila sin L7 (pila_v1) | 138 de 138 (100.0%) | 0 de 156 | 8.10, 7.99, 8.02 |
| Línea base óptima (S14_optima r1) | 137 de 138 (99.3%) | 1 de 156 | 6.92, 6.46, 6.49 |

## 3. Nivel sistema (ArchIA completo, copia aislada, 21 consultas, embeddings y recuperación locales)

| Variante | p50 (s) | p95 (s) | Máximo (s) | Con error | Llamadas al modelo por consulta | Llamadas fallidas |
|---|---|---|---|---|---|---|
| optima_S14 (sin la pila) | 10.42 | 12.97 | 19.04 | 0 | 3.76 | 0 |
| pila_v1 | 11.98 | 27.64 | 49.41 | 1 | 3.95 | 0 |
| pila_v2 | 42.79 | 53.49 | 123.12 | 0 | 6.38 | 0 |

Referencia del S10 (gpt-5-mini por API, sin T5): p95 de punta a punta 75.42 s; tope del S6: 113.13 s.

## 4. Ablación en el dev (40 casos, un evaluador ciego por ítem)

| Palanca | Comparación | n | Diferencia media (IC95) | Ejes (corr., viab., alin.) | Consulta p95 (s) | Decisión |
|---|---|---|---|---|---|---|
| L1 (recuperación, solo T2) | base frente a L1 | 10 | +1.20 (0.63 a 1.83) | +0.80, +1.40, +1.40 | 5.27 a 5.36 | se queda |
| L1 + L2 (contexto en todas las tareas) | base frente a L1L2 | 40 | +0.52 (0.16 a 0.87) | +0.55, +0.45, +0.55 | 5.27 a 5.82 | L2 se queda en T1 y T2; se descarta en T3 y T4 |
| L3 (prompt por tarea) | vigente_v1 frente a L3 | 40 | +0.05 (-0.17 a 0.27) | -0.20, +0.35, +0.00 | 5.39 a 6.34 | se queda solo en T4 |
| L5 (dos pasos en T3 y T4) | vigente_v2 frente a L5 | 20 | -0.47 (-0.72 a -0.17) | -0.10, -0.65, -0.65 | 6.90 a 23.86 | se descarta |
| L4 (un ejemplo del dev por llamada) | vigente_v2 frente a L4 | 27 | -0.06 (-0.35 a 0.21) | -0.18, -0.04, +0.04 | 6.90 a 7.63 | se descarta |
| L2b (referencia en T3 y T4 sin umbral) | vigente_v2 frente a L2b | 20 | -0.20 (-0.45 a 0.07) | -0.20, -0.25, -0.15 | 6.90 a 9.12 | se descarta |
| L8 (rangos coherentes en T3) | vigente_v2 frente a L8 | 10 | -0.03 (-0.20 a 0.13) | -0.10, +0.00, +0.00 | 6.90 a 6.90 | se descarta |
| L6 (Chain-of-Verification con RAG) | vigente_v2 frente a L6 | 20 | -0.25 (-0.43 a -0.07) | -0.45, -0.10, -0.20 | 6.90 a 23.80 | se descarta |
| L7 (Best-of-N, N=4, selector abierto) | vigente_v2 frente a L7 | 30 | +0.09 (-0.06 a 0.26) | +0.00, +0.20, +0.07 | 6.90 a 28.94 | se queda (Best-of-N en T1, T3 y T4) |
| L7a (muestreo de Qwen, una muestra) | vigente_v2 frente a L7a | 30 | +0.06 (-0.10 a 0.20) | -0.03, +0.07, +0.13 | 6.90 a 8.62 | no se agrega (alternativa a L7, menor) |

Ruido del evaluador del dev: la misma salida calificada dos veces coincide en 73% de los ejes, con diferencia absoluta media de 0.23 en la nota media y un corrimiento entre rondas de +0.03 (n=20).

## 5. Ajuste fino

No ejecutado en el S14; ver `ft/ESTADO_FT.md` (pasa al S16).

## 6. Llamadas a APIs de pago

0. Se revisaron 86 archivos de logs y registros de esta fase: 0 mencionan api.openai.com y el proxy del nivel sistema registró 0 peticiones hacia OpenAI.

## 7. Hallazgos y limitaciones

- Lo que más aportó fue la recuperación local (L1) y llevar el contexto a T1 y T2 (L2): T1 y T2 explican el 84% de la mejora en el test (T1 +1.72, T2 +1.28, T4 +0.67, T3 +0.00 por caso). T3 no mejoró con ninguna palanca y T4 mejoró poco: las dos dependen del criterio propio del modelo y el corpus casi no las cubre (L2b).
- Las técnicas que piden al 7B revisar o reescribir su propia salida empeoraron la calidad: dos pasos (L5) y Chain-of-Verification con RAG (L6), aun con evidencia externa. Los ejemplos en el prompt (L4) no ayudaron.
- Best-of-N con un selector abierto (L7) suma poco (+0.10 en el test, IC95 incluye 0) y cuesta 4 veces la latencia del arnés; a nivel sistema descarta candidatos fallidos (0 errores frente a 1 sin L7).
- Hallazgo para ArchIA: langchain-openai 1.6 envía el tope de salida como `max_completion_tokens` y el /v1 de Ollama 0.40.2 lo ignora (max_completion_tokens=8 -> completion_tokens 1091 finish stop; max_tokens=8 -> completion_tokens 8 finish length). El tope de 2048 de la configuración óptima no llegaba al servidor; en la copia del S14 se repite como `max_tokens` (`extra_body`). Sin ese arreglo, una consulta T1 quedó generando más de 10 minutos (corrida abortada, conservada en `sistema/abortada_tope_tokens__*`).
- Limitaciones: los evaluadores son instancias del mismo modelo (Claude) con la misma rúbrica; el acuerdo tan alto (kappa sobre 0.95) mide consistencia del criterio, no independencia como la de evaluadores humanos. El dev lo redactó Claude y cada palanca se decidió con un evaluador por ítem y de 10 a 40 casos. El test tiene 21 casos (de 4 a 6 por tarea). Las respuestas de gpt-5-mini son las del S10 (descrito, r1), sin volver a correrlo.
- Ajuste fino (QLoRA por destilación desde un maestro abierto): no se ejecutó por disco (unos 30 GB extra) y tiempo de GPU; el pipeline queda listo para el S16.
