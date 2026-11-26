#!/bin/bash
# Cola de GPU: después de la cola de pila_v1 (test y sistema), la configuración final (pila_v2) en el test.
until grep -q "FIN cola" $HOME/logs/S14_mejora/cola_test_sistema.log; do sleep 10; done
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
HF_HUB_OFFLINE=1 $HOME/logs/S14_mejora/test_final.sh $R/test_final/config_pila_v2_test.json
echo "FIN cola_v2 $(date -u)"
