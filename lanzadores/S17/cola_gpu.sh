#!/bin/bash
# S17: cola de GPU. Espera a que termine la cola de B3; después corre, en el orden en que estén listos, las corridas del
# holdout (B4) y las de C2 (dev ampliado de T1); al final el nivel sistema (E2, 3 repeticiones). Un trabajo a la vez.
S=$HOME/paquete_S10/benchmark-slm/resultados/S17_estudios; L=$HOME/logs/S17
until grep -q "FIN cola_b3" $L/cola_b3.log || ! pgrep -f "logs/S17/cola_b3[.]sh" > /dev/null; do sleep 30; done
echo "B3 terminó $(date -u +%FT%TZ)"
hecho_h=0; hecho_c=0
while [ $hecho_h -eq 0 ] || [ $hecho_c -eq 0 ]; do
  if [ $hecho_h -eq 0 ] && [ -f $S/holdout/holdout_fresco.sha256 ]; then
    $L/b4_correr_holdout.sh > $L/b4_correr_holdout.log 2>&1; echo "holdout rc=$? $(date -u +%FT%TZ)"; hecho_h=1
  elif [ $hecho_c -eq 0 ] && [ -f $S/c2_palancas_t1/dev_T1_ampliado.sha256 ]; then
    $L/c2_correr_dev.sh > $L/c2_correr_dev.log 2>&1; echo "c2 rc=$? $(date -u +%FT%TZ)"; hecho_c=1
  else
    sleep 60
  fi
done
for r in 1 2 3; do $L/sistema_s17.sh $r > $L/sistema_s17_r$r.log 2>&1; echo "sistema r$r rc=$? $(date -u +%FT%TZ)"; done
echo "FIN cola_gpu $(date -u +%FT%TZ)"
