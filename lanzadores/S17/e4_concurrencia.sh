#!/bin/bash
# S17 E4 (opcional): OLLAMA_NUM_PARALLEL 1, 2 y 4, cada uno desde arranque en frío, con 1, 2 y 4 consultas de T2 en vuelo.
set -e
unset OPENAI_API_KEY
B=$HOME/paquete_S10/benchmark-slm; O=$B/resultados/S17_estudios/e_sistema/e4_concurrencia
mkdir -p $O; cd $B/arnes
echo "inicio e4 $(date -u +%FT%TZ)"
for P in 1 2 4; do
  pkill -f "^$HOME/ollama/bin/ollama serve" || true; sleep 3
  (cd $HOME; OLLAMA_HOST=127.0.0.1:11434 OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_MODELS=$HOME/ollama/models OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_NUM_PARALLEL=$P \
    setsid nohup $HOME/ollama/bin/ollama serve >> $HOME/logs/S17/ollama_serve_e4.log 2>&1 < /dev/null &)
  for i in $(seq 1 30); do curl -s http://127.0.0.1:11434/api/version >/dev/null && break; sleep 1; done
  echo "ollama en frío NUM_PARALLEL=$P $(date -u +%FT%TZ)"
  $HOME/venv_slm/bin/python -u e4_concurrencia_s17.py --paralelo $P --salida $O
done
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192
echo "FIN e4 $(date -u +%FT%TZ)"
