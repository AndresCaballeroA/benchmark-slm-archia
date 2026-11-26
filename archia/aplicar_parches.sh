#!/usr/bin/env bash
# Aplica, en orden, los cuatro parches del proyecto a una COPIA AISLADA de ArchIA (nunca a la instancia en producción).
# Uso: bash aplicar_parches.sh <raíz de la copia de ArchIA, la carpeta que contiene back/>
set -euo pipefail
R="$(cd "$1" && pwd)"
P="$(cd "$(dirname "$0")" && pwd)"
cd "$R"

# 1. S12 (configuración óptima): diff normal de tres archivos; se corta por las líneas "diff -r" y se aplica a cada uno
awk -v dir="$(mktemp -d)" '
  /^diff -r/ { n = $NF; sub(/.*\/back\//, "back/", n); f = dir "/" (++i) ".diff"; print n > (dir "/lista"); print f >> (dir "/lista"); next }
  { print > f }
  END { print dir }' "$P/parches_archia_optima.diff" > /tmp/_dir_parches
D="$(tail -n1 /tmp/_dir_parches)"
while read -r destino && read -r trozo; do
  patch --forward "$destino" < "$trozo"
done < "$D/lista"

# 2. S14: diff unificado con prefijo archia_s14/
patch --forward -p1 < "$P/parches_archia_s14.diff"

# 3. S16: diff normal de llm_factory.py (max_tokens y parámetros extra por S16_EXTRA_BODY)
patch --forward back/src/services/llm_factory.py < "$P/parche_archia_s16.diff"

# 4. S17: fusión de mensajes consecutivos del asistente en el evaluador (S17_FUSIONAR_ASISTENTE=1)
patch --forward back/src/graph.py < "$P/parche_archia_s17_fusion.diff"

echo "parches aplicados en $R"
