# Diagnóstico de T1 (conceptos), S17 · C1

Sin correr ni calificar nada nuevo. Fuentes: 290 ítems de T1 ya calificados (hoja del test del S16 con 3 evaluadores, 36
ítems; hoja del test del S14, 24 ítems; 8 hojas del dev del S14 y del S16, 230 ítems), recopilados por
`arnes/c1_t1_items_s17.py` en `t1_items.jsonl`; análisis en `arnes/c1_diagnostico_s17.py` (`c1_cifras.json`); auditoría
ciega de los puntos clave del dev en `auditoria_puntos_clave_T1.json` (subagente, solo preguntas y puntos clave).

Nota de método: C1 pidió leer las justificaciones del test. Por eso las hipótesis de abajo están informadas por el test, y
la variante de T1 se elige en el dev ampliado (C2) y se confirma en el holdout fresco (B4), que nadie de la sesión ha visto.

## 1. Dónde se pierde la nota

T1 en el test del S16 (mediana de 3 evaluadores por eje):

| Configuración | Media T1 | Corrección | Viabilidad | Alineación | Media sin T1-01 |
|---|---|---|---|---|---|
| Granite recomendada | 3.17 | 3.67 | 2.83 | 3.00 | 3.80 |
| gpt-5-mini | 3.28 | 3.33 | 3.50 | 3.00 | 3.93 |
| Qwen3.8 27B | 3.28 | 4.00 | 2.83 | 3.00 | 3.93 |
| Final del S14 | 2.89 | 3.50 | 2.67 | 2.50 | 3.47 |
| Qwen3.5 4B | 2.89 | 3.33 | 2.50 | 2.83 | 3.47 |
| Línea base | 1.28 | 1.67 | 1.33 | 0.83 | 1.53 |

- **Un caso fuera del corpus da 0 en las seis configuraciones** (T1-01). Granite se niega ("no está en el contexto")
  a pesar de L2c; gpt-5-mini, el 27B, el 4B y la línea base interpretan mal el término. Con n = 6, ese caso vale 0.63
  puntos de la media de Granite. Sin él, Granite, gpt-5-mini y el 27B quedan sobre 3.5. En el dev pasó lo mismo antes de
  L2c: Granite y el 27B se negaron en los dos casos fuera del corpus del dev (Circuit Breaker y Strangler Fig).
- **La viabilidad es el eje más bajo** en el test (media de los 36 ítems 2.61) y en el dev (2.84 en 230 ítems), contra la
  corrección (3.25 y 4.22).

## 2. Causas en las justificaciones

Clasificación multietiqueta por reglas de palabras clave publicadas en `c1_cifras.json` (`reglas_causas`), sobre los
ítems con media menor que 4. Porcentaje de esos ítems que tiene cada causa:

| Causa | Test S16 (25 ítems) | Test S14 (20) | Dev (162) |
|---|---|---|---|
| Omite un punto clave específico ("no relaciona", "no explica", "omite") | 76% | 50% | 62% |
| Error conceptual o fuera de tema | 44% | 30% | 1% |
| Ejemplo ausente o no concreto (sin medida, genérico) | 40% | 25% | 32% |
| Sin compromisos ni costos | 24% | 30% | 26% |
| Definición incompleta o superficial | 20% | 10% | 19% |
| Rechazo o sin contenido ("no lo cubre") | 8% | 10% | 6% |
| Respuesta corta | 8% | 5% | 3% |

Lectura: en el test pesan los errores de interpretación (casi todos en T1-01 y en la línea base); en el dev, que tiene
conceptos más estándar, pesan las omisiones, los ejemplos poco concretos y la falta de compromisos. "Sin compromisos ni
costos" aparece también en ítems con media de 4 o más: en el test lo dicen las justificaciones de 12 de los 36 ítems,
incluidas las de gpt-5-mini y el 27B.

## 3. Longitud

- Correlación de Spearman entre palabras de la respuesta y cada eje, sin los rechazos (n = 275):
  corrección 0.21 (IC95 0.11 a 0.34), viabilidad 0.47 (0.35 a 0.54), alineación 0.48 (0.37 a 0.57), media 0.51.
- Por tramos de longitud (terciles, sin rechazos): hasta 155 palabras, media 2.76 (viabilidad 2.29, alineación 2.30);
  de 156 a 225, media 3.60; más de 225, media 3.70. La subida se aplana después de unas 225 palabras.
- Granite escribió más corto en el test que en el dev: mediana de 165 palabras en T1 del test (98 y 101 en dos casos
  dentro del corpus) frente a 243 en el dev; gpt-5-mini 254 y el 27B 188 en el test.
- Es correlación, no causa: una respuesta más completa también es más larga. Por eso L15 (extensión objetivo) se prueba
  como palanca y no se asume.

## 4. Esquema y prompt de T1

- `investigatorSchema` de ArchIA (`graph.py`, copiado en `arnes/esquemas.py`) tiene tres campos de texto:
  `definition`, `useCases` y `examples`. **No hay lugar para compromisos, costos ni cuándo no usar el concepto**, que es
  lo que la rúbrica exige para viabilidad 5 ("con costos y compromisos explícitos") y que en T1 se lee como "casos de uso
  y ejemplos concretos, no solo la definición".
- La instrucción del arnés en modo descrito solo dice `definition: string`, `useCases: string`, `examples: string` y
  "Fill every value with your actual answer"; no pide profundidad, propósito, relación con atributos de calidad ni
  extensión. L2c agrega la regla de usar el contexto y, si no cubre, decirlo en una frase y responder con conocimiento
  general; Granite la cumple en el dev pero no en T1-01.
- En ArchIA, el nodo investigador (`researcher_node`) es un agente ReAct con un mensaje de sistema propio ("You are an
  expert in software architecture ...") que llama a `local_RAG` y a la herramienta `LLM` (con `with_structured_output`
  del mismo esquema). El arnés mide la llamada a la herramienta `LLM`, sin ese mensaje de sistema. `local_RAG` en
  producción entrega 2 fragmentos de 400 caracteres (S10); el arnés usa L1 (hasta 4 páginas, τ 0.05).

## 5. Recuperación en T1

| Conjunto | Casos T1 | Fuera del corpus | Dentro con alguna página de oro | Dentro sin contexto | Fuera con contexto |
|---|---|---|---|---|---|
| Test | 6 | 2 | 3 de 4 | 1 (T1-02, indexado: τ filtró todo) | 0 |
| Dev | 10 | 2 | 8 de 8 | 0 | 0 |

L1 no entrega contexto falso en los casos fuera del corpus. En el test un caso indexado se queda sin contexto (su página
de oro es SAIP p.31, casi sin texto en el extracto). La recuperación no explica la nota de los casos fuera del corpus;
sí puede ayudar en los casos dentro del corpus que hoy reciben 1 de 2 páginas de oro (6 de 8 en el dev).

## 6. Auditoría de los puntos clave de T1 del dev (subagente ciego; no cambia la rúbrica ni ninguna nota)

50 puntos: 26 estándar, 20 parcialmente estándar y 4 idiosincráticos. Exigencias: 10 piden terminología de un libro,
10 un ejemplo concreto, 6 una lista completa, 5 compromisos o costos, 3 cuándo usar o no, 2 una fuente o autor
específico; 20 ninguna. Los casos con más puntos no estándar son D-T1-05, D-T1-06 (un idiosincrático y tres parciales
cada uno) y D-T1-01. Para la discusión: parte de la alineación baja en T1 mide fidelidad a la formulación de un libro
(por ejemplo, "relación entre viewtype, estilo y vista" o "táctica de usar un intermediario" en el test), no solo
corrección conceptual.

## 7. Hipótesis principal

T1 no cumple por la suma de dos efectos: **(a)** un caso fuera del corpus que ningún modelo resuelve (el rechazo de
Granite y la mala interpretación de los demás valen 0.6 puntos con n = 6), y **(b)** respuestas que se quedan en la
definición: el esquema y la instrucción no piden propósito, cuándo usar y cuándo no, compromisos ni un ejemplo concreto,
y Granite escribe corto en T1 (viabilidad 2.83). La alineación pierde además por puntos clave atados a la terminología
de un libro.

Palancas que se derivan (C2): L11 (prompt de T1 guiado por la rúbrica, para (b)), L15 (extensión objetivo, para (b)),
L12 (recuperación propia de T1 y sin bloque de contexto cuando no llega nada, para el rechazo de (a) y el caso indexado
sin contexto), L13 (razonamiento solo en T1) y L14 (Best-of-N solo en T1).
