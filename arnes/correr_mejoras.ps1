# Corre, en orden y sin solaparse en la GPU, los experimentos de mejora del 25-sep.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
$log = "..\resultados\mejoras.log"
"inicio $(Get-Date -Format s)" | Out-File $log -Encoding utf8

"== experimento de presupuesto de contexto ==" | Out-File $log -Append -Encoding utf8
python -u experimento_presupuesto.py --modelos qwen2.5:3b phi3.5 llama3.2:3b *>> $log

"== corrida 2: modo descrito con retroalimentacion y guiado con 2048 tokens ==" | Out-File $log -Append -Encoding utf8
python -u orquestador.py --config config_mejoras.json --id-corrida corrida2-20260925 *>> $log
python -u resumen.py --dir ..\resultados\corrida2-20260925 *>> $log

"fin $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
