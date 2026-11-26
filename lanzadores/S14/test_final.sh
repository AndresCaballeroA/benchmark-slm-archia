#!/bin/bash
# Test final del S14 (21 casos de casos_sin_T5.jsonl): contextos con la pila congelada y 3 repeticiones desde frío.
# Uso: test_final.sh <config_final.json>   (el JSON trae "lanzador": correr_dev.sh o correr_dev_rag.sh)
set -e
CF=$1
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
T=$HOME/paquete_S10/benchmark-slm/conjunto_evaluacion/casos_sin_T5.jsonl
A=$HOME/paquete_S10/benchmark-slm/arnes
unset OPENAI_API_KEY
echo "test congelado: $(sha256sum $T | cut -c1-16) (esperado $(head -1 $R/test_congelado.sha256 | cut -c1-16))"
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192
cd $A
NEED_REF=$(~/venv_slm/bin/python -c "import json;print(1 if json.load(open('$CF')).get('rag_ref_tareas') else 0)")
[ -f $R/test_final/contextos_L1_test.json ] || HF_HOME=$HOME/hf HF_HUB_OFFLINE=1 $HOME/rag312/bin/python rag_s14.py contextos --casos $T --config $R/recuperacion/config_l1.json --salida $R/test_final/contextos_L1_test.json
if [ "$NEED_REF" = "1" ]; then
  [ -f $R/test_final/contextos_ref_test.json ] || HF_HOME=$HOME/hf HF_HUB_OFFLINE=1 $HOME/rag312/bin/python contextos_ref_s14.py --casos $T --config-l1 $R/recuperacion/config_l1.json --salida $R/test_final/contextos_ref_test.json --k 3
fi
L=$(~/venv_slm/bin/python -c "import json;print(json.load(open('$CF')).get('lanzador','correr_dev.sh'))")
N=$(~/venv_slm/bin/python -c "import json;print(json.load(open('$CF'))['nombre'])")
for r in 1 2 3; do
  $HOME/logs/S14_mejora/$L $CF $T $R/test_final/$N-r$r
done
echo "FIN test_final $(date -u)"
