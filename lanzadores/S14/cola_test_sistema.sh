#!/bin/bash
# Cola de GPU: espera a L7, corre la pila_v1 en el test (3 repeticiones desde frío) y luego el nivel sistema.
until grep -q "FIN L7" $HOME/logs/S14_mejora/l7_dev.log; do sleep 10; done
R=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora
$HOME/logs/S14_mejora/test_final.sh $R/test_final/config_pila_v1_test.json
$HOME/logs/S14_mejora/sistema_s14.sh pila_v1 0
echo "FIN cola $(date -u)"
