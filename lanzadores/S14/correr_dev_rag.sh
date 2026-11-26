#!/bin/bash
# Igual que correr_dev.sh pero con el venv rag312 (L6 recupera en vivo). Uso: correr_dev_rag.sh <config.json> <casos.jsonl> <salida_dir>  (arranque en frío, estado registrado)
set -e
CFG=$1; CASOS=$2; OUT=$3
mkdir -p $OUT
unset OPENAI_API_KEY
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 | tee $OUT/estado_servidor.txt
cd $HOME/paquete_S10/benchmark-slm/arnes
HF_HOME=$HOME/hf $HOME/rag312/bin/python -u correr_s14.py --config $CFG --casos $CASOS --salida-dir $OUT
{ echo "--- ollama ps al terminar"; OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama ps; nvidia-smi --query-gpu=memory.used --format=csv; } >> $OUT/estado_servidor.txt
