#!/bin/bash
# S17 B3: robustez a la redacción. Paráfrasis (42) con la base local, la final del S14 (pila_v2) y Granite recomendada.
# La base se corre además sobre las 21 originales (sus T2 del test usaban fragmentos guardados de text-embedding-3-small,
# que no se pueden reproducir para las paráfrasis sin API): originales y paráfrasis con la misma recuperación local.
# Granite y pila_v2: las originales son sus salidas r1 del test (misma tubería L1, contextos deterministas).
set -e
R=$HOME/paquete_S10/benchmark-slm/resultados; S=$R/S17_estudios; B=$S/b3_parafrasis; A=$HOME/paquete_S10/benchmark-slm/arnes
export RAG_TRADUCCIONES=$S/traducciones_s17.json HF_HOME=$HOME/hf
unset OPENAI_API_KEY
cd $A
echo "inicio $(date -u +%FT%TZ)"
echo "test: $(sha256sum ../conjunto_evaluacion/casos_sin_T5.jsonl | cut -c1-16) (esperado $(head -1 $R/S14_mejora/test_congelado.sha256 | cut -c1-16))"
cat ../conjunto_evaluacion/casos_sin_T5.jsonl $B/parafrasis_test.jsonl > $B/casos_orig_y_parafrasis.jsonl
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192
$HOME/rag312/bin/python rag_s14.py traducir --casos $B/parafrasis_test.jsonl
HF_HUB_OFFLINE=1 $HOME/rag312/bin/python rag_s14.py contextos --casos $B/parafrasis_test.jsonl --config $R/S14_mejora/recuperacion/config_l1.json --salida $B/contextos_L1_parafrasis.json
$HOME/venv_slm/bin/python recuperar_base_s14.py --casos $B/casos_orig_y_parafrasis.jsonl --salida $B/contextos_base_b3.json
$HOME/venv_slm/bin/python - <<PY
import json
B="$B"; R="$R"
c=json.load(open(R+"/S14_mejora/palancas/base.json")); c["contextos"]=B+"/contextos_base_b3.json"; c["nombre"]="base_local_b3"
json.dump(c,open(B+"/cfg_base_local.json","w"),ensure_ascii=False,indent=1)
c=json.load(open(R+"/S14_mejora/test_final/config_pila_v2_test.json")); c["contextos"]=B+"/contextos_L1_parafrasis.json"; c["nombre"]="pila_v2_parafrasis"
json.dump(c,open(B+"/cfg_pila_v2_par.json","w"),ensure_ascii=False,indent=1)
c=json.load(open(R+"/S16_final/test_final/cfg_granite_rec.json")); c["contextos"]=B+"/contextos_L1_parafrasis.json"; c["nombre"]="granite_rec_parafrasis"
json.dump(c,open(B+"/cfg_granite_rec_par.json","w"),ensure_ascii=False,indent=1)
PY
CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $B/cfg_base_local.json $B/casos_orig_y_parafrasis.jsonl $B/base_local
CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $B/cfg_granite_rec_par.json $B/parafrasis_test.jsonl $B/granite_rec_par
HF_HUB_OFFLINE=1 CTX=8192 $HOME/logs/S14_mejora/correr_dev_rag.sh $B/cfg_pila_v2_par.json $B/parafrasis_test.jsonl $B/pila_v2_par
echo "FIN cola_b3 $(date -u +%FT%TZ)"
