#!/bin/bash
# Fase 1 (sin razonamiento) del barrido de modelos para la entrega final (S16): cada modelo con la pila_v1 (L1 + L2 en T1 y T2 + L3 en T4) en el dev,
# en dos modos: sin razonamiento (reasoning_effort none, contexto 8192, tope 2048) y con razonamiento (contexto 16384,
# tope 8192). Arranque en frío por corrida. Los modelos se borran al terminar (registro en modelos_borrados_S14.json).
R=$HOME/paquete_S10/benchmark-slm/resultados
B=$R/S16_final/barrido
A=$HOME/paquete_S10/benchmark-slm/arnes
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
unset OPENAI_API_KEY
cfg() {  # cfg <modelo> <modo> -> ruta del json
  local f=$B/cfg_$(echo $1 | tr ':/' '--')_$2.json
  $HOME/venv_slm/bin/python -c "
import json,sys
v=json.load(open('$R/S14_mejora/palancas/vigente_v2.json'))
m,modo=sys.argv[1],sys.argv[2]
c=dict(v, nombre=m+'@'+modo, modelo=m, max_tokens=2048 if modo=='sin' else 8192,
       extra_cuerpo={'reasoning_effort':'none'} if modo=='sin' else {},
       extra_cuerpo_clasificador={'reasoning_effort':'none'})
json.dump(c,open('$f','w'),ensure_ascii=False)" $1 $2
  echo $f
}
correr() {  # correr <modelo> <modo>
  local d=$B/$(echo $1 | tr ':/' '--')@$2/dev-r1
  if [ -f "$d/config_usada.json" ] && ls $d/*.csv >/dev/null 2>&1; then echo "ya existe $d"; return; fi
  local ctx=8192; [ "$2" = "pensar" ] && ctx=16384
  echo "== $1 $2 (ctx $ctx) $(date -u +%FT%TZ)"
  CTX=$ctx $HOME/logs/S14_mejora/correr_dev.sh $(cfg $1 $2) $R/S14_mejora/dev/dev.jsonl $d
}
bajar() { $HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null; $O pull $1 2>&1 | tail -1; df -h ~ | tail -1; }
borrar() { $HOME/venv_slm/bin/python $A/registrar_borrado.py $1 "$2"; $O rm $1; df -h ~ | tail -1; }

# espacio: mistral-small:24b ya no hace falta (maestro: qwen3.8:27b, también Apache-2.0)
$O list | grep -q "^qwen3.5:4b-q4_K_M " && borrar qwen3.5:4b-q4_K_M "fase 1 sin razonamiento hecha; se vuelve a bajar para la fase 2"
for M in granite4.2:8b-q4_K_M qwen3.5:9b-q4_K_M; do
  $O list | grep -q "^$M " || bajar $M
  correr $M sin
  :
  borrar $M "barrido terminado; se vuelve a bajar si queda elegido"
done
M=qwen3.8:27b-q4_K_M
$O list | grep -q "^$M " || bajar $M
correr $M sin
:
echo "FIN fase1 $(date -u)"
