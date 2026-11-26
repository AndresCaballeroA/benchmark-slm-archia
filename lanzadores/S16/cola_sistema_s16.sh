#!/bin/bash
# Cola de GPU: después de cola_test_final.sh (tests de Granite y del 4B), el nivel sistema con la recomendada.
until grep -q -E "FIN cola_test_final|AVISO" $HOME/logs/S16_final/cola_test_final.log; do sleep 30; done
grep -q "FIN cola_test_final" $HOME/logs/S16_final/cola_test_final.log || { echo "AVISO: la cola de tests no terminó bien"; exit 2; }
$HOME/logs/S16_final/sistema_s16.sh granite_rec
echo "FIN cola_sistema_s16 $(date -u)"
