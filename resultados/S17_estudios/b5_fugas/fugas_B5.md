# B5 · Auditoría de fugas entre prompts y test (S17)

Script: `arnes/b5_fugas_s17.py` (venv rag312); cifras completas en `auditoria_fugas.json`. Se comparan 22 textos
de prompts y palancas (los que se usan y los descartados) con las 21 preguntas, respuestas de referencia y puntos clave del
test congelado: 13-gramas de palabras compartidos (umbral del S14), 6-gramas compartidos (más sensible) y coseno máximo
entre cada oración del prompt y cada pregunta o punto clave (Qwen3-Embedding-0.6B, umbral 0.85).

## Prompts y palancas frente al test

| Texto | Palabras | 13-gramas compartidos con el test | 6-gramas compartidos | Coseno máximo (oración del prompt frente a pregunta o punto clave) | Par del coseno máximo |
|---|---|---|---|---|---|
| L2 (INSTR_CTX, T1 y T2) | 85 | 0 | 0 | 0.55 | T2-02|punto_clave_4 |
| L2b (INSTR_REF, descartada) | 64 | 0 | 0 | 0.60 | T2-06|punto_clave_4 |
| L2c (INSTR_CTX_GENERAL, T1) | 86 | 0 | 0 | 0.58 | T2-04|pregunta |
| L9 (REFUERZO de formato) | 47 | 0 | 0 | 0.50 | T3-02|punto_clave_0 |
| L11 (GUIA_T1_RUBRICA, S17) | 90 | 0 | 0 | 0.69 | T1-02|punto_clave_5 |
| L15 (extensión de T1, S17) | 12 | 0 | 0 | 0.51 | T3-02|punto_clave_0 |
| L12 (PROMPT_HYDE, S17) | 27 | 0 | 0 | 0.55 | T2-05|punto_clave_5 |
| prompt de T2 de la línea base (optima) | 29 | 0 | 0 | 0.63 | T2-02|punto_clave_4 |
| clasificador de ArchIA | 47 | 0 | 0 | 0.66 | T2-04|pregunta |
| traducción de L1 | 19 | 0 | 0 | 0.48 | T4-04|punto_clave_2 |
| L3 sistema T1 (descartado) | 132 | 0 | 0 | 0.67 | T2-01|punto_clave_3 |
| L3 sistema T2 (descartado) | 92 | 0 | 0 | 0.66 | T2-02|punto_clave_4 |
| L3 sistema T3 (descartado) | 120 | 0 | 0 | 0.72 | T3-01|punto_clave_2 |
| L3 sistema T4 (en uso) | 132 | 0 | 0 | 0.75 | T4-02|punto_clave_4 |
| prefijo de T4 de ArchIA (theory) | 19 | 0 | 0 | 0.70 | T2-04|pregunta |
| prefijo de T4 de ArchIA (viability) | 15 | 0 | 0 | 0.59 | T1-05|punto_clave_3 |
| prefijo de T4 de ArchIA (needs) | 21 | 0 | 0 | 0.61 | T4-05|punto_clave_5 |
| instrucción de formato descrito (investigatorSchema) | 32 | 0 | 0 | 0.60 | T3-02|punto_clave_0 |
| instrucción de formato descrito (evaluatorSchema) | 32 | 0 | 0 | 0.60 | T3-02|punto_clave_0 |
| instrucción de formato descrito (TACTICS_ARRAY_SCHEMA) | 63 | 0 | 0 | 0.67 | T3-02|punto_clave_0 |
| instrucción de formato descrito (ClassifyOut) | 46 | 0 | 0 | 0.60 | T3-02|punto_clave_0 |
| envoltura de T3 de ArchIA | 88 | 0 | 0 | 0.74 | T3-03|punto_clave_0 |

Ningún texto comparte un 13-grama ni un 6-grama con el test, y el coseno más alto es 0.75 (L3 de T4 frente a un punto
clave de T4, por vocabulario general de evaluación de propuestas). Revisión de términos: de los 59 términos con
mayúscula o cifras de las preguntas del test, en los prompts solo aparecen "JSON" y "Return" (la instrucción fija de
formato de T3, que está a propósito en ambos lados), cifras sueltas (1, 2, 3, 5) y "ADD", que está en el prompt original
del clasificador de ArchIA ("software-architecture question (ADD, tactics, latency, ...)"): es texto de ArchIA, no de
una palanca, y sus autores también escribieron T1-01 como pregunta de referencia. Ninguna palanca nombra un concepto,
escenario, tecnología o cifra de un caso del test. L11 y L15 (S17) se escribieron desde la rúbrica; el prompt de L12 es
genérico.

## Conceptos de T1 del test que aparecen en el dev

| Concepto del test (T1) | Aparece en el dev | Dónde | Coseno máximo pregunta dev frente a pregunta test | Tipo |
|---|---|---|---|---|
| T1-01 ADD 3.0 (Attribute-Driven Design) | no | | | |
| T1-02 proxy | sí, 3 casos | D-T1-07 (respuesta_referencia); D-T1-10 (respuesta_referencia, puntos_clave); D-T4-04 (respuesta_referencia, puntos_clave) | 0.38 | tema |
| T1-03 Factory | no | | | |
| T1-04 escenario de atributo de calidad | no | | | |
| T1-05 árbol de utilidad (utility tree) | no | | | |
| T1-06 viewtype | sí, 6 casos | D-T1-01 (pregunta, respuesta_referencia); D-T1-02 (pregunta, respuesta_referencia); D-T1-03 (respuesta_referencia); D-T1-04 (pregunta); D-T1-08 (respuesta_referencia, puntos_clave); D-T1-09 (pregunta) | 0.71 | tema |

"Tema" quiere decir que el concepto aparece en el dev, pero ninguna pregunta del dev pregunta lo mismo que la del test
(coseno de las preguntas menor o igual a 0.85). Factory no aparece en el dev. Proxy aparece solo dentro de respuestas de
referencia y puntos clave de otros conceptos (Circuit Breaker, Strangler Fig, un caso de T4), que los modelos no ven:
solo los ven los evaluadores. Viewtype aparece en 4 preguntas de T1 del dev (estilos dentro de un viewtype) y en
respuestas de referencia: es el mismo libro y el mismo vocabulario, pero otra pregunta.

## Conclusión

No hay fuga de contenido del test hacia los prompts ni hacia las palancas: cero 13-gramas, cero 6-gramas y similitud
semántica máxima de 0.75, por debajo del umbral. Todos los textos de las palancas son instrucciones genéricas de
formato, uso del contexto o cobertura derivadas de la rúbrica. El único solapamiento entre el dev (donde se eligieron las
palancas) y el test de T1 es de tema: el viewtype del borrador de Documenting Software Architectures aparece en varias
preguntas del dev, y "proxy" aparece de pasada en respuestas de referencia, sin que ninguna pregunta del dev pida lo
mismo que una del test. Ese solapamiento no explica la nota de T1-06 (viewtype): todas las configuraciones pierden allí
por el mismo punto clave atado al libro.

## Adenda (25 nov): dev ampliado de T1 (C2)

Fuente: `b5_fugas/addendum_dev_ampliado.json` y `c2_palancas_t1/descontaminacion_dev_T1.json`. Los 20 casos nuevos del dev
ampliado (D-T1-11 a D-T1-30) se descontaminaron contra el test, el dev y el holdout fresco antes de sellarse: 0 descartados en
la versión final, 0 13-gramas compartidos y coseno máximo 0.774 (umbral 0.85). En el primer intento se descartaron 2 casos que
chocaban con el holdout (incidencia registrada en `decisiones_S17.json`).

Conceptos de T1 del test que reaparecen en el dev ampliado (mismos patrones de B5):
- T1-02 (proxy): D-T1-26 pregunta por la malla de servicios y menciona "proxies sidecar". Es un concepto distinto que usa la
  palabra: solapamiento de tema, no de pregunta.
- T1-06 (viewtype): D-T1-14 (estilo de implementación del viewtype de asignación) y D-T1-28 (Siemens Four Views, documentadas
  con viewtypes) lo nombran en la pregunta; D-T1-11 y D-T1-17 solo en la referencia. Son preguntas sobre otros conceptos del
  mismo libro (Clements et al.): solapamiento de tema. Ninguna pregunta qué es un viewtype.
- T1-01, T1-03, T1-04 y T1-05: sin apariciones.
- En sentido inverso, D-T1-13 (CQRS) toca un tema que aparece en el test en T4-05 (otra tarea).

Conclusión: el dev ampliado comparte temas del corpus con el test, como era de esperar, pero ninguna pregunta repetida ni
parafraseada (coseno máximo 0.774). Como la variante de T1 se eligió en ese dev, el resultado de C3 en T1-06 podría
beneficiarse algo del tema compartido; por eso la evidencia confirmatoria de T1 es el holdout, que tampoco comparte preguntas.
