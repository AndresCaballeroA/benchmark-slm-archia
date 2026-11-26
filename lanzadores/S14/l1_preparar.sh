#!/bin/bash
set -e
cd $HOME/paquete_S10/benchmark-slm/arnes
export HF_HOME=$HOME/hf
$HOME/rag312/bin/python rag_s14.py sinteticas --n 100
$HOME/rag312/bin/python rag_s14.py traducir --casos ../resultados/S14_mejora/dev/dev.jsonl ../conjunto_evaluacion/casos_sin_T5.jsonl --sinteticas
date
