#!/bin/bash
export HF_HOME=$HOME/hf
df -h ~ | tail -1
for m in tomaarsen/Qwen3-Reranker-0.6B-seq-cls BAAI/bge-reranker-v2-m3 Qwen/Qwen3-Embedding-4B; do
  $HOME/rag312/bin/python -c "from huggingface_hub import snapshot_download as s; print(s('$m', allow_patterns=['*.json','*.safetensors','*.txt','*.model','*.py','tokenizer*','*.md']))"
  df -h ~ | tail -1
done
du -sh $HOME/hf
