#!/bin/bash
# L6 en el dev, después de la ronda 4 (misma GPU, en secuencia)
until grep -q "FIN ronda4" $HOME/logs/S14_mejora/ronda4_dev.log; do sleep 10; done
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
$HOME/logs/S14_mejora/correr_dev_rag.sh $R/palancas/L6.json $R/dev/dev.jsonl $R/palancas/L6/dev-r1
echo "FIN L6 $(date -u)"
