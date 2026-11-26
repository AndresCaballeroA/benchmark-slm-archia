#!/bin/bash
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
HF_HUB_OFFLINE=1 $HOME/logs/S14_mejora/correr_dev_rag.sh $R/palancas/L7.json $R/dev/dev.jsonl $R/palancas/L7/dev-r1
echo "FIN L7 $(date -u)"
