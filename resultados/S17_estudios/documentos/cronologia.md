# Cronología real de las fases, del S10 al S17

Hora de Colombia (UTC-5). Fuentes: encabezados y marcas de estado de `CONTINUAR_AQUI.md` y fecha de modificación del primer
y del último archivo de cada fase en `resultados/`, `~/logs/` y los paquetes `.zip` (la máquina guarda las fechas en UTC; aquí
se pasaron a UTC-5). "Inicio" es el primer archivo o registro de la fase y "fin" el último o el paquete de entrega.

| Fase | Inicio | Fin | Qué se hizo (resumen) | Fuente de las fechas |
|---|---|---|---|---|
| S10 · Benchmark v1 | jue 8 oct 2026, 18:37 | vie 9 oct 2026, 09:21 | Instalación en la L40, 3 SLM × 3 repeticiones, gpt-5-mini por API, juez, índice corregido, nivel sistema; checkpoint el 9 oct a las 8:30 | `resultados/conteo_corpus.json` (primer archivo), último log `~/logs/ollama_serve.log` 08:14, `~/paquete_S10/resultados_S10.zip` 09:21 |
| S12 · Adaptación y mediciones parciales | jue 22 oct, 23:28 | vie 23 oct, 09:33 | 7 variantes de cuantización y modelo, juez v2 (gpt-5), perturbaciones, T5 sale del benchmark | `~/logs/pull_s12.sh` (primero), `~/logs/ollama_s12b.log` (último); sección "Checkpoint S12" |
| S14 · Limpieza, capacidad y configuración óptima | vie 23 oct, 07:51 | vie 23 oct, 09:33 | Techo local (14B a 32B), corrida5-optima r1 a r3 (línea base óptima), cero API | `~/paquete_S10/S14_optima/corrida5-optima-r*` (07:51 a 07:55), `resultados/capacidad_S14/` (08:26 a 09:25), `~/capacidad_S14_descarga.zip` 09:33 |
| S14 · Mejora máxima (primera parte) | jue 29 oct, 22:01 | jue 29 oct, 23:23 | Test congelado, dev de 40 casos, L1 y rondas 1 a 3 de palancas, pila_v1 | `resultados/S14_mejora/test_congelado.sha256` (22:01), `pila_v1.json` (23:23) |
| S14 · Mejora máxima (segunda parte) | jue 5 nov, 23:02 | vie 6 nov, 04:11 | Rondas 4 a 6 (L4, L2b, L8, L6, L7), pila_v2, test con 3 evaluadores, nivel sistema, RESULTADOS_S14 | `resultados/S14_mejora/dev/contextos_ref_L2b.json` (23:02), `~/paquete_S10/S14_mejora_resultados.zip` (04:11); sección "Estado final del S14 (6 nov, 04:00)" |
| S16 · Entrega final (barrido) | vie 6 nov, 08:06 | vie 6 nov, 10:24 | Barrido de modelos nuevos (qwen3.5 4B y 9B, Granite 4.2 8B, qwen3.8 27B), L2c, L9 y L10 | primer archivo de `resultados/S16_final/barrido/` (08:06), `~/logs/S16_final/cola_pila_s16.log` (10:24) |
| Pausa | vie 6 nov, 10:24 | dom 22 nov, 15:10 | Sin archivos nuevos en `resultados/` ni en `~/logs/` | conteo de archivos modificados por día |
| S16 · Cierre de resultados | dom 22 nov, 15:10 | lun 23 nov, 00:11 | Dev y test del 27B, hoja del dev de finalistas, prerregistro, test de Granite y el 4B (3 evaluadores), nivel sistema, evaluador gpt-5 (126 llamadas, USD 1.19), métricas por tarea | sección "Cierre S16" (15:10), `~/S16_final_descarga.zip` y `~/paquete_S10/paquete_S16.zip` (00:11) |
| S17 · Estudios finales | mar 24 nov, 12:20 | en curso (tope: vie 27 nov, 12:00) | Sobreajuste (holdout fresco, encogimiento dev a test, paráfrasis, fugas), subir T1, evaluadores, nivel sistema | `~/logs/S17/bitacora.log` |

Notas:
- El S14 de mejora tuvo dos tramos de trabajo (29 oct y 5 a 6 nov). Entre el 30 oct y el 5 nov no hay archivos nuevos.
- El S16 también tuvo dos tramos (6 nov y 22 a 23 nov). La entrega del proyecto es el lunes 30 nov.
- Las fechas de modificación pueden correrse si un archivo se reescribió después (por ejemplo, `resultados/corrida3-S10-r*`
  tiene archivos tocados el 22 oct por el S12); por eso cada fase usa los archivos propios de su carpeta.
