#!/bin/bash
# Paso 5 del cierre S16: análisis de la hoja ciega del test (3 evaluadores, mediana por eje), kappa, IC95 y umbrales S6.
cd $HOME/paquete_S10/benchmark-slm/arnes
R=../resultados; F=$R/S16_final/test_final; E=$R/S14_mejora/test_final; O=$HOME/paquete_S10/S14_optima
$HOME/venv_slm/bin/python final_s14.py --dir $F/calif --base optima_r1 --final granite_rec --ref gpt-5-mini \
  --extra final_s14 --extra q35_4b_alt --extra q38_27b_techo \
  --runs granite_rec=$F/granite_rec-r1,$F/granite_rec-r2,$F/granite_rec-r3 \
  --runs q35_4b_alt=$F/q35_4b_alt-r1,$F/q35_4b_alt-r2,$F/q35_4b_alt-r3 \
  --runs q38_27b_techo=$F/q38_27b_techo-r1,$F/q38_27b_techo-r2,$F/q38_27b_techo-r3 \
  --runs final_s14=$E/pila_v2-r1,$E/pila_v2-r2,$E/pila_v2-r3 \
  --runs optima_r1=$O/corrida5-optima-r1,$O/corrida5-optima-r2,$O/corrida5-optima-r3 \
  --salida $F/analisis_test_s16.json
