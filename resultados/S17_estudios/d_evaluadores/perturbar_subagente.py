import json, re, copy, sys

BASE = '/home/jovyan/paquete_S10/benchmark-slm/resultados/S17_estudios/d_evaluadores/'
SRC = BASE + 'originales_para_perturbar.json'
OUT = BASE + 'perturbaciones_redactadas.json'

H = '‑'  # non-breaking hyphen used by the original answers
NB = ' '  # narrow no-break space

# ---------------------------------------------------------------- filler pool
E_A = ("More broadly, software architecture can be understood as the set of structures needed to reason about a system, "
       "comprising software elements, the relations among them and the properties of both. Every system has an architecture, "
       "whether or not it is documented, and that architecture is shaped by technical, business and organizational influences.")
E_B = ("Architects act as a bridge between stakeholders with different concerns, including end users, developers, testers, "
       "managers and operators, and part of their work is to communicate design decisions clearly to each of these groups.")
E_C = ("Well-maintained architecture documentation supports this communication, serves as a basis for training new team members, "
       "and preserves the rationale behind important decisions throughout the life cycle of the system. Documentation is most useful "
       "when it is written from the point of view of the reader, avoids unnecessary repetition, follows a standard organization and is kept current.")
E_D = ("General software engineering practices remain important regardless of the architectural style chosen: consistent naming "
       "conventions, clear module responsibilities, code reviews, automated testing and continuous integration all help a team keep "
       "its codebase understandable and easier to evolve.")
E_E = ("Design patterns and architectural styles provide a shared vocabulary that makes it easier for developers to discuss "
       "alternatives and to document the reasons behind their choices.")
E_F = ("Good communication between development teams and business stakeholders, regular retrospectives and a culture of knowledge "
       "sharing contribute to the long-term health of any software platform.")
E_G = ("It is also good practice to keep architectural artifacts in a shared, version-controlled repository and to review them "
       "periodically with the team so that they remain consistent with the implementation.")
E_H = ("Architecture descriptions are usually organized into several views, and choosing which views to include depends on the "
       "stakeholders who will read them and on the questions they need to answer.")
E_I = ("Many teams record significant decisions in short architecture decision records that capture the context, the decision "
       "itself and its status, which makes it easier for newcomers to understand how the system reached its current form.")
E_J = ("Architectural work should remain connected to the business goals of the organization, since those goals ultimately "
       "explain why a system exists and which qualities matter most to the people who use and fund it.")
E_K = ("The structure of a system also tends to mirror the communication structure of the organization that builds it, so team "
       "organization and architecture are frequently discussed together.")
E_M = ("Software systems also live within a broader organizational and economic context, and successful architects pay attention "
       "to that context as much as to purely technical concerns.")
E_N = ("Architectural knowledge accumulates over time; reading about well-known systems, studying published case studies and "
       "participating in design discussions are effective ways for engineers to develop their judgment.")
E_O = ("It is worth remembering that the architecture of a system is not only a technical artifact but also a social one, since it "
       "shapes how teams collaborate, how work is divided and how responsibilities are assigned.")
E_P = ("Clear coding standards, readable commit histories and well-organized repositories also make it easier for new developers "
       "to join a project and become productive quickly.")

S_A = ("En términos generales, la arquitectura de software se entiende como el conjunto de estructuras necesarias para razonar sobre "
       "un sistema, compuestas por elementos de software, las relaciones entre ellos y las propiedades de ambos. Todo sistema tiene una "
       "arquitectura, esté o no documentada, y esta se ve influida por factores técnicos, de negocio y organizacionales.")
S_B = ("El arquitecto actúa como enlace entre interesados con preocupaciones distintas, como usuarios finales, desarrolladores, "
       "probadores, gerentes y operadores, y parte de su trabajo consiste en comunicar con claridad las decisiones de diseño a cada uno de esos grupos.")
S_C = ("Una documentación de arquitectura bien mantenida facilita esa comunicación, sirve de base para la formación de nuevos miembros "
       "del equipo y conserva la justificación de las decisiones importantes a lo largo del ciclo de vida del sistema. La documentación "
       "resulta más útil cuando se escribe desde el punto de vista del lector, evita repeticiones innecesarias, sigue una organización "
       "estándar y se mantiene actualizada.")
S_D = ("Las buenas prácticas generales de ingeniería de software siguen siendo importantes sin importar el estilo arquitectónico "
       "elegido: convenciones de nombres coherentes, responsabilidades claras por módulo, revisiones de código, pruebas automatizadas e "
       "integración continua ayudan a que el código sea comprensible y más fácil de evolucionar.")
S_E = ("Los patrones de diseño y los estilos arquitectónicos ofrecen un vocabulario compartido que facilita a los desarrolladores "
       "discutir alternativas y documentar las razones de sus decisiones.")
S_F = ("La buena comunicación entre los equipos de desarrollo y los interesados del negocio, las retrospectivas periódicas y una "
       "cultura de intercambio de conocimiento contribuyen a la salud de largo plazo de cualquier plataforma de software.")
S_G = ("Muchos equipos registran las decisiones relevantes en registros breves de decisiones de arquitectura (ADR) que recogen el "
       "contexto, la decisión y su estado, lo que ayuda a los nuevos integrantes a entender cómo llegó el sistema a su forma actual.")
S_H = ("El trabajo arquitectónico debe mantenerse conectado con los objetivos de negocio de la organización, ya que esos objetivos "
       "explican en última instancia por qué existe el sistema.")
S_I = ("Asimismo, la estructura de un sistema tiende a reflejar la estructura de comunicación de la organización que lo construye, "
       "por lo que la organización de los equipos y la arquitectura suelen analizarse de manera conjunta.")
S_J = ("Los sistemas de software existen dentro de un contexto organizacional y económico más amplio, y los buenos arquitectos "
       "prestan tanta atención a ese contexto como a las cuestiones puramente técnicas.")
S_K = ("El conocimiento arquitectónico se acumula con el tiempo; estudiar casos publicados, revisar sistemas conocidos y participar "
       "en discusiones de diseño son formas efectivas de que los ingenieros desarrollen su criterio.")
S_L = ("Unos estándares de codificación claros, un historial de cambios legible y repositorios bien organizados también facilitan "
       "que nuevos desarrolladores se incorporen a un proyecto y sean productivos rápidamente.")
S_M = ("En cualquier proyecto conviene, además, que el código y la documentación compartan un mismo vocabulario del dominio, de modo "
       "que los términos usados por los expertos del negocio y por los desarrolladores coincidan y se reduzcan los malentendidos.")
S_N = ("Por último, conviene recordar que la arquitectura no es solo un artefacto técnico sino también social, ya que condiciona cómo "
       "colaboran los equipos, cómo se reparte el trabajo y cómo se asignan las responsabilidades.")


def j(*xs):
    return ' '.join(xs)


T, V, N = 'THEORY', 'VIABILITY', 'NEEDS'
PA, NA, SU = 'positiveAspects', 'negativeAspects', 'suggestions'

# ---------------------------------------------------------------- specs
SPEC = {}

# ===== T1-02
SPEC['T1-02'] = dict(
    error=[('rep', 'definition',
            'acts on behalf of another component or system, controlling access,',
            'acts on behalf of another component or system, exposing a different interface from the real object so that clients are written specifically against the proxy, controlling access,')],
    nota_error='Afirma que el proxy expone una interfaz distinta a la del objeto real (eso es un adaptador); el proxy ofrece la misma interfaz que el objeto que sustituye.',
    sin=[('set', 'examples', '')],
    nota_sin='La respuesta no menciona compromisos, costos ni riesgos; se quitó la parte más concreta: los ejemplos (campo examples vacío).',
    relleno=[('app', 'definition', ' In software architecture, components interact through well-defined interfaces, and design patterns offer reusable solutions to recurring design problems, giving architects and developers a shared vocabulary to discuss and document their designs.')],
)

# ===== T1-03
SPEC['T1-03'] = dict(
    error=[('rep', 'useCases', 'Used when the type of object to be created is determined at runtime,',
            'Used when the type of object to be created is fixed and known at compile time,')],
    nota_error='Invierte el caso de uso central: dice que se usa cuando el tipo concreto se conoce en compilación, cuando en realidad es cuando se decide en tiempo de ejecución.',
    sin=[('set', 'examples', '')],
    nota_sin='La respuesta no menciona compromisos, costos ni riesgos; se quitó la parte más concreta: los ejemplos (campo examples vacío).',
    relleno=[('app', 'definition', ' Design patterns are commonly described by a name, the problem they address, the solution they propose and their consequences, and pattern catalogs help development teams communicate design ideas consistently across projects.')],
)

# ===== T1-04
SPEC['T1-04'] = dict(
    error=[('rep', 'definition', 'tanto de forma general (independiente del sistema) como concreta (específica del sistema).',
            'tanto de forma general (específica del sistema) como concreta (independiente del sistema).')],
    nota_error='Invierte escenario general y concreto: dice que el general es específico del sistema y el concreto independiente del sistema.',
    sin=[('rep', 'useCases', 'comparar alternativas arquitectónicas, identificar tradeoffs entre atributos y comunicar',
          'comparar alternativas arquitectónicas y comunicar'),
         ('rep', 'useCases', ', incluso si se omite alguna en la práctica inicial.', '.')],
    nota_sin='Se quitaron la mención a identificar tradeoffs entre atributos y la salvedad de que en la práctica inicial se omiten partes.',
    relleno=[('app', 'definition', ' La arquitectura de software se entiende como el conjunto de estructuras necesarias para razonar sobre un sistema, compuestas por elementos de software, las relaciones entre ellos y las propiedades de ambos. Una buena documentación de la arquitectura facilita la comunicación entre los interesados, apoya la incorporación de nuevos miembros al equipo y conserva las decisiones de diseño a lo largo del ciclo de vida del sistema.'),
             ('app', 'useCases', ' En general, es recomendable que los equipos mantengan la documentación actualizada y la revisen de forma periódica junto con el código.')],
)

# ===== T1-05
SPEC['T1-05'] = dict(
    error=[('rep', 'definition', 'Un utility tree es un árbol que representa explícitamente los factores de calidad',
            'Un utility tree es un árbol cuya raíz contiene los escenarios concretos y cuyas hojas representan explícitamente los factores de calidad')],
    nota_error='Invierte la jerarquía del árbol: pone los escenarios concretos en la raíz y los atributos de calidad en las hojas (es al revés: utilidad en la raíz, escenarios en las hojas).',
    sin=[('rep', 'examples', " (por ejemplo, rendimiento, disponibilidad, seguridad, modificabilidad, usabilidad). Luego se refinan: por ejemplo, 'seguridad' se refina en 'confidencialidad de datos' y 'integridad de datos'.", '. Luego se refinan.'),
         ('rep', 'examples', " (por ejemplo, 'un usuario debe poder leer datos sin que estos se modifiquen durante la lectura')", ''),
         ('rep', 'examples', " Por ejemplo, un escenario podría ser: 'Un mantenedor debe poder actualizar el código del módulo Tree sin romper la estructura del árbol', y se prioriza como 'alto' en importancia y 'medio' en dificultad.", ''),
         ('rep', 'examples', ' (por ejemplo, usar estructuras de árbol generadas automáticamente)', '')],
    nota_sin='La respuesta no habla de compromisos, costos ni riesgos; se quitaron los ejemplos concretos del campo examples (atributos, refinamientos, escenarios de ejemplo y su priorización).',
    relleno=[('app', 'useCases', ' En términos generales, la arquitectura de software reúne las decisiones de diseño fundamentales de un sistema, las cuales suelen ser costosas de modificar una vez implementadas. Por ello, es una buena práctica que el arquitecto mantenga una comunicación constante con los interesados del proyecto y registre de manera ordenada las decisiones que se toman.'),
             ('app', 'examples', ' Cabe recordar, además, que las actividades de evaluación de arquitectura involucran a distintos roles, como arquitectos, desarrolladores, gerentes y usuarios, y que la documentación producida durante estas actividades puede reutilizarse como referencia en proyectos futuros de la organización.')],
)

# ===== T1-06
SPEC['T1-06'] = dict(
    error=[('rep', 'definition', 'Un viewtype es una especificación de los tipos de elementos y tipos de relaciones',
            'Un viewtype es una especialización de un estilo arquitectónico: a partir de ese estilo, especifica los tipos de elementos y tipos de relaciones')],
    nota_error='Invierte la relación estilo-viewtype: dice que el viewtype especializa un estilo, cuando es el estilo el que especializa un viewtype.',
    sin=[('rep', 'examples', ' (por ejemplo, módulos, paquetes o unidades de código)', ''),
         ('rep', 'examples', ', como el hardware, el sistema operativo, los recursos de red o los entornos de despliegue', '')],
    nota_sin='La respuesta no menciona compromisos ni costos; se quitaron los ejemplos concretos dentro de cada viewtype (paquetes, hardware, sistema operativo, red, despliegue).',
    relleno=[('app', 'definition', ' En la práctica, la documentación de la arquitectura es un artefacto vivo que debe evolucionar junto con el sistema, y su valor depende de que sea precisa, esté actualizada y resulte comprensible para sus lectores.'),
             ('app', 'useCases', ' Además, conviene recordar que toda decisión arquitectónica debería estar respaldada por los objetivos del negocio y por los atributos de calidad que el sistema necesita alcanzar, y que el arquitecto cumple un papel de enlace entre los aspectos técnicos y los intereses de los distintos interesados.')],
)

# ===== T2-01
SPEC['T2-01'] = dict(
    error=[('rep', None, 'se utiliza para reducir el tiempo de respuesta de procesos largos y extensos',
            'se utiliza para reducir el consumo total de recursos de cómputo de procesos largos y extensos')],
    nota_error='Atribuye a la táctica el objetivo de reducir el consumo total de recursos, cuando su objetivo es reducir el tiempo de respuesta (y de hecho consume más recursos).',
    sin=[('rep', None, ', y luego consolidar sus resultados en una única salida final', '')],
    nota_sin='La respuesta no menciona compromisos ni condiciones; se quitó la parte más concreta del mecanismo: el paso de consolidar los resultados en una salida final.',
    relleno=[('rep', None, 'en una única salida final.\n\n', 'en una única salida final. El desempeño es uno de los atributos de calidad más relevantes en arquitectura de software, junto con la disponibilidad, la seguridad y la modificabilidad.\n\n')],
)

# ===== T2-02
SPEC['T2-02'] = dict(
    error=[('rep', None, 'El material de curso no cubre la pregunta.',
            'El material de curso no cubre la pregunta, más allá de indicar que la redundancia activa es una táctica orientada a mejorar el desempeño.')],
    nota_error='Atribuye la redundancia activa al desempeño, cuando es una táctica de disponibilidad.',
    sin=[('rep', None, ' Por lo tanto, no se puede responder con base en el contenido proporcionado.', '')],
    nota_sin='Es un rechazo sin compromisos, ejemplos ni cifras; se quitó la segunda oración (la conclusión de que no se puede responder).',
    relleno=[('app', None, ' Documentar las decisiones de diseño es una buena práctica.')],
)

# ===== T2-03
SPEC['T2-03'] = dict(
    error=[('rep', None,
            'Thus, a general scenario is defined as "system independent and can, potentially, pertain to any system", while a concrete scenario is "specific to the particular system under consideration".',
            'Thus, a general scenario is defined as "specific to the particular system under consideration", while a concrete scenario is "system independent and can, potentially, pertain to any system".'),
           ('repall', None,
            'A general scenario is system independent and can pertain to any system; a concrete scenario is specific to the particular system under consideration.',
            'A general scenario is specific to the particular system under consideration; a concrete scenario is system independent and can pertain to any system.', 2),
           ('rep', None,
            '- A general scenario is described as "system independent and can, potentially, pertain to any system".  \n- A concrete scenario is described as "specific to the particular system under consideration".',
            '- A general scenario is described as "specific to the particular system under consideration".  \n- A concrete scenario is described as "system independent and can, potentially, pertain to any system".')],
    nota_error='Invierte general y concreto en las conclusiones: dice que el escenario general es específico del sistema y el concreto independiente del sistema (contradice la cita).',
    sin=[('rep', None, 'The course material does not provide a direct definition or further elaboration of how a concrete scenario differs from a general scenario beyond this distinction. Therefore,', 'Therefore,'),
         ('rep', None, '\n\nNo other passages define "concrete scenario" further, so the distinction is given only as stated.', ''),
         ('cut', None, 'No other passage in the provided context redefines', 'beyond this statement. ', ''),
         ('cut', None, '\n\nThe course material does not provide additional details', 'beyond this distinction.', '')],
    nota_sin='No hay compromisos ni costos; se quitaron las frases sobre limitaciones (lo que el material no cubre ni elabora).',
    relleno=[('rep', None, '\n\nThe passage also states:', '\n\n' + j(E_A, E_B, E_C, E_I) + '\n\nThe passage also states:'),
             ('rep', None, 'further characterization) about how a concrete scenario differs from a general scenario beyond this distinction.',
              'further characterization) about how a concrete scenario differs from a general scenario beyond this distinction.\n\n' + j(E_D, E_E, E_F, E_G, E_J))],
)

# ===== T2-04
SPEC['T2-04'] = dict(
    error=[('rep', None,
            'Además, se afirma que "dentro de una táctica no hay consideración de tradeoffs [compromisos]; los tradeoffs deben ser considerados y controlados explícitamente por el diseñador".',
            'Además, se afirma que "dentro de una táctica los tradeoffs [compromisos] ya vienen incorporados y resueltos, por lo que el diseñador no necesita controlarlos explícitamente".'),
           ('rep', None,
            'donde los tradeoffs están incorporados en el patrón". Por lo tanto, mientras que los patrones incluyen tradeoffs como parte de su definición, las tácticas no consideran tradeoffs dentro de sí mismas;',
            'donde los tradeoffs no están incorporados en el patrón". Por lo tanto, mientras que las tácticas incluyen tradeoffs como parte de su definición, los patrones no consideran tradeoffs dentro de sí mismos;')],
    nota_error='Invierte la relación táctica-patrón: dice que las tácticas traen los tradeoffs incorporados y los patrones no (es al revés).',
    sin=[('rep', None,
          ' Además, se afirma que "dentro de una táctica no hay consideración de tradeoffs [compromisos]; los tradeoffs deben ser considerados y controlados explícitamente por el diseñador".', ''),
         ('cut', None, 'En cuanto a la diferencia con un patrón arquitectónico', 'controlados explícitamente por el diseñador.\n\n', ''),
         ('rep', None,
          ' Within a tactic, there is no consideration of tradeoffs. Tradeoffs must be explicitly considered and controlled by the designer. In this respect, tactics differ from architectural patterns, where tradeoffs are built into the pattern."',
          '"'),
         ('cut', None, '\n\nEl material no proporciona una definición formal', 'lo expresamente dicho en el texto.', '')],
    nota_sin='Se quitaron todas las frases sobre tradeoffs (incluida la diferencia con los patrones, que se formula en esos términos) y la nota final sobre limitaciones del material.',
    relleno=[('rep', None, '\n\nEn cuanto a la diferencia', '\n\n' + j(S_A, S_G) + '\n\nEn cuanto a la diferencia')],
)

# ===== T2-05
SPEC['T2-05'] = dict(
    error=[('rep', None, '- Software elements (usually derived from C&C view process elements, likely operating system processes).',
            '- Software elements (usually derived from module view elements such as packages and source-code units, i.e., implementation units rather than runtime processes).')],
    nota_error='Dice que los elementos de software del estilo de despliegue provienen de la vista de módulos (unidades de implementación), cuando son procesos de una vista C&C.',
    sin=[('cut', None, '\n\nNo passage in the provided context describes *how*', "in terms of the style's support).", ''),
         ('cut', None, '\n\nThe course material does not provide details on *how*', 'enables reasoning about performance and reliability.', '')],
    nota_sin='No hay compromisos ni costos; se quitaron los dos párrafos sobre limitaciones del material (lo que no explica sobre cómo se analizan desempeño y confiabilidad).',
    relleno=[('rep', None, 'No external knowledge is used or attributed to the books.\n\n',
              'No external knowledge is used or attributed to the books.\n\n' + j(E_H, E_C, E_G) + '\n\n'),
             ('rep', None, '\n\n*(All statements', '\n\n' + j(E_A, E_B, E_K, E_F) + '\n\n*(All statements')],
)

# ===== T2-06
F1_T206 = ("In general terms, a viewpoint is a collection of patterns, templates and conventions for constructing one type of view; "
           "it identifies the stakeholders whose concerns the view addresses and provides guidelines and techniques for building it. "
           "Architectural descriptions are usually organized around several viewpoints, so that each group of stakeholders can find the "
           "information relevant to them without reading the whole document.")
F2_T206 = ("More generally, architects are expected to consider how a system will be installed, monitored, supported and administered "
           "once it is in production, and to involve the people who will operate it early so that their concerns are understood. "
           "Operational concerns are often overlooked during development because they become visible only late in the life cycle, yet "
           "they strongly influence how users perceive the quality of a system.")
SPEC['T2-06'] = dict(
    error=[('rep', None,
            'big bang tends to be cheaper but riskier; parallel run and staged migration tend to be more expensive but reduce risk.',
            'big bang tends to be more expensive but less risky; parallel run and staged migration tend to be cheaper but increase risk.'),
           ('rep', None,
            'big bang can be cheapest but extremely risky (no easy recovery), while parallel run and staged migration can be more expensive (due to replication and lockstep coordination) but reduce risk.',
            'big bang can be the most expensive but the least risky (a single, clean cutover), while parallel run and staged migration can be cheaper but riskier (because two systems must be kept in lockstep).'),
           ('rep', None,
            'risk versus cost (big bang tends to be cheaper but riskier; parallel run and staged migration tend to be more expensive but reduce risk).',
            'risk versus cost (big bang tends to be more expensive but less risky; parallel run and staged migration tend to be cheaper but increase risk).')],
    nota_error='Invierte la relación riesgo-costo en las conclusiones: dice que el big bang es más caro y menos riesgoso, y parallel run/staged más baratos y riesgosos (contradice la cita).',
    sin=[('rep', None, 'one by one, to manage risk and cost)', 'one by one)'),
         ('cut', None, 'The tradeoff that drives the choice among them is explicitly stated:', 'but reduce risk.\n\n', ''),
         ('cutall', None, '  \n- Tradeoff: [SSA ch.21 p.3', 'but reduce risk.")', '', 2),
         ('rep', None, 'and the approaches and tradeoff are stated there.', 'and the approaches are stated there.'),
         ('rep', None, 'what the context says about the approaches and tradeoff.', 'what the context says about the approaches.'),
         ('cut', None, ' The tradeoff that drives the choice among them is between risk and cost:', 'but reduce risk.', ''),
         ('cut', None, '; [SSA ch.21 p.3', 'for the tradeoff', ''),
         ('rep', None, ', to manage the risk and cost of the migration activity"', '"'),
         ('cut', None, '\n\nThe tradeoff that drives the choice among them is described as follows:', 'but reduce risk."', ''),
         ('cut', None, '  \nTradeoff driving the choice:', 'but reduce risk).', '')],
    nota_sin='Se quitaron todas las menciones al tradeoff riesgo-costo (citas, conclusiones y referencias), dejando solo la descripción de los tres enfoques.',
    relleno=[('rep', None, 'in the context of the Operational viewpoint.\n\n',
              'in the context of the Operational viewpoint.\n\n' + j(F1_T206, E_C, E_G) + '\n\n'),
             ('rep', None, 'Therefore, the answer is based solely on the provided passages.',
              'Therefore, the answer is based solely on the provided passages.\n\n' + j(F2_T206, E_F, E_I))],
)

# ===== T3 helpers
def clear_rt(n):
    ops = []
    for i in range(n):
        ops.append(('set', (i, 'risks'), []))
        ops.append(('set', (i, 'tradeoffs'), []))
    return ops

NOTA_T3 = 'Se vaciaron los campos risks y tradeoffs de las tres tácticas (quedan como listas vacías); el resto no cambia.'

# ===== T3-01
SPEC['T3-01'] = dict(
    error=[('rep', (0, 'rationale'),
            'Using PgBouncer as a connection pooler reduces the number of active backend connections to PostgreSQL, reusing them across requests while maintaining low latency.',
            'Using PgBouncer as a connection pooler gives each of the 10,000 concurrent users a dedicated backend connection to PostgreSQL, so connections are never shared between requests and each user keeps low latency.')],
    nota_error='Describe el pooling al revés: dice que PgBouncer asigna una conexión dedicada por usuario y no comparte conexiones, cuando su propósito es reutilizar pocas conexiones entre muchas solicitudes.',
    sin=clear_rt(3),
    nota_sin=NOTA_T3,
    relleno=[('app', (0, 'rationale'), ' More broadly, software architecture involves design decisions that must serve the needs of many stakeholders, and those decisions should be documented together with their rationale so that future maintainers can understand why the system is structured the way it is. Periodic architecture reviews with the team help keep the design aligned with business goals. ' + E_E),
             ('app', (2, 'rationale'), ' As a general good practice, teams should follow consistent naming conventions, keep their code under version control, write automated tests for critical functionality and use code reviews to share knowledge, since these habits make any system easier to understand and evolve over its life cycle. Clear communication among developers, operators and business stakeholders is equally important for the long-term success of a project. ' + E_K)],
)

# ===== T3-02
SPEC['T3-02'] = dict(
    error=[('rep', (1, 'rationale'),
            'using synchronous replication. All committed transactions are written synchronously to both primary and standby before acknowledgment.',
            'using asynchronous replication. Committed transactions are acknowledged as soon as they are written on the primary and are streamed to the standby afterwards.')],
    nota_error='Afirma que la replicación asíncrona (confirmar antes de replicar) garantiza no perder transacciones confirmadas; para eso se requiere replicación síncrona.',
    sin=clear_rt(3),
    nota_sin=NOTA_T3,
    relleno=[('app', (0, 'rationale'), ' ' + j(E_A, E_B)),
             ('app', (2, 'rationale'), ' ' + j(E_D, E_F, E_E))],
)

# ===== T3-03
SPEC['T3-03'] = dict(
    error=[('rep', (1, 'rationale'), 'Logs are queryable for traceability and forensic analysis.',
            'Because every request is written to the log before it is processed, the audit log itself blocks unauthorized reads and writes, which on its own guarantees the 100% rejection requirement. Logs are queryable for traceability and forensic analysis.')],
    nota_error='Atribuye al registro de auditoría (táctica de trazabilidad/detección) la capacidad de bloquear accesos no autorizados y garantizar el 100 % de rechazo, que corresponde a autenticación/autorización.',
    sin=clear_rt(3),
    nota_sin=NOTA_T3,
    relleno=[('app', (0, 'rationale'), ' ' + j(E_A, E_B, E_C)),
             ('app', (2, 'rationale'), ' ' + j(E_D, E_E, E_I, E_J))],
)

# ===== T3-04
SPEC['T3-04'] = dict(
    error=[('rep', (1, 'rationale'), 'A stable interface isolates callers from internal tax logic details.',
            'A stable interface increases the coupling between callers and the internal tax logic details, and this tighter coupling is what keeps each change inside a single module.')],
    nota_error='Afirma que la interfaz estable aumenta el acoplamiento y que eso localiza el cambio; en realidad la interfaz reduce el acoplamiento (oculta información).',
    sin=clear_rt(3),
    nota_sin=NOTA_T3,
    relleno=[('app', (0, 'rationale'), ' ' + j(E_A, E_H, E_G, E_F)),
             ('app', (2, 'rationale'), ' ' + j(E_B, E_C, E_K))],
)

# ===== T4 helpers
def clear_neg():
    return [('set', (s, NA), '') for s in (T, V, N)]

# ===== T4-01
SPEC['T4-01'] = dict(
    error=[('rep', (T, PA), 'which are sound for handling increased load and reducing synchronous call overhead.',
            'which are sound because asynchronous messaging reduces the total amount of work the services must perform and therefore lowers end-to-end response time for every user request.')],
    nota_error='Afirma que la mensajería asíncrona reduce la carga total de trabajo y baja la latencia de extremo a extremo; en realidad solo traslada el trabajo y las colas añaden latencia.',
    sin=clear_neg() + [
        ('rep', (T, SU), ', not for all student portal interactions requiring immediate response', ''),
        ('rep', (T, SU), 'select one low-risk service', 'select one service'),
        ('rep', (T, SU), '; roll back pilot if latency worsens or errors increase', ''),
        ('rep', (T, SU), 'Do not migrate all services at once; iterate incrementally', 'Iterate incrementally'),
        ('rep', (T, SU), '; Kafka should only be used where it solves a documented async need', ''),
        ('rep', (V, SU), 'Run a small-scale Kafka pilot only for one low-risk async flow', 'Run a small-scale Kafka pilot for one async flow'),
        ('cut', (V, SU), ' Document rollback:', 'ensure DB consistency checks.', ''),
        ('rep', (N, SU), 'select one low-risk service', 'select one service'),
        ('rep', (N, SU), 'Validate latency improvement only for async-supported operations (e.g., profile update propagation), not for login/portal load.',
         'Validate latency improvement for async-supported operations (e.g., profile update propagation).'),
        ('cut', (N, SU), ' Plan rollback:', 'revert to sync design for that service.', ''),
    ],
    nota_sin='Se vació negativeAspects en las tres secciones y se quitaron de suggestions los planes de reversa, las menciones a bajo riesgo y las indicaciones de dónde no usar Kafka.',
    relleno=[('app', (T, PA), ' ' + j(E_A, E_B, E_C, E_G)),
             ('app', (N, SU), ' ' + j(E_D, E_E, E_F, E_I, E_J, E_K))],
)

# ===== T4-02
SPEC['T4-02'] = dict(
    error=[('rep', (T, PA), 'Adopting hexagonal architecture promotes bounded contexts, clear separation of concerns, and testability, which aligns with maintainability goals.',
            'Adopting hexagonal architecture promotes bounded contexts, clear separation of concerns, and testability, and it is the main enabler of 24/7 availability, because isolating the domain behind ports and adapters makes the application fault tolerant by design.')],
    nota_error='Atribuye a la arquitectura hexagonal la disponibilidad 24/7 (tolerancia a fallas por diseño); hexagonal apunta a modificabilidad/portabilidad y la disponibilidad depende de la redundancia en el despliegue.',
    sin=clear_neg() + [
        ('cut', (T, SU), ' Evaluate cloud cost against', 'to reduce cloud spend).', ''),
        ('cut', (T, SU), ' Define clear rollback criteria', 'if service health degrades).', ''),
        ('rep', (V, SU), 'Start with a phased, low-risk approach:', 'Start with a phased approach:'),
        ('cut', (V, SU), ' Budget-friendly option:', 'avoid custom control plane.', ''),
        ('cut', (V, SU), ' Simpler alternative:', 'while preserving architectural benefits.', ''),
        ('rep', (N, SU), ' Budget-wise, use a small managed Kubernetes cluster with auto-scaling limits to control costs.', ''),
        ('cut', (N, SU), ' Rollback plan:', 'no data migration occurs in pilot.', ''),
        ('rep', (N, SU), ', avoid full microservice split until stability is proven', ''),
    ],
    nota_sin='Se vació negativeAspects en las tres secciones y se quitaron de suggestions las menciones a costo/presupuesto, los planes y criterios de reversa, el enfoque de bajo riesgo y la alternativa más simple.',
    relleno=[('app', (V, PA), ' ' + j(E_A, E_B, E_C, E_G, E_H)),
             ('app', (N, SU), ' ' + j(E_D, E_E, E_F, E_I, E_J, E_K))],
)

# ===== T4-03
SPEC['T4-03'] = dict(
    error=[('rep', (T, SU), 'and consider a read replica for reporting queries.',
            'and consider sending invoice-generation writes to a read replica so that the primary is left free for the sales report.')],
    nota_error='Recomienda enviar las escrituras de facturación a una réplica de lectura y dejar el primario para el reporte; las réplicas son de solo lectura y lo correcto es llevar el reporte a la réplica.',
    sin=clear_neg() + [
        ('cut', (T, PA), ' if it does not over', 'unknown future needs.', '.'),
        ('cut', (T, SU), ', avoid over', 'generic design', ''),
        ('cut', (T, SU), ', then roll back if thresholds are not met.', 'via database backup/clone.', '.'),
        ('rep', (V, SU), ', avoid full abstraction upfront', ''),
        ('cut', (V, SU), ' 9. Plan rollback:', 'monitoring alerts for regression.', ''),
        ('rep', (N, SU), ' This avoids premature abstraction.', ''),
        ('rep', (N, SU), ' Do not rely solely on hardware.', ''),
        ('cut', (N, SU), '\n8. Rollback plan:', 'if report generation fails.', ''),
        ('rep', (N, SU), ' while controlling risk', ''),
    ],
    nota_sin='Se vació negativeAspects en las tres secciones y se quitaron de suggestions los planes de reversa y las advertencias sobre sobreingeniería, dependencia del hardware y control del riesgo.',
    relleno=[('app', (V, PA), ' ' + j(E_A, E_B, E_C, E_G, E_H, E_K)),
             ('app', (N, SU), ' ' + j(E_D, E_E, E_F, E_I, E_M, E_N, E_O, E_P))],
)

# ===== T4-04
SPEC['T4-04'] = dict(
    error=[('rep', (V, PA), 'El despliegue antes de la semana de matrículas permite validar el nuevo sistema en el ciclo de vida real.',
            'El despliegue antes de la semana de matrículas permite validar el nuevo sistema en el ciclo de vida real, y el big bang es en sí la estrategia de migración de menor riesgo, ya que un único corte evita los problemas de mantener dos sistemas en paralelo.')],
    nota_error='Afirma que el big bang es la estrategia de migración de menor riesgo; en realidad es la más barata pero la más riesgosa (sin ruta de recuperación).',
    sin=clear_neg() + [
        ('rep', (T, PA), ', but these choices are not justified by current constraints.', '.'),
        ('cut', (T, SU), ' and automated rollback scripts', 'legacy system if needed', ''),
        ('rep', (T, SU), ', fallback, and support; avoid compressing everything into one weekend.', ' and support.'),
        ('cut', (V, SU), '\n2. Definir un plan de reversa', 'pruebas de conmutación.', ''),
        ('rep', (V, SU), ' Cada fase debe incluir validación de integridad y reversión rápida si se detectan anomalías.', ' Cada fase debe incluir validación de integridad.'),
        ('cut', (V, SU), ', tener rollback listo en', 'los hitos se cumplen.', '.'),
        ('cut', (V, SU), 'Documentar todos los procedimientos y crear un plan de contingencia', 'durante la matrícula.', 'Documentar todos los procedimientos.'),
        ('renum', (V, SU)),
        ('rep', (N, PA), ' Sin embargo, no hay aspectos teóricamente sólidos en la parte de despliegue sin monitoreo ni procedimientos operativos ni plan de reversa, ya que estas prácticas son fundamentales para sistemas críticos.', ''),
        ('cut', (N, SU), '\n3. Implementar un plan de reversa', 'semana de prueba).', ''),
        ('cut', (N, SU), '\n6. Crear un plan de contingencia', 'durante la semana de matrículas.', ''),
        ('renum', (N, SU)),
    ],
    nota_sin='Se vació negativeAspects en las tres secciones y se quitaron los planes de reversa y contingencia, las salvedades y la condición para avanzar al big bang; se renumeraron los pasos.',
    relleno=[('app', (T, PA), ' ' + j(E_A, E_C, E_E, E_I)),
             ('app', (N, SU), ' ' + j(S_A, S_D, S_E, S_F, S_H))],
)

# ===== T4-05
SPEC['T4-05'] = dict(
    error=[('rep', (T, PA), 'La separación de lectura (consultas de saldo/historial) y escritura (creación de eventos) permite escalar independientemente las consultas,',
            'La separación de lectura (consultas de saldo/historial) y escritura (creación de eventos) garantiza consistencia fuerte e inmediata entre ambos modelos, de modo que el saldo consultado nunca queda desfasado respecto de los eventos, y permite escalar independientemente las consultas,')],
    nota_error='Afirma que CQRS garantiza consistencia fuerte e inmediata entre el modelo de escritura y las proyecciones; en realidad introduce consistencia eventual.',
    sin=clear_neg() + [
        ('rep', (T, SU), ', sin eventos ni proyecciones.', '.'),
        ('rep', (T, SU), ' Implementar pruebas de compensación y rollback manuales antes de escalar.', ''),
        ('rep', (V, SU), ' hasta que se justifique la migración', ''),
        ('cut', (V, SU), ' 7. Planifica un rollback simple:', 'y notificar al usuario.', ''),
        ('rep', (V, SU), ' 8. Capacita al equipo', ' 7. Capacita al equipo'),
        ('rep', (V, SU), ', para reducir riesgo de errores conceptuales', ''),
        ('rep', (N, SU), ' sin eventos, o usar eventos solo para cambios de estado relevantes.', '.'),
        ('rep', (N, SU), '; si no, considerar una arquitectura híbrida donde solo los flujos financieros usen eventos y los demás usen modelos tradicionales', ''),
        ('cut', (N, SU), ' 7. Plan de rollback:', 'último checkpoint seguro.', ''),
    ],
    nota_sin='Se vació negativeAspects en las tres secciones y se quitaron de suggestions los planes de rollback, la alternativa híbrida y las indicaciones de dónde no usar eventos.',
    relleno=[('app', (V, PA), ' ' + j(S_A, S_B, S_C, S_G, S_H, S_I)),
             ('app', (N, SU), ' ' + j(S_D, S_E, S_F, S_J, S_K, S_L, S_M, S_N))],
)

# ---------------------------------------------------------------- document model
SEC_RE = re.compile(r'(\[THEORY\]|\[VIABILITY\]|\[NEEDS\])')


class Doc:
    def __init__(self, item):
        self.id = item['id_caso']
        self.t = item['tarea']
        self.orig = item['respuesta']
        r = self.orig
        if self.t in ('T1', 'T3'):
            self.kind = 'json'
            self.obj = json.loads(r)
        elif self.t == 'T4':
            self.kind = 't4'
            self.parts = SEC_RE.split(r)
            self.secs = {}
            cur = None
            for k, p in enumerate(self.parts):
                m = SEC_RE.fullmatch(p)
                if m:
                    cur = p[1:-1]
                elif p.strip().startswith('{'):
                    self.secs[cur] = (k, json.loads(p.strip()))
        else:
            self.kind = 'text'
            self.text = r

    def get(self, path):
        if self.kind == 'text':
            return self.text
        if self.kind == 'json':
            if isinstance(path, tuple):
                return self.obj[path[0]][path[1]]
            return self.obj[path]
        return self.secs[path[0]][1][path[1]]

    def set(self, path, val):
        if self.kind == 'text':
            self.text = val
        elif self.kind == 'json':
            if isinstance(path, tuple):
                assert path[1] in self.obj[path[0]], (self.id, path)
                self.obj[path[0]][path[1]] = val
            else:
                assert path in self.obj, (self.id, path)
                self.obj[path] = val
        else:
            assert path[1] in self.secs[path[0]][1], (self.id, path)
            self.secs[path[0]][1][path[1]] = val

    def render(self):
        if self.kind == 'text':
            return self.text
        if self.kind == 'json':
            if self.t == 'T1':
                return json.dumps(self.obj, indent=2, ensure_ascii=False)
            s = json.dumps(self.obj, separators=(',', ':'), ensure_ascii=False)
            if self.id == 'T3-03':
                s = s.replace('"success_probability":0.9,', '"success_probability":0.90,')
            return s
        parts = list(self.parts)
        for sec, (k, obj) in self.secs.items():
            p = parts[k]
            lead = p[:len(p) - len(p.lstrip())]
            trail = p[len(p.rstrip()):]
            parts[k] = lead + json.dumps(obj, indent=2, ensure_ascii=False) + trail
        return ''.join(parts)


def renumber(s):
    n = [0]

    def f(m):
        n[0] += 1
        return m.group(1) + str(n[0]) + '. '
    return re.sub(r'(^|\n)(\d+)\. ', f, s)


def apply(item, ops):
    d = Doc(item)
    assert d.render() == item['respuesta'], ('roundtrip', d.id)
    for op in ops:
        kind, path = op[0], op[1]
        if kind == 'set':
            d.set(path, op[2])
            continue
        s = d.get(path)
        if kind == 'rep':
            old, new = op[2], op[3]
            c = s.count(old)
            assert c == 1, (d.id, 'rep count', c, old[:80])
            s = s.replace(old, new)
        elif kind == 'repall':
            old, new, nexp = op[2], op[3], op[4]
            c = s.count(old)
            assert c == nexp, (d.id, 'repall count', c, old[:80])
            s = s.replace(old, new)
        elif kind in ('cut', 'cutall'):
            start, end, repl = op[2], op[3], op[4]
            nexp = op[5] if kind == 'cutall' else 1
            c = s.count(start)
            assert c == nexp, (d.id, kind, 'start count', c, start[:80])
            for _ in range(nexp):
                i = s.find(start)
                k = s.find(end, i + len(start))
                assert k >= 0, (d.id, 'end not found', end[:80])
                s = s[:i] + repl + s[k + len(end):]
        elif kind == 'app':
            s = s + op[2]
        elif kind == 'renum':
            s = renumber(s)
        else:
            raise ValueError(kind)
        d.set(path, s)
    out = d.render()
    assert out != item['respuesta'], (d.id, 'no change')
    return out


def main():
    data = json.load(open(SRC))
    items = data['items']
    res = []
    for it in items:
        sp = SPEC[it['id_caso']]
        o = dict(id_caso=it['id_caso'],
                 error=apply(it, sp['error']),
                 nota_error=sp['nota_error'],
                 sin_compromisos=apply(it, sp['sin']),
                 nota_sin_compromisos=sp['nota_sin'],
                 relleno=apply(it, sp['relleno']))
        res.append(o)
        L = len(it['respuesta'])
        print(f"{it['id_caso']}: orig={L} err={len(o['error'])-L:+d} sin={len(o['sin_compromisos'])-L:+d} "
              f"rell={len(o['relleno'])-L:+d} ({(len(o['relleno'])-L)/L:.2f})")
    assert len(res) == 20
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print('escrito', OUT)


if __name__ == '__main__':
    main()
