#!/bin/bash
set -e
export HF_HOME=$HOME/hf UV_NO_CACHE=1
UV=$HOME/venv_slm/bin/uv
date
$UV venv $HOME/rag312 --python 3.12
$UV pip install --python $HOME/rag312/bin/python --no-cache torch --index-url https://download.pytorch.org/whl/cu126
$UV pip install --python $HOME/rag312/bin/python --no-cache sentence-transformers "transformers>=4.51" "bm25s[core]" PyStemmer numpy requests jsonschema rapidfuzz datasketch
$HOME/rag312/bin/python -c "import torch,sentence_transformers,transformers,bm25s;print(torch.__version__,torch.cuda.is_available(),sentence_transformers.__version__,transformers.__version__)"
$UV pip freeze --python $HOME/rag312/bin/python > $HOME/paquete_S10/benchmark-slm/resultados/S14_mejora/recuperacion/requirements-rag312.txt
du -sh $HOME/rag312
date
