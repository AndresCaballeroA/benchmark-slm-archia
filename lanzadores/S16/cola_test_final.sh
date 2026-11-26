#!/bin/bash
# Paso 4 del cierre S16 (22 nov 2026). Orden obligado por el disco (2.3 GB libres con el 27B instalado):
#   1. espera el test del 27B (test_q38_27b_techo.log) y mide su memoria en la GPU;
#   2. registra y borra el 27B (ollama rm), con etiqueta y digest en resultados/S16_final/modelos_borrados.json;
#   3. pull de Granite 4.2 8B y qwen3.5 4B con las MISMAS etiquetas del dev y verificación del digest (ID de ollama list);
#   4. test de 21 casos x 3 repeticiones desde arranque en frío: recomendada (granite_rec) y alternativa (q35_4b_alt);
#   5. memoria de ambos con medir_memoria.py.
# Configuraciones congeladas en config_final_S16.json (prerregistro de las 23:28 UTC del 22 nov).
set -u
unset OPENAI_API_KEY
R=$HOME/paquete_S10/benchmark-slm/resultados
S=$R/S16_final
T=$S/test_final
A=$HOME/paquete_S10/benchmark-slm/arnes
L=$HOME/logs/S16_final
PY=$HOME/venv_slm/bin/python
O="env OLLAMA_HOST=127.0.0.1:11434 $HOME/ollama/bin/ollama"
M27=qwen3.8:27b-q4_K_M; MG=granite4.2:8b-q4_K_M; M4=qwen3.5:4b-q4_K_M
echo "inicio cola_test_final $(date -u +%FT%TZ)"

# 1. esperar el test del 27B
while pgrep -f "test_s16.sh .*q38_27b_techo" > /dev/null; do sleep 30; done
grep -q "FIN test q38_27b_techo" $L/test_q38_27b_techo.log || { echo "AVISO: el test del 27B no terminó bien; no se borra nada"; exit 2; }
echo "test del 27B terminado $(date -u +%FT%TZ)"
$PY - "$M27" "$T/memoria_q38_27b_techo.json" <<'EOF'
import json, sys, time, requests
m, sal = sys.argv[1], sys.argv[2]
R = "http://127.0.0.1:11434"
ps = lambda: next((x for x in requests.get(R + "/api/ps", timeout=10).json().get("models", []) if x["name"] == m), None)
info, nota = ps(), "leído con el modelo ya cargado tras el test"
if not info:
    t0 = time.perf_counter()
    requests.post(R + "/api/generate", json={"model": m, "prompt": "", "keep_alive": "5m"}, timeout=1500)
    info, nota = ps(), f"precargado para medir ({round(time.perf_counter() - t0, 1)} s)"
out = {m: {"vram_gb": round(info["size_vram"] / 1e9, 2), "total_gb": round(info["size"] / 1e9, 2),
           "pct_gpu": round(100 * info["size_vram"] / max(1, info["size"])), "contexto": info.get("context_length"),
           "nota": nota + "; carga en frío en estado_servidor.txt de cada repetición (precarga con curl)"}}
json.dump(out, open(sal, "w"), ensure_ascii=False, indent=2)
print(out)
EOF

# 2. registrar y borrar el 27B
$PY - "$M27" "$S/modelos_borrados.json" <<'EOF'
import datetime, json, os, subprocess, sys
m, p = sys.argv[1], sys.argv[2]
env = dict(os.environ, OLLAMA_HOST="127.0.0.1:11434")
fila = next(l.split() for l in subprocess.run([os.path.expanduser("~/ollama/bin/ollama"), "list"], capture_output=True,
            text=True, env=env).stdout.splitlines() if l.split()[:1] == [m])
reg = {"modelo": m, "id_digest": fila[1], "tamano": " ".join(fila[2:4]),
       "borrado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
       "motivo": "cierre S16: liberar disco tras su dev y su test (techo local) para bajar Granite y el 4B",
       "como_bajar": f"ollama pull {m}", "digest_esperado": "25b843619e94"}
d = json.load(open(p)) if os.path.exists(p) else []
d.append(reg)
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
print("registrado", reg)
EOF
cd $A && $PY registrar_borrado.py $M27 "cierre S16: tras dev y test del techo local" > /dev/null
$O rm $M27 && echo "borrado $M27 $(date -u +%FT%TZ)"
df -h ~ | tail -1

# 3. pull con las mismas etiquetas y verificación del digest
V=$T/verificacion_modelos_test.txt
: > $V
for par in "$MG f586c02fdecd" "$M4 d8b0f5e9760c"; do
  set -- $par; m=$1; esperado=$2
  $O pull $m 2>&1 | tail -1
  id=$($O list | awk -v m=$m '$1==m {print $2}')
  { echo "$m: ID $id (en el dev: $esperado) $( [ "$id" = "$esperado" ] && echo 'IGUAL: es el mismo modelo' || echo 'DISTINTO: NO es el mismo modelo del dev')"
    curl -s 127.0.0.1:11434/api/show -d "{\"model\":\"$m\"}" | $PY -c "import json,sys;d=json.load(sys.stdin)['details'];print('  ', d.get('parameter_size'), d.get('quantization_level'), d.get('family'))"
  } | tee -a $V
done
df -h ~ | tail -1

# 4. test de la recomendada y de la alternativa
$L/test_s16.sh $S/barrido/cfg_granite_sin_L2c_L9_L10.json granite_rec $MG
$L/test_s16.sh $S/barrido/cfg_pila_s16_qwen3.5-4b-q4_K_M.json q35_4b_alt $M4

# 5. memoria en la GPU (contexto 8192, el servidor queda con la configuración del último arranque en frío)
cd $A && $PY medir_memoria.py --modelos $MG $M4 --salida $T/memoria_modelos.json
echo "FIN cola_test_final $(date -u)"
