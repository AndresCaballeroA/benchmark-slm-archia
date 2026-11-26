#!/bin/bash
# Ronda 4 del dev: L4 y L2b (cada una desde arranque en frío)
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
for C in L4 L2b; do
  $HOME/logs/S14_mejora/correr_dev.sh $R/palancas/$C.json $R/dev/dev.jsonl $R/palancas/$C/dev-r1
done
echo "FIN ronda4 $(date -u)"
