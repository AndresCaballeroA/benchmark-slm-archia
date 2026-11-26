# CONTINUAR AQUÍ · Estudios S17 (desde el martes 24 de noviembre de 2026, 12:20 hora de Colombia)

> Pedido del autor (24 nov): "ESTUDIOS FINALES (S17): SUBIR T1 Y DESCARTAR SOBREAJUSTE". TOPE DURO: viernes 27 nov, 12:00
> hora de Colombia (`TZ='<-05>5' date`). Entrega parcial: jueves 26 nov, 12:00 (`~/S17_parcial.zip`). Final: `~/S17_descarga.zip`.
> Cero dinero: ninguna API de pago, NO leer ~/.clave_openai, OPENAI_API_KEY sin definir (única excepción posible: gpt-5-mini en
> el holdout, B4, solo con autorización explícita del autor en el chat). El S16 está cerrado y no se toca.
> Todo en `resultados/S17_estudios/`; código nuevo en `arnes/`; logs en `~/logs/S17/` (bitácora: `~/logs/S17/bitacora.log`).
> Prioridad si no alcanza: C1 y C2, B1 y B4, B2 y B3, C3, D, E, F.

## ESTADO S17 (2026-11-25 06:46 hora de Colombia) · leer primero
- TODO lo obligatorio está hecho: A, B1 a B5, C1 a C3, D1 a D3, E1, E2, E3 (párrafo), E4. F1 y F3 imposibles por disco
  (7.0 GB libres); F2 no se hizo. Informe: `resultados/S17_estudios/RESULTADOS_S17.md` y `analisis_s17.json`, generados por
  `arnes/informe_s17.py` (regenerar con `~/venv_slm/bin/python arnes/informe_s17.py` si cambia algún análisis).
- T1: variante L11+L12+L15 (`c2_palancas_t1/cfg_L11_L12_L15.json`). Dev +0.67 (IC95 0.41 a 0.91); holdout +0.25 (IC95 -0.21
  a 0.71, n 8; corrección -0.63); test +0.67 (IC95 0.50 a 0.83, n 6; 3.06 a 3.72, cumple S6 en T1).
- Sobreajuste: no en lo global (holdout Granite 3.54, mismo orden y veredictos que el test; B2, B3, B5 limpios). Vigilar T2
  de Granite en el holdout (3.00).
- Paquetes: `~/S17_parcial.zip` y `~/S17_descarga.zip` (resultados/S17_estudios, arnes nuevos o cambiados, ~/logs/S17,
  CONTINUAR_AQUI.md). Llamadas a APIs de pago: 0. Incidencia: proxy_archia.py cargó ~/.clave_openai en E2 (corregido).
- Nada corre en la GPU. El S16 no se tocó.

## Estado (se actualiza)
- 24 nov 12:21: máquina recién reiniciada; GPU libre; 11 GB libres; Ollama 0.40.2 arrancado en frío; digests Granite
  f586c02fdecd y 4B d8b0f5e9760c iguales al S16. Skywork (selector de L7) bajado otra vez (revisión e51ea3e): 7.1 GB libres.
  F1 (q8_0, pide 12 GB libres tras el pull) y F3 (35 GB) no caben hoy.
- A HECHO (12:45): `documentos/modelos.json` (`arnes/documentos_s17.py`), `entorno.md`, `cronologia.md`, `ejemplos_test.json`
  (`arnes/ejemplos_test_s17.py`, regla fija: caso de nota de Granite más cercana a su media de la tarea).
- B1 en curso: subagente aparte construye y sella `holdout/holdout_fresco.jsonl` (32 casos, 8 por tarea). LA SESIÓN PRINCIPAL
  NO LEE SU CONTENIDO: solo `holdout_fresco.sha256` e `informe_holdout.json`. Se abre una vez (B4 y C3).
- B3: paráfrasis hechas (`b3_parafrasis/parafrasis_test.jsonl`, 42, subagente). Cola `~/logs/S17/cola_b3.sh` (log
  `cola_b3.log`): traducción (copia de la caché en `S17_estudios/traducciones_s17.json`, variable RAG_TRADUCCIONES),
  contextos L1 y base, corridas base_local (originales + paráfrasis), granite_rec_par, pila_v2_par.
- B2: hoja ciega del dev `b2_encogimiento/calif/` (160 ítems: base, pila_v2, granite_rec, q35_4b; 6 lotes, semilla 20261124),
  6 evaluadores ciegos escriben `calif_loteN.json`. Si se corta, relanzar solo los lotes que falten.
- Cambios de código: `descontaminar_s14.py` acepta rutas en `--contra`; `rag_s14.py` lee RAG_TRADUCCIONES (si no, la del S14).
- LECCIÓN repetida: `pkill -f` con un patrón que aparece en el propio comando mata el shell (pasó con la descarga de Skywork).
- 12:40 B2 HECHO (`b2_encogimiento/analisis_b2.json`, `arnes/b2_encogimiento_s17.py`): ganancia sobre la base, dev frente a
  test: Granite +1.48 y +1.57 (encogimiento -0.09, IC95 -0.58 a 0.43); pila_v2 +0.77 y +1.03; 4B +1.07 y +1.30. El nivel
  baja en todas (test más difícil), la ventaja no. 4B: 3.76 en esta hoja del dev (3.52 en la del S16), test 3.44.
- C1 HECHO: `c1_diagnostico/diagnostico_T1.md` (+ `t1_items.jsonl`, `c1_cifras.json`, `auditoria_puntos_clave_T1.json`).
- B5 HECHO: `b5_fugas/fugas_B5.md` y `auditoria_fugas.json` (0 13-gramas, 0 6-gramas, coseno máx 0.75).
- D2 HECHO: `d_evaluadores/d2_longitud.json` (`arnes/d2_longitud_s17.py`).
- Prerregistro de C2, B4 y C3 en `S17_estudios/decisiones_S17.json` (12:38, antes de medir nada de T1).
- Palancas nuevas en `correr_s14.py`: prompt_t1 (L11), largo_t1 (L15), contextos_t1 y sin_contexto_t1 (L12); L12 en
  `arnes/contextos_t1_s17.py` (+ `c2_elegir_l12_s17.py`). L13 = sin reasoning_effort none, tope 8192, CTX 16384. L14 = bon T1.
- E1 HECHO (código): `~/archia_s14/back/src/graph.py` fusiona AIMessage consecutivos en evaluator_node si
  S17_FUSIONAR_ASISTENTE=1 (diff en `e_sistema/parche_archia_s17_fusion.diff`; respaldo `~/logs/S17/graph.antes_s17.py.txt`).
- COLA DE GPU `~/logs/S17/cola_gpu.sh` (log `cola_gpu.log`): espera B3; luego `b4_correr_holdout.sh` (holdout, 4 configs,
  sin imprimir contenido) y `c2_correr_dev.sh` (dev ampliado T1: ref, L11, L15, L12, L14, L13) según estén sellados; luego
  `sistema_s17.sh 1..3` (E2). Si se corta: ver qué carpetas quedaron completas y relanzar solo lo que falte.
- Subagentes en curso: B1 (holdout), dev ampliado de T1 (espera el sello del holdout), perturbaciones de D1.
- 12:47 a 17:20: SE AGOTÓ EL LÍMITE DE USO de Claude (5 horas); los subagentes se cortaron y se reanudaron a las 17:20.
  Para no repetirlo: pocas llamadas largas, sin sondeos; calificaciones repartidas por ventanas de 5 horas (prioridad C2, B4).
- 17:22 B1 HECHO: holdout sellado (sha256 aafec09e...; 32 casos, 8 por tarea, 16 es/16 en; 12 de preguntas de los libros;
  0 descartados, coseno máx 0.818). NO LEER `holdout_fresco.jsonl`, `traducciones_s17.json` (ya trae preguntas del holdout)
  ni el generador del subagente en el scratchpad.
- B3 corridas HECHAS (base_local 97.1%, granite_par 100%, pila_v2_par 98.9%); hoja `b3_parafrasis/calif` (189 ítems, 7 lotes,
  semilla 20261126) en calificación. Análisis: `arnes/b3_parafrasis_s17.py`.
- D: perturbaciones listas (`d_evaluadores/perturbaciones_redactadas.json`); hoja `d_evaluadores/calif` (163 ítems, 6 lotes,
  r1 a r3 + 5 perturbaciones × 20) armada con `arnes/hoja_d_s17.py`, SIN calificar aún. Análisis: `arnes/d_analisis_s17.py`.
- Análisis listos para cuando haya notas: `c2_analisis_s17.py`, `b4_holdout_s17.py`.
- B3 HECHO (`b3_parafrasis/analisis_b3.json`): paráfrasis menos original: base +0.15 (IC95 -0.05 a 0.36), Granite -0.10
  (-0.34 a 0.10), pila_v2 -0.27 (-0.46 a -0.10).
- 24 nov 18:28: corridas del holdout (4 configs, 80 filas cada una) y de C2 (ref, L11, L15, L12, L14, L13; 60 filas cada una)
  HECHAS. L12 elegida antes de calificar: modo hyde, k 6, τ 0.05 (`c2_palancas_t1/eleccion_L12.json`).
- Hoja C2 ronda 1: `c2_palancas_t1/calif_r1/` (180 ítems, 6 lotes, semilla 20261124), 6 evaluadores ciegos (se cortaron por
  el límite de uso a las 18:31; reanudados a las 22:10). Siguiente: `c2_analisis_s17.py --hoja c2_palancas_t1/calif_r1
  --ref ref --salida c2_palancas_t1/analisis_r1.json`; ronda 2 si 2 o más palancas suben en lo puntual.
- Guion listo para la variante: `~/logs/S17/variante_t1_correr.sh <cfg_variante_del_dev.json> holdout|test` (holdout: T1
  con etiqueta granite_T1var en `b4_holdout_eval/`; test: 3 repeticiones en `c3_test_t1/var_T1-rN`).
- 25 nov 22:30: C2 ronda 1 ANALIZADA (`c2_palancas_t1/analisis_r1.json`): ninguna cumple. L11 +0.556 (IC95 0.378 a 0.722)
  pero corrección -0.333 (tope -0.2); L15 +0.089; L12 +0.011; L14 -0.044; L13 -0.378. Ronda 2 (prerregistrada) L11+L12+L15
  CORRIDA (`c2_palancas_t1/L11_L12_L15`); hoja `c2_palancas_t1/calif_r2/` (60 ítems, 2 lotes) ARMADA SIN CALIFICAR.
  SIGUIENTE: 2 evaluadores ciegos (instrucción de `instruccion_evaluador_s17.md`, temporales con nombre del lote), luego
  `c2_analisis_s17.py --hoja c2_palancas_t1/calif_r2 --ref ref --salida c2_palancas_t1/analisis_r2.json`. Si cumple:
  registrar la elección en decisiones_S17.json y correr `~/logs/S17/variante_t1_correr.sh c2_palancas_t1/cfg_L11_L12_L15.json holdout`
  (y `test` para C3). Si no: B4 sin variante y C3 no se corre. Luego hoja B4 (3 evaluadores) y D.
- 25 nov 01:44: C2 ronda 2: L11+L12+L15 +0.667 (IC95 0.411 a 0.911), corrección -0.200 (EN EL LÍMITE), CUMPLE. Elección
  registrada en decisiones_S17.json (eleccion_C2) antes de B4 y C3. INCIDENCIA registrada: proxy_archia.py cargó
  ~/.clave_openai en E2 (0 llamadas de pago); corregido en sistema_s17.sh.
- 01:52: variante corrida en holdout (`b4_holdout_eval/granite_T1var`, 8 casos de T1) y test (`c3_test_t1/var_T1-r1..r3`).
  Hojas: B4 `b4_holdout_eval/calif` (136 ítems, 5 lotes) en calificación con 3 evaluadores (calif_e{A,B,C}_loteN.json; si se
  cortan, reanudar los que falten); C3 `c3_test_t1/calif` (42 ítems, 2 lotes) ARMADA, sin calificar (3 evaluadores, mismos
  nombres de archivo). Análisis: `arnes/b4_holdout_s17.py`, `arnes/c3_analisis_s17.py`. Después: D (hoja armada).
- B4 HECHO (`b4_holdout_eval/analisis_b4.json`, 3 evaluadores, kappa 0.90 a 0.94): holdout Granite 3.542 (cumple S6),
  4B 3.323, pila_v2 2.823, base 2.552; mismo orden y veredictos globales que el test. Variante T1 en holdout: +0.25 (IC95
  -0.208 a 0.708, n 8), corrección -0.625. C3 en calificación (6 evaluadores: calif_e{A,B,C}_lote{1,2}.json); luego
  `arnes/c3_analisis_s17.py`. Después: D (hoja `d_evaluadores/calif`, 6 lotes, 1 evaluador, `arnes/d_analisis_s17.py`).
- C3 HECHO (`c3_test_t1/analisis_c3.json`): T1 del test en una hoja nueva: Granite 3.056 frente a variante 3.722 (r1),
  +0.667 (IC95 0.5 a 0.833), cumple S6 en T1; repeticiones 3.722, 3.722, 3.778. Holdout más modesto (+0.25, n.s.).
  B5: adenda del dev ampliado en `b5_fugas/fugas_B5.md`. D en calificación (6 lotes, `d_evaluadores/calif`).
- E4 HECHO (`e_sistema/e4_concurrencia/`): NUM_PARALLEL 4 con 4 en vuelo duplica el caudal (11.2 frente a 5.76 pet/min).
- E2 HECHO (`e_sistema/analisis_E2.json`, `arnes/e2_sistema_s17.py`): 0 errores en 63 consultas con el parche E1; p50
  19.68 s, p95 35.45 s.

---

# CONTINUAR AQUÍ · Cierre de resultados S16 (desde el domingo 22 de noviembre de 2026, 15:10 hora de Colombia)

> Pedido del autor (22 nov): "CIERRE DE RESULTADOS DEL S16, CON TOPE DURO". Tope: miércoles 25 de noviembre, 23:59 hora de
> Colombia (`TZ='<-05>5' date`); a esa hora se detiene todo, se documenta y se empaqueta. Entrega del proyecto: lunes 30 nov
> (tesis, póster y sustentación las hace el autor fuera de esta máquina; NO hacer presentación ni Word).
> Cero dinero: ninguna API de pago, no leer ni crear ~/.clave_openai, gpt-5-mini = salidas guardadas del S10.
> El ajuste fino NO se hace (Granite con L2c dio 4.23 en el dev; la condición era < 3.5). Pipeline en `ft/ESTADO_FT.md` como trabajo futuro.
> Prioridad si no alcanza: pasos 2 a 5 con Granite y el 4B; luego el 27B; luego el nivel sistema.

## Cierre S16 · ESTADO FINAL (22 nov, 22:15 hora de Colombia) · leer primero
- LOS 6 PASOS ESTÁN HECHOS (antes del tope del miércoles 25). Llamadas a APIs de pago: 126, USD 1.19, solo el evaluador gpt-5 autorizado (ver `analisis_s16.json`,
  sección `api_de_pago`).
- Entregables: `resultados/S16_final/RESULTADOS_S16.md` y `analisis_s16.json` (los escribe `arnes/informe_s16.py` desde los
  archivos; para regenerar: `~/venv_slm/bin/python arnes/informe_s16.py`), esta sección y `~/S16_final_descarga.zip`
  (`python3 ~/logs/S16_final/empaquetar_s16.py`). Sin presentación ni Word (los hace el autor).
- Recomendada: Granite 4.2 8B (8.79B, clase 8B con salvedad) con la combinación del S16. Test: 3.71 (3.86, 3.67, 3.62),
  cumple calidad S6; validez 138/138; nivel sistema p95 44.58 s, 2 de 21 consultas con error (T4-04 y T4-05: la plantilla
  de Granite en Ollama rechaza dos mensajes del asistente seguidos que arma el agente evaluador de ArchIA).
  Alternativa 4B 3.44 (no cumple); techo 27B 4.02; gpt-5-mini 4.05; final S14 3.17; línea base 2.14.
- Modelos instalados ahora: granite4.2:8b-q4_K_M, qwen3.5:4b-q4_K_M, qwen2.5:7b-instruct-q4_K_M (traductor de L1),
  nomic-embed-text. El 27B se borró (`resultados/S16_final/modelos_borrados.json`).
- Pendiente opcional (no pedido): variante del nivel sistema que fusione mensajes del asistente consecutivos antes de
  llamar al modelo, para ver si desaparecen los 2 errores de T4.
- 22 nov 22:45: el autor entregó una clave de OpenAI (en ~/.clave_openai, permisos 600; NUNCA imprimirla ni copiarla) y
  autorizó UN uso con tope de USD 5: gpt-5 como evaluador ciego de otra familia sobre la hoja del test.
  Hecho: `arnes/evaluador_gpt_s16.py` (126 llamadas, USD 1.19, registro `test_final/calif_gpt/registro_llamadas.jsonl`)
  y `arnes/acuerdo_gpt_s16.py` (`test_final/analisis_gpt_s16.json`): kappa frente a la mediana Claude 0.88, 0.87, 0.91;
  mismo orden de las 6 configuraciones; Granite 3.83 con gpt-5 (cumple). Con gpt-5 dejan de ser significativas las
  brechas con gpt-5-mini y el 27B, y pasa a serlo la ventaja sobre el 4B. Integrado en RESULTADOS_S16.md (sección 5b).
  Llamadas a APIs de pago del cierre: 126 (USD 1.19). Cualquier otro uso de la clave requiere nueva autorización.
- 23 nov: métricas por tarea de las 3 configuraciones locales del S16 (27B, Granite, 4B: calidad por eje, media gpt-5,
  validez, fallos y latencia p50/p95) con `arnes/por_tarea_s16.py` -> `test_final/metricas_por_tarea_s16.json`;
  integradas en RESULTADOS_S16.md (sección 5c). Paquete completo en la carpeta base: `~/paquete_S10/paquete_S16.zip`
  (`~/venv_slm/bin/python ~/logs/S16_final/empaquetar_paquete_s16.py`): todo `resultados/S16_final`, las entradas de las
  comparaciones (`S14_mejora/test_final`, `S14_optima/corrida5-optima-r*`), arnés, conjunto de evaluación, logs y este
  archivo, con `LEEME_S16.txt`; sin pesos ni claves (comprobado). Sin llamadas nuevas de pago.

## Plan (hora de Colombia)
1. 27B (hasta lun 23, 14:00): reanudar la descarga, verificar (list, /api/show, ps al 100% GPU), correr el dev con la pila
   del S16. Corte: si a esa hora no corre en el dev o no cabe al 100% en GPU, se borra y queda "no medido: disco o GPU".
2. Hoja ciega del dev (lun 23), 1 evaluador por ítem: gr_s16 (Granite pila S16), gr_l2c (ancla, ya 4.23), q35_s16 (4B pila
   S16), q38_s16 (27B pila S16, si alcanzó).
3. Decisiones prerregistradas con fecha en `resultados/S16_final/decisiones_S16.json` ANTES del test (L9 y L10 se quedan si
   suben la validez sin bajar ningún eje más de 0.2; recomendada Granite clase 8B con salvedad de 8.79B; alternativa 4B;
   techo 27B). Configuraciones congeladas con hash del código.
4. Test (mar 24): 27B primero (si se midió) y `ollama rm`; luego pull de Granite y 4B con las mismas etiquetas y digests;
   test de 21 casos × 3 repeticiones con `~/logs/S16_final/test_s16.sh`; memoria con medir_memoria.py.
5. Hoja ciega del test (mié 25), 3 evaluadores, mediana por eje: optima r1, final S14, recomendada, alternativa, 27B, gpt-5-mini.
6. Nivel sistema (si alcanza). Entrega: RESULTADOS_S16.md, analisis_s16.json, sección "Cierre S16", ~/S16_final_descarga.zip.

## Estado
- 22 nov 15:13: máquina reiniciada, nada corriendo. GPU L40 24 GB libre. Ollama 0.40.2 arrancado en frío.
  La descarga del 27B NO reaprovechó los blobs (Ollama los descartó y bajó desde cero, unos 60 MB/s).
  Cola: `~/logs/S16_final/dev_27b_pila_s16.sh` (log `dev_27b_pila_s16.log`): espera el pull, verifica en
  `resultados/S16_final/verificacion_27b.txt` y corre el dev en `barrido/qwen3.8-27b-q4_K_M@pila_s16/dev-r1`.
- Métricas del runner ya disponibles en el dev: 4B pila S16 validez 98.9% (1 fallo al primer intento de 90), consulta p95
  13.06 s; Granite pila S16 validez 97.8%, p95 24.77 s; Granite L2c 95.6%, p95 24.46 s.
- 22 nov 15:21: 27B instalado y verificado (`resultados/S16_final/verificacion_27b.txt`): digest 25b843619e94 (el mismo del
  6 nov), 27.3B (27320697856), Q4_K_M, 16 GB, 100% GPU, CONTEXT 8192, 17.5 GB en la GPU.
  Primer intento del dev fallido: el calentamiento del runner corta a 180 s y la carga del 27B desde el disco tarda hoy
  unos 280 s (el 6 nov tardaba de 29 a 78 s). Carpeta movida a `barrido/qwen3.8-27b-q4_K_M@pila_s16/intento1_timeout_calentamiento`.
  Segundo intento: `~/logs/S16_final/dev_27b_precarga.sh` (arranque en frío + precarga con curl, 280.0 s; luego el runner).
  Para el test del 27B: `PRECARGA=1 ~/logs/S16_final/test_s16.sh <cfg> q38_27b_techo qwen3.8:27b-q4_K_M`
  (usa `~/logs/S16_final/correr_precarga.sh`). Granite y 4B siguen con `correr_dev.sh`, como en su dev.
- 22 nov 18:00: el contenedor se reinició hacia las 17:39 (Jupyter arrancó a las 22:39 UTC) y cortó el segundo intento en el
  caso 10 de 40 (carpeta movida a `.../qwen3.8-27b-q4_K_M@pila_s16/intento2_cortado_reinicio_contenedor`, log
  `dev_27b_precarga.intento2.log`). El 27B sigue instalado. 18:00: tercer intento con el mismo `dev_27b_precarga.sh`
  (log `dev_27b_precarga.log`, salida en `dev-r1`). El runner no reanuda: si se corta otra vez, se relanza completo.
- Paso 2: hoja en `resultados/S16_final/calif_finalistas/` con gr_s16 = `granite4.2-8b-q4_K_M@sin+L2c+L9+L10`, gr_l2c =
  `granite4.2-8b-q4_K_M@sin+L2c+descrito` (el ancla de 4.23, calificada en calif_barrido2), q35_s16 =
  `qwen3.5-4b-q4_K_M@pila_s16`, q38_s16 = `qwen3.8-27b-q4_K_M@pila_s16` (todas en `dev-r1`).
- 22 nov 18:22: PASO 1 HECHO. Dev del 27B completo (`dev-r1`, 100 filas en 1163.4 s, precarga 137.5 s, 100% GPU de
  principio a fin, 17.5 GB). Runner en el dev: 27B validez 100% (0 reintentos), consulta p95 53.8 s; Granite S16 97.8%,
  24.77 s; Granite L2c 95.6%, 24.46 s; 4B S16 98.9%, 13.06 s.
- 22 nov 18:23: prerregistro del techo (`decisiones_S16.json`, sección `prerregistro_techo_27b`, con config y hashes)
  ANTES de su test; su config no depende de la calificación del dev. 18:23: test del 27B en marcha
  (`PRECARGA=1 test_s16.sh ... q38_27b_techo`, log `~/logs/S16_final/test_q38_27b_techo.log`, salidas
  `test_final/q38_27b_techo-r1..r3`). Al terminar: `registrar_borrado.py` + `ollama rm qwen3.8:27b-q4_K_M` y anotar en
  `resultados/S16_final/modelos_borrados.json`; luego pull de Granite (f586c02fdecd) y 4B (d8b0f5e9760c).
- 22 nov 18:25: PASO 2 en calificación. Hoja `calif_finalistas/` (160 ítems, 6 lotes, semilla 20261122), 6 evaluadores
  ciegos (uno por lote) con `resultados/S16_final/instruccion_evaluador_s16.md`. Escriben `calif_loteN.json`. Si se corta,
  relanzar solo los lotes sin `calif_loteN.json` completo. Al terminar: `python arnes/finalistas_s16.py` (comparaciones
  pareadas y `calidad_finalistas.json`) y `python arnes/prerregistro_s16.py` (paso 3).
- 22 nov 18:28: PASOS 2 Y 3 HECHOS. Dev (misma hoja, 160 ítems, `calif_finalistas/calidad_finalistas.json`): Granite L2c
  4.125 (ejes 4.125, 4.075, 4.175); Granite S16 4.067 (4.15, 3.90, 4.15); 4B S16 3.517 (3.60, 3.425, 3.525); 27B S16 4.325
  (4.425, 4.275, 4.275). Pareadas: S16 menos L2c en Granite −0.058 (IC95 −0.184 a 0.067), viabilidad −0.175 (−0.35 a
  −0.025); 4B menos Granite S16 −0.55 (−0.808 a −0.267); 27B menos Granite S16 +0.258 (0.058 a 0.475).
  Regla: L9 y L10 SE QUEDAN (validez 95.6% a 97.8%, ningún eje baja más de 0.2). Prerregistro en `decisiones_S16.json`
  (`prerregistro_cierre`, 23:28 UTC) y `config_final_S16.json`: recomendada Granite con `cfg_granite_sin_L2c_L9_L10.json`
  (etiqueta de test `granite_rec`), alternativa 4B (`q35_4b_alt`), techo 27B (`q38_27b_techo`).
- 22 nov 18:30: colas de GPU en marcha (setsid nohup, logs en `~/logs/S16_final/`):
  1. `test_q38_27b_techo.log`: test del 27B (3 repeticiones).
  2. `cola_test_final.sh` (log `cola_test_final.log`): espera el 27B, mide su memoria, lo registra y borra
     (`resultados/S16_final/modelos_borrados.json`), pull de Granite y 4B con verificación del digest
     (`test_final/verificacion_modelos_test.txt`), test de `granite_rec` y `q35_4b_alt`, memoria (`test_final/memoria_modelos.json`).
  3. `cola_sistema_s16.sh` (log `cola_sistema_s16.log`): después, `sistema_s16.sh granite_rec` (nivel sistema en
     ~/archia_s14, salida `resultados/S16_final/sistema/`). Parche de la copia: `S16_EXTRA_BODY` en llm_factory.py
     (`resultados/S16_final/parche_archia_s16.diff`); L2c y L9 no se montan en el grafo (ver comentario del script).
  Si el contenedor se reinicia: ver qué carpetas `test_final/<etq>-rN` quedaron completas (CSV con 46 filas de tarea) y
  relanzar desde ahí; el 27B ya no se puede repetir si se borró.
- 22 nov 21:30: el test del 27B terminó a las 18:55 (3 de 3 repeticiones: validez 100%, 0 reintentos, consulta p95
  58.4 a 58.5 s, primer token p50 854 a 894 ms; precarga 76 a 85 s). La cola quedó esperando 2.5 h sin motivo: su
  `pgrep -f "test_s16.sh .*q38_27b_techo"` coincidía con la línea de comando del shell que la lanzó, que seguía vivo.
  Se mató ese shell a las 21:29 y la cola siguió sola: memoria del 27B 17.05 GB (100% GPU, contexto 8192,
  `test_final/memoria_q38_27b_techo.json`), borrado a las 02:31 UTC (`modelos_borrados.json`), 19 GB libres, pull de
  Granite en curso. LECCIÓN: en las colas, esperar por un archivo o un PID, nunca con `pgrep -f` sobre un texto que
  aparezca en el comando que lanza la cola.
- 22 nov 21:50: tests hechos de q38_27b_techo (r1 a r3) y granite_rec (r1 a r3: validez 100%, 0 reintentos, consulta
  p95 23.45 a 23.55 s); q35_4b_alt en curso (r1: 97.8%, 1 reintento, p95 11.87 s). Digests verificados iguales al dev
  (`test_final/verificacion_modelos_test.txt`; ojo: Ollama informa 4.2B para el 4B y Hugging Face 4.66B).
  PASO 5 en calificación: hoja `test_final/calif/` (126 ítems = 6 configs × 21, 5 lotes, semilla 20261123), 15
  evaluadores ciegos (A, B y C por lote) escriben `calif_e{A,B,C}_lote{1..5}.json`. Si se corta: relanzar solo los que
  falten. Al terminar: `arnes/final_s14.py --dir ../resultados/S16_final/test_final/calif ...`.
- 22 nov 22:00: PASOS 4 Y 5 HECHOS. Tests completos (3 × 21 casos cada uno): granite_rec, q35_4b_alt, q38_27b_techo.
  Memoria: Granite 6.68 GB, 4B 3.34 GB, 27B 17.05 GB (100% GPU, contexto 8192). Hoja del test calificada (126 ítems ×
  3 evaluadores, `test_final/calif/`), análisis `test_final/analisis_test_s16.json` (`~/logs/S16_final/analisis_test_s16.sh`):
  optima_r1 2.143; final S14 3.175; Granite rec 3.714 (3.857, 3.667, 3.619: CUMPLE S6 en calidad, validez 138/138,
  p95 23.55 s); 4B alt 3.444 (no cumple: media < 3.5; validez 97.83%); 27B 4.016; gpt-5-mini 4.048.
  Pareadas: rec − base +1.571 (1.159 a 1.968); rec − final S14 +0.540 (0.222 a 0.857); rec − gpt-5-mini −0.333
  (−0.540 a −0.111); rec − 4B +0.270 (−0.079 a 0.635); rec − 27B −0.302 (−0.524 a −0.063). Kappa media 0.962, 0.964,
  0.979 (S14: 0.966, 0.955, 0.977); sin justificaciones idénticas entre evaluadores. T1 no cumple en ningún modelo
  (Granite 3.167, gpt-5-mini 3.278). Nivel sistema en curso (`cola_sistema_s16.log`).
- Paso 5 (referencia): hoja del test con optima_r1 y gpt-5-mini de `S14_mejora/test_final/entradas/`, pila_v2-r1
  de `S14_mejora/test_final/`, y `S16_final/test_final/{granite_rec,q35_4b_alt,q38_27b_techo}-r1`; 3 evaluadores por
  ítem; `arnes/final_s14.py` para mediana, kappa e IC95.
- Paso 3 (referencia): `arnes/prerregistro_s16.py [--sin-27b]` (lee
  `calif_finalistas/comparacion_gr_l2c_vs_gr_s16.json`, escribe la sección `prerregistro_cierre` en `decisiones_S16.json`
  y `config_final_S16.json` con hashes). Digests del dev: Granite f586c02fdecd, 4B d8b0f5e9760c.

---

# CONTINUAR AQUÍ · Entrega final S16 (desde el 6 de noviembre de 2026, 08:00 hora de Colombia)

> Pedido del autor (6 nov): "Procede a trabajar en la entrega final, corre todo lo necesario para lograr el mejor resultado
> posible, si es necesario correr un modelo con más B de parámetros". Entrega final: viernes 20 de noviembre.
> Llamadas de pago: solo si son estrictamente necesarias (hasta ahora 0). Todo en `resultados/S16_final/`; logs en `~/logs/S16_final/`.

## Plan
1. Barrido de modelos nuevos con la pila_v1 (L1 + L2 en T1 y T2 + L3 en T4) en el dev, dos modos: `sin` (reasoning_effort
   none, contexto 8192, tope 2048) y `pensar` (razonamiento por defecto, contexto 16384, tope 8192). Cola:
   `~/logs/S16_final/barrido_modelos.sh` (log `barrido_modelos.log`), salidas en `resultados/S16_final/barrido/<modelo>@<modo>/dev-r1`.
   - Catálogo S6 (1 a 8B): qwen3.5:4b-q4_K_M, granite4.2:8b-q4_K_M. Justo fuera (9B): qwen3.5:9b-q4_K_M.
   - Techo local: qwen3.8:27b-q4_K_M (18 GB, Apache-2.0, agosto de 2026).
   - Licencias verificadas en Hugging Face: Qwen3.5, Qwen3.8 y Granite 4.2 Apache-2.0. Gemma 4 sin confirmar: fuera.
   - Ollama 0.40.2 los carga; por /v1 `reasoning_effort: "none"` apaga el razonamiento (`low` y `think:false` no hacen nada);
     el razonamiento llega aparte (campo reasoning), el contenido queda limpio. Humo: qwen3.5:4b con razonamiento,
     validez 4 de 4, consulta p95 86 s en el arnés (cerca del tope de 113 s).
2. Calificar el barrido en el dev (evaluador ciego, misma hoja con vigente_v2 = qwen2.5 7B) y elegir: mejor modelo del
   catálogo y mejor modelo local (techo), con su modo. Revisar palancas sobre el elegido (L7, L2 en T3 y T4).
3. Ajuste fino del elegido del catálogo con maestro qwen3.8:27b si sigue bajo 3.5 en el dev y hay disco.
4. Test final (3 evaluadores, una sola hoja): línea base óptima, final del S14 (qwen2.5 pila_v2), final del catálogo, techo
   local y gpt-5-mini. Nivel sistema con la configuración final. Informe y presentación del S16.

## Estado (6 nov, 09:15 hora de Colombia)
- Fase 1 del barrido hecha y calificada (`resultados/S16_final/calif_barrido1/`, `decisiones_S16.json`): en el dev, qwen2.5 7B
  3.41; qwen3.5 4B 3.71; qwen3.5 9B 3.85; **Granite 4.2 8B 4.00** (catálogo S6); qwen3.8 27B 4.08. Validez en descrito bajo
  98.5% en los nuevos pequeños. Granite falla en T1 solo en 2 casos fuera del corpus (se niega): se prueba L2c en T1
  (`correr_s14.py`, `instr_ctx_tareas`).
- En curso: qwen3.8 27B con L2c (`~/logs/S16_final/q38_27b_L2c.log`) y luego `~/logs/S16_final/cola_granite.sh` (borra el 27B,
  baja Granite, corre Granite con L2c en descrito y en json_schema).
- Siguiente: calificar esas tres corridas; elegir la configuración del catálogo (Granite) y la del techo (27B); probar razonamiento
  y L7 en Granite si hay margen; test final con 3 evaluadores; nivel sistema; informe y presentación del S16.

## Estado (6 nov, 11:00 hora de Colombia)
- L2c en T1 se queda (Granite +0.93, 27B +0.90). Modo guiado se descarta (Granite −0.33). Granite + pila_v1 + L2c: dev 4.23.
- L9 (refuerzo de formato) y L10 (posproceso de tácticas de ArchIA) suben la validez de Granite de 95.6% a 97.8% (2 fallos de 90).
  Pila del S16 = L1 + L2 (T1, T2) + L2c (T1) + L3 (T4) + L9 + L10, descrito, sin razonamiento. Config: `barrido/cfg_granite_sin_L2c_L9_L10.json`.
- Parámetros (HF): Granite 4.2 8B = 8.79B (pasa del límite del S6 por 0.79B); qwen3.5:4b = 4.66B (dentro). Se llevan ambos al test.
- En curso: `~/logs/S16_final/cola_pila_s16.sh` (qwen3.5:4b y qwen3.8:27b con la pila del S16). Después: calificar en el dev
  (Granite pila S16, Granite L2c, 4B, 27B), congelar y correr el test con `~/logs/S16_final/test_s16.sh <cfg> <etiqueta> <modelo>`.

## Disco
- Borrados para el barrido (re-descargables, en `resultados/modelos_borrados_S14.json`): selector Skywork (3.44 GB) y
  mistral-small:24b (14 GB). Los modelos del barrido se borran al terminar cada uno (`arnes/registrar_borrado.py`).

---

# CONTINUAR AQUÍ · Mejora máxima S14 (desde el jueves 29 de octubre de 2026, noche)

## Estado final del S14 (6 de noviembre de 2026, 04:00 hora de Colombia) · leer primero
- Resultados para el informe: `resultados/S14_mejora/RESULTADOS_S14.md` (lo escribe `arnes/informe_s14.py` desde
  `analisis_s14.json` y `test_final/analisis_test_final.json`). Llamadas a APIs de pago: 0.
- Configuración final: `config_final.json` (pila_v2: L1 + L2 en T1 y T2 + L3 en T4 + L7 Best-of-N en T1, T3 y T4).
- Test (21 casos, 3 evaluadores ciegos, mediana por eje): línea base óptima 2.19, pila_v1 3.11,
  final 3.21, gpt-5-mini 4.09. No llega al 3.5 global (alineación 2.86); cumple el S6 en T2.
  Validez 138 de 138, 0 fallos. Nivel sistema (`~/archia_s14`): p95 53.49 s, 0 errores.
- Presentación del S14 (13 láminas con notas): `~/paquete_S10/Checkpoint S14 - Mejora del mejor modelo local.pptx` y
  `.pdf`, generada por `benchmark-slm/entregable/build_deck_s14.py` (traza de cifras en `entregable/trazas_deck_s14.json`;
  ejemplos de `resultados/S14_mejora/ejemplos_s14.json`). PDF con `~/herramientas/soffice.sh`.
- Pendiente para el S16: ajuste fino (`ft/ESTADO_FT.md`), framework completo y documento final.
- Hallazgo para ArchIA: el /v1 de Ollama 0.40.2 ignora `max_completion_tokens` (lo que manda langchain-openai 1.6);
  prueba en `sistema/prueba_tope_tokens_ollama.txt`, arreglo en `sistema/parches_archia_s14.diff` (`extra_body`).

> Sesión nueva: lee esta sección primero. Manda el pedido "FASE DE MEJORA MÁXIMA" del autor (cero dinero, un solo modelo:
> qwen2.5:7b-instruct-q4_K_M). Todo en `resultados/S14_mejora/`; código nuevo en `arnes/`; logs en `~/logs/S14_mejora/`.

## Reglas activas
- Cero API de pago. OPENAI_API_KEY sin definir. Calidad: subagentes de Claude ciegos (1 por ítem en dev, 3 en el test final).
- TEST congelado: `resultados/S14_mejora/test_congelado.sha256` (casos_sin_T5.jsonl, 3aa6c39b…). No se usa para ajustar nada.
- DEV congelado: `resultados/S14_mejora/dev/dev.jsonl` (40 casos, 10 por tarea, 20 en español), hash en `dev_congelado.sha256`
  (11361a23…). Lo redactó Claude (solo evaluación, NUNCA entrenamiento). Descontaminación: `dev/descontaminacion.json`
  (0 de 40 descartados; coseno máx 0.72 con Qwen3-Embedding-0.6B; sin 13-gramas compartidos).
- Nada escrito por Claude entra en datos de entrenamiento; el maestro es un modelo abierto local.

## Entorno
- Ollama 0.40.2: arranque en frío con `~/logs/S14_mejora/reiniciar_ollama.sh [MAX_LOADED] [CTX]` (CTX 8192 por defecto).
  OJO: `pkill -f "ollama serve"` mata el propio shell si el comando contiene ese texto; el script usa la ruta completa.
- `~/rag312` (Python 3.12, torch 2.14.1+cu126, sentence-transformers 6.2.0, transformers 5.22.0, bm25s): RAG local.
  HF_HOME=~/hf. Versiones: `resultados/S14_mejora/recuperacion/requirements-rag312.txt`. uv está en `~/venv_slm/bin/uv`.
- Modelos borrados hoy (re-descargables, manifiesto en `resultados/modelos_borrados_S14.json`): llama3.2:3b, qwen2.5:3b,
  llama3.1:8b-instruct-q4_K_M. Quedan: qwen2.5:7b-instruct-q4_K_M, mistral-small:24b (Apache-2.0, maestro candidato), nomic-embed-text.

## Código nuevo (arnes/)
- `crear_dev_s14.py` (dev), `descontaminar_s14.py` (13-gramas + coseno; sirve también para datos de entrenamiento).
- `recuperar_base_s14.py`: recuperación de la línea base (óptima con nomic local, 2 × 2000) para cualquier archivo de casos.
- `correr_s14.py`: envuelve runner.py con palancas por JSON (contextos, rag_tareas, prompt_t2, sistema_por_tarea, fewshot).
  Lanzador con arranque en frío: `~/logs/S14_mejora/correr_dev.sh <config.json> <casos.jsonl> <salida_dir>`.
- `rag_s14.py`: L1 (trozos 900/150 con encabezado, Qwen3-Embedding, BM25 sobre traducción, RRF k=60, reordenador).
  Subcomandos traducir, sinteticas, evaluar, contextos.
- `hoja_ciega_s14.py` (hoja ciega mezclada, llave aparte; T4 = un ítem con las tres salidas) y `comparar_s14.py`
  (pareada con IC95 bootstrap, validez, latencia, criterio de la regla 5).

## Estado (se actualiza cada día)
- 30 oct 04:05 UTC (23:05 del 29 hora de Colombia): Fase 0 hecha y L1 medida.
  - Línea base en dev: `palancas/base/dev-r1` (validez 98.9%, 1 fallo final, consulta p95 5.27 s, sin recuperación).
  - L1 (recuperación): malla en `recuperacion/malla_recuperacion_q06.json` y `malla_recuperacion.json` (4B). Elegida:
    `recuperacion/config_l1.json` = Qwen3-Embedding-4B + BM25 sobre traducción + RRF + bge-reranker-v2-m3, sin páginas de
    índice, 4 páginas, τ 0.05. Dev recall@5 0.815 / recall@10 0.852 (base densa 0.6B sin reordenar: 0.667 / 0.778);
    sintéticas recall@5 0.97. Diferencias entre las mejores de 1 a 2 consultas de 27 (ruido).
  - Corridas en dev: `palancas/L1/dev-r1` (L1 solo T2) y `palancas/L1L2/dev-r1` (contexto en todas, 100% validez).
    Descartadas (documentadas): `L1L2/dev-r1_descartada_cita_literal` (citaba "[book p.N]") y
    `L1L2/dev-r1_descartada_cita_ejemplo` (copiaba la etiqueta de ejemplo en casos sin contexto: cita inventada).
  - Calificación ronda 1 (base 40 + L1 solo T2 10 + L1L2 40 = 90 ítems, 3 lotes, 1 evaluador por ítem):
    `palancas/calif_ronda1/`. Al terminar: `comparar_s14.py` base vs L1 y base vs L1L2.
- 30 oct 04:30 UTC: ronda 1 calificada. Decisiones en `palancas/decisiones.json`: L1 se queda (T2 +1.20, IC95 0.63 a 1.83);
  L2 se queda en T1 (+1.43) y T2, se descarta en T3 (-0.40) y T4 (-0.23). Vigente: `palancas/vigente_v1.json`.
  Ronda 2 (vigente_v1 frente a L3, 80 ítems) en calificación: `palancas/calif_ronda2/`.
- Siguiente tras ronda 2: L3 (`arnes/prompts_s14.py` ya escrito), L4, L5; maestro mistral-small:24b (Apache-2.0) salvo
  objeción del autor.
- 30 oct 04:23 UTC: rondas 2 y 3 calificadas (ver `palancas/decisiones.json`): L3 se queda solo en T4, L5 se descarta.
  `pila_v1.json` registrada (L1 + L2 en T1 y T2 + L3 en T4). La sesión se cortó ahí (piloto del maestro sin terminar).
- 6 nov 04:00 UTC (23:00 del 5 en Colombia; checkpoint S14 a las 8:30): sesión nueva, pedido del autor "complétalo todo,
  la meta es alcanzar o superar 3.5". Plan de la noche, en orden:
  1. Ronda 4 en dev frente a vigente_v2: L4 (ejemplos del dev, `arnes/fewshot_s14.py`, casos D-T1-10, D-T3-09 y D-T4-01
     excluidos de la comparación), L2b (T3 y T4 con consulta reescrita por el 7B y sin umbral, `arnes/contextos_ref_s14.py`:
     en la ronda 1 el umbral τ dejó sin contexto 9 de 10 T3 y 10 de 10 T4, así que L2 en T3 y T4 no se había probado de
     verdad), L8 (posproceso determinista de rangos en T3, `arnes/post_rangos_s14.py`) y L6 (Chain-of-Verification con
     RAG en T1 y T4, en `correr_s14.py`, corre con rag312: `~/logs/S14_mejora/correr_dev_rag.sh`).
     Scripts: `~/logs/S14_mejora/ronda4_dev.sh` y `l6_dev.sh`. Calificación en `palancas/calif_ronda4/`.
  2. pila_v2 con las que queden, confirmada en dev; `config_final.json`; test de 21 casos con 3 repeticiones desde frío.
  3. Hoja ciega final (línea base óptima r1, final r1 y gpt-5-mini; entradas en `test_final/entradas/`), 3 evaluadores,
     mediana por eje y kappa ponderada. Nivel sistema en una copia de `~/archia_optima`. Ablación y `analisis_s14.json`.
  4. Ajuste fino: no alcanza esta noche (6 a 7 h de GPU exclusiva y unos 30 GB de disco; hay 5.9 GB libres). Queda para el
     S16 con `arnes/datos_ft_s14.py` listo.
- 6 nov 04:35 UTC: rondas 4 a 6 calificadas (`palancas/decisiones.json`, `palancas/calif_ronda4..6/`):
  L4 -0.06, L2b -0.20, L8 -0.03, L6 -0.25 (IC95 -0.43 a -0.07): se descartan. L7 (Best-of-N, N=4, en T1, T3 y T4, selector
  Skywork/Skywork-Reward-V2-Qwen3-1.7B, Apache-2.0, en ~/hf) +0.09 (IC95 -0.06 a 0.26), viabilidad +0.20: se queda.
  La pila_v1 calificada completa en el dev (ronda 4): media 3.56, ejes 3.98, 3.35, 3.35 (base del dev: 2.71).
  `pila_v2.json` y `config_final.json` (congelada 04:34 UTC, con hashes del código). Ruido del evaluador:
  `palancas/ruido_evaluador_dev.json`.
- Test (`test_final/`): `pila_v1-r1..r3` hecho (138 de 138 válidas). Colas de GPU en ~/logs/S14_mejora/:
  `cola_test_sistema.sh` (pila_v1 en el test y nivel sistema pila_v1), `cola_test_v2.sh` (pila_v2 en el test, con
  `correr_dev_rag.sh`), `cola_sistema_v2.sh` (nivel sistema pila_v2 con `sistema_s14_bon.sh`).
- Nivel sistema: copia nueva `~/archia_s14` (nunca producción). Parches por variables de entorno
  (`~/logs/S14_mejora/archia_env_s14.sh`): S14_RAG_URL (L1 por `arnes/servicio_rag_s14.py`, que también sirve el selector
  de L7 en /puntuar), S14_PROMPTS (`~/archia_s14/back/s14_prompts.json` de `arnes/prompts_archia_s14.py`: L3 en T4),
  S14_BON_N y S14_BON_TAREAS (L7). Proxy `proxy_archia.py --embeddings-local nomic-embed-text`, sin clave (0 a OpenAI).
- Falta: hoja ciega final (`entradas_test_s14.py` ya armó optima_r1 y gpt-5-mini en `test_final/entradas/`; agregar
  pila_v1-r1 y pila_v2-r1) con 3 evaluadores (calif_eA/eB/eC_loteN.json en `test_final/calif/`), `arnes/final_s14.py`,
  `arnes/analisis_s14.py`, `arnes/informe_s14.py` (escribe `RESULTADOS_S14.md`). Ajuste fino: `ft/ESTADO_FT.md` (S16).

---

# CONTINUAR AQUÍ · Checkpoint S12 (noche del 22 al 23 de octubre de 2026)

> Sesión nueva: lee esta sección primero. Lo del S10 sigue debajo, sin cambios.
> Entregables del S12 en `~/paquete_S10/S12/`. Presentación: 10 láminas exactas (pedido del autor, 23:40).

## Limpieza y capacidad (S14) · 23 de octubre de 2026 · sin API de pago
- Regla absoluta desde esta tarea: cero dinero de API (prioridad sobre CLAUDE.md y los mensajes anteriores). Nada a OpenAI,
  Anthropic ni Google; ~/.clave_openai no existe y no se crea; OPENAI_API_KEY sin definir o ficticia; T2 con fragmentos
  guardados o nomic-embed-text local; rechazos de T2 por expresión regular; la calidad la califica el autor fuera de esta
  máquina. Lo que solo se pueda hacer con API queda como "pendiente: requiere API de pago".
- Limpieza: detalle en `~/limpieza_S14.md`. Libre de 2.6 GB a 16 GB (con mistral-small:24b instalado); liberados unos 28 GB
  (2.4 GB de zips, cachés, instaladores y copias viejas de ArchIA, más 25.9 GB de 7 modelos ya medidos). Metadatos para volver
  a bajar cada modelo: `resultados/modelos_borrados_S14.json`. Herramientas verificadas antes y después.
- Capacidad (`resultados/capacidad_S14/capacidad.json` y `capacidad.md`, script `arnes/capacidad_s14.py`):
  experimento de techo local para la curva de calidad según el tamaño. La especificación S6 limita el catálogo a modelos de
  1 a 8B: estos modelos NO son candidatos del catálogo.
  - Caben al 100% en la GPU con contexto 8192: qwen2.5:14b-instruct-q4_K_M (10.4 GB), gpt-oss:20b (12.85 GB),
    mistral-small:24b (15.77 GB). El mayor que cabe: mistral-small:24b (23.6B, Q4_K_M), 47.4 tokens/s, primer token p50 55 ms.
  - No cabe sin descargar capas a la CPU: qwen2.5:32b-instruct-q4_K_M (ollama ps 5%/95% CPU/GPU, 63 de 65 capas en la GPU).
  - gpt-oss:20b: el arnés no fija su esfuerzo de razonamiento; sin reasoning_effort sale igual que medium y el razonamiento
    gasta el tope de 2048 tokens (T1-01 vacío). Con low respondió en 333 tokens
    (`capacidad_S14/gpt-oss-20b__esfuerzo_razonamiento.json`). Si se usa en el S14, fijar reasoning_effort o subir el tope.
- Configuración óptima con modelos grandes (igual que corrida5-optima, 1 repetición, 21 casos, fragmentos guardados en T2):
  - `capacidad_S14/corrida6-optima-qwen14b-r1`: validez 46 de 46, rechazos T2 1 de 6.
  - `capacidad_S14/corrida6-optima-mistralsmall24b-r1`: validez 46 de 46, rechazos T2 1 de 6.
  - Cada carpeta trae `hoja_ciega.json` (31 ítems, sin modelo) y `llave_hoja_ciega.json` aparte, más `resumen.json`.
  - gpt-oss:20b no tiene corrida óptima (no era el mayor que cabe ni el 14B).
- Supuestos: Mistral Small 24B se borró para hacer espacio al 32B después de correr su configuración óptima, y se volvió a
  bajar con el mismo digest al confirmar que el 32B no cabe. Qwen 14B y gpt-oss quedaron borrados (se rebajan con su etiqueta).
- Pendiente: la calidad de las corridas 14B y 24B (hojas ciegas del autor). Pendiente: requiere API de pago: ninguna tarea de hoy.
- Llamadas a APIs de pago en esta tarea: 0.

## Configuración óptima (23 de octubre de 2026, pedido del autor; sin API de pago)
- Qué es: una sola configuración que junta los hallazgos del S12. qwen2.5:7b-instruct-q4_K_M, modo descrito con reintento
  retro, `casos_sin_T5.jsonl` (21 casos), salida máxima 2048, contexto 8192 (verificado con `ollama ps`), temperatura 0,
  semilla 42. T2 con el índice corregido (6 PDF, una ingesta, títulos correctos, 2 × 2000) y el mismo prompt de
  `experimento_indice.py`.
- Recuperación de T2 declarada: fragmentos ya guardados en `resultados/indice_S10/indice.json` (calculados en el S10 con
  text-embedding-3-small); cero llamadas nuevas a OpenAI. `--recuperacion local` usa `indice_S10_local` (nomic-embed-text).
- Código nuevo (no toca nada del S10 ni del S12): `arnes/correr_optima.py` (envuelve runner.py y reemplaza en memoria solo
  la rama T2), `arnes/analisis_optima.py` (resumen y hoja ciega). Scripts: `~/logs/optima.sh`, `~/logs/sistema_optima.sh`.
- Entregables en `~/paquete_S10/S14_optima/`: `corrida5-optima-r1`, `-r2`, `-r3`, `corrida5-optima-memoria_modelos.json`,
  `optima_resumen.json`, `hoja_ciega_optima.json` (31 ítems de r1, sin modelo, orden aleatorio, semilla 20261023),
  `llave_hoja_ciega_optima.json` (aparte), `determinismo_prueba_cache_t2.json`, `sistema/` y `optima.zip`.
- Resultados (de `optima_resumen.json`):
  - Validez al primer intento en 3 repeticiones: 137 de 138 (99.3%, IC95 96.0% a
    99.9%); por repetición 97.8%, 100.0%, 100.0%. Un fallo final
    en 156 llamadas (JSON inválido, T4 en r1). T2: r1 1, r2 1, r3 1
    rechazos de 6 por expresión regular (sin clasificador gpt-5-mini, que requiere API).
  - Latencia: primer token p50 54.7 ms y p95 87.67 ms; llamada p50 0.93 s y p95
    4.68 s; consulta p50 2.11 s y p95 6.87 s.
  - Memoria: 5.13 GB en GPU según Ollama (contexto 8192).
  - Determinismo: r1 frente a corrida4-S12-r1, 46 de
    46 idénticas en T1, T3, T4 y clasificador. T2: 0 de 6 idénticas a
    indice_S12 aunque el prompt es idéntico (casos T2-01 a T2-06). r1 frente a r2 y r3: 27 de 52; r2 frente a r3: 51 de 52.
    La salida depende del estado del servidor (r1 arrancó con el modelo en frío, como el S12; r2 y r3 con el modelo ya
    cargado). La prueba de `determinismo_prueba_cache_t2.json` lo confirma: el mismo prompt de T2 cambia según lo que el
    servidor procesó antes. Mecanismo probable (no verificado): reutilización del prefijo en la caché de llama.cpp.
    Consecuencia: el determinismo del S12 vale solo con el mismo orden de peticiones desde un arranque en frío.
  - Nivel sistema (`~/archia_optima`, copia nueva, nunca producción; parches en `sistema/parches_archia_optima.diff`:
    índice corregido de 1342 vectores, recorte 2 × 2000 en local_RAG, max_tokens 2048 en llm_factory): 21 consultas,
    0 con error, p50 10.42 s, p95 12.97 s (0.17 veces la
    referencia del S10 sin T5; Qwen 7B sin parches en el S12: p95 19.45 s), 3.76
    llamadas por consulta (2 a 8), 0 reintentos, ninguna de más de 60 s. Recuperación: T2 en
    5 de 6 consultas (el grafo decide la ruta). Embeddings: nomic-embed-text local.
    Supuesto: durante el nivel sistema Ollama corrió con OLLAMA_MAX_LOADED_MODELS=2 (chat y embeddings residentes, como en un
    despliegue local real); al terminar se volvió a 1.
- Pendiente: la calidad. La califica el autor con `hoja_ciega_optima.json` (rúbrica de `conjunto_evaluacion/rubrica.md`);
  con la llave se cruza por id_caso con las calificaciones J1 del S12.

## S12.1 Estado (se actualiza cada hora; marca al final)
- Ollama 0.40.2 levantado con `~/logs/ollama_s12.log` (mismas variables del S10, sección C).
- Modelos nuevos (descarga `~/logs/pull_s12.sh`): phi3.5:3.8b-mini-instruct-q4_K_M, qwen2.5:3b-instruct-q8_0,
  llama3.2:3b-instruct-q8_0, phi3.5:3.8b-mini-instruct-q8_0, qwen2.5:7b-instruct-q4_K_M, llama3.1:8b-instruct-q4_K_M,
  mistral:7b-instruct-v0.3-q4_K_M. Cuantización y digest: `resultados/modelos_S12_api_show.json`.
  qwen2.5:3b y llama3.2:3b del S10 son Q4_K_M (verificado con /api/show): sus corridas del S10 son su nivel de 4 bits.
- Corridas GPU: `arnes/config_s12.json` → `resultados/corrida4-S12-r1` (script `~/logs/corridas_s12.sh`, log `~/logs/corridas_s12.log`).
- T2 con recuperación real (índice de hoy 2 × 400 y corregido 2 × 2000, recuperación ya guardada en `indice_S10/indice.json`,
  sin embeddings nuevos): `resultados/indice_S12/` (script `~/logs/t2_s12.sh`).
- Juez v2: `arnes/juez_v2.py`, prompt congelado (SHA256 31defe41…), prerregistro en `resultados/juez_v2_S12/prerregistro.md`.
  Candidatos J1 (gpt-5 low), J2 (gpt-5-mini low), J3 (gpt-5 por defecto). J4 no se ejecutó (sin disco).
  Calificaciones: `resultados/<corrida>/calificaciones_v2_<J>.csv` (nunca se mezcla con `calificaciones.csv`, juez v1).
- Perturbaciones: `arnes/perturbaciones.py` → `resultados/juez_v2_S12/perturbaciones/`.
- Acuerdo entre jueces y elección: `arnes/validar_jueces_s12.py` → `resultados/juez_v2_S12/validacion_jueces.json`.
- Vigilante de la hoja del autor: `~/logs/vigilante_kappa_s12.sh` (log `~/logs/vigilante_kappa_s12.log`).
- Gasto: `arnes/costo_s12.py` → `resultados/analisis_s12/gasto_api_s12.json`. Tope de la noche 10 USD.

## S12.1b Cambio de alcance (23 de octubre de 2026, pedido del autor): T5 sale del benchmark
- T5 (diagramas Mermaid) sale del benchmark y de la investigación desde el S12. Razón: en el S10 no distingue entre
  modelos (gpt-5-mini entre 1.29 y 1.62 en T5) y su límite es la canalización de ArchIA (prompt que fuerza graph LR,
  saneamiento que rompe diagramas válidos: 42 de 96 renderizan crudos frente a 36 tras sanear). Queda como recomendación
  para ArchIA y trabajo futuro. Nada del S10 se borra.
- Casos: `conjunto_evaluacion/casos_sin_T5.jsonl` (21 casos, T1 a T4). `casos.jsonl` no cambia. Úsalo en el S14 y el S16.
- Las corridas del S12 de phi3.5 Q4_K_M y qwen2.5 3B Q8_0 se lanzaron antes del cambio con los 25 casos: T5 se excluye en
  el análisis, no se repiten. Las demás usan casos_sin_T5.jsonl.
- Línea base del S10 recalculada sin T5 (sin sus 4 llamadas de diagrama ni las 4 del clasificador de esos casos): rótulo "sin T5".
- Kappa y acuerdo entre jueces: solo las filas T1 a T4 de la hoja (n = 24). Perturbaciones: 8 casos (2 por tarea, T1 a T4).

## S12.3 Cómo reanudar (si la sesión se corta)
1. Procesos: `ps -eo pid,etime,args | grep -E "[o]llama serve|[o]rquestador|[j]uez_v2|[e]xperimento_indice|[c]lasificar_t2|_s12.sh"`.
2. Colas en `~/logs/`: `corridas_s12.sh` (GPU r1) → `t2_s12.sh` (T2 índices) → `post_s12.sh` (memoria y r2 de qwen 7B) → `p1_s12.sh`
   (FP16 de Qwen 3B y repeticiones 2 y 3, no lanza nada después de las 4:50). Juez: `juez_completo.sh` (fase 1),
   `juez_fase2.sh` (S12 descrito, T2 de índices, clasificación de rechazos), `juez_reps.sh` (gpt-5-mini r2 y r3).
   Todo es reanudable: el juez salta las claves ya calificadas.
3. Regenerar: `cd arnes && ~/venv_slm/bin/python analisis_s12.py && cd ../entregable && ~/venv_slm/bin/python redactar_s12.py &&
   ~/venv_slm/bin/python build_deck_s12.py && ~/herramientas/soffice.sh --headless --convert-to pdf --outdir ~/paquete_S10/S12
   "$HOME/paquete_S10/S12/Checkpoint S12 - Adaptacion y mediciones parciales.pptx" && ~/venv_slm/bin/python build_informe_s12.py
   && ~/venv_slm/bin/python build_guia_s12.py` (los .docx se pasan a PDF con el mismo soffice). Empaquetar: `arnes/empaquetar_S12.py`.
4. Si llega la hoja del autor: el vigilante corre `validar_jueces_s12.py`; luego regenerar (paso 3). La elección del juez no cambia
   (la regla del autor exige también pasar las perturbaciones, y ninguno las pasa).
5. Tope de API: 10 USD según `arnes/costo_s12.py`. Si aparece insufficient_quota, detener todo lo de API.

## S12.4b Estado a las 01:41 (todas las mediciones de la noche cerradas)
- P1 terminado 01:29: repeticiones r2 y r3 de las 7 variantes (solo latencia) en `corrida4-S12-r2` y `corrida4-S12-r3`.
- Nivel sistema terminado 01:38 (`resultados/sistema_S12/`, script `~/logs/sistema_s12.sh`): ArchIA completo, T1 a T4, una
  repetición. Qwen2.5 7B Q4_K_M p95 19.45 s (0.26 veces la referencia del S10 sin T5, 75.42 s), Llama 3.1 8B Q4_K_M p95
  13.08 s (0.17 veces); 0 de 21 con error en ambos. Las demás variantes: nivel sistema pendiente para el S14.
  Revisado: ningún archivo de `sistema_S12/` contiene la clave.
- Corrección en `entregable/redactar_s12.py`: el agregado de T2 usa solo variantes con las tres condiciones (FP16 tiene solo el
  oráculo sin clasificar); el texto vuelve a 40 de 60, 51 de 60, 7 de 60 y "sube en 7 de 10 modelos".
- Entregables regenerados 01:40; comprobación: 10 láminas, 10 con notas, 0 guiones largos o medios.
- ~/.clave_openai borrada a las 01:40: no quedan llamadas pagas. Si hiciera falta API antes del S14, volver a crearla con el
  mismo comando del autor (umask 077; read -s K; ...).
- Sigue activo solo el vigilante de la hoja (no usa API). El ciclo de respaldo se detuvo tras el respaldo final.

## S12.4 Estado a las 00:40 (v1 completa entregada en ~/paquete_S10/S12/; regenerar con `benchmark-slm/regenerar_s12.sh`)
- FP16 de Qwen 3B medido (P1): 6.65 GB, validez 100% en descrito; sin calificar. Repeticiones 2 y 3 en curso (`~/logs/p1_s12.log`).
- El vigilante de la hoja (`~/logs/vigilante_kappa_s12.sh`) calcula las kappas y corre `regenerar_s12.sh` solo; probado con una
  hoja sintética en el scratchpad (columnas `*_0a5`). Si la kappa contra el autor queda bajo 0.6, los textos dicen
  "juez no aceptado contra el autor".
- Medido: las 7 variantes (r1, ambos modos), memoria (`corrida4-S12-memoria_modelos.json`), determinismo (r2 de Qwen 7B:
  salidas idénticas), T2 con índice de hoy y corregido para las 7 variantes (`indice_S12/`), clasificación de rechazos.
- Juez J1 (gpt-5 low): calificados descrito y guiado de corrida3-S10-r1 y corrida4-S12-r1, réplicas r2 y r3 de gpt-5-mini en
  descrito, T2 de indice_S10 (r1) e indice_S12. Perturbaciones y candidatos sobre la hoja.
- Gasto de API de la noche: 8.16 USD (costo_s12.py), tope 10. No se lanzan más llamadas pagas. FP16 de Qwen 3B (P1) no se
  califica (regla: solo si el juez elegido es J2 o J4); queda con validez, latencia y memoria.
- P2 resuelto: `resultados/analisis_s12/p2_llama_t4_05.json` (una llamada de 81920 tokens, tope interno de Ollama sin max_tokens).
- Pendiente para el S14: kappa contra la hoja del autor (el vigilante la calcula sola), condición sin contexto en T2, nivel
  sistema y costeo, benchmark v2, confirmar el juez con muestra nueva.

## S12.5 Plan de gasto de API hasta el S16 (presupuesto total 49.73 USD = 29.73 de saldo + 20 de recarga máxima)
- S12: 8.16 USD gastados. Quedan 41.57 USD.
- S14 (hasta 25 USD): benchmark v2 con J1 (unos 0.008 USD por calificación). Proyección en `analisis_s12.json`
  (`proyeccion_gasto`): unas 880 calificaciones, unos 7.1 USD, o la mitad con la Batch API (50% de descuento, entrega en
  menos de 24 horas): lanzarla con un día de anticipación (miércoles 4 de noviembre).
- S16 (hasta 10 USD): validación del framework con un caso no visto. Reserva: unos 5 USD.
- El saldo puede no alcanzar sin recargar: 29.73 - 8.16 = 21.57 USD de saldo real; recargar antes del S14 si hace falta.

## S12.2 Supuestos tomados sin preguntar
- J4 (juez local) no se ejecuta: 34 GB libres y 27 GB de modelos nuevos no dejan 9 GB para qwen2.5:14b.
- En T3 y T5 la versión (a) de las perturbaciones es la referencia convertida a formato (JSON de tácticas, Mermaid) por
  gpt-5-mini, porque la referencia de esos casos es una descripción en prosa. En T2 el contexto de las perturbaciones
  son las páginas citadas del caso (para que la referencia sea fiel a su contexto).
- Criterio (e) de las perturbaciones: media de 1 o menos en cada eje.
- backends.py y experimento_indice.py quedaron con finales de línea LF (antes CRLF); copias en `*.orig_S10`.

---

# CONTINUAR AQUÍ · Checkpoint S10 (noche del 8 al 9 de octubre de 2026)

> Si una sesión nueva retoma este trabajo, que lea primero esta sección y luego `~/paquete_S10/CLAUDE.md`.
> Máquina: contenedor JupyterHub (usuario `jovyan`), NO la VM `estudiante@172.24.100.64` del CLAUDE.md.
> Aquí no existe el ArchIA en producción. Hora de Colombia: `TZ='<-05>5' date` (el contenedor no tiene tzdata;
> `TZ=America/Bogota` cae a UTC).
> Última actualización: ver la marca al final de esta sección.

## A. Entregables (en `~/paquete_S10/`)

| Archivo | Generador | Estado |
|---|---|---|
| `Checkpoint S10 - Benchmark v1.pptx` y `.pdf` | `benchmark-slm/entregable/build_deck_s10.py` | final (25 láminas) |
| `S10 - Benchmark v1.docx` y `.pdf` (carta vertical) | `benchmark-slm/entregable/build_informe_s10.py` | final (20 páginas) |
| `Guia para presentar el checkpoint S10.docx` y `.pdf` | `benchmark-slm/entregable/build_guia_s10.py` | final (29 páginas) |
| `resultados_S10.zip` | `benchmark-slm/arnes/empaquetar_S10.py` | final (553 archivos) |
| Copia de seguridad v1 | `~/paquete_S10/versiones/v1/` | hecha 01:11 |

Regenerar todo: `cd ~/paquete_S10/benchmark-slm/arnes && ~/venv_slm/bin/python analisis_v1.py && cd ../entregable &&
~/venv_slm/bin/python build_deck_s10.py && ~/venv_slm/bin/python build_informe_s10.py` y para el PDF del deck:
`~/herramientas/soffice.sh --headless --convert-to pdf --outdir ~/paquete_S10 "$HOME/paquete_S10/Checkpoint S10 - Benchmark v1.pptx"`.
Todo número de los entregables sale de `benchmark-slm/resultados/analisis_v1/analisis_v1.json` (y `ejemplos.json`).
La especificación de contenido es `benchmark-slm/entregable/contenido_S10.md` (sección 7: correcciones de la verificación).

## B. Qué se midió esta noche (resultados en `benchmark-slm/resultados/`)

- `corrida3-S10-r1`, `-r2`, `-r3`: benchmark v1, 4 modelos (qwen2.5:3b, phi3.5, llama3.2:3b en Ollama local;
  gpt-5-mini por API) × 2 modos (descrito con reintento retro, json_schema) × 3 repeticiones × 60 llamadas = 1440
  llamadas, con salida completa (`*.respuestas.jsonl`). Juez gpt-5 completo: `calificaciones.csv` en cada carpeta
  (840 calificaciones válidas).
- `analisis_v1/`: análisis consolidado (`analisis_v1.json`, `ejemplos.json`, `tablas/`, `S10_variabilidad.csv`,
  `clasificacion_t2_benchmark.csv`). Verificado por tres recálculos independientes (sus hallazgos están aplicados).
- `corrida3-S10-memoria_modelos.json`: memoria por modelo según Ollama (contexto 8192).
- `mermaid_S10/`: render de los 96 diagramas con mermaid-cli 11.17.0 (crudo y tras `_sanitize_mermaid` de ArchIA).
- `indice_S10/` (embeddings text-embedding-3-small, los de ArchIA) e `indice_S10_local/` (control con nomic-embed-text):
  índice reconstruido (6 PDF, una ingesta, 2 × 2000) frente al de hoy (2 PDF, doble ingesta, 2 × 400) y T2 con
  recuperación real; `clasificacion_t2.csv/.json` clasifica cada respuesta en responde / rechaza / con_reservas.
- `sistema_S10/`: ArchIA completo en copias aisladas (`~/archia_benchmark`, `~/archia_benchmark_ref`) con el proxy de
  medición: `*__sistema_r*.csv` y `.respuestas.jsonl`, registros `proxy_local.jsonl` (SLM) y `proxy_ref.jsonl` (gpt-5-mini).
- `hoja_experta.xlsx` (r1): 30 respuestas ciegas para la kappa. Andrés la devuelve como `hoja_experta_calificada.xlsx`;
  un vigilante (`~/logs/vigilante_kappa.sh`, log `~/logs/vigilante_kappa.log`) calcula la kappa y regenera todo.
- `gasto_api.md`: gasto de API de la noche (lo genera `analisis_v1.py`).

## C. Entorno instalado en esta máquina (todo en espacio de usuario, sin sudo)

- Ollama 0.40.2 en `~/ollama` (servidor: `OLLAMA_HOST=127.0.0.1:11434 OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_MODELS=$HOME/ollama/models
  OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=1 ~/ollama/bin/ollama serve`). Modelos: qwen2.5:3b, phi3.5, llama3.2:3b, nomic-embed-text.
- GPU: NVIDIA L40-24C (perfil vGPU de 24 GB de una L40). En el S8 fue una RTX 4060 de 8 GB con Ollama 0.34.4.
- `~/venv_slm` (Python 3.10: requests, pandas, python-pptx, python-docx, openpyxl, pymupdf, matplotlib, pypdf,
  langchain-text-splitters, tiktoken). Instalar con `PIP_CONFIG_FILE=/dev/null` (la config global apunta a un índice caído).
- `~/venv_archia` (Python 3.12 instalado con uv): dependencias de ArchIA (`requirements.txt` pide Python 3.11 o más).
- LibreOffice en `~/herramientas` con el envoltorio `~/herramientas/soffice.sh` (librerías de Ubuntu 22.04 extraídas en
  `~/herramientas/sysroot`, Calibri mapeada a Carlito). mermaid-cli en `~/herramientas/mmdc` (Node 20 en `~/herramientas/node-v20.18.1-linux-x64`).
- Clave de OpenAI: solo en `~/.clave_openai` (se borra al final); se pasa por variable de entorno, nunca se imprime.

## D. Cómo reanudar (si la sesión se corta)

1. Ver qué corre: `ps -eo pid,etime,args | grep -E "[o]llama serve|[u]vicorn|[p]roxy_archia|[j]uez.py|[s]istema_archia|[e]xperimento_indice"`.
2. Logs de la noche en `~/logs/` (`slm_runs.log`, `juez_r*.log`, `p2_*.log`, `t2_*.log`, `vigilante_kappa.log`).
3. Si falta algo del juez: `cd ~/paquete_S10/benchmark-slm/arnes && OPENAI_API_KEY=$(cat ~/.clave_openai) ~/venv_slm/bin/python juez.py
   --corrida ../resultados/corrida3-S10-rN --casos ../conjunto_evaluacion/casos.jsonl --base-url https://api.openai.com/v1
   --modelo gpt-5 --api-key-env OPENAI_API_KEY --max-llamadas 300 --max-tokens 6000 --hilos 6` (reanuda solo lo que falta).
4. Kappa a mano: `~/venv_slm/bin/python validacion_juez.py kappa --hoja ../resultados/corrida3-S10-r1/hoja_experta_calificada.xlsx
   --calificaciones ../resultados/corrida3-S10-r1/calificaciones.csv`.
5. Luego regenerar (sección A) y empaquetar: `~/venv_slm/bin/python empaquetar_S10.py`.
6. Tope de API: 25 USD según `gasto_api.md`. Si aparece `insufficient_quota` o "exceeded your current quota" en
   algún log: detener todo lo que llama a la API y declarar lo no ejecutado como "no ejecutado por presupuesto".

## E. Hallazgos principales de la noche (todos con archivo)

- gpt-5-mini en json_schema no estricto (como lo llama ArchIA: langchain-openai 1.6.0 no activa strict para esquemas
  dict, `base.py:4272-4276`) omite el campo `examples` de investigatorSchema en las 18 llamadas de T1.
- El prompt de diagramas de ArchIA exige `graph LR` siempre; `_sanitize_mermaid` rompe un stateDiagram-v2 válido.
- Con la doble ingesta del índice de hoy, los 2 fragmentos que llegan al modelo en T2 son el mismo fragmento.
- Los SLM dan salidas idénticas en las tres repeticiones; la variación de calidad entre repeticiones es ruido del juez.
- A nivel sistema: un SLM llamó a la herramienta de imágenes con una ruta inventada y el grafo respondió HTTP 500;
  sin max_tokens (rama openai de llm_factory) una consulta tardó cerca de 396 s.
- La cuenta de OpenAI se desactivó por facturación a las 00:34 y se completó todo tras la recarga.
- Nivel sistema con los embeddings de producción (mismo grafo que la referencia): Llama cumple el umbral de latencia de punta a punta (p95 0.12 veces la referencia); Qwen tiene mediana mucho menor que la referencia pero su p95 no cumple por las generaciones sin max_tokens; Phi no admite herramientas en Ollama y ArchIA falla en 11 de 25 consultas.
- Con embeddings locales y Ollama con un solo modelo cargado, cada consulta con recuperación recarga modelos en la GPU: un despliegue 100% local debe permitir dos modelos cargados.
- Las salidas de los SLM son idénticas entre repeticiones: cada configuración SLM es una muestra de 54 llamadas (intervalos de Wilson en analisis_v1.json, p_primer_intento_wilson); con 54 llamadas, 0.985 exige 54 de 54.

_Estado final a las 09:21 (hora de Colombia): todo medido y entregado desde las 04:44; la sesión quedó cortada por el límite de uso entre las 04:45 y las 09:21. Versiones finales en ~/paquete_S10: presentación regenerada a las 04:44 (25 láminas), informe 04:41 (20 páginas), guía 04:42 (29 páginas; sus imágenes de las láminas 12, 18, 20 y 25 son de la versión de las 04:40, con el mismo contenido y otro ajuste visual). La hoja experta no llegó: la kappa queda pendiente para S12 (23 de octubre); el vigilante se detuvo y la kappa se calcula a mano (sección D). Gasto de API: 15.47 USD de 25. La clave de OpenAI se borró y los proxies que la tenían en memoria se detuvieron. Pendientes menores conocidos (no corregidos para no cambiar lo presentado): en la taxonomía, 3 fallos de Phi descrito etiquetados «tipo de dato incorrecto» son JSON inválido (artefacto de la extracción del runner), y el T5-04 de Llama trae PlantUML antes del Mermaid, que el caso permite._

---

# Informe de traspaso: entregable del checkpoint S8

> **Si abres una sesión nueva de Claude Code para continuar, dale este archivo primero.**
> Escrito el jueves 24 de septiembre de 2026 a las 23:05, la noche antes del checkpoint.
> La memoria persistente de Claude (`C:\Users\USUARIO\.claude\projects\C--Users-USUARIO-Desktop\memory\`)
> tiene 17 archivos con todo el historial del proyecto; este informe resume lo necesario para terminar esta noche.


## 000. VERSIÓN FINAL DEL CHECKPOINT (viernes 25-sep, 01:00)

Deck de 25 láminas y informe de 6 páginas en el Escritorio, con tildes (revisados con el corrector de Word) y notas del orador en cada lámina. Estructura pedida por el usuario: (1) qué se hizo, (2) recursos con ejemplos, (3) cada prueba con qué es, cómo se hizo, un ejemplo real por modelo y sus métricas, (4) pasos pendientes según el cronograma de la propuesta.

Nuevo esta noche:
- **Corrida 2** (`resultados/corrida2-20260925`, config `arnes/config_mejoras.json`): modo `descrito` (campos en prosa, reintento que devuelve el error) y guiado con 2048 tokens. Validez al primer intento, libre → descrito: Qwen 88.9 → 98.2%, Phi 57.4 → 85.2%, Llama 90.7 → 96.3%; media 79.0 → 93.2% (96.9% tras reintento). 0 de 71 respuestas descritas válidas con campos vacíos, frente a 3 de 71 en modo guiado.
- **Límite identificado:** 2048 tokens en modo guiado arregla a Phi (1 → 0 fallos finales) pero no a Llama (3 → 5); sus salidas guiadas llegan al tope sin cerrar el JSON.
- **Curva de contexto** (`resultados/experimento_presupuesto`, clasificación manual): rechazos 12/15 con 2×400, 5/15 con 2×1000, 1/15 con 2×2000, 0/15 con páginas completas.
- **Memoria explicada:** `corrida1-20260924/arquitectura_modelos.json`; la caché teórica de Phi (3.22 GB, 32 cabezas de caché) coincide con lo medido (3.23 GB).
- **Diagramas, métrica estricta:** tipo Mermaid válido y tipo pedido (Qwen 3 de 4, Phi 1 de 4, Llama 1 de 4 del tipo pedido).

Scripts del entregable: `build_deck_s8.py`, `build_informe_s8.py`, `exportar.ps1` (PDF), `render_deck.ps1` (PNG), `verificar_deck.ps1` (PowerPoint conserva los 24 gráficos), `ortografia.ps1` y `ortografia_informe.ps1` (corrector de Word). Versiones anteriores en `entregable/anteriores/`.

---

## 00. ENTREGABLE TERMINADO (viernes 25-sep, 00:05)

Todo lo de la lista "Falta" de abajo está hecho. Archivos finales en el Escritorio:
- `Checkpoint S8 - Conjunto de evaluacion y arnes.pptx` y `.pdf` (10 láminas, revisadas una por una).
- `S8 - Conjunto de evaluacion, arnes y primera medicion.docx` y `.pdf` (5 páginas, carta vertical).

Correcciones de la última pasada:
- Notación numérica: el punto se reserva para decimales (90.7%, 3.1 GB). Las latencias de respuesta van en segundos (1.35 s, no "1.355 ms") y los enteros no llevan separador hasta 4 cifras (2192 vectores), como recomienda la RAE.
- Las etiquetas del gráfico de la lámina 6 son texto fijo; con formato numérico PowerPoint ponía coma decimal y no coincidían con la tabla.
- Lámina 4: la "redundancia activa" se describe como "solo aparece como entrada del índice analítico, sin contenido", no como "no está en el corpus".
- Informe: las tablas ya no se parten entre páginas.

Para regenerar: `cd entregable; python build_deck_s8.py; python build_informe_s8.py; .\exportar.ps1`.

---

## 0. ESTADO ACTUALIZADO (jueves 24-sep, 23:30)

**Hecho y verificado:**
- `conjunto_evaluacion/casos.jsonl` y `casos.csv`: **25 casos** (T1 6, T2 6, T3 4, T4 5, T5 4), 12 ES y 13 EN, 11 preguntas originales de ArchIA + 14 nuevas. Verificación adversarial: 13 OK, 12 corregidos, 0 descartados (`verificacion.csv`). Cobertura: 14 indexado, 5 no_indexado, 6 fuera_de_corpus.
- `conjunto_evaluacion/rubrica.md`: 3 ejes de 0 a 5 con descriptores por nivel.
- Arnés completo en `arnes/`: esquemas, prompts, backends, runner, orquestador, resumen, juez (implementado, se activa en S9), experimento_recorte, medir_memoria, README, config. Probado con backend simulado y contra modelos reales.
- Ollama 0.34.4 instalado; modelos qwen2.5:3b, phi3.5 y llama3.2:3b descargados. Servidor corriendo con `OLLAMA_CONTEXT_LENGTH=8192` (si se reinicia la PC, relanzar así: `$env:OLLAMA_CONTEXT_LENGTH="8192"; ollama serve`).
- `corpus/` copiado dentro del paquete (ya no depende de la carpeta temporal de la sesión).
- Resultados de Qwen (2 modos) completos: libre 88.9% de validez al primer intento (proyección 7 llamadas 43.9%); **guiado 100%**. La guía cuesta latencia: respuesta típica 1.36 s a 2.43 s.
- Artefacto detectado y corregido: `localhost` sumaba 2044 ms por petición en Windows; se usa `127.0.0.1`.

**Corriendo como proceso independiente (sobrevive si la sesión se corta):**
- Orquestador PID 25052, log en `resultados/corrida1-20260924/orquestador.log`. Va por phi3.5; luego llama3.2:3b. Con `--saltar-completos` se puede relanzar sin repetir lo ya hecho:
  `cd arnes; python -u orquestador.py --config config.json --id-corrida corrida1-20260924 --saltar-completos`

**Falta, en orden:**
1. Cuando termine la matriz: `python resumen.py --dir ../resultados/corrida1-20260924`
2. `python experimento_recorte.py --modelos qwen2.5:3b phi3.5 llama3.2:3b` (solo con la GPU libre; no correr en paralelo con la matriz).
3. `python medir_memoria.py --modelos qwen2.5:3b phi3.5 llama3.2:3b --salida ../resultados/corrida1-20260924/memoria_modelos.json`
4. `cd ../entregable; python build_deck_s8.py` genera `Checkpoint S8 - Conjunto de evaluacion y arnes.pptx` en el Escritorio (10 láminas, lee los números de los resultados). Exportar a PDF con PowerPoint por COM y revisar visualmente cada lámina.
5. Informe corto en Word (carta vertical, sin guiones largos) y actualizar la memoria.

**Hallazgos nuevos de esta noche (verificados):**
- 6 de las 11 preguntas originales de ArchIA no se responden con lo que ArchIA indexa; **las dos que prueban local_RAG quedan fuera** ("Dividir y paralelizar" solo está en SSA25, no indexado; "Redundancia activa" solo aparece como entrada del índice de SAIP, sin contenido).
- El extracto SAIP es solo portada, contenido, prefacio, capítulo 4 e índice analítico.
- En T2 con recuperación perfecta y el recorte de ArchIA, Qwen rechazó responder en 5 de 6 casos por falta de contexto; el experimento del recorte lo pone a prueba.
- En modo libre los modelos fallan por estructura, no por conocimiento: devuelven el esquema en vez de llenarlo, o anidan la respuesta bajo el título del esquema.
- Phi-3.5 ocupa 5.0 GB en GPU a 8192 de contexto, frente a 2.4 GB de Qwen.

**Nota:** los generadores antiguos (`build_*.py` del scratchpad) se perdieron con la limpieza de la carpeta temporal; el generador del deck S8 vive ahora en `entregable/build_deck_s8.py`.

---

## 1. Qué se entrega y cuándo

- **Checkpoint quincenal: viernes 25 de septiembre de 2026, 8:30 a.m.** (semana S8), con el asesor Darío Correal y los co-asesores de Bancolombia.
- Según el cronograma de la propuesta, este checkpoint cierra la primera mitad del Sprint 1 y su compromiso es: **"conjunto de evaluación y arnés de medición operativos"**.
- Actividades de S7 y S8 en el plan:
  1. Conjunto de evaluación: **20 a 30 casos con respuesta de referencia y rúbrica** (S7 a S8).
  2. Arnés de medición reproducible que registra modelo, cuantización, prompt, hardware y parámetros, y **escribe resultados en CSV** (S7 a S9).
  3. Línea base del corpus de recuperación corregida y reconstruida, con **conteo de fragmentos antes y después** (S7).
- Entrega final del proyecto: **S16, 20 de noviembre**. S17 y S18 son reserva.

**Lo que el usuario pidió esta noche:** "revisa el cronograma, genera el entregable para mañana, haz todo lo posible, y genera una presentación al respecto".

---

## 2. El proyecto en tres líneas

- **Estudiante:** Andrés Camilo Caballero Ayala, código 202216295, ac.caballero@uniandes.edu.co, pregrado Ingeniería de Sistemas y Computación, Uniandes. Proyecto de grado 2026-2, individual.
- **Tema:** Small Language Models (Línea 01 de Bancolombia). Título: *"Small Language Models para asistencia en arquitectura de software: benchmark y framework de selección de modelo para ArchIA"*.
- **Alcance elegido:** benchmark reproducible de SLM locales frente a un LLM grande por API, sobre las tareas de **ArchIA** (asistente de arquitectura del grupo, en LangGraph), más un framework de selección de modelo. Router híbrido = trabajo futuro.

---

## 3. Mapa de carpetas

| Ruta | Qué hay |
|---|---|
| `C:\Users\USUARIO\Desktop\benchmark-slm\` | **Carpeta del entregable de esta noche** |
| `...\benchmark-slm\arnes\` | Código del arnés de medición (en construcción) |
| `...\benchmark-slm\conjunto_evaluacion\` | Conjunto de evaluación (lo llena el workflow) |
| `...\benchmark-slm\resultados\` | CSV de las corridas y resúmenes |
| `...\benchmark-slm\CONTINUAR_AQUI.md` | Este archivo |
| `C:\Users\USUARIO\Downloads\ArchIA-main\ArchIA-main\` | Repositorio de ArchIA (solo lectura, no se modifica) |
| `C:\Users\USUARIO\Desktop\` | Entregables anteriores: propuesta, especificación S6, protocolo del comité, deck S6 |
| Scratchpad: `C:\Users\USUARIO\AppData\Local\Temp\claude\C--Users-USUARIO-Desktop\bd36692a-0447-4dab-b15b-2f0ee2f0853b\scratchpad\` | Archivos de trabajo temporales (abajo) |
| `...\scratchpad\corpus\<LIBRO>\pNNNN.txt` | **Texto de los 6 PDFs del corpus, una página por archivo** |
| `...\scratchpad\ollama\` | Instalador de Ollama, script `setup.ps1` y `setup.log` |
| `...\scratchpad\build_*.py` | Generadores de los documentos anteriores (docx y pptx) |

### Entregables previos en el Escritorio
- `Propuesta PG - Small LLM - Andres Camilo Caballero.docx/.pdf`: propuesta con cronograma S1-S18.
- `S6 - Especificacion de tareas, metricas y umbrales.docx/.pdf`: **define las 5 tareas, las métricas, los umbrales y el esquema del CSV. Es la especificación que el arnés implementa.**
- `Protocolo de manejo de datos - PG Small LLM.docx/.pdf`, `Carta de aprobacion director de tesis - PG Small LLM (para firma).docx`: comité de ética.
- `Checkpoint S6 - Proyecto Small LLM.pptx/.pdf` y `(corregido).pptx`: deck del checkpoint anterior, 8 láminas. **La versión (corregido) es la buena.**

---

## 4. Lo que está corriendo en segundo plano

### 4.1 Workflow que construye el conjunto de evaluación
- **Task ID:** `w4izh9su8`  ·  **Run ID:** `wf_91612978-f8f`
- 5 agentes constructores (uno por tarea T1 a T5, 25 casos) y 5 verificadores adversariales que abren las páginas citadas e intentan refutar cada caso.
- **Resultados por agente:** `C:\Users\USUARIO\.claude\projects\C--Users-USUARIO-Desktop\bd36692a-0447-4dab-b15b-2f0ee2f0853b\subagents\workflows\wf_91612978-f8f\journal.jsonl` (una línea `{"type":"result",...}` por agente).
- **Script:** `C:\Users\USUARIO\.claude\projects\C--Users-USUARIO-Downloads-ArchIA-main-ArchIA-main-back-src\bd36692a-0447-4dab-b15b-2f0ee2f0853b\workflows\scripts\conjunto-evaluacion-slm-wf_91612978-f8f.js`
- **Si se cortó:** en la MISMA sesión, `Workflow({scriptPath: <script>, resumeFromRunId: "wf_91612978-f8f"})` reutiliza lo ya hecho. En una sesión NUEVA no se puede reanudar: lee el `journal.jsonl`, rescata los casos de las líneas `result` y, si faltan tareas, relanza solo esas.
- **Qué hacer con el resultado:** fusionar casos y veredictos. `OK` se conserva; `CORREGIR` se reemplaza con los campos `*_corregida(os)`; `DESCARTAR` se elimina. Escribir `conjunto_evaluacion\casos.jsonl`, una vista `casos.csv` y reportar el conteo por cobertura.

### 4.2 Instalación de Ollama y modelos (autorizada por el usuario)
- **Task ID de fondo:** `b3c5te76v`  ·  **Log:** `...\scratchpad\ollama\setup.log`
- Descarga `OllamaSetup.exe` desde ollama.com (ya descargado, 1.5 GB), lo instala en modo silencioso en `%LOCALAPPDATA%\Programs\Ollama\ollama.exe`, levanta el servidor en `localhost:11434` y baja **qwen2.5:3b, phi3.5 y llama3.2:3b** (~6 GB).
- **Si se cortó:** `& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull <modelo>` reanuda descargas parciales. Verificar con `ollama list` y `Invoke-RestMethod http://localhost:11434/api/tags`.
- **Hardware:** NVIDIA GeForce RTX 4060, **8 GB de VRAM**, 34 GB de RAM. Es el "hardware modesto controlado" del proyecto: aquí se mide latencia.

---

## 5. Plan de esta noche, con estado

### A. Conjunto de evaluación v1  ·  en curso (workflow)
- **25 casos:** T1 conceptos (6), T2 consulta sobre corpus (6), T3 ASR y tácticas (4), T4 evaluación de propuesta (5), T5 diagramas (4). Español e inglés mezclados.
- Cada caso: `id, tarea, idioma, pregunta, respuesta_referencia, puntos_clave (3-6), fuentes [{libro, paginas}], esquema_archia, cobertura, origen, notas`.
- **`cobertura`** es un dato experimental central: `indexado` (SAIP o EVAL, los que ArchIA indexa), `no_indexado` (solo los capítulos SSA, que ArchIA no indexa), `fuera_de_corpus` (mide conocimiento paramétrico).
- **Falta:** fusionar resultados, escribir `casos.jsonl`/`casos.csv` y **`rubrica.md`**: rúbrica 0-5 por eje con descriptores por nivel (tres ejes: corrección teórica, viabilidad, alineación con requisitos, adaptados por tipo de tarea). La especificación S6 lo pide y el deck S6 lo listó como faltante.

### B. Arnés de medición  ·  en construcción
Diseño (todo en `benchmark-slm\arnes\`, solo stdlib + `requests`, sin LangChain):

| Archivo | Rol | Estado |
|---|---|---|
| `esquemas.py` | Los 5 esquemas copiados textualmente de `graph.py` + validador propio | **Hecho** |
| `prompts.py` | Constructores de prompt por tarea que reproducen los de ArchIA, incluido el prompt exacto del clasificador (graph.py:2522) | Pendiente |
| `backends.py` | Cliente compatible con la API de OpenAI por `requests` con streaming SSE (para medir tiempo al primer token), más `MockBackend` para probar sin modelos | Pendiente |
| `metricas.py` | Tiempos, tokens, validación de esquema, taxonomía de fallos, muestreo de VRAM con `nvidia-smi` | Pendiente |
| `runner.py` | Corre todo el conjunto contra UNA configuración y escribe el CSV | Pendiente |
| `orquestador.py` | Un subproceso por configuración (modelo x cuantización x modo de formato) | Pendiente |
| `resumen.py` | Agrega CSVs: p50/p95, éxito de esquema, proyección p^3 y p^7, exactitud del clasificador | Pendiente |
| `config.json`, `README.md` | Catálogo y uso | Pendiente |

**Pruebas que corre por cada caso:**
1. **Prueba del clasificador:** la pregunta pasa por el prompt textual de `classifier_node` y se valida contra `ClassifyOut`. Mide el punto más crítico de ArchIA: el primer nodo del grafo, sin try/except. Se valida además exactitud: el idioma esperado es el del caso y la intención se deriva de la tarea (T1, T2, T4 → architecture; T3 → asr o tactics; T5 → diagram).
2. **Prueba de la tarea:** la pregunta con el esquema que ArchIA exige para esa tarea.

**Dos modos de formato**, que es un contraste experimental valioso:
- `libre`: el esquema se pide solo en el prompt. Mide la capacidad del modelo.
- `json_schema`: se envía `response_format` con el esquema (decodificación guiada). Mide lo que garantiza la pila de servicio.

**Columnas del CSV** (definidas en la especificación S6): id_corrida, marca_tiempo, modelo, cuantizacion, servidor_version, num_ctx, prueba, id_tarea, id_caso, idioma, cobertura, modo_formato, version_prompt, config_recuperacion, n_fragmentos, tokens_entrada, tokens_salida, ttft_ms, total_ms, tokens_por_s, exito_esquema, reintentos, categoria_fallo, errores_esquema, memoria_pico_mb, hardware.

**Calidad por rúbrica:** el juez automático queda implementado pero **no se corre esta noche**: requiere un modelo de referencia grande por API que aún no está disponible, y un modelo pequeño juzgando a otros pequeños sería metodológicamente débil. Esta noche se miden las métricas objetivas. Eso es consistente con el cronograma: el benchmark v1 completo es S9-S10.

### C. Primera corrida real en la RTX 4060  ·  espera a Ollama
- 3 modelos x 25 casos x (clasificador + tarea), modo `libre`; si alcanza el tiempo, también `json_schema`.
- `temperature=0`, semilla fija, `num_ctx` explícito en 8192 (evita el truncamiento silencioso de 4096).
- Se sirve por el endpoint compatible con OpenAI de Ollama (`http://localhost:11434/v1`), **no** por el cliente nativo.

### D. Conteo del corpus antes y después  ·  opcional
Con el texto ya extraído: fragmentos de 2 PDFs (hoy) frente a 6 PDFs, y el efecto de la doble ingesta. No requiere embeddings.

### E. Informe y presentación del checkpoint S8  ·  al final
- Informe corto en Word, carta vertical, sin guiones largos.
- Presentación de 7 a 9 láminas (ver preferencias abajo) con: dónde estamos en el cronograma, el conjunto de evaluación, el arnés, los primeros resultados reales si la corrida alcanza, estado del acceso al clúster, y plan S9-S10.
- Generadores reutilizables: `...\scratchpad\build_deck_v2.py` (helpers de pptx en `deck_helpers.py`) y `...\scratchpad\build_spec.py` (docx). Exportar a PDF con Word/PowerPoint por COM desde PowerShell; renderizar a PNG con `pypdfium2` para revisar visualmente.

---

## 6. Decisiones técnicas y por qué

1. **Servir modelos por un endpoint compatible con OpenAI, no con `ChatOllama`.** La rama Ollama de `llm_factory.py` fija `num_ctx=4096` y descarta `timeout`, `max_tokens` y `max_retries`. Además el modelo de referencia usa el cliente de OpenAI; usar el mismo cliente aísla el modelo como única variable.
2. **Para conmutar el modelo en ArchIA, usar `ROS_LG_LLM_MODEL`, nunca `OLLAMA_MODEL`.** `diagram_nl.py` lee también `OLLAMA_MODEL` con otro valor por defecto; cambiarla altera dos componentes a la vez.
3. **La latencia se mide en hardware local controlado (la RTX 4060), no en el clúster**, porque las GPU del clúster son compartidas y no se reservan. En el clúster: calidad, cuantización y ajuste fino.
4. **Umbral de validez de esquema 0.985 por llamada**, porque 7 llamadas estructuradas encadenadas dan p^7: con p=0.95 solo completa el 70% de las consultas complejas.
5. **Esta noche se mide a nivel modelo**, no el grafo completo: el Python del usuario no tiene LangChain y ArchIA pide 205 dependencias. El nivel sistema queda para S9-S10.

---

## 7. Hallazgos verificados que sirven para la presentación

Sobre el sistema que se mide (usar solo como insumo de decisiones del proyecto, **no** como recorrido por ArchIA):
- El mecanismo de sustitución de modelo existe en `llm_factory.py`, pero **la rama local nunca se ha ejercitado**: los modelos de `OLLAMA_ALIASES` solo aparecen en esa tabla, y `.env.example` selecciona OpenAI.
- 16 puntos de invocación al LLM, 7 con salida estructurada; **solo 2 tienen fallback**; el clasificador (primer nodo) no tiene ninguno.
- `local_RAG` entrega 2 fragmentos de 400 caracteres: el modelo ve unos 800 caracteres de contexto.

Nuevos de esta noche, sobre el corpus:
- **El archivo `Software architectures evaluation.pdf` es en realidad *Documenting Software Architectures*** (Clements et al., borrador de 2001, 342 páginas), pero ArchIA lo indexa con el título *"Evaluating Software Architectures"*. Las fuentes que ArchIA muestra al usuario nombran el libro equivocado.
- **`Software Architecture in practice.pdf` es un extracto de 62 páginas**, no el libro completo.
- Ojo: una primera búsqueda sugirió que "Redundancia activa" no está en el corpus, pero **sí hay páginas sobre redundancia** en SAIP y EVAL, solo que sin ese nombre exacto. No afirmar lo contrario; la cobertura real la determina el conjunto de evaluación caso por caso.

---

## 8. Estado de otros frentes

- **Acceso al clúster GPU (deeplab.virtual.uniandes.edu.co): bloqueado.** El usuario SIS existe, pero `deeplab` solo resuelve en el DNS interno. La Universidad migró de Pulse Secure a **Cloudflare One (WARP)**; el cliente quedó instalado con el equipo `uniandes`, pero al autenticarse con Azure AD responde **"That account does not have access"**: la cuenta del estudiante no está en la política de acceso. Se escaló a la DSIT (ticket en Mis Solicitudes) y a admonsis. Presentarlo como "bloqueado por habilitación de acceso, escalado"; no bloquea el trabajo de S7-S8.
- **Comité de ética:** solicitud preparada con protocolo de datos y carta del director (pendiente la firma de Correal).

---

## 9. Preferencias del usuario (obligatorias)

- **Nunca usar guiones largos ni medios** en los textos; usar comas. Rangos de semana como "S1-S6" o "S1 a S6".
- Documentos en **Word carta vertical** y convertidos a PDF.
- Presentaciones **sobre su proyecto de SLM, no un recorrido por ArchIA**: los hechos del sistema solo aparecen cuando justifican una decisión propia.
- **Sin lámina final de peticiones o decisiones**; el deck cierra en el plan y el cumplimiento del cronograma.
- Mostrar que **se está cumpliendo el cronograma**.
- Responder en español.

---

## 10. Cómo continuar en una sesión nueva, paso a paso

1. Abrir Claude Code con directorio de trabajo `C:\Users\USUARIO\Desktop` y pedirle que lea este archivo.
2. Revisar `...\scratchpad\ollama\setup.log`. Si no dice `LISTO`, correr los `ollama pull` que falten.
3. Revisar el `journal.jsonl` del workflow. Si están los 10 resultados, fusionar el conjunto (sección 4.1). Si faltan, relanzar solo las tareas faltantes con el mismo diseño de prompts del script.
4. Terminar los archivos pendientes del arnés (tabla de la sección 5.B), probarlo primero con `MockBackend` y luego contra `http://localhost:11434/v1`.
5. Correr la primera medición real y generar el resumen.
6. Escribir `rubrica.md`, el informe corto y la presentación del checkpoint S8.
