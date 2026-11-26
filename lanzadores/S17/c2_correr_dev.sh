#!/bin/bash
# S17 C2 (corridas): referencia (Granite recomendada) y L11, L15, L12, L14, L13 sobre el dev ampliado de T1 (30 casos).
# Todas las candidatas tocan solo T1. Arranque en frío por corrida (correr_dev.sh).
set -e
B=$HOME/paquete_S10/benchmark-slm; R=$B/resultados; S=$R/S17_estudios; C=$S/c2_palancas_t1
D=$C/dev_T1_ampliado.jsonl
export RAG_TRADUCCIONES=$S/traducciones_s17.json HF_HOME=$HOME/hf
unset OPENAI_API_KEY
cd $B
head -1 $C/dev_T1_ampliado.sha256 | sha256sum -c - || { echo "SELLO DEL DEV AMPLIADO NO COINCIDE"; exit 1; }
cd $B/arnes
echo "inicio c2 $(date -u +%FT%TZ)"
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192
$HOME/rag312/bin/python rag_s14.py traducir --casos $D | tail -1
HF_HUB_OFFLINE=1 $HOME/rag312/bin/python rag_s14.py contextos --casos $D --config $R/S14_mejora/recuperacion/config_l1.json --salida $C/contextos_L1_devT1.json 2>&1 | grep -v "Loading\|it/s" | tail -1
$HOME/rag312/bin/python contextos_t1_s17.py hyde --casos $D --salida $C/hyde_devT1.json --modelo granite4.2:8b-q4_K_M
HF_HUB_OFFLINE=1 $HOME/rag312/bin/python contextos_t1_s17.py malla --casos $D --hyde $C/hyde_devT1.json --salida $C/malla_L12.json 2>&1 | grep -v "Loading\|it/s" | tail -22
$HOME/venv_slm/bin/python c2_elegir_l12_s17.py $C/malla_L12.json $C/eleccion_L12.json
read MODO K TAU < <($HOME/venv_slm/bin/python -c "import json; e=json.load(open('$C/eleccion_L12.json'))['elegida']; print(e['modo'], e['k'], e['tau'])")
HF_HUB_OFFLINE=1 $HOME/rag312/bin/python contextos_t1_s17.py contextos --casos $D --hyde $C/hyde_devT1.json --modo $MODO --k $K --tau $TAU --salida $C/contextos_L12_devT1.json 2>&1 | grep -v "Loading\|it/s" | tail -1
$HOME/venv_slm/bin/python - <<PY
import json
C="$C"; R="$R"
base=json.load(open(R+"/S16_final/barrido/cfg_granite_sin_L2c_L9_L10.json")); base["contextos"]=C+"/contextos_L1_devT1.json"
def w(nombre, **cambios):
    c=dict(base); c.update(cambios); c["nombre"]=nombre; json.dump(c,open(C+"/cfg_"+nombre+".json","w"),ensure_ascii=False,indent=1)
w("ref")
w("L11", prompt_t1="rubrica")
w("L15", largo_t1=[250,400])
w("L12", contextos_t1=C+"/contextos_L12_devT1.json", sin_contexto_t1="omitir")
w("L14", bon=["T1"], bon_n=4)
w("L13", extra_cuerpo={}, max_tokens=8192)
PY
for v in ref L11 L15 L12; do
  CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $C/cfg_$v.json $D $C/$v 2>&1 | grep -E "^OK|Error|error" | tail -2
done
HF_HUB_OFFLINE=1 CTX=8192 $HOME/logs/S14_mejora/correr_dev_rag.sh $C/cfg_L14.json $D $C/L14 2>&1 | grep -E "^OK|Error|error" | tail -2
CTX=16384 $HOME/logs/S14_mejora/correr_dev.sh $C/cfg_L13.json $D $C/L13 2>&1 | grep -E "^OK|Error|error" | tail -2
echo "FIN c2_correr_dev $(date -u +%FT%TZ)"
