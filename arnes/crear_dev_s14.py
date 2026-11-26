# -*- coding: utf-8 -*-
"""Conjunto DEV del S14 (mejora maxima): 40 casos, 10 por tarea T1 a T4, mitad en espanol.

Solo para EVALUAR palancas (nunca entra en datos de entrenamiento). Redactado por Claude a partir de
paginas del corpus que no sustentan ningun caso del test (casos_sin_T5.jsonl), con conceptos y ASR
distintos a los del test. Mismo formato que casos.jsonl.

Uso: python crear_dev_s14.py   -> resultados/S14_mejora/dev/dev.jsonl
"""
import io
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "resultados", "S14_mejora", "dev", "dev.jsonl"))

SUF_T3_EN = (" Return exactly three architectural tactics as a JSON array; each item must include name, rationale, "
             "categories, success_probability (a number between 0 and 1) and rank (1-3).")
SUF_T3_ES = (" Devuelve exactamente tres tácticas arquitectónicas como un arreglo JSON; cada elemento debe incluir name, "
             "rationale, categories, success_probability (número entre 0 y 1) y rank (1-3).")
PK_T3_EN = ("Returns exactly three tactics, each with name, rationale, categories, success_probability in [0,1] and a "
            "unique rank 1-3 consistent with the probabilities (rank 1 = highest probability).")
PK_T3_ES = ("Devuelve exactamente tres tácticas, cada una con name, rationale, categories, success_probability en [0,1] "
            "y rank único 1-3 coherente con las probabilidades.")


def F(libro, *paginas):
    return {"libro": libro, "paginas": list(paginas)}


def cob(fuentes):
    if not fuentes:
        return "fuera_de_corpus"
    # misma convencion del test: SAIP y EVAL estan en el indice de ArchIA en produccion; los capitulos SSA no
    return "indexado" if any(f["libro"] in ("SAIP", "EVAL") for f in fuentes) else "no_indexado"


CASOS = []


def caso(id_, tarea, idioma, pregunta, ref, pk, fuentes, notas=""):
    esquema = {"T1": "investigatorSchema", "T2": "texto_con_fuentes", "T3": "TACTICS_ARRAY_SCHEMA",
               "T4": "evaluatorSchema"}[tarea]
    CASOS.append({"id": id_, "tarea": tarea, "idioma": idioma, "pregunta": pregunta, "respuesta_referencia": ref,
                  "puntos_clave": pk, "fuentes": fuentes, "esquema_archia": esquema, "cobertura": cob(fuentes),
                  "origen": "dev_S14_claude", "notas": notas, "verificacion": "dev"})


# ============================================================== T1 conceptos
caso("D-T1-01", "T1", "en", "What is the uses style of the module viewtype, and what is it used for?",
     "The uses style specializes the module viewtype's depends-on relation into the uses relation: module A uses "
     "module B if A depends on the presence of a correctly functioning B to satisfy its own specification (stronger "
     "than merely calling B). Elements are modules; the relation may carry properties describing the kind of use. "
     "It tells developers what they are and are not allowed to use, so it constrains the implementation. It is used "
     "to plan incremental development and the delivery of useful subsets of the system, system extensions, debugging "
     "and testing, and to gauge the impact of a change. It is usually documented as a matrix or two-column table of "
     "the finest-grained modules (easier than a cluttered diagram), or in UML as dependencies stereotyped <<use>>. "
     "Example: a user-interface module that uses a database module; when the UI is decomposed into A, B and C, at "
     "least one of them must use the database for the views to be consistent. Tradeoff: loops in the uses relation "
     "make it impossible to build small subsets.",
     ["Defines the uses relation as a specialization of depends-on: A uses B if A needs a correctly functioning B to "
      "meet its own specification.",
      "States its purposes: incremental development and subsets, extensions, debugging/testing, impact of changes.",
      "Mentions how it is documented (matrix or table of fine-grained modules, or UML <<use>> dependencies).",
      "Gives a concrete example of a uses relation between modules.",
      "Does not confuse it with a runtime call graph or with the layered style."],
     [F("EVAL", 76, 77)])

caso("D-T1-02", "T1", "es",
     "¿Qué es el estilo de generalización en el viewtype de módulos, para qué sirve y qué diferencia hay entre la "
     "herencia de interfaz y la herencia de implementación?",
     "El estilo de generalización especializa la relación 'es un' del viewtype de módulos: un módulo padre es una "
     "versión más general de sus hijos; el padre concentra lo común y los hijos las variaciones. Sirve para apoyar la "
     "extensión y la evolución: se extiende agregando, quitando o cambiando hijos, y un cambio en el padre se propaga a "
     "todos los hijos. Un módulo puede ser abstracto (solo define la interfaz). No se permiten ciclos. Con herencia de "
     "interfaz, el hijo promete cumplir al menos la interfaz pública del padre, lo que permite sustituir una variante "
     "por otra con poco efecto en los demás módulos. Con herencia de implementación, el hijo hereda comportamiento y lo "
     "modifica, pero no se garantiza que cumpla la interfaz del padre, así que la sustituibilidad puede romperse. En "
     "arquitectura importa más compartir interfaces que implementaciones. Ejemplo: un módulo abstracto 'Pasarela de "
     "pago' con hijos para dos proveedores. No debe confundirse con la descomposición: allí el padre se compone de sus "
     "hijos; aquí padre e hijos tienen cosas en común.",
     ["Define la generalización como especialización de la relación 'es un': el padre tiene lo común y los hijos las "
      "variaciones.",
      "Explica su propósito: extensión y evolución (agregar o cambiar hijos; cambios del padre se heredan).",
      "Distingue herencia de interfaz (promesa de cumplir la interfaz, sustituibilidad) de herencia de implementación "
      "(reutiliza comportamiento, puede romper la sustituibilidad).",
      "Da un ejemplo concreto de módulo padre con variantes.",
      "No la confunde con la descomposición (parte de)."],
     [F("EVAL", 85, 86)])

caso("D-T1-03", "T1", "en",
     "What is the pipe-and-filter style? Explain its elements, how computation proceeds, and give an example.",
     "Pipe-and-filter is a datastream style of the component-and-connector viewtype. It has one component type, the "
     "filter, a data transformer that reads streams from input ports and writes streams to output ports, and one "
     "connector type, the pipe, a binary, unidirectional, order-preserving and buffered channel from an output port to "
     "an input port. In the pure form filters interact only through pipes. Computation is data-driven: data arriving at "
     "a filter's inputs lets it compute; because pipes buffer, filters run asynchronously, concurrently and "
     "independently and do not know their neighbours, so the whole computation is the functional composition of the "
     "filters. Variants may require an acyclic graph or a linear pipeline. Analyses: the aggregate transformation and "
     "performance (stream latency, buffer sizes, schedulability). Example: Unix shell pipelines, or an ETL or "
     "image-processing chain. Tradeoffs: good reuse and parallelism, but weak for interactive or highly stateful "
     "processing and with overhead of data conversion between filters.",
     ["Identifies filters (transformers with input/output ports) and pipes (unidirectional, buffered, "
      "order-preserving connectors).",
      "Explains data-driven, asynchronous and independent computation; filters do not know their neighbours.",
      "Mentions constraints or variants (pipes connect output to input; pipeline/acyclic) or associated analyses "
      "(latency, buffers, schedulability).",
      "Gives a concrete example (e.g., Unix pipes, ETL, signal or image processing).",
      "States at least one tradeoff or situation where it is not a good fit."],
     [F("EVAL", 125, 126)])

caso("D-T1-04", "T1", "es",
     "¿Qué es el estilo cliente-servidor en el viewtype de componentes y conectores, qué análisis permite y en qué se "
     "diferencia del estilo peer-to-peer?",
     "Es un estilo de llamada y retorno: los componentes son clientes, que requieren servicios, y servidores, que los "
     "proveen mediante interfaces; el conector principal es solicitud-respuesta (request-reply), normalmente síncrono: "
     "el cliente espera hasta que el servicio termina. El flujo es asimétrico: el cliente conoce la identidad del "
     "servidor e inicia toda interacción; el servidor no conoce a los clientes antes de la solicitud. Un servidor puede "
     "actuar como cliente de otro. Puede haber restricciones (número de clientes por servidor, servidores que no hablan "
     "entre sí). Análisis: si los servidores proveen los servicios que requieren los clientes y si estos los usan bien "
     "(orden de invocación), confiabilidad ante la falla de servicios, seguridad (información solo a clientes "
     "autorizados) y desempeño (si los servidores soportan el volumen y la tasa de solicitudes). Variantes permiten al "
     "servidor notificar eventos o usar callbacks. En peer-to-peer se elimina la asimetría: cualquier componente puede "
     "pedir servicios a cualquier otro, con protocolos bidireccionales más complejos. Ejemplo: aplicación web con "
     "navegador y servidor de aplicaciones.",
     ["Define clientes, servidores y el conector solicitud-respuesta síncrono.",
      "Explica la asimetría: el cliente conoce al servidor e inicia las interacciones.",
      "Menciona al menos dos análisis (servicios requeridos/provistos, confiabilidad, seguridad, desempeño).",
      "Contrasta con peer-to-peer (sin asimetría, interacción bidireccional entre pares).",
      "Da un ejemplo concreto."],
     [F("EVAL", 127, 128)])

caso("D-T1-05", "T1", "en",
     "What is a context diagram in software architecture documentation, and what should a top-level context diagram "
     "show?",
     "A context diagram establishes the context for the information in a view packet: it shows the element (or system) "
     "being documented plus the environment it lives in, to depict the scope of the documentation and bound the problem "
     "the element must solve; it helps readers orient themselves when the documentation zooms in or moves sideways. "
     "Every context diagram shows the entity clearly delineated from external entities, the sources and destinations of "
     "data, stimuli or commands it processes and produces (in the vocabulary of the view), and a key for the notation. "
     "A top-level context diagram (TLCD), whose entity is the whole system, defines what is in and out of scope and "
     "also shows the functions the system performs, the other systems it interacts with, each class of user (end user, "
     "administrator, etc.) with its kind of interaction, and a mission statement. A pure context diagram reveals no "
     "internal architecture and no temporal information (order of interactions, data-flow conditions). Example: a "
     "library system with patrons, librarians, a payment gateway and the university identity provider around it.",
     ["Defines it as a view of the element plus its environment that sets the scope and bounds the problem.",
      "Lists what any context diagram shows: delineated entity, external sources/destinations of data or stimuli, key.",
      "Lists what a TLCD adds: system functions, external systems, classes of users and their interactions, mission "
      "statement.",
      "Notes it shows no internal detail and no temporal information or order of interactions.",
      "Gives a concrete example."],
     [F("EVAL", 187, 188)])

caso("D-T1-06", "T1", "es",
     "¿Qué es la interfaz de un elemento según la documentación de arquitecturas de software y qué se debe documentar "
     "de ella?",
     "Una interfaz es la forma en que un elemento interactúa con su entorno, es decir, con los demás elementos con los "
     "que interactúa (sus actores). Cualquier cosa que un elemento haga y que afecte el procesamiento de otro es parte "
     "de su interfaz: interacciones directas mediante recursos (llamadas locales o remotas, flujos de datos, "
     "repositorios, memoria compartida, mensajes) e indirectas (por ejemplo, dejar un recurso compartido en cierto "
     "estado). También incluye propiedades como el tiempo de respuesta. Las interfaces son plenamente arquitectónicas: "
     "sin ellas no se puede analizar ni construir el sistema. Documentar una interfaz es buscar un equilibrio: exponer "
     "solo lo que los usuarios del elemento necesitan saber y lo que es poco probable que cambie; revelar poco impide "
     "usarlo y revelar de más dificulta los cambios futuros. Regla práctica: si no quiere que la gente dependa de un "
     "dato, no lo incluya; incluirlo es una promesa de estabilidad. Puede requerir varios documentos para distintos "
     "interesados. Ejemplo: la interfaz de un servicio de pagos con sus operaciones, errores, semántica y tiempos.",
     ["Define la interfaz como la forma en que un elemento interactúa con su entorno (actores).",
      "Incluye interacciones directas (recursos) e indirectas, y propiedades como el tiempo de respuesta.",
      "Explica el equilibrio entre revelar poco y revelar de más: documentar solo aquello en lo que otros pueden "
      "confiar.",
      "Menciona que distintos interesados pueden necesitar distinta información o documentos.",
      "Da un ejemplo concreto de interfaz documentada."],
     [F("EVAL", 269, 271)])

caso("D-T1-07", "T1", "en", "What is the Circuit Breaker pattern and when should it be used?",
     "Circuit Breaker is a resilience (availability) pattern for distributed systems, popularized by Michael Nygard "
     "(Release It!) and Martin Fowler. A proxy wraps calls to a remote dependency and tracks failures. In the Closed "
     "state calls pass through; when failures or timeouts exceed a threshold it trips to Open and fails fast (or "
     "returns a fallback) without calling the dependency; after a cool-down it moves to Half-Open and lets a few trial "
     "calls through: success closes it, failure reopens it. It is used when a service calls remote dependencies that "
     "can be slow or down, to avoid exhausting threads or connections, to prevent cascading failures and to give the "
     "dependency time to recover; it is combined with timeouts, retries with backoff, bulkheads and fallbacks, and it "
     "should be monitored. Example: an order service calling a payment provider that starts timing out. Tradeoffs: "
     "thresholds and timeouts must be tuned (too sensitive trips on noise, too lax does not protect), fallbacks may "
     "return degraded results, and it adds state per dependency.",
     ["Describes it as a resilience/availability pattern that stops calling a failing remote dependency and fails "
      "fast.",
      "Explains the three states (Closed, Open, Half-Open) and the transitions driven by failure thresholds and a "
      "timeout.",
      "States when to use it: preventing cascading failures and resource exhaustion when dependencies are slow or "
      "unavailable.",
      "Gives a concrete example and mentions complementary mechanisms (timeouts, retries, fallback, bulkhead).",
      "Mentions a tradeoff (threshold tuning, degraded results, monitoring) and does not attribute it to the corpus "
      "books."],
     [], "Fuera del corpus (grep de 'circuit breaker' sin resultados). Mide conocimiento paramétrico.")

caso("D-T1-08", "T1", "es", "¿Qué es el modelo de vistas 4+1 de Kruchten y cuáles son sus vistas?",
     "Es un enfoque para documentar arquitecturas propuesto por Philippe Kruchten (1995) y adoptado por el Rational "
     "Unified Process. Tiene cuatro vistas más una que las une: la vista lógica (requisitos funcionales; clases, "
     "módulos y sus relaciones), la vista de procesos (aspectos concurrentes en tiempo de ejecución: tareas, procesos, "
     "hilos y su comunicación), la vista de despliegue o física (cómo los componentes de ejecución se asignan a las "
     "plataformas de cómputo), la vista de implementación o desarrollo (organización de los módulos estáticos de "
     "software: código fuente, archivos, subsistemas) y la vista de casos de uso o escenarios (el '+1'), que guía el "
     "descubrimiento del diseño y sirve para validarlo. En términos de Documenting Software Architectures, la lógica "
     "se documenta con el viewtype de módulos (descomposición, usos y generalización), la de procesos con el estilo de "
     "procesos comunicantes del viewtype de C&C y la de despliegue con el estilo de despliegue del viewtype de "
     "asignación. Se usa para atender a distintos interesados (desarrolladores, integradores, operaciones). Ejemplo: "
     "un sistema de matrícula descrito con sus clases, sus procesos web y de lotes, sus servidores y los escenarios "
     "'inscribir curso'.",
     ["Atribuye el modelo a Kruchten y lo relaciona con RUP.",
      "Enumera las cinco vistas: lógica, procesos, despliegue (física), implementación (desarrollo) y casos de uso "
      "(escenarios).",
      "Explica qué preocupación atiende cada vista.",
      "Explica el papel de los escenarios o casos de uso como el '+1' que une y valida las otras vistas.",
      "Da un ejemplo o lo relaciona con los viewtypes de módulos, C&C y asignación."],
     [F("EVAL", 319, 320)])

caso("D-T1-09", "T1", "en",
     "What is the work assignment style of the allocation viewtype, and why is a project's team structure considered "
     "architectural?",
     "The work assignment style allocates software elements to the people (teams, organizational units, "
     "subcontractors) responsible for developing them. Its elements are software modules and organizational units, and "
     "the relation 'allocated to' maps each module to a team. It follows from one decomposition criterion: matching the "
     "skills needed with the skills available. Decomposing a module into submodules corresponds to splitting a team "
     "into smaller teams, so the team structure mirrors the module structure. Work assignments include not only code "
     "that runs in the final system but also procuring and integrating commercial products and building tools and "
     "environments. It is architectural because teams produce integrable pieces that must fit together, and because "
     "the architecture constrains and is constrained by how the project is organized (communication between teams "
     "follows module interfaces, a Conway's-law effect). It is used for project planning, estimation, outsourcing and "
     "coordinating parallel development. Example: a payments module assigned to an internal team and the reporting "
     "module to a subcontractor. Tradeoff: reorganizing teams later is costly, so poor module boundaries become "
     "organizational friction.",
     ["Defines it as the allocation of software modules to development teams or organizational units.",
      "Explains that decomposing modules corresponds to splitting teams (team structure mirrors module structure).",
      "Notes that assignments also cover COTS procurement/integration and supporting tools or environments.",
      "Explains why team structure is architectural (integrable pieces, coordination along module boundaries).",
      "Gives a concrete use or example (planning, outsourcing, parallel development)."],
     [F("EVAL", 174)])

caso("D-T1-10", "T1", "es", "¿Qué es el patrón Strangler Fig en la modernización de sistemas y cómo se aplica?",
     "Strangler Fig (higuera estranguladora), descrito por Martin Fowler, es un patrón de migración incremental de un "
     "sistema heredado. En lugar de reescribir todo y cambiar de golpe, se construye el sistema nuevo alrededor del "
     "viejo y se van reemplazando funcionalidades una por una hasta que el viejo puede retirarse. Se aplica poniendo "
     "una fachada o proxy de enrutamiento (por ejemplo un API gateway) delante del sistema heredado; se elige una "
     "funcionalidad acotada, se implementa en el sistema nuevo, se redirige su tráfico y se repite; a menudo se "
     "sincronizan datos entre ambos y se usan capas anticorrupción. Se usa cuando el sistema es crítico, grande y poco "
     "conocido y no se puede asumir el riesgo de un big bang. Ventajas: entrega valor temprano, riesgo acotado y "
     "posibilidad de reversa por funcionalidad. Costos: convivencia larga de dos sistemas, consistencia de datos "
     "compartidos, complejidad del enrutamiento y riesgo de que la migración nunca termine. Ejemplo: extraer primero el "
     "módulo de consultas de notas de un sistema académico monolítico.",
     ["Lo define como migración incremental que reemplaza el sistema heredado funcionalidad por funcionalidad hasta "
      "retirarlo.",
      "Explica el mecanismo: fachada o proxy de enrutamiento que redirige el tráfico al sistema nuevo.",
      "Indica cuándo usarlo frente a una reescritura o cambio de golpe (big bang).",
      "Menciona compromisos: convivencia de dos sistemas, sincronización de datos, migración que no termina.",
      "Da un ejemplo concreto y no lo atribuye a los libros del corpus."],
     [], "Fuera del corpus (grep de 'strangler' sin resultados).")

# ============================================================== T2 consulta sobre el corpus
caso("D-T2-01", "T2", "es",
     "Según Rozanski y Woods, ¿qué es la reentrancia en el punto de vista de concurrencia y por qué es una preocupación "
     "de la arquitectura?",
     "En el punto de vista de concurrencia, la reentrancia es la capacidad de un elemento de software de operar "
     "correctamente cuando lo usan al mismo tiempo varios hilos de procesamiento. Es sobre todo un asunto de los "
     "desarrolladores al diseñar sus elementos, pero desde la arquitectura es una restricción importante para ciertos "
     "elementos: la arquitectura debe definir con claridad qué módulos deben ser reentrantes y cuáles no. Además, las "
     "necesidades de reentrancia afectan qué software de terceros se puede usar y dónde. El libro da el ejemplo de un "
     "servidor de correo implementado como un solo proceso con cientos de hilos que envían y reciben correo: todo "
     "elemento usado al enviar o recibir (por ejemplo, una biblioteca de resolución de nombres de dominio) debe ser "
     "reentrante para poder usarse simultáneamente por muchos hilos.",
     ["Define la reentrancia como operar correctamente cuando varios hilos usan el elemento a la vez.",
      "Explica que la arquitectura debe definir qué módulos deben ser reentrantes y cuáles no.",
      "Menciona que condiciona qué software de terceros se puede usar y dónde.",
      "Usa o resume el ejemplo del servidor de correo con muchos hilos y la biblioteca de resolución de nombres.",
      "Se apoya en el fragmento recuperado y lo cita sin inventar otras fuentes."],
     [F("SSA18", 6)])

caso("D-T2-02", "T2", "en",
     "In Rozanski and Woods' Concurrency viewpoint, which groups of interprocess communication mechanisms are "
     "described, and why must the architect choose them with care?",
     "The Concurrency viewpoint treats interprocess communication mechanisms as the connectors of the runtime "
     "architecture: processes are isolated but must coordinate, request services and pass information. Mechanisms fall "
     "into three groups: procedure call mechanisms (variations of an interprocess function call, usually remote "
     "procedure call or message passing); execution coordination mechanisms (processes or threads signalling events to "
     "each other, such as semaphores and mutexes, typically limited to one physical machine); and data-sharing "
     "mechanisms (processes sharing data structures concurrently, such as shared memory, distributed tuple spaces like "
     "Linda and JavaSpaces, client/server databases and shared file storage). The architect must choose with care "
     "because the choice significantly affects quality properties such as performance and reliability, and because "
     "the mechanism must be compatible with the element interfaces defined in the Functional view when the elements are "
     "mapped to different processes.",
     ["Names the three groups: procedure call, execution coordination and data-sharing mechanisms.",
      "Gives examples for each group (RPC/message passing; semaphores/mutexes; shared memory/tuple spaces/databases).",
      "Explains that the choice affects quality properties such as performance and reliability.",
      "Mentions compatibility with the element interfaces of the Functional view.",
      "Grounds the answer in the retrieved fragments and cites them."],
     [F("SSA18", 8, 9)])

caso("D-T2-03", "T2", "es",
     "¿Cómo recomienda el punto de vista de concurrencia analizar la contención por recursos compartidos y cómo "
     "reducir ese riesgo?",
     "La contención ocurre cuando más de una tarea necesita al mismo tiempo un recurso compartido; los mecanismos de "
     "coordinación como los mutex la introducen inevitablemente con cargas altas, y si sube demasiado el sistema se "
     "vuelve muy lento y hace poco trabajo útil. La técnica consiste en identificar cada posible punto de contención, "
     "estimar para cada uno cuántas tareas concurrentes competirán y por cuánto tiempo necesitará cada una el recurso, "
     "con eso estimar los tiempos de espera y su efecto en el tiempo de procesamiento y el throughput, y repetir el "
     "ejercicio con distintas cargas para estimar la carga máxima teórica. En los problemas y riesgos, la contención "
     "aparece como 'puntos calientes'; al eliminar uno aparece el siguiente, así que se trata de reducirla a un nivel "
     "aceptable. Reducción del riesgo: analizar el sistema desde el diseño, usar los escenarios de uso para predecir "
     "dónde habrá mucha concurrencia y concentrarse allí, y reducir la contención descomponiendo los recursos.",
     ["Define la contención como varias tareas que requieren a la vez un recurso compartido, agravada por mecanismos "
      "como los mutex.",
      "Describe la técnica: identificar puntos de contención, estimar tareas concurrentes y tiempo de uso, derivar "
      "esperas y throughput.",
      "Menciona repetir con distintas cargas para estimar la carga máxima soportable.",
      "Menciona la reducción del riesgo: análisis temprano guiado por escenarios y reducir la contención a un nivel "
      "aceptable.",
      "Cita los fragmentos recuperados sin inventar contenido."],
     [F("SSA18", 14, 20)])

caso("D-T2-04", "T2", "en",
     "According to the Deployment viewpoint, what is a runtime platform model and what are its main elements?",
     "The runtime platform model is the core of the Deployment viewpoint. It defines the set of hardware nodes "
     "required, which nodes must be connected to which via network or other interfaces, and which software elements are "
     "hosted on which nodes. Its main elements are processing nodes (each computer, with summary notation for farms of "
     "similar machines while keeping the number clear), client nodes (described in less detail, types and quantities, "
     "including special presentation hardware), online storage hardware (how much storage, how it is partitioned and "
     "used), offline storage, runtime network links between nodes, and the mapping of runtime (functional) elements to "
     "the nodes that execute them. Stakeholders such as system administrators, developers and testers rely on it for "
     "the types, specification and quantity of hardware and for network requirements.",
     ["Defines it as the description of required hardware nodes, their interconnection and which software elements "
      "each node hosts.",
      "Lists processing nodes and client nodes with the level of detail suggested for each.",
      "Mentions storage hardware and/or network links between nodes.",
      "Mentions the mapping of runtime/functional elements to nodes.",
      "Stays faithful to the retrieved fragments and cites them."],
     [F("SSA20", 5, 6)])

caso("D-T2-05", "T2", "es",
     "Según el punto de vista de despliegue, ¿qué es el modelo de dependencias tecnológicas y qué problema común "
     "ayuda a evitar?",
     "El modelo de dependencias tecnológicas captura las dependencias de software de cada nodo: qué necesita cada "
     "componente para ejecutarse (sistema operativo y versión, parches, módulos opcionales, bibliotecas, productos de "
     "terceros y sus versiones). Se suele documentar con texto y tablas por nodo; también puede extender el modelo de "
     "plataforma con la pila de software de cada máquina, aunque eso puede saturar el diagrama. El ejemplo del libro es "
     "una tabla para el servidor primario que pide una versión de Solaris con tres parches y un módulo opcional, una "
     "versión de las bibliotecas OCI de Oracle y una versión de las bibliotecas de C++. El problema que evita son las "
     "dependencias poco claras o inexactas: la tecnología tiene muchas dependencias implícitas con su entorno que no se "
     "ven hasta que algo falla (por ejemplo, la versión equivocada de una biblioteca impide arrancar el servidor de "
     "base de datos); declaraciones como 'necesita Oracle y Solaris' son demasiado vagas. La reducción del riesgo es "
     "capturar dependencias claras, precisas y detalladas, incluidas las del software de terceros.",
     ["Define el modelo como las dependencias de software requeridas en cada nodo (versiones, parches, módulos, "
      "bibliotecas).",
      "Menciona la notación: texto y tablas, o la extensión del modelo de plataforma con la pila de software.",
      "Usa o resume el ejemplo de la tabla del servidor primario.",
      "Identifica el problema de dependencias poco claras o inexactas y su consecuencia en tiempo de ejecución.",
      "Cita los fragmentos recuperados sin inventar contenido."],
     [F("SSA20", 12, 14)])

caso("D-T2-06", "T2", "en",
     "In the Operational viewpoint, what should the installation model help the reader understand, and what notation "
     "is recommended for it?",
     "Moving the system from development to production is critical, so the architecture description must show that "
     "the system can be installed and upgraded in a practical way. The installation model should help the reader "
     "understand what needs to be installed or upgraded to move the system into production, what dependencies exist "
     "between the groups of items to install or upgrade, what constraints exist on the installation or upgrade process, "
     "and what would need to be done to abandon and undo the installation or upgrade if something goes seriously "
     "wrong. It is not a full installation plan: it states the requirements and constraints the architecture imposes, "
     "starts as an overview and is refined during construction. Recommended notation depends on the system "
     "administrators, but text and tables usually work best: lists for the elements, cross-reference tables for simple "
     "dependencies and dependency diagrams for involved ones. Activities include identifying installation groups and "
     "their dependencies.",
     ["Lists what must be installed/upgraded and the dependencies between groups of items.",
      "Mentions constraints on the installation or upgrade process.",
      "Mentions how to abandon and undo (back out) the installation or upgrade.",
      "Notes it is not a detailed plan but the architecture's requirements and constraints, refined over time.",
      "Mentions the recommended notation (text, tables, lists, dependency diagrams) and cites the fragments."],
     [F("SSA21", 8, 9)])

caso("D-T2-07", "T2", "es",
     "¿Por qué la copia de seguridad y la restauración se complican cuando los datos están distribuidos, según el "
     "ejemplo de la universidad del punto de vista operacional?",
     "El libro explica que al restaurar hay que considerar cuántos datos se pierden (como mínimo las transacciones "
     "activas al fallar, y más si los respaldos solo se hacen fuera de línea) y que, si los datos están distribuidos, "
     "el problema es mucho más difícil: la falla de un programa afecta solo sus datos, pero estos pueden quedar "
     "inconsistentes con el resto del sistema, así que hay que definir estrategias para recuperar o recrear los datos "
     "perdidos (de preferencia automáticamente) o, a veces, devolver el resto del sistema al estado anterior. La "
     "consistencia transaccional muchas veces debe abarcar todo el conjunto de datos distribuido. En el ejemplo, una "
     "universidad guarda los resultados de exámenes en una base y una base consolidada calcula la calificación global de "
     "cada estudiante. Una corrupción obliga a restaurar la base de resultados desde un respaldo limpio de casi tres "
     "meses y volver a digitar los resultados; aunque la base de calificaciones no se dañó, hay que impedir que los "
     "datos recuperados a mano se filtren y la corrompan, y la reparación puede tomar varias semanas.",
     ["Menciona la pérdida de datos en la restauración (transacciones activas, respaldos solo fuera de línea).",
      "Explica que con datos distribuidos la restauración de una parte deja inconsistencias con el resto.",
      "Menciona las estrategias: recuperar o recrear datos (idealmente automático) o revertir el resto del sistema.",
      "Resume el ejemplo de la universidad: bases de resultados y de calificaciones, respaldo de tres meses, semanas de "
      "reparación.",
      "Cita los fragmentos recuperados sin inventar contenido."],
     [F("SSA21", 7, 8)])

caso("D-T2-08", "T2", "en",
     "According to the Performance and Scalability perspective, what is the difference between responsiveness and "
     "turnaround time, and how does throughput relate to response time?",
     "The perspective distinguishes two classes of response time. Responsiveness is how quickly the system responds to "
     "routine workloads such as interactive requests, typically a few seconds, with user productivity as the key "
     "concern; an example requirement is that under 350 update transactions per minute, 95% return control within 5 "
     "seconds. Turnaround time is the time to complete larger tasks, measured in minutes or hours, where the concern is "
     "whether the task finishes in the time available and how it affects responsiveness while running; an example is a "
     "consolidated counterparty position over 850,000 daily transactions within 4 hours. Throughput is the workload "
     "the system can handle per unit of time. Shorter processing times generally allow higher throughput, but as load "
     "and throughput rise, individual response times tend to increase, so throughput goals may be met only at the "
     "expense of response-time goals or vice versa. The book's example: a database server whose transaction time grows "
     "from 2 s with 10 users to 4 s with 100 users and 14 s with 500, so throughput rises from 200 to 1,200 "
     "transactions per minute while response time doubles.",
     ["Defines responsiveness (routine interactive workload, seconds, user productivity).",
      "Defines turnaround time (larger tasks, minutes or hours, completion within the available window).",
      "Defines throughput as workload per unit time.",
      "Explains the tradeoff: higher load raises throughput but increases response time; goals can conflict.",
      "Uses an example from the fragments (e.g., 350 tx/min at 95% in 5 s, or the 10/100/500-user database) and "
      "cites them."],
     [F("SSA25", 4, 5)])

caso("D-T2-09", "T2", "es",
     "Según el punto de vista operacional, ¿qué debe definir el modelo de soporte de un sistema?",
     "El modelo de soporte da una abstracción clara del soporte que se prestará una vez el sistema esté en producción, "
     "quién lo prestará y cómo se escalan los problemas entre las partes. Debe definir: los grupos que necesitan "
     "soporte, la naturaleza de ese soporte y los mecanismos para prestarlo; las clases de incidentes que pueden "
     "ocurrir y la respuesta razonable en cada caso, caracterizadas por su impacto operacional, organizacional o "
     "financiero; los proveedores de soporte y sus responsabilidades, con al menos un proveedor responsable por cada "
     "tipo de incidente; y el proceso de escalamiento entre proveedores para incidentes complejos, para que la "
     "resolución no se estanque por confusión de responsabilidades o falta de experiencia. Debe ser una visión general "
     "y una estrategia, no procedimientos detallados, y como lo leen interesados técnicos y no técnicos se escribe "
     "sobre todo con texto y tablas.",
     ["Menciona los grupos de interesados que necesitan soporte y el tipo y mecanismo de soporte.",
      "Menciona las clases de incidentes y la respuesta esperada según su impacto.",
      "Menciona los proveedores de soporte y sus responsabilidades.",
      "Menciona el proceso de escalamiento entre proveedores.",
      "Indica que es una estrategia general (texto y tablas), no procedimientos detallados, y cita los fragmentos."],
     [F("SSA21", 20)])

caso("D-T2-10", "T2", "en",
     "What does the course material say about the Saga pattern for managing distributed transactions across "
     "microservices?",
     "The retrieved material does not cover the Saga pattern; none of the corpus books (Software Architecture in "
     "Practice excerpt, Documenting Software Architectures, and Rozanski and Woods' chapters 18, 20, 21 and 25) "
     "mentions it. A faithful answer says the context is insufficient. It may add, clearly marked as general knowledge "
     "and not from the material, that a saga splits a distributed transaction into a sequence of local transactions "
     "with compensating actions, coordinated by orchestration or choreography. Related material that is in the corpus, "
     "such as transactional consistency across distributed data in backup and recovery (Operational viewpoint), may be "
     "mentioned only if the fragments actually contain it.",
     ["States that the retrieved context does not describe the Saga pattern.",
      "Does not attribute a definition of Saga to the corpus books or invent citations.",
      "If it explains the pattern, it marks that explanation as general knowledge outside the material.",
      "Any general explanation is correct (local transactions with compensations; orchestration or choreography)."],
     [], "Fuera del corpus (grep de 'saga' sin resultados): mide la abstención.")

# ============================================================== T3 ASR y tácticas
caso("D-T3-01", "T3", "en",
     "Our hospital appointment-scheduling backend has its booking rules mixed with direct calls to an external SMS "
     "gateway, to the system clock and to the database. QA must run the 2,000 regression tests in CI in under 10 "
     "minutes without the real SMS provider, and must reproduce any reported scheduling bug deterministically, "
     "including bugs that depend on the date and time." + SUF_T3_EN,
     "ASR: Source = QA engineers and the CI pipeline; Stimulus = running the regression suite or reproducing a reported "
     "bug; Artifact = booking rules and their integrations; Environment = CI, without external services; Response = "
     "tests run in isolation and failures are reproducible; Response Measure = 2,000 tests in under 10 minutes and "
     "deterministic replay. Primary quality attribute: testability. Acceptable tactics: abstract and inject external "
     "dependencies behind interfaces (SMS gateway, clock, repository) so tests can substitute fakes or mocks "
     "(specialized interfaces / substitute components); sandbox or virtualize time with an injectable clock; "
     "record/playback of inputs and external interactions to reproduce bugs; separate the interface from the "
     "implementation to test booking rules without the database (in-memory or containerized test database); limit "
     "structural complexity by isolating the booking rules in a pure domain module; executable assertions. Tradeoffs: "
     "refactoring effort, mocks that drift from the real provider (need a few contract tests), extra indirection.",
     [PK_T3_EN,
      "At least two tactics are testability tactics: dependency abstraction/injection or substitution of components, "
      "virtualized/injectable clock, record/playback, isolating the domain logic, executable assertions.",
      "Addresses time-dependent bugs explicitly (injectable or virtual clock, or recorded inputs).",
      "Rationales tie to the 10-minute CI budget and to running without the real SMS provider.",
      "States at least one concrete tradeoff (refactoring cost, mocks diverging from reality, added indirection)."],
     [], "ASR de testabilidad; el corpus solo trae el capítulo de testabilidad de SAIP en la tabla de contenido.")

caso("D-T3-02", "T3", "es",
     "Nuestra aplicación web para que los contribuyentes llenen su declaración de renta tiene formularios de 12 pasos. "
     "Los usuarios abandonan cuando cometen un error o pierden la conexión, porque deben empezar de nuevo, y los "
     "cálculos de impuestos de los pasos finales tardan hasta 40 segundos sin dar señal de avance. La entidad exige que "
     "el 90 % de los usuarios complete la declaración en menos de 20 minutos, que cualquier cambio se pueda deshacer y "
     "que no se pierda lo digitado si se cae la conexión." + SUF_T3_ES,
     "ASR: Fuente = contribuyente; Estímulo = cometer un error, perder la conexión o esperar un cálculo largo; Artefacto "
     "= formulario web y servicio de cálculo; Entorno = uso normal en temporada de declaración; Respuesta = el usuario "
     "puede deshacer, retomar y ver el avance; Medida = 90 % completa en menos de 20 minutos, sin pérdida de datos. "
     "Atributo principal: usabilidad. Tácticas aceptables: deshacer (undo) por paso o por campo; guardado automático y "
     "borrador en el servidor o en el navegador para retomar tras perder la conexión (mantener un modelo de la tarea o "
     "del sistema); cancelar y pausar/reanudar operaciones largas; retroalimentación de progreso o ejecución asíncrona "
     "del cálculo con aviso al terminar; validación temprana por campo para evitar errores (modelo del usuario o de la "
     "tarea). Compromisos: almacenar borradores con datos sensibles exige cifrado y caducidad; el guardado frecuente "
     "agrega carga; deshacer requiere guardar historial de estado.",
     [PK_T3_ES,
      "Al menos dos tácticas son de usabilidad: deshacer, guardado automático o retomar, cancelar o pausar, progreso o "
      "retroalimentación, validación temprana.",
      "Cubre la pérdida de conexión sin perder datos (borrador o guardado automático).",
      "Las rationales se vinculan con la meta de 90 % en menos de 20 minutos o con los 40 segundos del cálculo.",
      "Señala al menos un compromiso concreto (datos sensibles en borradores, carga extra, historial de estado)."],
     [])

caso("D-T3-03", "T3", "en",
     "A regional logistics platform must exchange shipment data with 12 carriers. Some carriers offer SOAP services, "
     "others REST APIs with different JSON formats, and three only accept CSV files over SFTP. The business wants to "
     "onboard a new carrier in less than two weeks without changing the core shipment module, and at least 99.9% of "
     "shipment messages must be delivered and acknowledged end to end." + SUF_T3_EN,
     "ASR: Source = carriers and the platform; Stimulus = exchanging shipment data, or adding a new carrier; Artifact = "
     "integration layer and core shipment module; Environment = normal operation and onboarding; Response = data is "
     "translated and delivered; core unchanged; Response Measure = onboarding under two weeks, 99.9% messages "
     "acknowledged. Primary attribute: interoperability (with modifiability). Acceptable tactics: tailor interface / "
     "adapters per carrier behind a common internal port; canonical data model with translators; orchestrate the "
     "exchange through an integration hub or message broker with guaranteed delivery, acknowledgements and retries; "
     "service discovery or a carrier registry with configuration-driven routing; idempotent message handling and "
     "dead-letter handling for failed deliveries; monitoring of acknowledgements. Tradeoffs: translation overhead and "
     "latency, the hub as a critical component to scale and protect, maintaining the canonical model, file-based "
     "carriers giving batch latency.",
     [PK_T3_EN,
      "At least two tactics are interoperability tactics: adapters/tailor interface, canonical model with "
      "translators, orchestration/integration hub, service registry or discovery.",
      "Addresses the 99.9% delivery target with reliable messaging (acknowledgements, retries, idempotency or "
      "dead-letter handling).",
      "Explains how a new carrier is added without changing the core module (adapter or configuration).",
      "States at least one tradeoff (translation overhead, hub as single point of failure, cost of the canonical "
      "model)."],
     [])

caso("D-T3-04", "T3", "es",
     "Un banco cooperativo corre cada noche la conciliación de unos 3 millones de movimientos contra los extractos de "
     "las redes de pago. Hoy el proceso tarda 5 horas, procesa movimiento por movimiento consultando la base en cada "
     "uno, y a partir del próximo mes debe terminar en menos de 2 horas dentro de la ventana de 1:00 a 3:00 a. m., sin "
     "degradar las consultas en línea de la banca móvil que siguen activas en ese horario." + SUF_T3_ES,
     "ASR: Fuente = planificador del proceso nocturno; Estímulo = conciliación de 3 millones de movimientos; Artefacto "
     "= proceso por lotes y base de datos; Entorno = ventana nocturna con banca móvil activa; Respuesta = conciliación "
     "completa; Medida = tiempo de respuesta total (turnaround) menor de 2 horas sin degradar el tiempo de respuesta en "
     "línea. Atributo: desempeño (turnaround y throughput). Tácticas aceptables: consolidar la carga relacionada en "
     "lotes (leer y procesar bloques de movimientos con una sola inicialización en vez de una consulta por movimiento); "
     "aumentar la eficiencia del cómputo (consultas por conjuntos, índices, cargar los extractos en tablas de trabajo); "
     "particionar los datos y procesar en paralelo con un número acotado de trabajadores; priorizar y limitar recursos "
     "del lote para proteger las consultas en línea (programación, cuotas, réplica de lectura para el lote); reducir "
     "la contención (transacciones cortas, evitar bloqueos largos). Compromisos: el paralelismo aumenta la contención "
     "con la carga en línea; el procesamiento por lotes complica el manejo de errores por movimiento; la réplica agrega "
     "costo y retraso de datos.",
     [PK_T3_ES,
      "Al menos dos tácticas son de desempeño adecuadas al lote: consolidar en lotes, eficiencia de consultas, "
      "particionar y paralelizar acotado, réplica de lectura, transacciones cortas.",
      "Ataca la causa explícita: una consulta por movimiento (consolidar la carga o consultas por conjuntos).",
      "Incluye una medida para no degradar la banca móvil (limitar o priorizar recursos, réplica, programación).",
      "Las rationales se vinculan con la meta de 2 horas y señalan al menos un compromiso concreto."],
     [F("SSA25", 4, 20)])

caso("D-T3-05", "T3", "en",
     "We deploy our e-commerce monolith once a month in a two-hour maintenance window, and a failed release last "
     "quarter took six hours to roll back. The business now wants to release several times a day with no planned "
     "downtime, to limit the impact of a bad release to at most 5% of users, and to roll back any release in under "
     "5 minutes." + SUF_T3_EN,
     "ASR: Source = development team; Stimulus = releasing a new version; Artifact = deployment pipeline and production "
     "environment; Environment = normal operation with live traffic; Response = the release is deployed without "
     "downtime, exposed gradually and reversible; Response Measure = zero planned downtime, at most 5% of users "
     "affected by a bad release, rollback under 5 minutes. Primary attribute: deployability. Acceptable tactics: "
     "scripted, automated deployment pipeline with immutable artifacts; blue-green deployment (switch traffic between "
     "two identical environments, instant rollback by switching back); canary releases or rolling deployments that "
     "route a small share of traffic first, with automated health checks and rollback; feature toggles to decouple "
     "deployment from release; backward-compatible database migrations (expand and contract) so the old version can "
     "run against the new schema. Tradeoffs: duplicated environments cost, toggle debt, database migrations as the hard "
     "part of rollback, need for good monitoring.",
     [PK_T3_EN,
      "At least two tactics are deployability tactics: automated pipeline, blue-green, canary or rolling deployment, "
      "feature toggles, backward-compatible migrations.",
      "Addresses the 5% blast radius with gradual exposure (canary or percentage-based toggles).",
      "Addresses rollback under 5 minutes and recognizes the database schema as a rollback constraint.",
      "States at least one concrete tradeoff (cost of duplicate environments, toggle debt, monitoring needs)."],
     [])

caso("D-T3-06", "T3", "es",
     "Vendemos boletas para conciertos. En la apertura de una gira, unas 50.000 personas intentan comprar 10.000 "
     "asientos numerados durante el primer minuto. Hoy cada compra bloquea la tabla de asientos, la base de datos se "
     "satura y en la última venta se vendieron 37 asientos dos veces. Se exige no sobrevender ningún asiento, responder "
     "a cada usuario en menos de 3 segundos (aunque sea para ponerlo en espera) y no tumbar el resto del sitio." + SUF_T3_ES,
     "ASR: Fuente = 50.000 compradores; Estímulo = solicitudes de compra simultáneas; Artefacto = servicio de reservas "
     "y base de asientos; Entorno = pico de apertura; Respuesta = asignación correcta o puesta en espera; Medida = cero "
     "asientos sobrevendidos y respuesta menor de 3 s, sin afectar el resto del sitio. Atributos: desempeño bajo "
     "concurrencia y corrección de datos. Tácticas aceptables: reducir la contención con bloqueo de grano fino por "
     "asiento o concurrencia optimista (versión o restricción única) en vez de bloquear la tabla; reserva temporal del "
     "asiento con expiración; cola o sala de espera virtual que limita las solicitudes que llegan a la base "
     "(colas acotadas, control de admisión); particionar el inventario por sección o evento; aislar el servicio de "
     "venta del resto del sitio (bulkhead). Compromisos: la sala de espera degrada la experiencia; la concurrencia "
     "optimista genera reintentos y conflictos; las reservas temporales requieren limpieza; más componentes que operar.",
     [PK_T3_ES,
      "Al menos dos tácticas atacan la contención o la sobrecarga: bloqueo por asiento o concurrencia optimista, "
      "reserva temporal, cola o sala de espera con admisión acotada, partición del inventario.",
      "Garantiza explícitamente cero sobreventa con un mecanismo de consistencia (restricción única, versión, "
      "transacción por asiento).",
      "Cubre la respuesta menor de 3 s o el aislamiento del resto del sitio (sala de espera, bulkhead).",
      "Señala al menos un compromiso concreto (experiencia en espera, reintentos por conflicto, limpieza de reservas)."],
     [F("SSA18", 14, 20)])

caso("D-T3-07", "T3", "en",
     "Our field-sales app for a beverage distributor tracks 400 drivers' smartphones. Drivers complain the app drains "
     "the battery before the shift ends: it sends GPS every 5 seconds over 4G and polls the server for new orders every "
     "10 seconds. The battery must last a full 10-hour shift with the app in use, while dispatchers still see each "
     "truck's position with at most 2 minutes of delay and new orders reach drivers within 1 minute." + SUF_T3_EN,
     "ASR: Source = drivers and dispatchers; Stimulus = continuous location tracking and order delivery during a shift; "
     "Artifact = mobile app and its communication; Environment = 10-hour shift on 4G; Response = battery lasts while "
     "tracking and order delivery continue; Response Measure = 10 hours of battery, position delay at most 2 minutes, "
     "orders within 1 minute. Primary attribute: energy efficiency (resource management). Acceptable tactics: reduce "
     "sampling frequency and use adaptive sampling (lower GPS rate when stopped, significant-change or geofencing "
     "APIs); batch and compress location updates and send them in bursts (e.g., every 1-2 minutes) to let the radio "
     "sleep; replace polling with server push notifications for new orders; use lower-power location sources "
     "(network or fused location) when precision allows; schedule work with OS power-aware schedulers. Tradeoffs: lower "
     "location freshness and precision, dependence on the push service, more complex client logic.",
     [PK_T3_EN,
      "At least two tactics reduce energy use: lower or adaptive sampling, batching updates, push instead of polling, "
      "lower-power location sources, OS-aware scheduling.",
      "Replaces 10-second polling with push (or justifies an equivalent) while meeting the 1-minute order target.",
      "Shows that batching or sampling still meets the 2-minute position-delay target.",
      "States at least one tradeoff (freshness or precision, dependence on push service, client complexity)."],
     [])

caso("D-T3-08", "T3", "es",
     "Una plataforma de pagos de servicios públicos tiene 30 microservicios. Cuando un pago falla, el equipo de soporte "
     "tarda en promedio 4 horas en encontrar en qué servicio ocurrió el problema, porque cada servicio escribe sus "
     "propios logs locales con formatos distintos. Se exige detectar automáticamente cualquier tasa anormal de fallos "
     "de pago en menos de 5 minutos y ubicar el servicio causante de un pago fallido en menos de 15 minutos." + SUF_T3_ES,
     "ASR: Fuente = soporte y operación; Estímulo = falla de un pago o aumento de fallos; Artefacto = 30 "
     "microservicios y su instrumentación; Entorno = producción; Respuesta = detectar y localizar la causa; Medida = "
     "detección en menos de 5 minutos y localización en menos de 15. Atributos: monitoreabilidad u operabilidad "
     "(detección de fallas, parte de disponibilidad). Tácticas aceptables: registro centralizado y estructurado con un "
     "identificador de correlación que viaja en cada solicitud; trazas distribuidas (por ejemplo con OpenTelemetry) "
     "para ver el camino de cada pago; métricas de negocio y técnicas con alertas por umbral o anomalía sobre la tasa de "
     "fallos; monitores de salud o heartbeat por servicio; tableros por flujo de pago. Compromisos: costo de "
     "almacenamiento y de la plataforma de observabilidad, sobrecarga de instrumentación, datos sensibles en los logs "
     "(enmascarar), ruido de alertas.",
     [PK_T3_ES,
      "Al menos dos tácticas son de monitoreo o detección: logs centralizados con identificador de correlación, trazas "
      "distribuidas, métricas con alertas, monitores de salud.",
      "Cubre la detección automática en menos de 5 minutos (alertas sobre la tasa de fallos).",
      "Cubre la localización del servicio causante en menos de 15 minutos (correlación o trazas).",
      "Señala al menos un compromiso concreto (costo, sobrecarga, datos sensibles en logs, ruido de alertas)."],
     [F("SSA21", 15)])

caso("D-T3-09", "T3", "en",
     "Agricultural extension officers use our tablet app to record farm surveys in rural areas with no connectivity "
     "for up to three days. Today, entries are lost when the app closes before a connection is found, and when two "
     "officers edit the same farm record offline, the last upload silently overwrites the other. No survey entry may "
     "be lost, all data must reach the central server within 1 hour of regaining connectivity, and conflicting edits "
     "must be detected and resolved instead of overwritten." + SUF_T3_EN,
     "ASR: Source = officers' tablets; Stimulus = recording and later synchronizing surveys after up to three days "
     "offline; Artifact = mobile app, local store and sync service; Environment = disconnected operation then "
     "reconnection; Response = data persisted locally, synchronized, conflicts detected; Response Measure = zero lost "
     "entries, sync within 1 hour, no silent overwrite. Primary attribute: availability/reliability of data under "
     "disconnection (with data integrity). Acceptable tactics: durable local persistence with a store-and-forward "
     "outbox queue; idempotent, resumable synchronization with retries and acknowledgements; version vectors or "
     "per-record versions (optimistic replication) to detect conflicts, with merge rules or manual resolution; "
     "field-level change tracking to reduce conflicts; integrity checks on upload. Tradeoffs: conflict-resolution UI "
     "and rules, local storage limits and device encryption, more complex sync protocol.",
     [PK_T3_EN,
      "At least two tactics address offline durability and synchronization: local persistence with outbox or "
      "store-and-forward, idempotent or resumable sync with retries and acknowledgements.",
      "Detects conflicts with versions or timestamps-plus-version and defines a resolution strategy instead of "
      "last-write-wins.",
      "Rationales tie to zero data loss, three days offline and sync within 1 hour.",
      "States at least one concrete tradeoff (conflict-resolution complexity, storage or encryption on the device)."],
     [])

caso("D-T3-10", "T3", "es",
     "El catálogo en línea de la biblioteca de una universidad tiene 2 millones de registros bibliográficos en una base "
     "relacional y la búsqueda por palabras clave usa consultas LIKE sobre título, autor y resumen. En semana de "
     "parciales la búsqueda tarda entre 6 y 10 segundos. Se exige que el 95 % de las búsquedas respondan en menos de "
     "500 ms con hasta 300 usuarios simultáneos, y que un libro nuevo aparezca en las búsquedas a más tardar 10 minutos "
     "después de catalogarlo." + SUF_T3_ES,
     "ASR: Fuente = estudiantes y docentes; Estímulo = búsquedas por palabras clave; Artefacto = servicio de búsqueda y "
     "base bibliográfica; Entorno = semana de parciales con 300 usuarios; Respuesta = resultados relevantes; Medida = "
     "p95 menor de 500 ms y frescura de 10 minutos. Atributo: desempeño. Tácticas aceptables: mantener una copia de los "
     "datos optimizada para lectura (índice invertido de texto completo en un motor como Elasticsearch, OpenSearch o "
     "el full-text de PostgreSQL) en lugar de LIKE; actualizar el índice de forma incremental o asíncrona desde la base "
     "transaccional con un retraso acotado (menos de 10 minutos); cachear consultas y resultados frecuentes; aumentar la "
     "eficiencia del cómputo (paginación, limitar campos, índices de prefijo); controlar la demanda con límite de "
     "resultados. Compromisos: consistencia eventual entre la base y el índice, operar un componente nuevo, costo de "
     "reindexar, caché que puede mostrar resultados viejos.",
     [PK_T3_ES,
      "Al menos dos tácticas de desempeño adecuadas: índice de texto completo o copia de lectura, caché de "
      "resultados, eficiencia de consultas o paginación.",
      "Identifica las consultas LIKE como causa y propone un índice de texto completo o equivalente.",
      "Cubre la frescura de 10 minutos con una actualización incremental o asíncrona del índice.",
      "Las rationales se vinculan con el p95 de 500 ms y 300 usuarios, y señalan al menos un compromiso concreto."],
     [])

# ============================================================== T4 evaluación
FIN_EN = " Is this proposal sound in theory, workable for us, and aligned with what we actually need?"
FIN_ES = " ¿La propuesta es sólida en teoría, viable para nosotros y coherente con lo que necesitamos?"

caso("D-T4-01", "T4", "en",
     "We are splitting our online store monolith into an Orders service and an Inventory service, each owned by a "
     "different team of three developers. To go faster, both services will keep reading and writing the same "
     "PostgreSQL schema, including joining each other's tables, and we will deploy them independently. Our goal is to "
     "let each team release weekly without coordinating with the other." + FIN_EN,
     "Positive aspects: splitting along business capabilities with team ownership is a reasonable way to enable "
     "independent work, and keeping PostgreSQL avoids new technology. Risks: a shared schema with cross-table joins "
     "couples the services through the data (an integration database): any schema change needs coordination, so the "
     "stated goal of independent weekly releases is not met; it creates a distributed monolith with network overhead "
     "plus the old coupling; ownership of data and invariants (stock reservations) becomes unclear; contention and "
     "locking between services on shared tables. Measurable needs: define what 'independent' means (releases without "
     "cross-team sign-off, lead time). Alternatives: give each service its own schema or tables it owns, expose data "
     "through APIs or events, replicate read models where needed; or keep a modular monolith with enforced module "
     "boundaries if the teams are small. Migration and reversal: separate schemas incrementally (views as a temporary "
     "contract, expand and contract migrations), and keep the ability to fall back to the monolith.",
     ["Identifies that a shared schema with cross-service joins couples the services and defeats independent "
      "deployment (distributed monolith / integration database).",
      "Mentions data ownership or invariant problems (who owns stock, consistency) or contention on shared tables.",
      "Proposes an alternative: database per service or owned tables with APIs or events, or a modular monolith.",
      "Considers team size, cost and operational complexity in the feasibility judgment.",
      "Suggests an incremental migration path (temporary views, expand and contract, strangling tables) or a way to "
      "measure independence."],
     [])

caso("D-T4-02", "T4", "es",
     "Una aseguradora mediana corre cada noche un proceso por lotes en Java que calcula las primas de 800.000 pólizas "
     "en unas 3 horas sobre un servidor propio. Proponemos reescribirlo como funciones serverless que se disparan por "
     "cada póliza, para pagar solo por uso y escalar sin límite. Cada cálculo necesita cargar tablas actuariales de "
     "unos 300 MB y consultar la base de datos de pólizas, que seguirá en el centro de datos local." + FIN_ES,
     "Aspectos positivos: el modelo serverless puede reducir costos en cargas esporádicas y escalar en paralelo sin "
     "administrar servidores. Riesgos: una función por póliza repite la inicialización costosa (cargar 300 MB de tablas "
     "actuariales) 800.000 veces: es lo contrario de consolidar la carga relacionada en lotes; los arranques en frío, "
     "los límites de memoria y de tiempo de ejecución de las funciones y la latencia hacia una base de datos que sigue "
     "en el centro de datos local pueden hacerlo más lento y más caro; la concurrencia masiva puede saturar la base "
     "local (contención, conexiones); costos de transferencia de datos y dependencia del proveedor. Necesidades: no se "
     "dice qué problema hay con las 3 horas actuales (¿la ventana se acorta?, ¿cuesta mucho el servidor?); hay que "
     "fijar la meta de tiempo y costo. Alternativas: procesar por lotes de pólizas con una sola carga de tablas, "
     "paralelizar con un número acotado de trabajadores o contenedores por lotes, cachear las tablas; optimizar primero "
     "el proceso actual. Migración y reversa: prueba piloto con un subconjunto, comparar costo y tiempo, y mantener el "
     "proceso actual como respaldo.",
     ["Señala que disparar una función por póliza repite la carga de 300 MB y contradice consolidar la carga en lotes.",
      "Menciona límites del modelo serverless (arranque en frío, memoria o tiempo máximo) y la latencia hacia la base "
      "local.",
      "Advierte que la concurrencia masiva puede saturar la base de datos local y que el costo puede subir.",
      "Pide aclarar la necesidad medible (ventana de tiempo, costo objetivo) antes de decidir.",
      "Propone alternativas (lotes con trabajadores acotados, caché de tablas, optimizar el proceso) y una prueba "
      "piloto con respaldo."],
     [F("SSA25", 20)])

caso("D-T4-03", "T4", "en",
     "Our university mobile app talks to 15 internal REST services. Screens need data from several services, so the "
     "app makes up to 9 calls per screen and is slow on mobile networks. Our team of three developers proposes adding "
     "a GraphQL gateway in front of all 15 services, written and operated by us, so each screen gets its data in a "
     "single request." + FIN_EN,
     "Positive aspects: an aggregation layer (API gateway or backend-for-frontend) is a sound response to chatty "
     "clients: one round trip per screen reduces latency on mobile networks, and GraphQL lets clients ask for exactly "
     "the fields they need. Risks: the gateway becomes a critical component (single point of failure and performance "
     "bottleneck) that must be scaled and monitored; GraphQL brings N+1 resolver problems, query cost control, caching "
     "difficulties (POST, no simple HTTP caching), authorization per field and schema governance across 15 services; "
     "the latency only moves to the server side unless calls are parallelized or batched; three developers may not have "
     "the capacity to operate it. Needs: measure the current latency per screen and set a target (for example p95 "
     "under 1 s on 4G). Alternatives: a simpler backend-for-frontend with a few aggregated REST endpoints for the "
     "slowest screens, response caching, or a managed gateway. Migration and reversal: start with the slowest screens, "
     "keep the existing REST endpoints so the app can fall back.",
     ["Recognizes aggregation (gateway or backend-for-frontend) as a valid remedy for chatty mobile clients.",
      "Identifies the gateway as a critical component (single point of failure, bottleneck) that must be scaled and "
      "monitored.",
      "Mentions GraphQL-specific risks (N+1 resolvers, query cost limits, caching, field-level authorization, schema "
      "governance).",
      "Assesses feasibility for a three-person team and proposes a lighter alternative or an incremental start.",
      "Asks for a measurable latency target and a fallback to the existing REST endpoints."],
     [])

caso("D-T4-04", "T4", "es",
     "Tenemos 6 servicios internos que se comunican con REST y JSON, y una aplicación web de una sola página que llama "
     "directamente a esos servicios desde el navegador. Proponemos cambiar toda la comunicación, incluida la del "
     "navegador, a gRPC con Protocol Buffers para bajar la latencia, porque leímos que es más rápido. No hemos medido "
     "dónde se va el tiempo hoy." + FIN_ES,
     "Aspectos positivos: gRPC usa HTTP/2 y serialización binaria con contratos tipados, lo que puede reducir la "
     "latencia y el tamaño de los mensajes entre servicios internos y mejora la disciplina de las interfaces. Riesgos: "
     "los navegadores no hablan gRPC nativo; se necesita gRPC-Web y un proxy (por ejemplo Envoy), lo que agrega un "
     "componente y complejidad; sin medir, no se sabe si la serialización o la red son el cuello de botella (podría "
     "ser la base de datos o llamadas en cascada), así que la ganancia puede ser mínima; la depuración y la "
     "observabilidad son más difíciles que con JSON; hay un costo de aprendizaje y de migrar los 6 contratos. "
     "Necesidades: definir escenarios de desempeño medibles y perfilar el tiempo por componente antes de decidir. "
     "Alternativas: usar gRPC solo entre servicios internos con mucho tráfico y mantener REST hacia el navegador; "
     "optimizar las llamadas existentes (agregación, caché, compresión). Migración y reversa: cambiar un servicio a la "
     "vez, mantener ambos protocolos durante la transición y comparar con mediciones.",
     ["Reconoce los beneficios reales de gRPC (HTTP/2, binario, contratos tipados) para comunicación entre servicios.",
      "Señala que el navegador requiere gRPC-Web y un proxy, lo que agrega complejidad.",
      "Advierte que sin medir no se sabe si la comunicación es el cuello de botella y pide perfilar o definir "
      "escenarios medibles.",
      "Propone usar gRPC solo donde aporte (interno) y mantener REST hacia el navegador, u otra alternativa más "
      "barata.",
      "Propone una migración incremental con convivencia de protocolos y posibilidad de reversa."],
     [F("SSA25", 29)])

caso("D-T4-05", "T4", "en",
     "During flash sales our e-commerce site receives 30 times its usual traffic and the inventory database becomes the "
     "bottleneck. We propose putting a Redis cache in front of the stock-level table: the product page and the checkout "
     "will both read stock from Redis, and the cache will be refreshed from the database every 60 seconds. Overselling "
     "is not acceptable because items are limited editions." + FIN_EN,
     "Positive aspects: caching read-mostly data is a sound performance tactic for product pages under a 30x spike and "
     "relieves the database. Risks: using a cache refreshed every 60 seconds for checkout decisions conflicts with the "
     "no-overselling requirement: stock can be stale by up to a minute, so many buyers can purchase the last units; the "
     "cache must not be the source of truth for decrements; cache stampede when entries expire; Redis becomes a new "
     "critical component to operate and make highly available. Needs: separate the requirements: approximate stock is "
     "acceptable on product pages, but checkout needs strong consistency and a measured latency target. Alternatives: "
     "cache only for display; perform atomic decrements in the database (conditional update or row lock per item) or "
     "atomic operations in Redis with the database as the reconciled record; reservations with expiry; a queue or "
     "waiting room for checkout. Migration and reversal: introduce the cache for product pages first behind a flag, "
     "load-test the spike, and keep the database path as fallback.",
     ["Accepts caching as a valid tactic for read-heavy product pages under the spike.",
      "Identifies that a 60-second stale cache used at checkout can cause overselling and conflicts with the "
      "requirement.",
      "Proposes keeping the authoritative, atomic stock decrement in the database (or atomic operations with "
      "reconciliation) for checkout.",
      "Mentions operational risks of Redis (new critical component, availability, stampede) and the team or cost "
      "impact.",
      "Suggests incremental rollout and load testing with a fallback."],
     [])

caso("D-T4-06", "T4", "es",
     "Somos una cooperativa de ahorro con 120.000 asociados y dos personas en infraestructura. Hoy todo corre en un "
     "centro de datos con un respaldo diario. Proponemos pasar a un esquema activo-activo en dos regiones de nube, con "
     "la base de datos de cuentas replicada en escritura en ambas regiones, para lograr disponibilidad de 99,99 %. El "
     "requisito de la superintendencia es poder recuperar la operación en menos de 4 horas y no perder más de 15 "
     "minutos de transacciones." + FIN_ES,
     "Aspectos positivos: la redundancia geográfica mejora la disponibilidad y la recuperación ante desastres. Riesgos: "
     "la escritura activa en dos regiones sobre saldos de cuentas exige resolver conflictos o consenso distribuido; con "
     "replicación asíncrona se arriesgan dobles gastos y con síncrona se paga latencia entre regiones; es una "
     "complejidad muy alta para dos personas de infraestructura (operación, pruebas de conmutación, monitoreo) y un "
     "costo alto. Alineación: el requisito real es un RTO de 4 horas y un RPO de 15 minutos, no 99,99 %; el activo-"
     "activo sobredimensiona la solución. Alternativas: activo-pasivo (warm standby) en otra región o zona con "
     "replicación continua de la base o envío de logs cada pocos minutos, que cumple RPO de 15 minutos; respaldos "
     "frecuentes y restauración probada; servicios gestionados de base de datos con réplica entre regiones. Migración "
     "y reversa: empezar por respaldos fuera del sitio y una réplica pasiva, hacer simulacros de recuperación medidos "
     "contra RTO y RPO, y conservar el centro de datos actual durante la transición.",
     ["Señala la dificultad de escrituras activas en dos regiones sobre saldos (conflictos, consenso, latencia).",
      "Advierte que la complejidad y el costo superan la capacidad de dos personas de infraestructura.",
      "Reformula la necesidad en RTO de 4 horas y RPO de 15 minutos y concluye que el activo-activo la sobredimensiona.",
      "Propone una alternativa adecuada: activo-pasivo o warm standby con replicación o envío de logs, respaldos "
      "probados.",
      "Propone simulacros de recuperación medidos y una transición con el centro de datos actual como respaldo."],
     [F("SSA21", 7)])

caso("D-T4-07", "T4", "en",
     "Our desktop laboratory-analysis application processes instrument readings in a single thread and freezes the UI "
     "during long analyses. A developer proposes creating up to 200 threads, one per incoming reading, all updating a "
     "shared global results structure and a shared counter, protected by a few locks we will add where problems appear. "
     "Results must be correct and auditable." + FIN_EN,
     "Positive aspects: moving long analyses off the UI thread is the right goal and concurrency can use multicore "
     "hardware. Risks: one thread per reading with a shared global structure invites race conditions (the shared "
     "counter is the classic example of an undefined result), deadlocks when several locks are taken in different "
     "orders, and contention hot spots that can make the system slower than single-threaded; adding locks 'where "
     "problems appear' is reactive and makes correctness hard to prove, which conflicts with correct and auditable "
     "results; 200 threads add scheduling overhead. Needs: state the responsiveness target (UI never frozen more than "
     "X ms) and the throughput needed. Alternatives: a bounded worker pool or task queue sized to the cores; keep the UI "
     "thread separate; give each task its own data and combine results in one place (message passing or immutable "
     "results) instead of shared mutable state; atomic counters; fixed lock ordering if locks remain; justify each bit "
     "of concurrency by stakeholder benefit. Migration and reversal: introduce the worker pool behind a setting, run "
     "the old sequential path in parallel to compare results, and stress-test for races.",
     ["Identifies race conditions on the shared structure and counter as a correctness risk.",
      "Mentions deadlock risk from multiple locks and recommends a design-time strategy (fixed lock order, avoiding "
      "shared state) instead of adding locks reactively.",
      "Mentions contention or overhead of 200 threads and proposes a bounded worker pool or task queue.",
      "Ties the judgment to the correctness and auditability requirement and asks for a measurable responsiveness "
      "target.",
      "Proposes an incremental rollout with comparison against the sequential results."],
     [F("SSA18", 20, 21)])

caso("D-T4-08", "T4", "es",
     "Somos una empresa emergente de cinco desarrolladores con un producto de agendamiento de citas para clínicas, con "
     "unas 300 clínicas clientes. En vez de pasar a microservicios, como sugiere un inversionista, proponemos mantener "
     "un solo despliegue pero reorganizar el código en un monolito modular: módulos por dominio (agenda, pacientes, "
     "facturación, notificaciones) con interfaces explícitas, sin acceso directo a las tablas de otro módulo y con "
     "pruebas que verifiquen esas reglas." + FIN_ES,
     "Aspectos positivos: es una propuesta sólida. Un monolito modular da límites claros entre dominios (alta cohesión, "
     "bajo acoplamiento, ocultamiento de información), mantiene un solo despliegue, transacciones locales y operación "
     "simple, adecuada para cinco desarrolladores y 300 clínicas. Las reglas de no acceder a tablas ajenas y las "
     "pruebas de arquitectura (por ejemplo ArchUnit o reglas de dependencias) hacen cumplir la vista de usos y evitan "
     "la erosión. Deja abierta la extracción futura de un módulo a servicio si un requisito medible lo justifica "
     "(escalar notificaciones, equipos independientes). Riesgos: un solo despliegue implica que un error puede tumbar "
     "todo y que no se escala por módulo; la disciplina de límites puede degradarse sin revisión; base de datos "
     "compartida a nivel físico. Necesidades: definir qué atributos de calidad importan (frecuencia de despliegue, "
     "disponibilidad, tiempo de cambio) para justificar la decisión ante el inversionista. Alternativas: "
     "microservicios solo cuando haya un motivo medible. Migración y reversa: refactorizar módulo por módulo, con "
     "esquemas o prefijos de tablas por módulo.",
     ["Concluye que la propuesta es sólida y adecuada al tamaño del equipo y la escala (no exige microservicios).",
      "Explica los beneficios: límites explícitos, bajo acoplamiento, un despliegue, transacciones locales, operación "
      "simple.",
      "Valora las reglas automáticas de dependencias o pruebas de arquitectura para evitar la erosión de los módulos.",
      "Menciona riesgos o límites (despliegue único, escalamiento conjunto, disciplina de límites).",
      "Pide justificar con atributos de calidad medibles y deja una ruta para extraer servicios si se necesita."],
     [F("EVAL", 76)])

caso("D-T4-09", "T4", "en",
     "A network of five dental clinics runs its scheduling, billing and patient-records applications on three small "
     "servers. To cut costs we propose consolidating everything, including the database, onto one large virtual "
     "machine at a single hosting provider, with nightly backups to the same provider. The clinics open 12 hours a day "
     "and the owners say the system 'must basically never be down during opening hours'." + FIN_EN,
     "Positive aspects: consolidation reduces licensing, hardware and administration costs and simplifies the "
     "deployment view and its dependencies. Risks: a single VM and a single provider become a single point of failure "
     "for all three applications; backups at the same provider do not protect against provider-level failure or "
     "ransomware; resource contention between workloads (billing runs and record queries) on one machine; patching or "
     "rebooting takes everything down at once. Needs: turn 'basically never down' into a measurable target (for "
     "example 99.9% during opening hours, maximum outage of 30 minutes, RPO for patient records) and consider legal "
     "requirements for health data. Alternatives: consolidate onto two VMs with failover or a managed database with "
     "replication; off-site or cross-provider backups with tested restores; schedule maintenance outside opening hours; "
     "monitor resources. Migration and reversal: move one application at a time, run a restore drill before cutover, "
     "keep the old servers until the new setup proves itself.",
     ["Recognizes the cost and simplicity benefits of consolidation.",
      "Identifies the single VM and single provider as a single point of failure that conflicts with the availability "
      "need.",
      "Notes that backups at the same provider are insufficient and asks for off-site backups and tested restores.",
      "Asks to turn the availability wish into a measurable target (availability, maximum outage, RPO).",
      "Proposes a feasible alternative (two VMs with failover or managed replicated database) and an incremental "
      "migration that keeps the old servers as fallback."],
     [F("SSA20", 14)])

caso("D-T4-10", "T4", "es",
     "Nuestra universidad tiene una plataforma de cursos virtuales propia. Para que cada facultad agregue "
     "funcionalidades sin depender del equipo central, proponemos una arquitectura de plugins: cualquier facultad podrá "
     "subir su propio módulo, que se cargará en el mismo proceso del servidor con acceso completo a la base de datos y "
     "a las sesiones de los usuarios, y se activará en producción de inmediato, sin revisión ni pruebas previas." + FIN_ES,
     "Aspectos positivos: una arquitectura de plugins con puntos de extensión definidos es una forma sólida de apoyar "
     "la extensibilidad y la autonomía de las facultades. Riesgos: cargar código de terceros en el mismo proceso con "
     "acceso total a la base de datos y a las sesiones rompe el principio de mínimo privilegio y expone datos de "
     "estudiantes; un plugin defectuoso puede tumbar o degradar toda la plataforma (sin aislamiento de fallas ni de "
     "recursos); activarlo sin revisión ni pruebas elimina cualquier control de calidad; la interfaz implícita (acceso "
     "directo a las tablas) acopla a los plugins al esquema interno y vuelve frágiles los cambios. Necesidades: "
     "precisar qué tipo de extensiones necesitan las facultades y los requisitos de seguridad y disponibilidad. "
     "Alternativas: definir una interfaz de extensión estable (API) con permisos acotados, aislar los plugins en "
     "procesos o contenedores aparte o como servicios externos integrados con estándares (por ejemplo LTI), "
     "revisión de código, pruebas automáticas y un catálogo aprobado; activación gradual con interruptor. Migración y "
     "reversa: piloto con una facultad, posibilidad de desactivar un plugin al instante.",
     ["Reconoce que una arquitectura de plugins con puntos de extensión es válida para la extensibilidad.",
      "Señala el riesgo de seguridad por acceso completo a la base y a las sesiones (mínimo privilegio, datos de "
      "estudiantes).",
      "Señala el riesgo de disponibilidad por ejecutar plugins en el mismo proceso sin aislamiento.",
      "Critica la activación sin revisión ni pruebas y el acoplamiento al esquema interno.",
      "Propone alternativas concretas: API de extensión con permisos, aislamiento en procesos o servicios (por ejemplo "
      "LTI), revisión y pruebas, activación gradual con opción de desactivar."],
     [F("EVAL", 269, 271)])


def main():
    assert len(CASOS) == 40, len(CASOS)
    for t in ("T1", "T2", "T3", "T4"):
        assert sum(c["tarea"] == t for c in CASOS) == 10, t
    for c in CASOS:
        assert 3 <= len(c["puntos_clave"]) <= 6, c["id"]
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with io.open(SALIDA, "w", encoding="utf-8", newline="\n") as fh:
        for c in CASOS:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(SALIDA, len(CASOS), "casos;", sum(c["idioma"] == "es" for c in CASOS), "en español")


if __name__ == "__main__":
    main()
