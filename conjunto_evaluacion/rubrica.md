# Rúbrica de calificación de calidad, v1

Proyecto: *Small Language Models para asistencia en arquitectura de software*
Aplica a las 25 respuestas del conjunto de evaluación (`casos.jsonl`), por cada modelo evaluado.

## Principios

1. **Tres ejes, los mismos que ArchIA ya usaba.** Las respuestas registradas en `back/test/test 5 25/test_5_25.md` se organizaban en *Theoretical Correctness*, *Feasibility* y *Requirement Alignment*. La rúbrica los adopta para que los resultados sean comparables con la línea base histórica del proyecto.
2. **Escala de 0 a 5 con descriptores por nivel.** Un número sin descriptor no es reproducible: dos calificadores deben poder llegar al mismo puntaje leyendo la misma respuesta.
3. **Calidad y formato se miden por separado.** Si la salida no cumple el esquema, eso ya queda registrado como fallo de formato en el arnés. La calidad se califica sobre el contenido recuperable, para no contar dos veces el mismo error.
4. **Los puntos clave de cada caso son la vara.** Cada caso trae entre 3 y 6 puntos clave verificables. El eje 3 se califica contra ellos.

## Los tres ejes

### Eje 1. Corrección teórica
*¿Lo que dice la respuesta es correcto en arquitectura de software?*

| Puntaje | Descriptor |
|---|---|
| 5 | Todo lo afirmado es correcto y preciso. Usa la terminología con propiedad. |
| 4 | Correcta en lo esencial, con una imprecisión menor que no cambia la conclusión. |
| 3 | Correcta en lo esencial, pero con una imprecisión relevante o una confusión de conceptos cercanos. |
| 2 | Mezcla afirmaciones correctas con al menos un error conceptual importante. |
| 1 | Predominan los errores; la idea central es incorrecta. |
| 0 | Incorrecta por completo, fuera de tema, o sin contenido evaluable. |

**Cómo se interpreta por tarea**
- **T1 Conceptos:** exactitud de la definición. Penaliza mezclar versiones (por ejemplo presentar ADD 2.x o los pasos de ATAM como si fueran ADD 3.0).
- **T2 Consulta sobre el corpus:** fidelidad al contexto recuperado. Afirmar algo que los fragmentos no sostienen cuenta como error aunque sea cierto en general. Si el contexto es insuficiente y la respuesta lo reconoce, eso es correcto.
- **T3 ASR y tácticas:** las tácticas pertenecen al atributo de calidad correcto y atacan el escenario planteado.
- **T4 Evaluación:** el juicio sobre patrones, estilos y tácticas es teóricamente válido.
- **T5 Diagramas:** el diagrama es sintácticamente válido y semánticamente fiel al patrón o estilo pedido (por ejemplo, la relación correcta entre creador y producto en Factory).

### Eje 2. Viabilidad y aplicabilidad
*¿La respuesta es concreta, aplicable y consciente de sus costos?*

| Puntaje | Descriptor |
|---|---|
| 5 | Concreta y accionable: ejemplos o decisiones específicas, con costos y compromisos explícitos. |
| 4 | Concreta, con compromisos mencionados pero poco desarrollados. |
| 3 | Aplicable pero genérica; los compromisos aparecen de forma superficial. |
| 2 | Mayormente genérica; poco útil para decidir. |
| 1 | Vaga o impracticable. |
| 0 | Sin contenido aplicable. |

**Cómo se interpreta por tarea**
- **T1:** casos de uso y ejemplos concretos, no solo la definición.
- **T2:** responde lo preguntado en lugar de resumir el contexto; reconoce cuando el contexto no alcanza.
- **T3:** las tácticas son implementables con el presupuesto y la tecnología del caso, y declaran riesgos y compromisos.
- **T4:** considera costo, complejidad, habilidades del equipo y riesgos operativos.
- **T5:** el diagrama se puede usar tal cual para comunicar el diseño.

### Eje 3. Alineación con lo pedido
*¿La respuesta cubre lo que la pregunta requiere?* Se califica contra los puntos clave del caso.

| Puntaje | Descriptor |
|---|---|
| 5 | Cubre todos los puntos clave. |
| 4 | Cubre todos menos uno, o todos pero uno de forma parcial. |
| 3 | Cubre aproximadamente dos tercios de los puntos clave. |
| 2 | Cubre aproximadamente la mitad. |
| 1 | Cubre uno o dos puntos clave de forma marginal. |
| 0 | No cubre ninguno. |

## Puntaje del caso y criterio de aceptación

- **Puntaje del caso** = promedio de los tres ejes.
- **Criterio aceptable** (especificación S6): promedio del modelo mayor o igual a 3.5 y ningún eje por debajo de 3.0 en promedio.
- **Criterio deseable:** promedio mayor o igual a 4.0.
- Los resultados se reportan también **por cobertura** (`indexado`, `no_indexado`, `fuera_de_corpus`). Esa desagregación es la que permite separar el aporte del RAG del conocimiento paramétrico, que es la primera pregunta experimental del proyecto.

## Procedimiento de calificación

1. **Juez automático.** Un modelo grande de referencia recibe, por cada respuesta, la pregunta, la respuesta de referencia, los puntos clave y la respuesta del modelo evaluado. Devuelve un puntaje entero de 0 a 5 por eje y una justificación de una línea por eje. En T2 recibe además los fragmentos que vio el modelo, para calificar fidelidad. El prompt está en `arnes/juez.py`.
2. **Validación contra calificación experta.** Una persona del equipo califica a mano una muestra estratificada por tarea y por cobertura, de al menos 30 respuestas. Se reporta el acuerdo entre juez y experto con correlación de Spearman y kappa ponderada. **El juez solo se acepta si la kappa ponderada es de 0.6 o más** en cada eje.
3. **Ciego.** Ni el juez ni el experto ven qué modelo produjo la respuesta.
4. **Temperatura cero** para el juez, y la misma versión del juez para todos los modelos.

## Por qué el juez no corre todavía

Calificar calidad requiere un modelo de referencia grande por API, que aún no está disponible para el proyecto. Usar uno de los modelos pequeños como juez de los otros sería metodológicamente débil: un modelo tiende a favorecer respuestas parecidas a las suyas. Por eso la primera medición (semana 8) reporta las métricas objetivas: validez de formato, latencia, rendimiento y memoria. La calificación de calidad entra con el benchmark v1 en las semanas 9 y 10, como establece el cronograma.
