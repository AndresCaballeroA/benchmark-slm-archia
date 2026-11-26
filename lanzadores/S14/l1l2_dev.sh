#!/bin/bash
set -e
cd /home/jovyan/paquete_S10/benchmark-slm/arnes
HF_HOME=$HOME/hf $HOME/rag312/bin/python rag_s14.py contextos --casos ../resultados/S14_mejora/dev/dev.jsonl --config ../resultados/S14_mejora/recuperacion/config_l1.json --salida ../resultados/S14_mejora/dev/contextos_L1.json
$HOME/logs/S14_mejora/correr_dev.sh /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/palancas/L1.json /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/dev/dev.jsonl /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/palancas/L1/dev-r1
$HOME/logs/S14_mejora/correr_dev.sh /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/palancas/L1L2.json /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/dev/dev.jsonl /home/jovyan/paquete_S10/benchmark-slm/resultados/S14_mejora/palancas/L1L2/dev-r1
date
