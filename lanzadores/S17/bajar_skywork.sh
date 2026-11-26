#!/bin/bash
echo "inicio $(date -u +%FT%TZ)"; df -h /home/jovyan | tail -1
HF_HOME=~/hf ~/rag312/bin/hf download Skywork/Skywork-Reward-V2-Qwen3-1.7B --revision e51ea3e08fb81326c3b812a7ff0cb9cee83e59cc
echo "fin $(date -u +%FT%TZ) rc=$?"; df -h /home/jovyan | tail -1
