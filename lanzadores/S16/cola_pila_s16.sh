#!/bin/bash
# Pila del S16 (L1 + L2 en T1 y T2 + L2c en T1 + L3 en T4 + L9 + L10) en el dev para qwen3.5:4b y qwen3.8:27b,
# después de Granite con L10. Registro de validaciones activado.
until grep -q "^OK 100 filas\|Traceback" $HOME/logs/S16_final/granite_L10.log; do sleep 15; done
R=$HOME/paquete_S10/benchmark-slm/resultados
B=$R/S16_final/barrido
A=$HOME/paquete_S10/benchmark-slm/arnes
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
unset OPENAI_API_KEY
correr() {  # correr <modelo> <dir> 
  local f=$B/cfg_pila_s16_$(echo $1 | tr ':/' '--').json
  $HOME/venv_slm/bin/python -c "
import json
c=json.load(open('$B/cfg_granite_sin_L2c_L9_L10.json')); c.update(nombre='$1@pila_s16', modelo='$1')
json.dump(c,open('$f','w'),ensure_ascii=False)"
  CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $f $R/S14_mejora/dev/dev.jsonl "$B/$2/dev-r1"
}
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null
$O pull qwen3.5:4b-q4_K_M 2>&1 | tail -1
correr qwen3.5:4b-q4_K_M "qwen3.5-4b-q4_K_M@pila_s16"
for M in qwen3.5:4b-q4_K_M granite4.2:8b-q4_K_M; do
  $HOME/venv_slm/bin/python $A/registrar_borrado.py $M "espacio para el 27B; se vuelve a bajar para el test final"; $O rm $M
done
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null
$O pull qwen3.8:27b-q4_K_M 2>&1 | tail -1
correr qwen3.8:27b-q4_K_M "qwen3.8-27b-q4_K_M@pila_s16"
echo "FIN cola_pila_s16 $(date -u)"
