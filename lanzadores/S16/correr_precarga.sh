#!/bin/bash
# Igual que ~/logs/S14_mejora/correr_dev.sh (arranque en frío, estado registrado), pero precarga el modelo con curl antes
# del runner, sin el tope de 180 s por llamada del calentamiento. Se usa con el 27B, cuya carga desde el disco tarda de
# 3 a 5 min en esta máquina (22 nov). El tiempo de carga queda en estado_servidor.txt.
# Uso: correr_precarga.sh <config.json> <casos.jsonl> <salida_dir> <modelo>
set -e
CFG=$1; CASOS=$2; OUT=$3; M=$4
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
mkdir -p $OUT
unset OPENAI_API_KEY
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 ${CTX:-8192} | tee $OUT/estado_servidor.txt
t0=$(date +%s.%N)
curl -s --max-time 1500 http://127.0.0.1:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"\",\"keep_alive\":\"60m\"}" > /dev/null
t1=$(date +%s.%N)
{ echo "precarga del modelo en frío (curl /api/generate, keep_alive 60m): $(python3 -c "print(round($t1 - $t0, 1))") s"
  echo "--- ollama ps tras la precarga"; $O ps; nvidia-smi --query-gpu=memory.used,memory.total --format=csv; } | tee -a $OUT/estado_servidor.txt
$O ps | grep "^$M " | grep -q "100% GPU" || { echo "AVISO: $M no quedó al 100% en la GPU"; exit 2; }
cd $HOME/paquete_S10/benchmark-slm/arnes
$HOME/venv_slm/bin/python -u correr_s14.py --config $CFG --casos $CASOS --salida-dir $OUT
{ echo "--- ollama ps al terminar"; $O ps; nvidia-smi --query-gpu=memory.used --format=csv; } >> $OUT/estado_servidor.txt
