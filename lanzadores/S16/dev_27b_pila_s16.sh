#!/bin/bash
# Paso 1 del cierre S16 (22 nov): espera la descarga del 27B, lo verifica (ollama list, /api/show, ollama ps con carga
# de prueba) y lo corre en el dev (40 casos) con la pila del S16, con arranque en frío.
# Log: ~/logs/S16_final/dev_27b_pila_s16.log
set -u
unset OPENAI_API_KEY
M=qwen3.8:27b-q4_K_M
R=$HOME/paquete_S10/benchmark-slm/resultados
B=$R/S16_final/barrido
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
V=$R/S16_final/verificacion_27b.txt
until grep -q "^FIN pull" $HOME/logs/S16_final/pull_27b_reanudar.log; do sleep 15; done
echo "pull terminado: $(tail -1 $HOME/logs/S16_final/pull_27b_reanudar.log)"
{
  echo "# Verificación del 27B ($(date -u +%FT%TZ))"
  echo "--- ollama list"; $O list
  echo "--- /api/show (digest, parámetros, cuantización, contexto del modelo)"
  curl -s http://127.0.0.1:11434/api/show -d "{\"model\":\"$M\"}" | $HOME/venv_slm/bin/python -c "
import json,sys
d=json.load(sys.stdin); mi=d.get('model_info',{}); de=d.get('details',{})
print(json.dumps({'details':de,'general.parameter_count':mi.get('general.parameter_count'),
 'context_length':{k:v for k,v in mi.items() if k.endswith('context_length')},'license_primera_linea':(d.get('license') or '').splitlines()[:1],
 'modified_at':d.get('modified_at')},ensure_ascii=False,indent=1))"
  echo "--- digest en ollama list"; $O list | grep "^$M "
} > $V 2>&1
if ! $O list | grep -q "^$M "; then echo "ERROR: el 27B no quedó instalado"; cat $V; exit 1; fi
# Carga de prueba en frío para ver CONTEXT y fracción en GPU
$HOME/logs/S14_mejora/reiniciar_ollama.sh 1 8192 > /dev/null
curl -s http://127.0.0.1:11434/v1/chat/completions -H 'Content-Type: application/json' \
  -d "{\"model\":\"$M\",\"messages\":[{\"role\":\"user\",\"content\":\"Di hola.\"}],\"max_tokens\":16,\"reasoning_effort\":\"none\"}" > /dev/null
{ echo "--- ollama ps tras carga de prueba (CTX 8192)"; $O ps; echo "--- nvidia-smi"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv; } >> $V
cat $V
if ! $O ps | grep "^$M " | grep -q "100% GPU"; then echo "AVISO: el 27B no cabe al 100% en la GPU (ver $V). Se detiene: decide la regla de corte."; exit 2; fi
f=$B/cfg_pila_s16_qwen3.8-27b-q4_K_M.json
$HOME/venv_slm/bin/python -c "
import json
c=json.load(open('$B/cfg_granite_sin_L2c_L9_L10.json')); c.update(nombre='$M@pila_s16', modelo='$M')
json.dump(c,open('$f','w'),ensure_ascii=False)"
CTX=8192 $HOME/logs/S14_mejora/correr_dev.sh $f $R/S14_mejora/dev/dev.jsonl "$B/qwen3.8-27b-q4_K_M@pila_s16/dev-r1"
echo "FIN dev_27b_pila_s16 $(date -u)"
