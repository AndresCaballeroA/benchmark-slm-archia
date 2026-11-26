#!/bin/bash
# Nivel sistema S14: grafo completo de ArchIA (copia ~/archia_s14) con la pila final, 21 consultas (T1 a T4).
# Uso: sistema_s14_bon.sh <variante> [S14_POST_RANGOS] [tareas BoN] [N]  (L7 en ArchIA: selector en el servicio local)
V=${1:-pila_v2}; PR=${2:-0}; BON=${3:-T1,T3,T4}; BN=${4:-4}
S=$HOME/paquete_S10/benchmark-slm/resultados/S14_mejora/sistema
A=$HOME/paquete_S10/benchmark-slm/arnes
M=qwen2.5:7b-instruct-q4_K_M
mkdir -p $S
unset OPENAI_API_KEY
$HOME/logs/S14_mejora/reiniciar_ollama.sh 2 8192 | tee $S/estado_servidor_$V.txt
curl -s 127.0.0.1:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"ok\",\"stream\":false,\"options\":{\"num_predict\":1}}" > /dev/null
cd $A
HF_HOME=$HOME/hf HF_HUB_OFFLINE=1 setsid nohup $HOME/rag312/bin/python -u servicio_rag_s14.py --config-l1 ../resultados/S14_mejora/recuperacion/config_l1.json --puerto 18090 --selector Skywork/Skywork-Reward-V2-Qwen3-1.7B --log $S/servicio_rag_$V.jsonl > $HOME/logs/S14_mejora/servicio_rag.log 2>&1 < /dev/null &
timeout 300 bash -c "until curl -s -m 3 http://127.0.0.1:18090/salud > /dev/null; do sleep 3; done" || { echo "servicio_rag no arrancó"; exit 1; }
setsid nohup $HOME/venv_slm/bin/python -u proxy_archia.py --puerto 18084 --embeddings-local nomic-embed-text --log $S/proxy_$V.jsonl > $HOME/logs/S14_mejora/proxy_s14.log 2>&1 < /dev/null &
sleep 3
curl -s 127.0.0.1:11434/api/ps > $S/ollama_ps_antes_$V.json
( cd $HOME/archia_s14/back && source $HOME/logs/S14_mejora/archia_env_s14.sh && export S14_POST_RANGOS=$PR S14_BON_TAREAS=$BON S14_BON_N=$BN && \
  setsid nohup $HOME/venv_archia/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 18014 > $HOME/logs/S14_mejora/archia_uvicorn_s14.log 2>&1 < /dev/null & )
timeout 300 bash -c "until curl -s -m 3 http://127.0.0.1:18014/health > /dev/null; do sleep 2; done" || { echo "ArchIA no arrancó"; exit 1; }
echo "inicio $(date -u +%FT%TZ)"
$HOME/venv_slm/bin/python -u sistema_archia.py --modelo $M --url http://127.0.0.1:18014 --variante $V --tareas T1,T2,T3,T4 \
  --proxy-log $S/proxy_$V.jsonl --salida $S --rep 1 --timeout 900
curl -s 127.0.0.1:11434/api/ps > $S/ollama_ps_despues_$V.json
nvidia-smi --query-gpu=memory.used --format=csv >> $S/estado_servidor_$V.txt
for pid in $(ps -eo pid,args | grep -E "[u]vicorn src.main:app --host 127.0.0.1 --port 18014|[s]ervicio_rag_s14.py|[p]roxy_archia.py --puerto 18084" | awk '{print $1}'); do kill $pid; done
echo "FIN sistema $V $(date -u)"
