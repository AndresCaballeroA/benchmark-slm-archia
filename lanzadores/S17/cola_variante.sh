#!/bin/bash
C=$HOME/paquete_S10/benchmark-slm/resultados/S17_estudios/c2_palancas_t1/cfg_L11_L12_L15.json
$HOME/logs/S17/variante_t1_correr.sh $C holdout; echo "holdout rc=$? $(date -u +%FT%TZ)"
$HOME/logs/S17/variante_t1_correr.sh $C test; echo "test rc=$? $(date -u +%FT%TZ)"
echo "FIN cola_variante $(date -u +%FT%TZ)"
