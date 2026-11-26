#!/bin/bash
# S17 B4 (corridas): las 4 configuraciones sobre el holdout fresco sellado (32 casos). La sesión principal no lee el
# contenido: los scripts solo imprimen ids. La calificación (3 evaluadores) se hace una sola vez, después de C2.
set -e
B=$HOME/paquete_S10/benchmark-slm; R=$B/resultados; S=$R/S17_estudios; H=$S/holdout; O=$S/b4_holdout_eval
export RAG_TRADUCCIONES=$S/traducciones_s17.json HF_HOME=$HOME/hf
unset OPENAI_API_KEY
cd $B
head -1 $H/holdout_fresco.sha256 | sha256sum -c - || { echo "SELLO DEL HOLDOUT NO COINCIDE"; exit 1; }
cd $B/arnes
echo "inicio holdout $(date -u +%FT%TZ)"
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192
$HOME/rag312/bin/python rag_s14.py traducir --casos $H/holdout_fresco.jsonl > /dev/null
HF_HUB_OFFLINE=1 $HOME/rag312/bin/python rag_s14.py contextos --casos $H/holdout_fresco.jsonl --config $R/S14_mejora/recuperacion/config_l1.json --salida $O/contextos_L1_holdout.json 2>&1 | grep -v "Loading\|it/s" | tail -1
$HOME/venv_slm/bin/python recuperar_base_s14.py --casos $H/holdout_fresco.jsonl --salida $O/contextos_base_holdout.json | tail -1
$HOME/venv_slm/bin/python - <<PY
import json
O="$O"; R="$R"
def cfg(src, ctx, nombre, out):
    c=json.load(open(src)); c["contextos"]=ctx; c["nombre"]=nombre; json.dump(c,open(O+"/"+out,"w"),ensure_ascii=False,indent=1)
cfg(R+"/S14_mejora/palancas/base.json", O+"/contextos_base_holdout.json", "base_holdout", "cfg_base.json")
cfg(R+"/S14_mejora/test_final/config_pila_v2_test.json", O+"/contextos_L1_holdout.json", "pila_v2_holdout", "cfg_pila_v2.json")
cfg(R+"/S16_final/test_final/cfg_granite_rec.json", O+"/contextos_L1_holdout.json", "granite_rec_holdout", "cfg_granite_rec.json")
cfg(R+"/S16_final/test_final/cfg_q35_4b_alt.json", O+"/contextos_L1_holdout.json", "q35_4b_holdout", "cfg_q35_4b.json")
PY
for c in base granite_rec q35_4b; do
  CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $O/cfg_$c.json $H/holdout_fresco.jsonl $O/$c 2>&1 | grep -E "^OK|Error|error" | tail -2
done
HF_HUB_OFFLINE=1 CTX=8192 $HOME/logs/S14_mejora/correr_dev_rag.sh $O/cfg_pila_v2.json $H/holdout_fresco.jsonl $O/pila_v2 2>&1 | grep -E "^OK|Error|error" | tail -2
echo "FIN b4_correr_holdout $(date -u +%FT%TZ)"
