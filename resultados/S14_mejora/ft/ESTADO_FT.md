# Ajuste fino (QLoRA por destilación): estado al 6 de noviembre de 2026

**Estado:** no ejecutado en el S14. Pasa al S16 (entrega final del 20 de noviembre), como prevé el pedido del autor
("si el ajuste fino no mejora o el pipeline se bloquea más de un día, se documenta y queda como trabajo del S16").

## Qué está listo

- `arnes/datos_ft_s14.py`: generador de datos al estilo RAFT con un maestro abierto local, en cinco fases reanudables
  (`preguntas`, `contextos`, `respuestas`, `juez`, `filtrar`). Usa los mismos prompts del arnés con la pila vigente,
  el oráculo más 2 a 4 distractores de L1, cerca de 20% de casos sin oráculo (abstención), y los filtros del pedido:
  esquema, negativas, vacías, truncadas e idioma, juez local distinto del maestro (4 o más), autoconsistencia (n=3),
  ROUGE-L contra la página, deduplicación (hash, MinHash 128 y 0.8, coseno 0.92) y descontaminación contra test y dev
  (`arnes/descontaminar_s14.py`).
- Maestro elegido: `mistral-small:24b` (Apache-2.0, 15.77 GB en GPU con contexto 8192, ya instalado). `qwen2.5:32b`
  no cabe completo en la GPU (63 de 65 capas, `resultados/capacidad_S14/capacidad.json`).
- Piloto de la fase `preguntas` con 2 páginas: `ft/datos/preguntas.jsonl` (4 preguntas por página, una por tarea).
- Nada escrito por Claude entra en los datos de entrenamiento: Claude solo escribió el código y las instrucciones
  genéricas al maestro.

## Por qué no se ejecutó

1. **Disco:** quedan unos 2.4 GB libres de 49 GB (después del selector de L7). El pipeline necesita unos 30 GB extra en
   el pico: la base `unsloth/Qwen2.5-7B-Instruct-bnb-4bit` (5.55 GB), el venv de entrenamiento, la fusión a 16 bits
   (15.2 GB) y el GGUF f16 antes de cuantizar.
2. **GPU y tiempo:** la sesión del 30 de octubre se cortó en el piloto del maestro y no se retomó hasta el 5 de
   noviembre en la noche. Generar de 800 a 2000 ejemplos con autoconsistencia (3 respuestas por pregunta), filtrarlos,
   entrenar 2 o 3 épocas y exportar a GGUF ocupa la GPU de forma exclusiva de 6 a 7 horas. Esa noche la GPU se usó
   en las palancas sin entrenamiento, el test final y el nivel sistema.

## Cómo seguir (S16)

1. Liberar espacio: borrar `mistral-small:24b` después de generar los datos (se vuelve a bajar con su etiqueta;
   manifiesto en `resultados/modelos_borrados_S14.json`) y los pesos de Hugging Face que no use la pila final.
2. `datos_ft_s14.py preguntas --maestro mistral-small:24b` (unas 400 páginas), luego `contextos` (rag312),
   `respuestas --maestro mistral-small:24b --pila ../resultados/S14_mejora/config_final.json`, `juez` con un modelo
   distinto del maestro (qwen2.5:14b-instruct o gpt-oss:20b con reasoning_effort fijo) y `filtrar`.
3. Entrenamiento y exportación según el pedido (sección 6): `~/venv-ft`, LoRA r=16, alpha=32, ruta GGUF con llama.cpp.
4. Evaluación en el dev a igual cuantización: ajustado solo, ajustado con la pila y la pila con el modelo base.

Llamadas a APIs de pago: 0.
