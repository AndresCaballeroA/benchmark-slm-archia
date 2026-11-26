#!/bin/bash
# S17 C2 ronda 2 (prerregistrada): UNA combinación de las palancas con diferencia puntual > 0 en la ronda 1 (L11, L12, L15),
# en el dev ampliado de T1, arranque en frío. Espera a que termine E4 (una corrida por GPU).
set -e
B=$HOME/paquete_S10/benchmark-slm; R=$B/resultados; S=$R/S17_estudios; C=$S/c2_palancas_t1; D=$C/dev_T1_ampliado.jsonl
export RAG_TRADUCCIONES=$S/traducciones_s17.json HF_HOME=$HOME/hf
unset OPENAI_API_KEY
until grep -q "FIN e4" $HOME/logs/S17/e4_concurrencia.log; do sleep 30; done
cd $B; head -1 $C/dev_T1_ampliado.sha256 | sha256sum -c - || { echo "SELLO DEL DEV AMPLIADO NO COINCIDE"; exit 1; }
cd $B/arnes
echo "inicio c2 ronda 2 $(date -u +%FT%TZ)"
$HOME/venv_slm/bin/python - <<PY
import json
C="$C"
c=json.load(open(C+"/cfg_ref.json"))
c.update(prompt_t1="rubrica", largo_t1=[250,400], contextos_t1=C+"/contextos_L12_devT1.json", sin_contexto_t1="omitir", nombre="L11_L12_L15")
json.dump(c,open(C+"/cfg_L11_L12_L15.json","w"),ensure_ascii=False,indent=1)
PY
CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $C/cfg_L11_L12_L15.json $D $C/L11_L12_L15 2>&1 | grep -E "^OK|Error|error" | tail -2
echo "FIN c2 ronda 2 $(date -u +%FT%TZ)"
