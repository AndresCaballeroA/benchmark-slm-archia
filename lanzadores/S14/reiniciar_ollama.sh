#!/bin/bash
# Arranque en frío de Ollama (S14). Uso: reiniciar_ollama.sh [MAX_LOADED] [CTX]
ML=${1:-1}; CTX=${2:-8192}
pkill -f "^$HOME/ollama/bin/ollama serve"; sleep 3
cd $HOME
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_CONTEXT_LENGTH=$CTX OLLAMA_MODELS=$HOME/ollama/models OLLAMA_MAX_LOADED_MODELS=$ML OLLAMA_NUM_PARALLEL=1 \
  setsid nohup $HOME/ollama/bin/ollama serve >> $HOME/logs/S14_mejora/ollama_serve.log 2>&1 < /dev/null &
for i in $(seq 1 30); do curl -s http://127.0.0.1:11434/api/version >/dev/null && break; sleep 1; done
echo "ollama reiniciado en frío $(date -u +%FT%TZ) MAX_LOADED=$ML CTX=$CTX"
