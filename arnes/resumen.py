# -*- coding: utf-8 -*-
"""Agrega los CSV de una corrida y produce resumen.md, resumen.json y resumen_por_tarea.csv.

Metricas por configuracion (modelo x modo de formato):
  - Validez de esquema al primer intento y tras reintentos, sobre todas las llamadas
    estructuradas (clasificador, T1, T3 y T4).
  - Proyeccion de exito de punta a punta p^3 y p^7 (especificacion S6, seccion 5).
  - Clasificador: validez, exactitud de idioma, de intencion y de use_rag.
  - Latencia: tiempo al primer token y total, percentiles 50 y 95; tokens por segundo.
  - Validez sintactica de Mermaid (T5), tasa de cita en T2, memoria en pico y taxonomia de fallos.

Uso: python resumen.py --dir ../resultados/<id_corrida>
"""
import argparse
import glob
import io
import json
import os

import pandas as pd

UMBRAL_ACEPTABLE = 0.985
UMBRAL_DESEABLE = 0.995


def _bool(serie):
    return serie.astype(str).str.lower().map({"true": True, "false": False})


def _pct(x):
    return None if x is None or pd.isna(x) else round(float(x), 4)


def resumir(df):
    out = {}
    for (modelo, modo), g in df.groupby(["modelo", "modo_formato"], sort=False):
        est = g[g["exito_primer_intento"].astype(str).str.lower().isin(["true", "false"])]
        p1 = _bool(est["exito_primer_intento"]).mean() if len(est) else None
        pf = _bool(est["exito_esquema"]).mean() if len(est) else None
        cl = g[g["prueba"] == "clasificador"]
        cl_ok = cl[_bool(cl["exito_esquema"]) == True]
        t5 = g[g["id_tarea"] == "T5"]
        t2 = g[(g["id_tarea"] == "T2") & (g["prueba"] == "tarea")]
        lat = g[pd.to_numeric(g["total_ms"], errors="coerce").notna()]
        ttft = pd.to_numeric(lat["ttft_ms"], errors="coerce").dropna()
        tot = pd.to_numeric(lat["total_ms"], errors="coerce").dropna()
        tps = pd.to_numeric(g["tokens_por_s"], errors="coerce").dropna()
        vram = pd.to_numeric(g["memoria_pico_mb"], errors="coerce").dropna()
        fallos = g[g["categoria_fallo"].fillna("").astype(str) != ""]["categoria_fallo"].value_counts().to_dict()
        por_tarea = {}
        for t in ["T1", "T3", "T4"]:
            s = est[(est["id_tarea"] == t) & (est["prueba"] == "tarea")]
            por_tarea[t] = _pct(_bool(s["exito_primer_intento"]).mean()) if len(s) else None
        extr = est[_bool(est["exito_esquema"]) == True]
        out[f"{modelo} / {modo}"] = {
            "modelo": modelo, "modo_formato": modo,
            "cuantizacion": str(g["cuantizacion"].iloc[0]), "tamano_param": str(g["tamano_param"].iloc[0]),
            "n_casos": int(g["id_caso"].nunique()), "n_llamadas": int(len(g)), "n_estructuradas": int(len(est)),
            "p_primer_intento": _pct(p1), "p_tras_reintentos": _pct(pf),
            "p3_proyectado": _pct(p1 ** 3) if p1 is not None else None,
            "p7_proyectado": _pct(p1 ** 7) if p1 is not None else None,
            "cumple_umbral_aceptable": bool(p1 is not None and p1 >= UMBRAL_ACEPTABLE),
            "tasa_extraccion": _pct(_bool(extr["requirio_extraccion"]).mean()) if len(extr) else None,
            "p_por_tarea": por_tarea,
            "clasif_p_esquema": _pct(_bool(cl["exito_esquema"]).mean()) if len(cl) else None,
            "clasif_acc_idioma": _pct(_bool(cl_ok["clasif_idioma_ok"]).mean()) if len(cl_ok) else None,
            "clasif_acc_intencion": _pct(_bool(cl_ok["clasif_intencion_ok"]).mean()) if len(cl_ok) else None,
            "clasif_acc_rag": _pct(_bool(cl_ok["clasif_rag_ok"]).mean()) if len(cl_ok) else None,
            "t5_mermaid_valido": _pct(_bool(t5["exito_esquema"]).mean()) if len(t5) else None,
            "t2_tasa_cita": _pct((t2["observacion"] == "cita_fragmento").mean()) if len(t2) else None,
            "ttft_p50_ms": round(ttft.quantile(0.5), 0) if len(ttft) else None,
            "ttft_p95_ms": round(ttft.quantile(0.95), 0) if len(ttft) else None,
            "total_p50_ms": round(tot.quantile(0.5), 0) if len(tot) else None,
            "total_p95_ms": round(tot.quantile(0.95), 0) if len(tot) else None,
            "tokens_por_s_mediana": round(tps.median(), 1) if len(tps) else None,
            "vram_pico_mb": int(vram.max()) if len(vram) else None,
            "calentamiento_ms": str(g["calentamiento_ms"].iloc[0]) if "calentamiento_ms" in g else "",
            "fallos": {k: int(v) for k, v in fallos.items()},
        }
    return out


def _f(x, pct=False):
    if x is None:
        return "n/d"
    return f"{x * 100:.1f}%" if pct else f"{x:g}"


def a_markdown(res, dir_):
    L = [f"# Resumen de la corrida `{os.path.basename(dir_)}`", ""]
    L += ["## Validez de salida estructurada", "",
          "| Configuracion | Cuant. | p primer intento | p tras reintento | Proy. 3 llamadas | Proy. 7 llamadas | Cumple 0.985 | Requirio extraccion |",
          "|---|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        L.append(f"| {k} | {r['cuantizacion']} | {_f(r['p_primer_intento'], 1)} | {_f(r['p_tras_reintentos'], 1)} | "
                 f"{_f(r['p3_proyectado'], 1)} | {_f(r['p7_proyectado'], 1)} | {'si' if r['cumple_umbral_aceptable'] else 'no'} | "
                 f"{_f(r['tasa_extraccion'], 1)} |")
    L += ["", "## Por tarea (validez al primer intento)", "",
          "| Configuracion | T1 investigator | T3 tacticas | T4 evaluador | T5 Mermaid valido | T2 cita fragmento |",
          "|---|---|---|---|---|---|"]
    for k, r in res.items():
        pt = r["p_por_tarea"]
        L.append(f"| {k} | {_f(pt['T1'], 1)} | {_f(pt['T3'], 1)} | {_f(pt['T4'], 1)} | {_f(r['t5_mermaid_valido'], 1)} | {_f(r['t2_tasa_cita'], 1)} |")
    L += ["", "## Clasificador, primer nodo del grafo y sin fallback en ArchIA", "",
          "| Configuracion | Esquema valido | Idioma correcto | Intencion correcta | use_rag correcto |", "|---|---|---|---|---|"]
    for k, r in res.items():
        L.append(f"| {k} | {_f(r['clasif_p_esquema'], 1)} | {_f(r['clasif_acc_idioma'], 1)} | {_f(r['clasif_acc_intencion'], 1)} | {_f(r['clasif_acc_rag'], 1)} |")
    L += ["", "## Latencia y recursos (hardware local controlado)", "",
          "| Configuracion | TTFT p50 | TTFT p95 | Total p50 | Total p95 | Tokens/s | VRAM pico MB | Calentamiento ms |",
          "|---|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        L.append(f"| {k} | {_f(r['ttft_p50_ms'])} | {_f(r['ttft_p95_ms'])} | {_f(r['total_p50_ms'])} | {_f(r['total_p95_ms'])} | "
                 f"{_f(r['tokens_por_s_mediana'])} | {_f(r['vram_pico_mb'])} | {r['calentamiento_ms']} |")
    L += ["", "## Taxonomia de fallos", ""]
    for k, r in res.items():
        L.append(f"- **{k}**: " + (", ".join(f"{c} {n}" for c, n in r["fallos"].items()) or "sin fallos"))
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    a = ap.parse_args()
    # Solo los CSV del runner (<modelo>__<modo>.csv); en la carpeta tambien quedan los del juez y la hoja experta
    archivos = [f for f in glob.glob(os.path.join(a.dir, "*__*.csv")) if not os.path.basename(f).startswith("resumen")]
    if not archivos:
        raise SystemExit(f"No hay CSV en {a.dir}")
    df = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in archivos], ignore_index=True)
    res = resumir(df)
    io.open(os.path.join(a.dir, "resumen.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    io.open(os.path.join(a.dir, "resumen.md"), "w", encoding="utf-8").write(a_markdown(res, a.dir))
    filas = []
    for k, r in res.items():
        filas.append({"configuracion": k, **{c: v for c, v in r.items() if not isinstance(v, dict)}, **{f"p_{t}": v for t, v in r["p_por_tarea"].items()}})
    pd.DataFrame(filas).to_csv(os.path.join(a.dir, "resumen_por_config.csv"), index=False, encoding="utf-8")
    print(a_markdown(res, a.dir))


if __name__ == "__main__":
    main()
