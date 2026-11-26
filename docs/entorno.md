# Entorno de ejecución (S17)

Tomado el martes 24 de noviembre de 2026 en la máquina del proyecto (comandos: `nvidia-smi`, `ollama --version`,
`python -c "import ..."` en cada entorno). Es el mismo entorno del S14 y del S16 (versiones iguales a
`resultados/S14_mejora/recuperacion/requirements-rag312.txt`).

## Hardware
| Componente | Valor |
|---|---|
| GPU | NVIDIA L40-24C (vGPU de 24 GB, 24576 MiB) |
| Driver NVIDIA | 550.144.03 |
| CUDA Version (nvidia-smi) | 12.4 |
| Sistema operativo | Ubuntu 22.04.3 LTS, núcleo 6.8.0-107-generic |

## Servidor de modelos
| Componente | Versión y configuración |
|---|---|
| Ollama | 0.40.2, en espacio de usuario (`~/ollama/bin/ollama`), `OLLAMA_CONTEXT_LENGTH=8192`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, 127.0.0.1:11434, endpoint compatible con OpenAI (/v1) |

## Entornos de Python
| Entorno | Python | Uso | Bibliotecas |
|---|---|---|---|
| `~/venv_slm` | 3.10.12 | arnés (runner, hojas ciegas, análisis) | requests 2.34.2, pandas 2.3.3 |
| `~/rag312` | 3.12.15 | L1 (recuperación), selector de L7, descontaminación | torch 2.14.1+cu126 (CUDA 12.6 en la rueda), transformers 5.22.0, sentence-transformers 6.2.0, bm25s 0.3.16 |
| `~/venv_archia` | 3.12.15 | nivel sistema (copia aislada de ArchIA) | langchain-openai 1.6.0, langgraph 1.2.11, langchain-core 1.6.0, langchain 1.3.16, chromadb 1.5.9, fastapi 0.141.1, uvicorn 0.52.4, pandas 3.0.5 |
| sistema (`/usr/bin/python3`) | 3.10.12 | no se usa en las mediciones | torch 2.2.0a0 (CUDA 12.3) |

Nota: la versión de CUDA de la rueda de torch (12.6) es mayor que la que informa el driver (12.4); funciona por la
compatibilidad menor de CUDA 12 (torch.cuda.is_available() = True en `~/rag312`).
