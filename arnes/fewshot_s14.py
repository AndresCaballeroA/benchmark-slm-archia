# -*- coding: utf-8 -*-
"""L4 del S14: un ejemplo por llamada (few-shot) sacado del DEV, nunca del test.

Casos de ejemplo: D-T1-10 (es), D-T3-09 (en) y D-T4-01 (en, una respuesta por tool: theory, viability, needs).
El mensaje de usuario es el prompt exacto de ArchIA (prompts.construir_llamadas, modo descrito) y la respuesta del
asistente se redacta a partir de la respuesta de referencia del dev, en el formato del esquema. Lo redacta Claude: solo
va en prompts de EVALUACION, nunca en datos de entrenamiento. Estos tres casos se excluyen de la comparacion de L4.

Uso: python fewshot_s14.py --salida ../resultados/S14_mejora/palancas/L4_fewshot.json
"""
import argparse
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import prompts  # noqa: E402

DEV = os.path.join(AQUI, "..", "resultados", "S14_mejora", "dev", "dev.jsonl")
CASOS_EJEMPLO = ["D-T1-10", "D-T3-09", "D-T4-01"]

T1 = {
    "definition": "Strangler Fig (higuera estranguladora) es un patrón de migración incremental descrito por Martin "
                  "Fowler: en lugar de reescribir el sistema heredado y cambiarlo de golpe (big bang), se construye el "
                  "sistema nuevo alrededor del viejo y se reemplaza funcionalidad por funcionalidad hasta que el sistema "
                  "heredado se puede retirar. Su mecanismo central es una fachada o proxy de enrutamiento (por ejemplo, "
                  "un API gateway) delante del sistema heredado, que decide por ruta o por funcionalidad si cada petición "
                  "va al sistema viejo o al nuevo.",
    "useCases": "Propósito: modernizar un sistema crítico, grande o poco documentado sin asumir el riesgo de una "
                "reescritura total. Cómo se aplica: 1) poner la fachada de enrutamiento delante del sistema heredado; "
                "2) elegir una funcionalidad acotada y de bajo riesgo; 3) implementarla en el sistema nuevo, con una "
                "capa anticorrupción si los modelos de datos difieren; 4) redirigir su tráfico de forma gradual y medir; "
                "5) repetir hasta retirar el sistema viejo. Conviene frente al big bang cuando el negocio no tolera una "
                "parada larga y se quiere entregar valor temprano con reversa por funcionalidad. Compromisos: dos "
                "sistemas conviven por mucho tiempo, hay que sincronizar o compartir datos con consistencia, el "
                "enrutamiento agrega complejidad y existe el riesgo de que la migración nunca termine. No conviene en "
                "sistemas pequeños, donde reescribir es más barato, ni cuando no se puede interceptar el tráfico.",
    "examples": "Un sistema académico monolítico: primero se extrae la consulta de notas a un servicio nuevo; el API "
                "gateway envía /notas al servicio nuevo y el resto al monolito; si el servicio nuevo falla, la ruta "
                "vuelve al monolito (reversa). Después se migran inscripciones y pagos, y al final se apaga el monolito.",
}

T3 = [
    {"name": "Durable local persistence with an outbox (store-and-forward)",
     "purpose": "Never lose a survey entry while the tablet is offline for up to three days.",
     "rationale": "Every entry is written to an encrypted local database on the tablet before the app reports it as "
                  "saved, and is queued in an outbox. Closing the app or losing power no longer loses data, which "
                  "directly meets 'no survey entry may be lost' during up to three days without connectivity.",
     "risks": ["Device storage can fill up after many days offline", "A lost or stolen tablet exposes local data if it is not encrypted"],
     "tradeoffs": ["More storage and encryption work on the device", "Slightly slower save operation"],
     "categories": ["Availability", "Fault prevention", "Store-and-forward"],
     "traces_to_asr": "No survey entry may be lost; up to three days without connectivity",
     "expected_effect": "Zero lost entries between recording and upload.",
     "success_probability": 0.9, "rank": 1},
    {"name": "Idempotent, resumable synchronization with retries and acknowledgements",
     "purpose": "Deliver all queued entries to the central server within 1 hour of regaining connectivity.",
     "rationale": "A sync worker starts as soon as connectivity returns and uploads the outbox in small batches, each "
                  "entry with a unique id. The server acknowledges each batch and ignores duplicates, so retries with "
                  "backoff are safe after a dropped connection. Small batches and resumable uploads keep three days of "
                  "data well inside the 1 hour limit even on a weak rural link.",
     "risks": ["Very slow links may still exceed 1 hour for large attachments"],
     "tradeoffs": ["A more complex sync protocol on client and server", "Server must store idempotency keys"],
     "categories": ["Availability", "Fault recovery", "Retry"],
     "traces_to_asr": "All data must reach the central server within 1 hour of regaining connectivity",
     "expected_effect": "Every entry acknowledged by the server within 1 hour, without duplicates.",
     "success_probability": 0.85, "rank": 2},
    {"name": "Per-record versioning with conflict detection and explicit resolution",
     "purpose": "Detect concurrent offline edits of the same farm record instead of overwriting one of them.",
     "rationale": "Each record carries a version number (or version vector). An upload based on a stale version is "
                  "rejected as a conflict instead of applied, which removes the current last-write-wins behavior. "
                  "Non-overlapping field changes are merged automatically; overlapping ones are shown to an officer to "
                  "resolve.",
     "risks": ["Officers may resolve conflicts incorrectly", "Merge rules can become complex"],
     "tradeoffs": ["A conflict-resolution screen and rules to build and test", "Extra metadata per record"],
     "categories": ["Integrity", "Optimistic replication", "Conflict detection"],
     "traces_to_asr": "Conflicting edits must be detected and resolved instead of overwritten",
     "expected_effect": "No silent overwrite; every conflict is detected and resolved.",
     "success_probability": 0.75, "rank": 3},
]

T4 = {
    "theory_tool": {
        "positiveAspects": "Splitting the store by business capability (Orders and Inventory), with one team owning "
                           "each service, is a sound decomposition and matches the team structure. Keeping PostgreSQL "
                           "avoids adding new technology.",
        "negativeAspects": "Sharing one schema and joining each other's tables makes it an integration database: the "
                           "services remain coupled through the data, so a schema change in one service breaks the "
                           "other. The result is a distributed monolith, with the old coupling plus network calls. Data "
                           "ownership and invariants (who owns stock and reservations) become unclear, and both "
                           "services contend for locks on the same tables. Independent deployment only holds when each "
                           "service owns its data.",
        "suggestions": "Give each service its own schema (database per service) and expose data through APIs or "
                       "domain events (for example OrderPlaced and StockReserved); replace cross-service joins with "
                       "replicated read models. With teams this small, a modular monolith with enforced module "
                       "boundaries is a simpler alternative that also allows independent work."},
    "viability_tool": {
        "positiveAspects": "Two teams of three developers can each own one service, and no new database technology is "
                           "needed, so the initial cost and learning curve are low.",
        "negativeAspects": "The teams must now operate two services and two pipelines, but every schema migration still "
                           "needs both teams, so the operational cost rises without the expected benefit. Lock "
                           "contention and incidents on shared tables are hard to attribute to one team.",
        "suggestions": "Migrate incrementally: 1) map which tables each service owns; 2) replace cross-service joins "
                       "with API calls or events, using database views as a temporary contract; 3) move tables to "
                       "separate schemas with expand-and-contract migrations; 4) pilot with one table, such as stock "
                       "levels, and measure. Keep the monolith deployable and use feature flags so each step can be "
                       "rolled back."},
    "needs_tool": {
        "positiveAspects": "The real need is explicit: each team must release weekly without coordinating with the "
                           "other, and splitting by capability points in that direction.",
        "negativeAspects": "With a shared schema the need is NOT met: a schema change by Orders forces Inventory to "
                           "coordinate and redeploy, so independent weekly releases fail. The proposal also does not "
                           "define a measurable target for 'independent'.",
        "suggestions": "Restate the need as measurable scenarios: each team deploys to production at least weekly with "
                       "no cross-team sign-off; a schema change in one service requires zero changes in the other; "
                       "track lead time and change failure rate. The proposal meets them only if each service owns its "
                       "data and integrates through APIs or events; until then, a modular monolith with one module per "
                       "team meets the release goal at lower cost."},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    casos = {c["id"]: c for c in (json.loads(l) for l in io.open(DEV, encoding="utf-8") if l.strip())}
    out = {"_meta": {"casos_ejemplo": CASOS_EJEMPLO, "fuente": "respuesta_referencia del dev (redactada por Claude)",
                     "uso": "solo prompts de evaluacion; nunca entrenamiento", "generado_con": "arnes/fewshot_s14.py"}}
    ll = prompts.construir_llamadas(casos["D-T1-10"], "descrito")
    out["T1"] = [[ll[0]["mensajes"][-1]["content"], json.dumps(T1, ensure_ascii=False, indent=2)]]
    ll = prompts.construir_llamadas(casos["D-T3-09"], "descrito")
    out["T3"] = [[ll[0]["mensajes"][-1]["content"], json.dumps(T3, ensure_ascii=False, indent=2)]]
    for l in prompts.construir_llamadas(casos["D-T4-01"], "descrito"):
        out[f"T4:{l['etiqueta']}"] = [[l["mensajes"][-1]["content"], json.dumps(T4[l["etiqueta"]], ensure_ascii=False, indent=2)]]
    json.dump(out, io.open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(a.salida, [k for k in out if k != "_meta"])


if __name__ == "__main__":
    main()
