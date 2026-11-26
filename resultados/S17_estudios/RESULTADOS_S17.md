# RESULTADOS S17 · Subir T1 y descartar sobreajuste

Generado por `arnes/informe_s17.py` el 2026-11-25 06:46 (hora de Colombia), solo a partir de los archivos de `resultados/S17_estudios/`. Puntajes de 0 a 5; media = promedio de corrección, viabilidad y alineación; umbral S6: media 3.5 o más y ningún eje bajo 3.0. IC95 por bootstrap pareado sobre casos (10000 remuestreos). Cada comparación se hace dentro de una misma hoja ciega.

## Resumen

1. **¿Se pudo subir T1?** En el dev ampliado y en el test, sí; en el holdout fresco, solo un poco y sin significancia. La variante elegida en C2 (L11 + L12 + L15: guía de la rúbrica en el prompt, recuperación propia de T1 y 250 a 400 palabras) sube T1 +0.67 (IC95 0.41 a 0.91) en el dev ampliado (30 casos).
2. Holdout fresco (8 casos de T1, 3 evaluadores): T1 pasa de 2.96 a 3.21, +0.25 (IC95 -0.21 a 0.71); la corrección baja 0.62. No alcanza el umbral S6 en T1.
3. Test congelado (6 casos de T1, tercer uso prerregistrado, 3 evaluadores): de 3.06 a 3.72, +0.67 (IC95 0.50 a 0.83); las tres repeticiones dan 3.72, 3.72, 3.78 y todas cumplen el umbral S6 en T1. T1-01 (fuera del corpus) sigue cerca de 0.
4. Lectura: la variante mejora sobre todo viabilidad y alineación (respuestas más completas) a costa de algo de corrección. La evidencia limpia (holdout) muestra una ganancia de un tercio de la del dev y el test, con n pequeño: es una mejora probable pero no confirmada.
5. **¿Hay evidencia de sobreajuste?** No en el nivel global. En el holdout fresco Granite recomendada da 3.54 (cumple S6), y el orden de las cuatro configuraciones y sus veredictos globales son los mismos que en el test.
6. La ganancia de Granite sobre la base no se encoge del dev al test: dev menos test -0.09 (IC95 -0.58 a 0.43) (B2).
7. Con paráfrasis de las preguntas del test, Granite cambia -0.10 (IC95 -0.34 a 0.10) (B3); la final del S14 sí cae -0.27 (IC95 -0.46 a -0.10).
8. No hay fugas de prompts ni palancas hacia el test: 0 13-gramas compartidos y coseno máximo 0.748 (umbral 0.85) (B5).
9. Señales a vigilar: Granite en T2 del holdout da 3.00 (cumplía en el test) y queda por debajo del 4B en esa tarea (3.58); la ventaja de Granite sobre el 4B no es significativa en el holdout (+0.22 (IC95 -0.14 a 0.54)).
10. Llamadas a APIs de pago: 0 (grep sobre 301 archivos nuevos y proxy del sistema). Incidencia: el proxy del nivel sistema cargó ~/.clave_openai en memoria en E2 sin usarla (sección I).

## A. Documentación

Archivos en `documentos/`: `modelos.json` (tag, digest, parámetros, cuantización, disco, VRAM con contexto 8192, primera línea de la licencia; generado por `arnes/documentos_s17.py`), `entorno.md`, `cronologia.md` y `ejemplos_test.json` (un caso por tarea elegido con regla fija: el de nota de Granite más cercana a su media en la tarea; `arnes/ejemplos_test_s17.py`).

## B1. Holdout fresco

32 casos (8 por tarea), sellado el 2026-11-24 17:22 hora de Colombia (sha256 `aafec09ebc70c901...`), construido por un subagente aparte. Descontaminado contra el dev y el test: coseno máximo 0.818. La sesión principal solo leyó el hash, los conteos y el informe de descontaminación (`holdout/informe_holdout.json`). Se abrió una vez, para B4 y la parte de T1 de C3.

## B2. Optimismo de selección (dev frente a test)

Una hoja del dev (40 casos, 160 ítems, 1 evaluador) con las cuatro configuraciones; el test sale de la hoja del S16 (3 evaluadores).

| Configuración | Dev | Test | Ganancia sobre la base, dev | Ganancia, test | Dev menos test (IC95) |
|---|---|---|---|---|---|
| granite_rec | 4.17 | 3.71 | 1.48 (1.21 a 1.77) | 1.57 (1.14 a 1.97) | -0.09 (-0.58 a 0.43) |
| q35_4b | 3.76 | 3.44 | 1.07 (0.77 a 1.38) | 1.30 (0.86 a 1.75) | -0.23 (-0.78 a 0.30) |
| pila_v2 | 3.46 | 3.17 | 0.77 (0.47 a 1.10) | 1.03 (0.65 a 1.46) | -0.27 (-0.79 a 0.24) |
| base | 2.69 | 2.14 | | | |

Significado: las ganancias no se encogen (todas las diferencias dev menos test tienen IC95 que cruza 0); el nivel baja en todas las configuraciones porque el test es más difícil. El 4B: 3.76 en esta hoja del dev y 3.52 en la hoja del S16 con las mismas salidas (la variación entre hojas es de ese orden); en el test 3.44 (IC95 2.95 a 3.86), con probabilidad bootstrap 0.43 de superar 3.5. Su caída del dev al test se explica por la dificultad del test y la variación entre hojas, no por selección.

## B3. Robustez a la redacción (paráfrasis)

Dos paráfrasis de cada una de las 21 preguntas del test (subagente aparte), corridas con tres configuraciones y calificadas mezcladas con los originales en una hoja (1 evaluador). Cambio = media de las paráfrasis menos el original.

| Configuración | Original | Paráfrasis | Cambio (IC95) |
|---|---|---|---|
| Línea base | 2.14 | 2.29 | +0.15 (IC95 -0.05 a 0.36) |
| Granite recomendada | 3.83 | 3.72 | -0.10 (IC95 -0.34 a 0.10) |
| Final del S14 | 3.24 | 2.97 | -0.27 (IC95 -0.46 a -0.10) |

Granite menos base en el cambio: -0.25 (IC95 -0.52 a 0.01). Significado: Granite no depende de la redacción exacta de las preguntas; la final del S14 sí pierde. Limitación: en Granite y la final del S14 el original es la r1 del test y las paráfrasis son otra corrida, así que el cambio incluye la variación entre corridas (D3).

## B4. Evaluación en el holdout fresco

Una hoja (136 ítems), 3 evaluadores ciegos, mediana por eje; kappa ponderada cuadrática media entre evaluadores: correccion 0.91, viabilidad 0.90, alineacion 0.94. gpt-5-mini no se corrió en el holdout: no hubo autorización del autor en el chat (la regla del S17 lo deja como opcional y solo con autorización).

| Configuración | Media | Corrección | Viabilidad | Alineación | T1 | T2 | T3 | T4 | Cumple S6 | Test S16 |
|---|---|---|---|---|---|---|---|---|---|---|
| granite_rec | 3.54 | 3.69 | 3.62 | 3.31 | 2.96 | 3.00 | 4.21 ✓ | 4.00 ✓ | sí | 3.71 |
| granite_T1 | 3.60 | 3.53 | 3.81 | 3.47 | 3.21 | 3.00 | 4.21 ✓ | 4.00 ✓ | sí |  |
| q35_4b | 3.32 | 3.47 | 3.28 | 3.22 | 2.75 | 3.58 ✓ | 3.25 | 3.71 ✓ | no | 3.44 |
| pila_v2 | 2.82 | 3.12 | 2.75 | 2.59 | 2.67 | 3.08 | 2.79 | 2.75 | no | 3.17 |
| base | 2.55 | 3.03 | 2.41 | 2.22 | 1.83 | 3.12 | 2.83 | 2.42 | no | 2.14 |

✓ = la tarea cumple el umbral S6. granite_T1 = Granite recomendada con la variante de T1 (T2 a T4 idénticos).

- granite_rec menos base: +0.99 (IC95 0.59 a 1.34)
- granite_rec menos pila_v2: +0.72 (IC95 0.38 a 1.03)
- granite_rec menos q35_4b: +0.22 (IC95 -0.14 a 0.54)
- q35_4b menos base: +0.77 (IC95 0.49 a 1.05)
- pila_v2 menos base: +0.27 (IC95 0.05 a 0.49)
- Variante de T1, solo T1 (n 8): media +0.25 (IC95 -0.21 a 0.71); correccion -0.62 (IC95 -1.25 a 0.00); viabilidad +0.75 (IC95 0.25 a 1.25); alineacion +0.62 (IC95 0.00 a 1.25)

Orden en el holdout: granite_rec, q35_4b, pila_v2, base; en el test: granite_rec, q35_4b, pila_v2, base. Veredicto global igual en las cuatro configuraciones: sí. Por tarea, los veredictos de Granite cambian en T2 (cumple en el test, no en el holdout); los demás se mantienen.

## B5. Fugas entre prompts, palancas y test

22 textos de prompts y palancas (L2, L2c, L3, L9, instrucción de T4 y otros) contra preguntas y puntos clave del test: 0 13-gramas compartidos; coseno máximo 0.748 (umbral 0.85, Qwen/Qwen3-Embedding-0.6B). Conceptos de T1 del test en el dev: ver `b5_fugas/fugas_B5.md` (solapamientos de tema, no de pregunta). Dev ampliado de C2: coseno máximo 0.774 contra test, dev y holdout; reaparecen temas (proxy, viewtype) pero ninguna pregunta.

## C1. Diagnóstico de T1

Fuente: 290 ítems de T1 ya calificados (detalle en `c1_diagnostico/diagnostico_T1.md`). Causas en los ítems del test del S16 con media bajo 4 (n 25): omite un punto clave específico 19, error conceptual o fuera de tema 11, ejemplo ausente o no concreto 10, sin compromisos ni costos 6. Longitud (sin rechazos, todas las hojas): respuestas cortas (menos de 155 palabras) 2.75 frente a 3.70 las largas (más de 225). El esquema de ArchIA (investigatorSchema: definición, usos, ejemplos) no pide compromisos ni cuándo no usar. Auditoría ciega de 50 puntos clave del dev: 26 estándar, 20 parcialmente, 4 idiosincráticos. T1-01 (fuera del corpus) da 0 en todas las configuraciones del S16.

## C2. Palancas de T1 en el dev ampliado

Dev de T1 ampliado de 10 a 30 casos (subagente aparte; descontaminado contra test y holdout; sellado). Referencia: Granite recomendada. 1 evaluador por ítem; cada ronda en una hoja con la referencia. Regla prerregistrada (12:38 del 24 nov, antes de medir): adoptar si la media de T1 tiene IC95 con límite inferior mayor que 0 y ningún eje baja más de 0.2.

| Palanca | Media T1 (IC95) | Corrección | Viabilidad | Alineación | p95 por consulta (s) | Cumple |
|---|---|---|---|---|---|---|
| L11 prompt guiado por la rúbrica | +0.56 (IC95 0.38 a 0.72) | -0.33 | +1.30 | +0.70 | 11.2 | no |
| L12 recuperación propia de T1 | +0.01 (IC95 -0.27 a 0.26) | -0.10 | +0.10 | +0.03 | 8.2 | no |
| L13 razonamiento | -0.38 (IC95 -0.60 a -0.18) | -0.07 | -0.67 | -0.40 | 70.4 | no |
| L14 Best-of-N (N 4) | -0.04 (IC95 -0.23 a 0.14) | +0.10 | -0.13 | -0.10 | 26.0 | no |
| L15 250 a 400 palabras | +0.09 (IC95 -0.06 a 0.23) | +0.00 | +0.10 | +0.17 | 7.6 | no |
| Ronda 2: L11 + L12 + L15 | +0.67 (IC95 0.41 a 0.91) | -0.20 | +1.43 | +0.77 | 11.7 | sí |

Referencia: p95 por consulta 7.4 s. L12 se configuró antes de calificar con las páginas de oro del dev: modo hyde, k 6, τ 0.05 (recall de páginas 0.82 frente a 0.65 de L1). L11 sube mucho viabilidad y alineación pero baja la corrección (-0.33, 13 de 30 casos un punto menos: más afirmaciones, alguna imprecisa; `c2_palancas_t1/L11_caida_correccion.json`). La combinación cumple la regla en el límite: corrección -0.200 (el tope es -0.2). Elección registrada el 2026-11-25 01:44 (`decisiones_S17.json`, eleccion_C2), antes de B4 y C3. Todas las palancas tocan solo T1, así que T2 a T4 no cambian. Sin corrección por multiplicidad (5 candidatas y 1 combinación): por eso la confirmación es el holdout.

## C3. T1 del test congelado (tercer uso prerregistrado)

Variante en los 6 casos de T1, 3 repeticiones desde arranque en frío, en una hoja nueva con las salidas de T1 ya existentes. 3 evaluadores, mediana por eje; kappa correccion 0.98, viabilidad 0.99, alineacion 0.98.

| Configuración | Media T1 | Corrección | Viabilidad | Alineación | Cumple S6 | Sin T1-01 |
|---|---|---|---|---|---|---|
| var_T1_r1 | 3.72 | 3.67 | 4.17 | 3.33 | sí | 4.33 |
| var_T1_r2 | 3.72 | 3.50 | 4.17 | 3.50 | sí | 4.40 |
| var_T1_r3 | 3.78 | 3.83 | 4.17 | 3.33 | sí | 4.40 |
| granite_rec | 3.06 | 3.50 | 2.67 | 3.00 | no | 3.67 |
| gpt-5-mini | 3.28 | 3.33 | 3.50 | 3.00 | no | 3.93 |
| q38_27b_techo | 3.22 | 4.17 | 2.50 | 3.00 | no | 3.73 |
| optima_r1 | 1.11 | 1.50 | 1.00 | 0.83 | no | 1.33 |

Primaria (prerregistrada), variante r1 menos Granite recomendada: +0.67 (IC95 0.50 a 0.83); correccion +0.17 (IC95 -0.33 a 0.67); viabilidad +1.50 (IC95 1.17 a 1.83); alineacion +0.33 (IC95 -0.33 a 0.83). Secundaria (media de r1 a r3): +0.69 (IC95 0.52 a 0.85). Desviación estándar entre repeticiones: 0.032. Granite recomendada en esta hoja da en T1 un valor distinto al de la hoja del S16 (variación entre hojas); la comparación válida es la de esta hoja.

Antes y después en los dos conjuntos: holdout 2.96 a 3.21 (+0.25 (IC95 -0.21 a 0.71), n 8); test 3.06 a 3.72 (+0.67 (IC95 0.50 a 0.83), n 6). En el test la corrección no baja; en el holdout sí. Cautelas: n muy pequeño; las hipótesis de C1 se formaron leyendo el test; el dev ampliado comparte temas con T1-06 (B5).

## D. Evaluadores

D1: 20 respuestas de Granite en el test (r1, todas menos T1-01) con cinco perturbaciones, mezcladas con los originales en una hoja (1 evaluador). Original: media 3.80. Cambio perturbada menos original:

| Perturbación | Media (IC95) | Corrección | Viabilidad | Alineación | Bajan / igual / suben |
|---|---|---|---|---|---|
| error conceptual plantado | -0.93 (-1.25 a -0.65) | -1.80 | -0.60 | -0.40 | 20 / 0 / 0 |
| sin compromisos ni costos | -0.63 (-0.87 a -0.38) | -0.25 | -0.95 | -0.70 | 15 / 3 / 2 |
| relleno correcto pero irrelevante | -0.25 (-0.38 a -0.13) | -0.25 | -0.50 | +0.00 | 12 / 7 / 1 |
| respuesta de otro caso | -3.75 (-3.97 a -3.53) | -3.90 | -3.75 | -3.60 | 20 / 0 / 0 |
| truncada a la mitad | -0.43 (-0.60 a -0.27) | +0.05 | -0.85 | -0.50 | 14 / 5 / 1 |

D3: r1, r2 y r3 de Granite en el test, misma hoja: medias 3.62, 3.70, 3.65 (desviación 0.040); diferencia absoluta media por caso entre corridas r1_r2 0.11, r1_r3 0.03, r2_r3 0.08; cumple S6 por corrida: r1 sí, r2 sí, r3 sí.

Significado: el evaluador detecta el error plantado (corrección -1.80), la falta de compromisos (viabilidad -0.95), la respuesta de otro caso (-3.75) y el truncado (viabilidad -0.85, sin castigo en corrección porque lo que queda es correcto). El relleno correcto pero irrelevante casi no se castiga (-0.25), pero tampoco se premia: alargar una respuesta sin contenido no sube la nota. Entre corridas de Granite la variación es pequeña frente a las diferencias entre configuraciones.

D2 (sesgo de longitud, hoja del test del S16, n 126): correlación de Spearman entre longitud y media por tarea: T1 0.46 (IC95 0.14 a 0.71); T2 0.42 (IC95 0.08 a 0.64); T3 0.68 (IC95 0.38 a 0.81); T4 0.84 (IC95 0.64 a 0.96). Por tramos de longitud en T1: corta 2.00, media 2.83, larga 3.56. Dentro de un mismo caso entre configuraciones, rho medio 0.62; con doble centrado (quita el nivel de cada configuración y la dificultad de cada caso) la correlación queda en 0.22. Significado: la longitud se asocia con la nota sobre todo porque las respuestas largas cubren más puntos; el efecto propio de la longitud, una vez descontados configuración y caso, es pequeño.

## E. Nivel sistema (ArchIA en la copia aislada)

E1: en `~/archia_s14/back/src/graph.py` (nunca producción) el nodo evaluador fusiona mensajes consecutivos del asistente antes de llamar al modelo (variable S17_FUSIONAR_ASISTENTE=1; diff en `e_sistema/parche_archia_s17_fusion.diff`).
E2: 21 consultas x 3 corridas con Granite recomendada: 0 errores de 63 (S16 sin el parche: 2 de 21, T4-04, T4-05); latencia por consulta p50 19.68 s, p95 35.45 s, máximo 69.15 s; 5.00 llamadas de chat por consulta, 0 fallidas. Memoria al terminar: r1 20796 MiB, r2 16401 MiB, r3 16401 MiB (en r1 también estaba cargado qwen2.5 7B como traductor de L1; en r2 y r3 las traducciones ya estaban en caché). Por tarea, p50: T1 9.43 s, T2 15.92 s, T3 24.34 s, T4 30.86 s.
E3: L2c y L9 no se montan en el grafo: `local_RAG` atiende T1 y T2 con la misma instrucción (para L2c habría que distinguir la intención de concepto en el clasificador y pasar una instrucción propia de T1 al nodo investigador), y la salida estructurada se pide en modo guiado con `with_structured_output` (json_schema), donde el refuerzo del modo descrito (L9) no aplica. Montar la variante de T1 del S17 exigiría además una recuperación propia de T1 en el servicio y la guía de la rúbrica en el prompt del investigador.
E4 (opcional): Ollama con OLLAMA_NUM_PARALLEL 1, 2 y 4 y 1, 2 y 4 consultas de T2 del dev en vuelo (8 peticiones por nivel):

| NUM_PARALLEL | En vuelo | p50 (s) | p95 (s) | Peticiones por minuto | Tokens de salida por s | Errores |
|---|---|---|---|---|---|---|
| 1 | 1 | 9.05 | 17.12 | 6.48 | 95.6 | 0 |
| 1 | 2 | 12.18 | 33.74 | 5.74 | 94.9 | 0 |
| 1 | 4 | 21.23 | 55.62 | 5.76 | 95.2 | 0 |
| 2 | 1 | 8.73 | 17.07 | 6.53 | 95.1 | 0 |
| 2 | 2 | 10.71 | 24.56 | 8.30 | 144.8 | 0 |
| 2 | 4 | 13.39 | 31.67 | 9.86 | 144.8 | 0 |
| 4 | 1 | 8.99 | 18.75 | 6.07 | 95.0 | 0 |
| 4 | 2 | 11.01 | 24.59 | 8.11 | 142.8 | 0 |
| 4 | 4 | 13.04 | 27.25 | 11.20 | 170.5 | 0 |

VRAM total con el modelo cargado: NUM_PARALLEL 1 6903 MiB, NUM_PARALLEL 2 8175 MiB, NUM_PARALLEL 4 10740 MiB.

## F. Extras

F1 (Granite q8_0) y F3 (ajuste fino por destilación) no se hicieron: el disco tenía 7.1 GB libres (`df -h` del 24 nov), y F1 pide 12 GB libres después de bajar el modelo y F3 35 GB. F2 (taxonomía de errores con un subagente) no se hizo para reservar el uso de subagentes a las calificaciones de B, C y D.

## I. Incidencias y verificación de pagos

- exposición parcial del holdout: El informe final del subagente que construyó el dev ampliado de T1 nombró los dos conceptos del dev que se descartaron por chocar con el holdout (coseno 0.91 y 0.98). Eso deja ver a la sesión principal dos temas de T1 del holdout. No se leyó ningún caso del holdout. Las palancas, la regla de adopción y su código estaban congelados antes (prerregistro de las 12:38, con hashes); nada se diseñó ni se cambió después de esto.
- Un evaluador de B3 leyó por accidente ítems de otro lote de la misma hoja (archivo temporal compartido en el scratchpad); sin llaves ni notas; declaró no usarlos.
- lectura de ~/.clave_openai por un programa (sin llamadas de pago): En E2 (sistema_s17.sh, 24 nov 18:29 a 18:55 hora de Colombia), arnes/proxy_archia.py (código del S10, reutilizado en S14 y S16) cargó en memoria ~/.clave_openai al arrancar, porque lee esa ruta por omisión si OPENAI_KEY_FILE no está definida (log ~/logs/S17/proxy_s17.log: 'clave OpenAI cargada'). Hora de acceso del archivo: 2026-11-24 23:29:13 UTC. La sesión principal no leyó ni imprimió la clave; el proxy no la escribe en ningún log. Ninguna llamada de pago: las 315 peticiones registradas por el proxy en las 3 corridas fueron hacia Ollama local (destino 'ollama'); embeddings locales (nomic-embed-text). Incumple la regla 'no leas ~/.clave_openai' aunque no hubo gasto. Corrección: sistema_s17.sh exporta OPENAI_KEY_FILE=/nonexistent/sin_clave antes de arrancar el proxy (respaldo en ~/logs/S17/sistema_s17.antes_incidencia.sh.txt). Ningún otro guion del S17 usa el proxy.

Llamadas a APIs de pago: 0. Verificación: 301 archivos nuevos de logs y resultados revisados con grep; mencionan api.openai.com: 1 (logs/S17/CONTINUAR_AQUI.antes_s17.md; texto copiado de traspasos anteriores, no llamadas); peticiones del proxy del sistema por destino: {'ollama': 315}. OPENAI_API_KEY en el entorno: no.

## Limitaciones

- Los evaluadores son instancias del mismo modelo (Claude) con la misma rúbrica; no hay calificación humana experta en el S17.
- El holdout tiene 8 casos por tarea y el test 4 a 6: los IC95 por tarea son anchos. En el holdout la subida de T1 con la variante es solo puntual (su IC95 incluye 0).
- Las notas de hojas distintas no se comparan entre sí; las cifras del test del S16 aparecen solo como referencia.
- El holdout y el dev ampliado los redactó Claude (solo evaluación; nada entra a datos de entrenamiento).
