#!/bin/bash
# Después del 27B con L2c: Granite 4.2 8B con L2c en descrito y en guiado (json_schema), en el dev, desde frío.
until grep -q "^OK 100 filas\|Traceback" $HOME/logs/S16_final/q38_27b_L2c.log; do sleep 15; done
R=$HOME/paquete_S10/benchmark-slm/resultados
B=$R/S16_final/barrido
A=$HOME/paquete_S10/benchmark-slm/arnes
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
unset OPENAI_API_KEY
$HOME/venv_slm/bin/python $A/registrar_borrado.py qwen3.8:27b-q4_K_M "espacio para Granite; se vuelve a bajar para el test final"
$O rm qwen3.8:27b-q4_K_M
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null
$O pull granite4.2:8b-q4_K_M 2>&1 | tail -1
for MODO in descrito json_schema; do
  F=$B/cfg_granite_sin_L2c_$MODO.json
  $HOME/venv_slm/bin/python -c "
import json
c=json.load(open('$B/cfg_granite4.2-8b-q4_K_M_sin.json'))
c.update(nombre='granite4.2:8b@sin+L2c+$MODO', instr_ctx_tareas={'T1':'general'}, modo_formato='$MODO')
json.dump(c,open('$F','w'),ensure_ascii=False)"
  CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $F $R/S14_mejora/dev/dev.jsonl "$B/granite4.2-8b-q4_K_M@sin+L2c+$MODO/dev-r1"
done
echo "FIN cola_granite $(date -u)"
