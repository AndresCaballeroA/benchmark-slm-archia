#!/bin/bash
# S17 E2: nivel sistema de Granite recomendada con el arreglo E1 (S17_FUSIONAR_ASISTENTE=1) en la copia aislada ~/archia_s14.
# (nunca producción). Igual que ~/logs/S14_mejora/sistema_s14.sh (pila_v1 sin L7 ni L8), con:
#   ROS_LG_LLM_MODEL=granite4.2:8b-q4_K_M y S16_EXTRA_BODY={"reasoning_effort":"none"} (sin razonamiento, como en el dev);
#   el tope de 2048 tokens va como max_tokens por extra_body (parche del S14 en llm_factory.py).
# Palancas en el grafo: L1 y L2 (servicio_rag_s14.py por S14_RAG_URL, instrucción de contexto en local_RAG), L3 en T4
# (S14_PROMPTS) y L10 (posproceso de tácticas propio de ArchIA). L2c y L9 son instrucciones del arnés: el grafo no separa
# T1 de T2 en local_RAG y pide la salida estructurada en modo guiado (with_structured_output, json_schema), así que no se montan.
# Uso: sistema_s17.sh <repeticion>   (variante granite_rec_fusion_r<rep>)
REP=${1:-1}; V=granite_rec_fusion_r$REP
S=$HOME/paquete_S10/benchmark-slm/resultados/S17_estudios/e_sistema
A=$HOME/paquete_S10/benchmark-slm/arnes
M=granite4.2:8b-q4_K_M
mkdir -p $S
unset OPENAI_API_KEY
# S17 incidencia (25 nov): el proxy carga ~/.clave_openai por omisión; se le da una ruta inexistente para que no la lea.
export OPENAI_KEY_FILE=/nonexistent/sin_clave
$HOME/logs/S14_mejora/reiniciar_ollama.sh 2 8192 | tee $S/estado_servidor_$V.txt
# el grafo usa create_react_agent (llamada a herramientas): el modelo debe declararlas
CAP=$(curl -s 127.0.0.1:11434/api/show -d "{\"model\":\"$M\"}" | $HOME/venv_slm/bin/python -c "import json,sys; print(' '.join(json.load(sys.stdin).get('capabilities',[])))")
echo "capacidades de $M: $CAP" | tee -a $S/estado_servidor_$V.txt
case " $CAP " in *" tools "*) ;; *) echo "AVISO: $M no declara tools"; exit 3;; esac
curl -s 127.0.0.1:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"ok\",\"stream\":false,\"options\":{\"num_predict\":1}}" > /dev/null
cd $A
HF_HOME=$HOME/hf HF_HUB_OFFLINE=1 setsid nohup $HOME/rag312/bin/python -u servicio_rag_s14.py --config-l1 ../resultados/S14_mejora/recuperacion/config_l1.json --puerto 18090 --log $S/servicio_rag_$V.jsonl > $HOME/logs/S17/servicio_rag.log 2>&1 < /dev/null &
timeout 300 bash -c "until curl -s -m 3 http://127.0.0.1:18090/salud > /dev/null; do sleep 3; done" || { echo "servicio_rag no arrancó"; exit 1; }
setsid nohup $HOME/venv_slm/bin/python -u proxy_archia.py --puerto 18084 --embeddings-local nomic-embed-text --log $S/proxy_$V.jsonl > $HOME/logs/S17/proxy_s17.log 2>&1 < /dev/null &
sleep 3
curl -s 127.0.0.1:11434/api/ps > $S/ollama_ps_antes_$V.json
( cd $HOME/archia_s14/back && source $HOME/logs/S14_mejora/archia_env_s14.sh && export ROS_LG_LLM_MODEL=$M S14_POST_RANGOS=0 \
  S16_EXTRA_BODY='{"reasoning_effort": "none"}' S17_FUSIONAR_ASISTENTE=1 && unset S14_BON_N S14_BON_TAREAS && \
  setsid nohup $HOME/venv_archia/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 18014 > $HOME/logs/S17/archia_uvicorn_s17.log 2>&1 < /dev/null & )
timeout 300 bash -c "until curl -s -m 3 http://127.0.0.1:18014/health > /dev/null; do sleep 2; done" || { echo "ArchIA no arrancó"; exit 1; }
echo "inicio $(date -u +%FT%TZ)"
$HOME/venv_slm/bin/python -u sistema_archia.py --modelo $M --url http://127.0.0.1:18014 --variante $V --tareas T1,T2,T3,T4 \
  --proxy-log $S/proxy_$V.jsonl --salida $S --rep $REP --timeout 900
curl -s 127.0.0.1:11434/api/ps > $S/ollama_ps_despues_$V.json
nvidia-smi --query-gpu=memory.used --format=csv >> $S/estado_servidor_$V.txt
for pid in $(ps -eo pid,args | grep -E "[u]vicorn src.main:app --host 127.0.0.1 --port 18014|[s]ervicio_rag_s14.py|[p]roxy_archia.py --puerto 18084" | awk '{print $1}'); do kill $pid; done
echo "FIN sistema $V $(date -u)"
