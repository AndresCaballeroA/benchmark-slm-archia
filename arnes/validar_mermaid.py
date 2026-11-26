# -*- coding: utf-8 -*-
"""Valida cada diagrama de T5 con el renderizador OFICIAL de Mermaid (mermaid-cli, `mmdc`).

Para cada salida de T5 (filas con prueba == "tarea" e id_tarea == "T5" de los
`*.respuestas.jsonl` de las corridas) se renderizan DOS variantes:

  crudo   el codigo tal como lo devolvio el modelo, despues de extraer el cuerpo de una cerca ```
          exactamente como lo hace ArchIA en `_llm_nl_to_mermaid` (graph.py): primero
          ```mermaid ...```, luego ```<algo> ...```, si no, todo el texto. Nada mas se modifica.
  archia  ese mismo cuerpo pasado por `_sanitize_mermaid` de ArchIA: es exactamente lo que ArchIA
          le enviaria a la interfaz.

Las dos funciones de ArchIA se toman del propio graph.py con `ast` (ast.get_source_segment) y se
ejecutan con `exec`, sin importar graph.py (necesita LangChain). `_llm_nl_to_mermaid` se ejecuta
con un LLM simulado que devuelve la salida guardada y con `_sanitize_mermaid` = identidad (crudo)
o la funcion real (archia), asi que la extraccion de la cerca es la de ArchIA, sin copia a mano.

Un diagrama "renderiza" si mmdc termina con codigo 0, el SVG existe y no contiene el marcador de
error de Mermaid ("Syntax error in text" o un elemento con class="error-icon"; la regla CSS
.error-icon esta en todo SVG de Mermaid y no cuenta).

Salidas en ../resultados/mermaid_S10/ :
  fuentes/<id_corrida>__<modelo>__<modo>__<id_caso>__{crudo,archia}.mmd   (modelo con ":" -> "-")
  svg/<...>.svg       los que renderizan
  errores/<...>.txt   los que no: linea 1 = resumen del error; despues stderr y stdout completos
  resultados.csv      una fila por (id_corrida, modelo, modo_formato, id_caso)
  resumen.json        conteos por configuracion, por modelo y por corrida (lo lee analisis_v1.py)
  png_muestra/        (opcional, --png-por-modelo K) PNG de K diagramas que renderizan, por modelo

Es reanudable: salta los diagramas ya renderizados (o ya fallidos) cuya fuente .mmd no cambio.
Los TIMEOUT se reintentan en la siguiente ejecucion. --forzar vuelve a renderizar todo.

------------------------------------------------------------------------------------------------
COMO CORRERLO (Linux, espacio de usuario, sin sudo)
------------------------------------------------------------------------------------------------
Instalacion (una sola vez, ya hecha en esta maquina):
    export PATH=~/herramientas/node-v20.18.1-linux-x64/bin:$PATH      # Node 20 (el del sistema es v16)
    mkdir -p ~/herramientas/mmdc && cd ~/herramientas/mmdc && npm init -y
    npm install @mermaid-js/mermaid-cli@11.17.0 mermaid@11.17.2 puppeteer@25.11.0
    # puppeteer baja chrome-headless-shell a ~/.cache/puppeteer. Las bibliotecas que le faltan al
    # sistema (NSS, atk, gbm, xkbcommon, X11...) estan extraidas de .deb de Ubuntu 22.04 en
    # ~/herramientas/sysroot (dpkg-deb -x, sin instalar nada).

Variables de entorno (el script las pone solo si existen las rutas por defecto; se pueden fijar a mano):
    export PATH=~/herramientas/node-v20.18.1-linux-x64/bin:$PATH
    export LD_LIBRARY_PATH=~/herramientas/sysroot/lib/x86_64-linux-gnu:~/herramientas/sysroot/usr/lib/x86_64-linux-gnu:~/herramientas/sysroot/usr/lib/x86_64-linux-gnu/nss
    export FONTCONFIG_FILE=~/herramientas/fontconfig/fonts.conf
    export MMDC=~/herramientas/mmdc/node_modules/.bin/mmdc             # opcional (o --mmdc)

Ejecucion (desde benchmark-slm/arnes):
    ~/venv_slm/bin/python validar_mermaid.py                      # todo lo que haya; salta lo hecho
    ~/venv_slm/bin/python validar_mermaid.py --png-por-modelo 1   # ademas, un PNG de muestra por modelo
    ~/venv_slm/bin/python validar_mermaid.py --forzar             # vuelve a renderizar todo

Chrome corre con --no-sandbox --disable-gpu --disable-dev-shm-usage (no usa la GPU). Como maximo
4 renderizados en paralelo (--paralelo). Ningun diagrama sale de la maquina.
"""
import argparse
import ast
import csv
import datetime
import glob
import io
import json
import os
import re
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
RES_DEF = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
_CANDIDATOS_GRAPH = [
    os.environ.get("ARCHIA_GRAPH_PY", ""),
    os.path.join(AQUI, "..", "..", "ArchIA-main", "back", "src", "graph.py"),
]
NODE_BIN_DEF = os.path.join(HOME, "herramientas", "node-v20.18.1-linux-x64", "bin")
SYSROOT_DEF = os.path.join(HOME, "herramientas", "sysroot")
FONTCONFIG_DEF = os.path.join(HOME, "herramientas", "fontconfig", "fonts.conf")
MMDC_DEF = os.environ.get("MMDC") or os.path.join(HOME, "herramientas", "mmdc", "node_modules", ".bin", "mmdc")
ARGS_CHROME = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
VARIANTES = ("crudo", "archia")
# Marcadores del diagrama de error de Mermaid. Ojo: ".error-icon{...}" aparece SIEMPRE en el CSS del SVG,
# por eso se busca la clase aplicada a un elemento (class="error-icon"), no el texto suelto.
MARCADORES_ERROR = ("Syntax error in text", 'class="error-icon"')
# Palabras clave de tipo de diagrama, en el orden en que se prueban (stateDiagram-v2 antes que stateDiagram).
TIPOS = ("classDiagram", "sequenceDiagram", "stateDiagram-v2", "stateDiagram", "flowchart", "graph", "erDiagram")


# ---------------------------------------------------------------- funciones de ArchIA (via ast)
def cargar_archia(ruta_graph):
    """Devuelve (extraer, sanitizar, info). Ambas salen del codigo fuente de graph.py."""
    src = io.open(ruta_graph, encoding="utf-8").read()
    arbol = ast.parse(src)
    fuentes, lineas = {}, {}
    for nodo in arbol.body:
        if isinstance(nodo, ast.FunctionDef) and nodo.name in ("_sanitize_mermaid", "_llm_nl_to_mermaid"):
            fuentes[nodo.name] = ast.get_source_segment(src, nodo)
            lineas[nodo.name] = f"{nodo.lineno}-{nodo.end_lineno}"
    faltan = {"_sanitize_mermaid", "_llm_nl_to_mermaid"} - set(fuentes)
    if faltan:
        sys.exit(f"No encontre {sorted(faltan)} en {ruta_graph}")

    ns_san = {"re": re}
    exec(fuentes["_sanitize_mermaid"], ns_san)  # noqa: S102 (codigo de ArchIA, solo lectura)
    sanitizar = ns_san["_sanitize_mermaid"]

    class _Resp:
        def __init__(self, contenido):
            self.content = contenido

    class _LLMSimulado:
        texto = ""

        def invoke(self, _msgs):
            return _Resp(self.texto)

    llm = _LLMSimulado()
    ns_ext = {
        "re": re, "llm": llm, "MERMAID_SYSTEM": "",
        "SystemMessage": lambda content=None: None, "HumanMessage": lambda content=None: None,
        "_sanitize_mermaid": lambda cuerpo: cuerpo,  # identidad: solo la extraccion de la cerca
    }
    exec(fuentes["_llm_nl_to_mermaid"], ns_ext)  # noqa: S102
    fn_ext = ns_ext["_llm_nl_to_mermaid"]

    def extraer(salida):
        llm.texto = salida
        return fn_ext("")

    # Comprobaciones minimas de que la extraccion se comporta como la descripcion de ArchIA.
    assert extraer("hola\n```mermaid\ngraph LR\n a-->b\n```\nfin") == "graph LR\n a-->b\n"
    assert extraer("```\ngraph LR\n a-->b```") == "graph LR\n a-->b"
    assert extraer("graph LR\n a-->b") == "graph LR\n a-->b"
    info = {"graph_py": os.path.relpath(ruta_graph, os.path.join(AQUI, "..", "..")),
            "_sanitize_mermaid": lineas["_sanitize_mermaid"], "_llm_nl_to_mermaid": lineas["_llm_nl_to_mermaid"]}
    return extraer, sanitizar, info


# ---------------------------------------------------------------- utilidades
def nombre_modelo(modelo):
    return modelo.replace(":", "-").replace("/", "_")  # misma convencion que orquestador.py


def tipo_declarado(cuerpo):
    """Primera palabra clave de Mermaid al inicio del cuerpo extraido (salta lineas vacias, %% y
    un bloque de front matter ---...---)."""
    en_front_matter, vista_primera = False, False
    for linea in (cuerpo or "").splitlines():
        s = linea.strip()
        if s == "---" and (en_front_matter or not vista_primera):
            en_front_matter, vista_primera = not en_front_matter, True
            continue
        if en_front_matter or not s or s.startswith("%%"):
            continue
        vista_primera = True
        for t in TIPOS:
            if re.match(re.escape(t) + r"(?![\w-])", s):
                return t
        return "none"
    return "none"


def primera_linea_graph_lr(cuerpo):
    for linea in (cuerpo or "").splitlines():
        if linea.strip():
            return linea.strip() == "graph LR"
    return False


def entorno(args):
    env = dict(os.environ)
    if os.path.isdir(args.node_bin):
        env["PATH"] = args.node_bin + os.pathsep + env.get("PATH", "")
    if os.path.isdir(args.sysroot):
        dirs = [os.path.join(args.sysroot, d) for d in
                ("lib/x86_64-linux-gnu", "usr/lib/x86_64-linux-gnu", "usr/lib/x86_64-linux-gnu/nss")]
        dirs = [d for d in dirs if os.path.isdir(d)]
        previas = [d for d in env.get("LD_LIBRARY_PATH", "").split(os.pathsep) if d]
        env["LD_LIBRARY_PATH"] = os.pathsep.join(previas + [d for d in dirs if d not in previas])
    if "FONTCONFIG_FILE" not in env and os.path.exists(FONTCONFIG_DEF):
        env["FONTCONFIG_FILE"] = FONTCONFIG_DEF
    return env


def correr(cmd, env, timeout):
    """subprocess con grupo de procesos propio, para matar tambien a Chrome si hay timeout."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
        return None, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), True


def resumen_error(stderr, stdout):
    lineas = [ln.strip() for ln in (stderr or "").splitlines() if ln.strip()]
    if not lineas:
        lineas = [ln.strip() for ln in (stdout or "").splitlines()
                  if ln.strip() and not ln.startswith("Generating")]
    primera = lineas[0] if lineas else "sin mensaje de error"
    m = re.search(r"got '([^']*)'", stderr or "")
    if m and "Parse error" in primera:
        primera += f" (got '{m.group(1)}')"
    return primera[:300]


def version_mermaid(args, env):
    rc, out, _, _ = correr([args.mmdc, "--version"], env, 60)
    cli = out.strip().splitlines()[-1] if rc == 0 and out.strip() else "?"
    raiz = os.path.dirname(os.path.dirname(os.path.realpath(args.mmdc)))  # .../node_modules/@mermaid-js/mermaid-cli
    mer = "?"
    for cand in (os.path.join(raiz, "node_modules", "mermaid", "package.json"),
                 os.path.join(raiz, "..", "..", "mermaid", "package.json")):
        if os.path.exists(cand):
            mer = json.load(io.open(cand, encoding="utf-8")).get("version", "?")
            break
    chrome = "?"
    binarios = sorted(glob.glob(os.path.join(HOME, ".cache", "puppeteer", "chrome-headless-shell", "*",
                                             "chrome-headless-shell-*", "chrome-headless-shell")))
    if binarios:
        rc, out, _, _ = correr([binarios[-1], "--version"], env, 60)
        chrome = (out.strip() + " (chrome-headless-shell de puppeteer)") if rc == 0 else "?"
    return f"mmdc (mermaid-cli) {cli} / mermaid {mer}", chrome


# ---------------------------------------------------------------- lectura de las salidas de T5
def leer_t5(dir_res, patron):
    filas, malas = {}, 0
    for f in sorted(glob.glob(os.path.join(dir_res, patron, "*.respuestas.jsonl"))):
        for linea in io.open(f, encoding="utf-8"):
            linea = linea.strip()
            if not linea:
                continue
            try:
                d = json.loads(linea)
            except json.JSONDecodeError:  # linea a medio escribir de una corrida en curso
                malas += 1
                continue
            if d.get("prueba") == "tarea" and d.get("id_tarea") == "T5":
                clave = (d["id_corrida"], d["modelo"], d["modo_formato"], d["id_caso"])
                filas[clave] = d  # si se repite, queda la ultima
    return filas, malas


# ---------------------------------------------------------------- renderizado
def estado_previo(rutas):
    """(renderiza, error) si ya hay resultado reutilizable; None si hay que renderizar."""
    if os.path.exists(rutas["svg"]):
        svg = io.open(rutas["svg"], encoding="utf-8", errors="replace").read()
        if not any(m in svg for m in MARCADORES_ERROR):
            return True, ""
    if os.path.exists(rutas["err"]):
        primera = io.open(rutas["err"], encoding="utf-8", errors="replace").readline().strip()
        if not primera.startswith("TIMEOUT"):
            return False, primera
    return None


def renderizar(trabajo, args, env, cfg):
    rutas = trabajo["rutas"]
    for r in ("svg", "err"):
        if os.path.exists(rutas[r]):
            os.remove(rutas[r])
    rc, out, err, timeout = correr([args.mmdc, "-i", rutas["mmd"], "-o", rutas["svg"], "-p", cfg],
                                   env, args.timeout)
    if timeout:
        resumen = f"TIMEOUT ({args.timeout} s)"
    elif rc != 0:
        resumen = resumen_error(err, out)
    elif not os.path.exists(rutas["svg"]):
        resumen = "mmdc termino con 0 pero no escribio el SVG"
    else:
        svg = io.open(rutas["svg"], encoding="utf-8", errors="replace").read()
        marca = next((m for m in MARCADORES_ERROR if m in svg), None)
        if marca is None:
            return True, ""
        resumen = f"SVG con marcador de error de Mermaid ({marca})"
    if os.path.exists(rutas["svg"]):
        os.remove(rutas["svg"])
    with io.open(rutas["err"], "w", encoding="utf-8") as fh:
        fh.write(resumen + "\n\n--- codigo de salida: " + str(rc) + "\n--- stderr ---\n" + err +
                 "\n--- stdout ---\n" + out)
    return False, resumen


# ---------------------------------------------------------------- agregados
def contar(filas):
    c = {"n": len(filas),
         "renderiza_crudo": sum(f["renderiza_crudo"] for f in filas),
         "renderiza_archia": sum(f["renderiza_archia"] for f in filas),
         "primera_linea_graph_lr": sum(f["primera_linea_graph_lr"] for f in filas),
         "con_cercas": sum(f["con_cercas"] for f in filas),
         "solo_renderiza_crudo": sum(f["renderiza_crudo"] and not f["renderiza_archia"] for f in filas),
         "solo_renderiza_archia": sum(f["renderiza_archia"] and not f["renderiza_crudo"] for f in filas),
         "tipo_declarado": {}}
    for f in filas:
        c["tipo_declarado"][f["tipo_declarado"]] = c["tipo_declarado"].get(f["tipo_declarado"], 0) + 1
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--resultados", default=RES_DEF, help="carpeta resultados/ del benchmark")
    ap.add_argument("--patron", default="corrida3-S10-r*", help="patron de carpetas de corrida")
    ap.add_argument("--salida", default=None, help="por defecto <resultados>/mermaid_S10")
    ap.add_argument("--mmdc", default=MMDC_DEF)
    ap.add_argument("--node-bin", default=NODE_BIN_DEF)
    ap.add_argument("--sysroot", default=SYSROOT_DEF)
    ap.add_argument("--graph-py", default=next((c for c in _CANDIDATOS_GRAPH if c and os.path.exists(c)), ""))
    ap.add_argument("--paralelo", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=60, help="segundos por diagrama")
    ap.add_argument("--forzar", action="store_true", help="vuelve a renderizar aunque ya exista")
    ap.add_argument("--png-por-modelo", type=int, default=0, help="PNG de muestra por modelo (variante archia)")
    args = ap.parse_args()
    args.paralelo = max(1, min(args.paralelo, 4))
    salida = args.salida or os.path.join(args.resultados, "mermaid_S10")
    if not args.graph_py or not os.path.exists(args.graph_py):
        sys.exit("No encuentro graph.py de ArchIA (use --graph-py o ARCHIA_GRAPH_PY)")
    if not os.path.exists(args.mmdc):
        sys.exit(f"No encuentro mmdc en {args.mmdc} (ver instrucciones al inicio del archivo)")

    extraer, sanitizar, info_archia = cargar_archia(args.graph_py)
    env = entorno(args)
    for sub in ("fuentes", "svg", "errores"):
        os.makedirs(os.path.join(salida, sub), exist_ok=True)
    cfg = os.path.join(salida, "puppeteerConfig.json")
    with io.open(cfg, "w", encoding="utf-8") as fh:
        json.dump({"args": ARGS_CHROME}, fh)

    t5, malas = leer_t5(args.resultados, args.patron)
    print(f"{len(t5)} salidas de T5 en {args.resultados}/{args.patron}" + (f" ({malas} lineas ilegibles)" if malas else ""))

    filas, trabajos, reusados = [], [], 0
    for clave in sorted(t5):
        d = t5[clave]
        id_corrida, modelo, modo, id_caso = clave
        salida_modelo = d.get("salida") or ""
        cuerpo = extraer(salida_modelo)
        codigos = {"crudo": cuerpo, "archia": sanitizar(cuerpo)}
        fila = {"id_corrida": id_corrida, "modelo": modelo, "modo_formato": modo, "id_caso": id_caso,
                "primera_linea_graph_lr": primera_linea_graph_lr(cuerpo),
                "con_cercas": "```" in salida_modelo, "tipo_declarado": tipo_declarado(cuerpo)}
        for var in VARIANTES:
            base = f"{id_corrida}__{nombre_modelo(modelo)}__{modo}__{id_caso}__{var}"
            rutas = {"mmd": os.path.join(salida, "fuentes", base + ".mmd"),
                     "svg": os.path.join(salida, "svg", base + ".svg"),
                     "err": os.path.join(salida, "errores", base + ".txt")}
            previo = None
            if os.path.exists(rutas["mmd"]) and not args.forzar:
                with io.open(rutas["mmd"], encoding="utf-8", newline="") as fh:
                    igual = fh.read() == codigos[var]
                previo = estado_previo(rutas) if igual else None
            if previo is not None:
                fila[f"renderiza_{var}"], fila[f"error_{var}"] = previo
                reusados += 1
                continue
            with io.open(rutas["mmd"], "w", encoding="utf-8", newline="") as fh:
                fh.write(codigos[var])
            trabajos.append({"fila": fila, "var": var, "rutas": rutas})
        filas.append(fila)

    print(f"reutilizados: {reusados} renderizados previos; por renderizar: {len(trabajos)} "
          f"(paralelo={args.paralelo}, timeout={args.timeout} s)")

    def tarea(tr):
        try:
            ok, err = renderizar(tr, args, env, cfg)
        except Exception as e:  # no se guarda en errores/: se reintenta en la siguiente ejecucion
            ok, err = False, f"EXCEPCION del validador: {type(e).__name__}: {e}"[:300]
        tr["fila"][f"renderiza_{tr['var']}"], tr["fila"][f"error_{tr['var']}"] = ok, err
        return tr, ok

    hechos = 0
    with ThreadPoolExecutor(max_workers=args.paralelo) as ex:
        for tr, ok in ex.map(tarea, trabajos):
            hechos += 1
            if hechos % 20 == 0 or hechos == len(trabajos):
                print(f"  {hechos}/{len(trabajos)}", flush=True)

    columnas = ["id_corrida", "modelo", "modo_formato", "id_caso", "renderiza_crudo", "renderiza_archia",
                "error_crudo", "error_archia", "primera_linea_graph_lr", "con_cercas", "tipo_declarado"]
    with io.open(os.path.join(salida, "resultados.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas)
        w.writeheader()
        for f in filas:
            w.writerow({k: f[k] for k in columnas})

    validador, chrome = version_mermaid(args, env)
    por_config, por_modelo, por_corrida = {}, {}, {}
    for f in filas:
        por_config.setdefault(f"{f['modelo']} / {f['modo_formato']}", []).append(f)
        por_modelo.setdefault(f["modelo"], []).append(f)
        por_corrida.setdefault(f["id_corrida"], []).append(f)
    timeouts = sum(f[f"error_{v}"].startswith("TIMEOUT") for f in filas for v in VARIANTES)
    resumen = {
        "validador": validador,
        "chrome": chrome,
        "generado": datetime.datetime.now().isoformat(timespec="seconds"),
        "n_diagramas": len(filas),
        "por_config": {k: contar(v) for k, v in sorted(por_config.items())},
        "por_modelo": {k: contar(v) for k, v in sorted(por_modelo.items())},
        "por_corrida": {k: contar(v) for k, v in sorted(por_corrida.items())},
        "funciones_archia": info_archia,
        "notas": (
            "Conteos, no porcentajes. Renderizador oficial: mermaid-cli (mmdc) con chrome-headless-shell "
            "local (--no-sandbox --disable-gpu --disable-dev-shm-usage), sin servicios en linea. "
            "crudo = cuerpo de la cerca ``` extraido como ArchIA (_llm_nl_to_mermaid), sin otra modificacion; "
            "archia = ese cuerpo pasado por _sanitize_mermaid de ArchIA (lo que ArchIA envia a la interfaz); "
            f"ambas funciones se ejecutan desde graph.py ({info_archia['_llm_nl_to_mermaid']} y "
            f"{info_archia['_sanitize_mermaid']}) extraidas con ast. Renderiza = mmdc sale con 0, el SVG existe y "
            "no contiene 'Syntax error in text' ni un elemento class=\"error-icon\" (la regla CSS .error-icon esta en todo SVG y no cuenta). primera_linea_graph_lr: la primera linea no vacia "
            "del cuerpo crudo es exactamente 'graph LR' (lo que exige MERMAID_SYSTEM); con_cercas: la salida del "
            "modelo contiene ```; tipo_declarado: primera palabra clave de Mermaid del cuerpo crudo. "
            "solo_renderiza_crudo = renderiza antes del saneador de ArchIA pero no despues; solo_renderiza_archia "
            f"= al reves. Corridas: {', '.join(f'{k} ({len(v)})' for k, v in sorted(por_corrida.items()))}; "
            "una corrida con menos de 32 diagramas estaba en curso cuando se valido (volver a correr el script). "
            f"Timeouts pendientes de reintento: {timeouts}."
        ),
    }
    with io.open(os.path.join(salida, "resumen.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=1)

    if args.png_por_modelo > 0:
        os.makedirs(os.path.join(salida, "png_muestra"), exist_ok=True)
        for modelo, fs in sorted(por_modelo.items()):
            for f in [x for x in fs if x["renderiza_archia"]][:args.png_por_modelo]:
                base = f"{f['id_corrida']}__{nombre_modelo(modelo)}__{f['modo_formato']}__{f['id_caso']}__archia"
                png = os.path.join(salida, "png_muestra", base + ".png")
                if not os.path.exists(png) or args.forzar:
                    correr([args.mmdc, "-i", os.path.join(salida, "fuentes", base + ".mmd"), "-o", png,
                            "-p", cfg, "-s", "2", "-b", "white"], env, args.timeout)
                print("PNG", png, "ok" if os.path.exists(png) else "FALLO")

    print(f"{validador} | {chrome}")
    print(f"{'configuracion':32s} {'n':>3s} {'crudo':>6s} {'archia':>6s} {'graphLR':>7s} {'cercas':>6s}")
    for k, c in resumen["por_config"].items():
        print(f"{k:32s} {c['n']:3d} {c['renderiza_crudo']:6d} {c['renderiza_archia']:6d} "
              f"{c['primera_linea_graph_lr']:7d} {c['con_cercas']:6d}")
    print("escrito:", salida)


if __name__ == "__main__":
    main()
