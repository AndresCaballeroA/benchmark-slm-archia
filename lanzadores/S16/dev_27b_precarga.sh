#!/bin/bash
# Paso 1 del cierre S16 (22 nov), segundo intento: el calentamiento del runner (tope de 180 s por llamada en backends.py)
# no alcanzó a cargar el 27B (hoy la carga desde el disco tarda de 3 a 5 min; el 6 nov tardaba de 29 a 78 s).
# Arranque en frío igual que correr_dev.sh, pero precarga el modelo con curl (sin ese tope) y registra el tiempo de carga;
# después corre correr_s14.py sin reiniciar el servidor. El calentamiento que reporta el runner queda con el modelo ya cargado.
set -u
unset OPENAI_API_KEY
M=qwen3.8:27b-q4_K_M
R=$HOME/paquete_S10/benchmark-slm/resultados
B=$R/S16_final/barrido
OUT=$B/qwen3.8-27b-q4_K_M@pila_s16/dev-r1
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
mkdir -p $OUT
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 | tee $OUT/estado_servidor.txt
t0=$(date +%s.%N)
curl -s --max-time 1500 http://127.0.0.1:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"\",\"keep_alive\":\"60m\"}" > /dev/null
t1=$(date +%s.%N)
CARGA=$(python3 -c "print(round($t1 - $t0, 1))")
{ echo "precarga del modelo en frío (curl /api/generate, keep_alive 60m): ${CARGA} s"; echo "--- ollama ps tras la precarga"; $O ps;
  nvidia-smi --query-gpu=memory.used,memory.total --format=csv; } | tee -a $OUT/estado_servidor.txt
if ! $O ps | grep "^$M " | grep -q "100% GPU"; then echo "AVISO: el 27B no quedó cargado al 100% en la GPU"; exit 2; fi
cd $HOME/paquete_S10/benchmark-slm/arnes
$HOME/venv_slm/bin/python -u correr_s14.py --config $B/cfg_pila_s16_qwen3.8-27b-q4_K_M.json --casos $R/S14_mejora/dev/dev.jsonl --salida-dir $OUT
{ echo "--- ollama ps al terminar"; $O ps; nvidia-smi --query-gpu=memory.used --format=csv; } >> $OUT/estado_servidor.txt
echo "FIN dev_27b_precarga $(date -u)"
