#!/bin/bash
# Cola de GPU: después del test de la pila_v2, el nivel sistema con la pila_v2 (L7 portado a ArchIA).
until grep -q "FIN cola_v2" $HOME/logs/S14_mejora/cola_test_v2.log; do sleep 10; done
$HOME/logs/S14_mejora/sistema_s14_bon.sh pila_v2 0 T1,T3,T4 4
echo "FIN cola_sistema_v2 $(date -u)"
