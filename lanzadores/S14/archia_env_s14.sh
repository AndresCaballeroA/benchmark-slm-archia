# Entorno de la copia aislada ~/archia_s14 (nunca producción). Cero API de pago: clave ficticia y proxy sin clave.
export ROS_LG_LLM_PROVIDER=openai
export OPENAI_BASE_URL=http://127.0.0.1:18084/v1
export OPENAI_API_KEY=sin-clave
export ROS_LG_LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
export OPENAI_EMBED_MODEL=text-embedding-3-small
export CHROMA_DIR=$HOME/archia_s14/back/chroma_db
export KROKI_BASE=http://127.0.0.1:9
export PLANTUML_SERVER_URL=http://127.0.0.1:9
export LOG_LEVEL=INFO
export S14_RAG_URL=http://127.0.0.1:18090
export S14_RAG_K=4
export S14_RAG_TAU=0.05
export S14_PROMPTS=$HOME/archia_s14/back/s14_prompts.json
unset OLLAMA_MODEL AZURE_OPENAI_API_KEY AZURE_OPENAI_ENDPOINT
