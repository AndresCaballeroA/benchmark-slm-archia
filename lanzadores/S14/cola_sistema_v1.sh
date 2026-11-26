#!/bin/bash
# Cola de GPU: después del sistema de la pila_v2, repetir el sistema de la pila_v1 (sin L7) con el tope de tokens corregido.
until grep -q "FIN cola_sistema_v2" $HOME/logs/S14_mejora/cola_sistema_v2.log; do sleep 10; done
$HOME/logs/S14_mejora/sistema_s14.sh pila_v1 0
echo "FIN cola_sistema_v1 $(date -u)"
