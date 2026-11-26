#!/bin/bash
# S17 B4 y C3: corre la variante de T1 elegida en C2 sobre los casos de T1 del holdout fresco (1 corrida, etiqueta
# granite_T1var) o del test congelado (3 repeticiones, cada una desde arranque en frío, etiqueta var_T1-r1..r3).
# Los contextos se calculan con la misma tubería que la variante usó en el dev: L1 (los mismos del holdout o del test que
# usa Granite recomendada) y, si la variante incluye L12, respuesta hipotética de Granite + modo, k y τ de eleccion_L12.json.
# La sesión principal no lee los casos: los scripts imprimen solo conteos e ids.
# Uso: variante_t1_correr.sh <cfg_variante_del_dev.json> holdout|test
set -e
CFGV=$1; DEST=$2
B=$HOME/paquete_S10/benchmark-slm; R=$B/resultados; S=$R/S17_estudios; C2=$S/c2_palancas_t1
export RAG_TRADUCCIONES=$S/traducciones_s17.json HF_HOME=$HOME/hf
unset OPENAI_API_KEY
cd $B
if [ "$DEST" = holdout ]; then
  head -1 $S/holdout/holdout_fresco.sha256 | sha256sum -c - || { echo "SELLO DEL HOLDOUT NO COINCIDE"; exit 1; }
  CASOS=$S/holdout/holdout_fresco.jsonl; O=$S/b4_holdout_eval; CTXL1=$O/contextos_L1_holdout.json; REPS=1
elif [ "$DEST" = test ]; then
  head -1 $R/S14_mejora/test_congelado.sha256 | sha256sum -c - || { echo "SELLO DEL TEST NO COINCIDE"; exit 1; }
  CASOS=$B/conjunto_evaluacion/casos_sin_T5.jsonl; O=$S/c3_test_t1; CTXL1=$R/S14_mejora/test_final/contextos_L1_test.json; REPS=3
else echo "destino: holdout o test"; exit 1; fi
mkdir -p $O; cd $B/arnes
echo "inicio variante_t1 $DEST $(date -u +%FT%TZ) cfg=$CFGV"
$HOME/venv_slm/bin/python - <<PY
import json
n=0
with open("$O/casos_T1.jsonl","w",encoding="utf-8") as f:
    for l in open("$CASOS",encoding="utf-8"):
        if l.strip() and json.loads(l)["tarea"]=="T1": f.write(l if l.endswith("\n") else l+"\n"); n+=1
print("casos de T1:", n)
PY
USA_L12=$($HOME/venv_slm/bin/python -c "import json; print(1 if json.load(open('$CFGV')).get('contextos_t1') else 0)")
if [ "$USA_L12" = 1 ]; then
  $HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null
  $HOME/rag312/bin/python rag_s14.py traducir --casos $O/casos_T1.jsonl > /dev/null
  $HOME/rag312/bin/python contextos_t1_s17.py hyde --casos $O/casos_T1.jsonl --salida $O/hyde_T1.json --modelo granite4.2:8b-q4_K_M
  read MODO K TAU < <($HOME/venv_slm/bin/python -c "import json; e=json.load(open('$C2/eleccion_L12.json'))['elegida']; print(e['modo'], e['k'], e['tau'])")
  HF_HUB_OFFLINE=1 $HOME/rag312/bin/python contextos_t1_s17.py contextos --casos $O/casos_T1.jsonl --hyde $O/hyde_T1.json --modo $MODO --k $K --tau $TAU --salida $O/contextos_L12_T1.json 2>&1 | grep -v "Loading\|it/s" | tail -1
fi
$HOME/venv_slm/bin/python - <<PY
import json
c=json.load(open("$CFGV")); c["contextos"]="$CTXL1"
if c.get("contextos_t1"): c["contextos_t1"]="$O/contextos_L12_T1.json"
c["nombre"]="variante_T1_$DEST"; json.dump(c,open("$O/cfg_variante_T1.json","w"),ensure_ascii=False,indent=1)
print("bon:", c.get("bon"), "extra_cuerpo:", c.get("extra_cuerpo"), "max_tokens:", c.get("max_tokens"))
PY
read BON PIENSA < <($HOME/venv_slm/bin/python -c "import json; c=json.load(open('$O/cfg_variante_T1.json')); print(1 if c.get('bon') else 0, 1 if c.get('extra_cuerpo')=={} else 0)")
CTXN=8192; [ "$PIENSA" = 1 ] && CTXN=16384
for r in $(seq 1 $REPS); do
  if [ "$DEST" = holdout ]; then OUT=$O/granite_T1var; else OUT=$O/var_T1-r$r; fi
  if [ "$BON" = 1 ]; then
    HF_HUB_OFFLINE=1 CTX=$CTXN $HOME/logs/S14_mejora/correr_dev_rag.sh $O/cfg_variante_T1.json $O/casos_T1.jsonl $OUT 2>&1 | grep -E "^OK|Error|error" | tail -2
  else
    CTX=$CTXN $HOME/logs/S14_mejora/correr_dev.sh $O/cfg_variante_T1.json $O/casos_T1.jsonl $OUT 2>&1 | grep -E "^OK|Error|error" | tail -2
  fi
done
echo "FIN variante_t1 $DEST $(date -u +%FT%TZ)"
