#!/bin/bash
# Test final del S16: una configuración (dev congelado) sobre los 21 casos del test, 3 repeticiones desde arranque en frío.
# Uso: test_s16.sh <cfg_dev.json> <etiqueta> [modelo_a_bajar]
set -e
CF=$1; ETQ=$2; M=${3:-}
R=$HOME/paquete_S10/benchmark-slm/resultados
T=$HOME/paquete_S10/benchmark-slm/conjunto_evaluacion/casos_sin_T5.jsonl
D=$R/S16_final/test_final
unset OPENAI_API_KEY
echo "test congelado: $(sha256sum $T | cut -c1-16) (esperado $(head -1 $R/S14_mejora/test_congelado.sha256 | cut -c1-16))"
if [ -n "$M" ] && ! env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama list | grep -q "^$M "; then
  $HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null; env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama pull $M 2>&1 | tail -1
fi
$HOME/venv_slm/bin/python -c "
import json
c=json.load(open('$CF')); c['contextos']='$R/S14_mejora/test_final/contextos_L1_test.json'; c['nombre']='$ETQ'
c['nota_test']='misma configuración que en el dev; solo cambia la ruta de los contextos (L1 sobre las preguntas del test)'
json.dump(c,open('$D/cfg_$ETQ.json','w'),ensure_ascii=False,indent=1)"
for r in 1 2 3; do
  if [ -n "${PRECARGA:-}" ]; then  # 27B: precarga sin el tope de 180 s del calentamiento (22 nov)
    CTX=8192 $HOME/logs/S16_final/correr_precarga.sh $D/cfg_$ETQ.json $T $D/$ETQ-r$r "$M"
  else
    CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $D/cfg_$ETQ.json $T $D/$ETQ-r$r
  fi
done
echo "FIN test $ETQ $(date -u)"
