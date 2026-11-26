# -*- coding: utf-8 -*-
"""Validacion del juez automatico contra calificacion experta (rubrica, seccion Procedimiento).

Dos pasos:
  1. muestra: toma una muestra estratificada de respuestas ya calificadas por el juez, ciega
     (sin modelo ni puntaje del juez), y escribe una hoja para que una persona califique.
  2. kappa: lee la hoja calificada a mano y calcula, por eje, la kappa ponderada cuadratica
     y la correlacion de Spearman entre juez y experto. El juez se acepta si kappa >= 0.6 en
     los tres ejes.

Uso:
  python validacion_juez.py muestra --calificaciones ../resultados/<c>/calificaciones.csv \
      --casos ../conjunto_evaluacion/casos.jsonl --corrida ../resultados/<c> --n 30
  python validacion_juez.py kappa --hoja ../resultados/<c>/hoja_experta.xlsx \
      --calificaciones ../resultados/<c>/calificaciones.csv
"""
import argparse
import csv
import glob
import io
import json
import os
import random
from collections import defaultdict

EJES = ("correccion_teorica", "viabilidad", "alineacion")


def kappa_ponderada(a, b, k=6):
    """Kappa de Cohen con pesos cuadraticos para categorias 0..k-1."""
    n = len(a)
    if n == 0:
        return None
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x][y] += 1
    ha = [sum(obs[i]) for i in range(k)]
    hb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = (i - j) ** 2 / (k - 1) ** 2
            num += w * obs[i][j]
            den += w * ha[i] * hb[j] / n
    return None if den == 0 else round(1 - num / den, 3)


def spearman(a, b):
    def rangos(v):
        orden = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[orden[j + 1]] == v[orden[i]]:
                j += 1
            for t in range(i, j + 1):
                r[orden[t]] = (i + j) / 2 + 1
            i = j + 1
        return r
    ra, rb = rangos(a), rangos(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return None if va == 0 or vb == 0 else round(cov / (va * vb), 3)


def ultimas_calificaciones(ruta):
    """Ultima calificacion valida por clave (las reanudaciones del juez agregan filas)."""
    out = {}
    for r in csv.DictReader(io.open(ruta, encoding="utf-8")):
        if not r["error"]:
            out[r["clave"]] = r
    return out


def legible(salida):
    """Presenta un JSON como texto por campos para quien califica; el contenido no cambia.
    Si no es JSON valido, se muestra tal cual."""
    s = (salida or "").strip()
    try:
        d = json.loads(s)
    except (json.JSONDecodeError, ValueError):
        return s
    if isinstance(d, dict) and isinstance(d.get("items"), list) and len(d) == 1:
        d = d["items"]
    if isinstance(d, dict):
        return "\n\n".join(f"{k}:\n{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in d.items())
    if isinstance(d, list):
        bloques = []
        for i, el in enumerate(d, 1):
            if isinstance(el, dict):
                bloques.append(f"[{i}]\n" + "\n".join(
                    f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in el.items()))
            else:
                bloques.append(f"[{i}] {el}")
        return "\n\n".join(bloques)
    return s


def contexto_t2(prompt_usuario):
    import re
    if not prompt_usuario:
        return ""
    m = re.search(r"Retrieved context:\n(.*?)\n\nQuestion:", prompt_usuario, flags=re.S)
    return m.group(1) if m else ""


def muestra(a):
    """Muestra ciega estratificada por TAREA (cuota igual por tarea) y balanceada por MODELO:
    en cada tarea entran todos los modelos presentes y el resto de la cuota rota entre ellos,
    para que la muestra mezcle los SLM y la referencia. El modo y el caso se eligen al azar."""
    cal = list(ultimas_calificaciones(a.calificaciones).values())
    casos = {json.loads(l)["id"]: json.loads(l) for l in io.open(a.casos, encoding="utf-8") if l.strip()}
    salidas = {}
    for f in glob.glob(os.path.join(a.corrida, "*.respuestas.jsonl")):
        for l in io.open(f, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                salidas["|".join([r["id_corrida"], r["modelo"], r["modo_formato"], r["id_caso"], r["etiqueta_llamada"]])] = r
    rng = random.Random(a.semilla)
    tareas = sorted({r["id_tarea"] for r in cal})
    modelos = sorted({r["modelo"] for r in cal})
    cuota_base, sobra = divmod(a.n, len(tareas))
    elegidos, giro = [], 0
    for ti, t in enumerate(tareas):
        cuota = cuota_base + (1 if ti < sobra else 0)
        por_modelo = defaultdict(list)
        for r in cal:
            if r["id_tarea"] == t:
                por_modelo[r["modelo"]].append(r)
        for m in por_modelo:
            rng.shuffle(por_modelo[m])
        orden = modelos[giro % len(modelos):] + modelos[:giro % len(modelos)]
        tomados, usados_caso = [], defaultdict(int)
        while len(tomados) < cuota and any(por_modelo[m] for m in orden):
            for m in orden:
                if len(tomados) >= cuota:
                    break
                if por_modelo[m]:
                    # preferir casos aun no usados en esta tarea, para cubrir mas casos y coberturas
                    por_modelo[m].sort(key=lambda r: usados_caso[r["id_caso"]])
                    r = por_modelo[m].pop(0)
                    usados_caso[r["id_caso"]] += 1
                    tomados.append(r)
        giro += cuota
        elegidos += tomados
    rng.shuffle(elegidos)

    filas = []
    for i, r in enumerate(elegidos, 1):
        c = casos[r["id_caso"]]
        s_ = salidas.get(r["clave"], {})
        filas.append({
            "id_ciego": f"R{i:02d}", "tarea": r["id_tarea"], "idioma": c["idioma"], "pregunta": c["pregunta"],
            "contexto_recuperado_T2": contexto_t2(s_.get("prompt_usuario")) if r["id_tarea"] == "T2" else "",
            "respuesta_referencia": c["respuesta_referencia"],
            "puntos_clave": "\n".join(f"- {p}" for p in c["puntos_clave"]),
            "respuesta_a_calificar": legible(s_.get("salida", "")),
            "correccion_teorica_0a5": "", "viabilidad_0a5": "", "alineacion_0a5": "", "comentario": "",
        })
    columnas = list(filas[0].keys())
    hoja = os.path.join(a.corrida, "hoja_experta.csv")
    llave = os.path.join(a.corrida, "hoja_experta_llave.csv")
    with io.open(hoja, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)
    with io.open(llave, "w", newline="", encoding="utf-8") as fl:
        wl = csv.writer(fl)
        wl.writerow(["id_ciego", "clave", "modelo", "modo_formato", "id_tarea", "cobertura"])
        for f_, r in zip(filas, elegidos):
            wl.writerow([f_["id_ciego"], r["clave"], r["modelo"], r["modo_formato"], r["id_tarea"], r["cobertura"]])
    xlsx = escribir_xlsx(filas, columnas, os.path.join(a.corrida, "hoja_experta.xlsx"), a.rubrica)
    from collections import Counter
    print(f"{len(filas)} respuestas en {hoja} y {xlsx}")
    print("Por tarea:", dict(Counter(r["id_tarea"] for r in elegidos)))
    print("Por modelo:", dict(Counter(r["modelo"] for r in elegidos)))
    print("Por cobertura:", dict(Counter(r["cobertura"] for r in elegidos)))
    print(f"Llave para descifrar (no mostrar a quien califica): {llave}")


def escribir_xlsx(filas, columnas, ruta, rubrica_md=""):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ws = wb.active
    ws.title = "Calificar"
    import re
    # caracteres que XML 1.0 no admite: controles y U+FFFE/U+FFFF (el texto extraido de los PDF trae U+FFFE)
    ILLEGAL_CHARACTERS_RE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
    ws.append(columnas)
    for f in filas:
        ws.append([ILLEGAL_CHARACTERS_RE.sub(" ", f[c]) if isinstance(f[c], str) else f[c] for c in columnas])
    anchos = {"id_ciego": 9, "tarea": 7, "idioma": 7, "pregunta": 40, "contexto_recuperado_T2": 45,
              "respuesta_referencia": 55, "puntos_clave": 45, "respuesta_a_calificar": 75,
              "correccion_teorica_0a5": 13, "viabilidad_0a5": 13, "alineacion_0a5": 13, "comentario": 30}
    cab = PatternFill("solid", fgColor="1F3B63")
    nota = PatternFill("solid", fgColor="FCE4D6")
    for j, c in enumerate(columnas, 1):
        letra = ws.cell(row=1, column=j).column_letter
        ws.column_dimensions[letra].width = anchos.get(c, 15)
        h = ws.cell(row=1, column=j)
        h.font = Font(bold=True, color="FFFFFF")
        h.fill = cab
        h.alignment = Alignment(wrap_text=True, vertical="center")
    for fila in ws.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(wrap_text=True, vertical="top")
        for celda in fila[-4:]:
            celda.fill = nota
    dv = DataValidation(type="whole", operator="between", formula1="0", formula2="5", allow_blank=True,
                        showErrorMessage=True, errorTitle="Puntaje", error="Entero de 0 a 5")
    ws.add_data_validation(dv)
    for c in ("correccion_teorica_0a5", "viabilidad_0a5", "alineacion_0a5"):
        letra = ws.cell(row=1, column=columnas.index(c) + 1).column_letter
        dv.add(f"{letra}2:{letra}{len(filas) + 1}")
    ws.freeze_panes = "B2"
    if rubrica_md and os.path.exists(rubrica_md):
        wr = wb.create_sheet("Rubrica")
        wr.column_dimensions["A"].width = 140
        for linea in io.open(rubrica_md, encoding="utf-8").read().splitlines():
            wr.append([ILLEGAL_CHARACTERS_RE.sub(" ", linea)])
            wr.cell(row=wr.max_row, column=1).alignment = Alignment(wrap_text=True)
    wb.save(ruta)
    return ruta


def leer_hoja(ruta):
    """Lee la hoja calificada en .xlsx o .csv (coma o punto y coma, UTF-8 o Windows-1252)."""
    if ruta.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        wb = load_workbook(ruta, data_only=True)
        ws = wb["Calificar"] if "Calificar" in wb.sheetnames else wb.worksheets[0]
        filas = list(ws.iter_rows(values_only=True))
        cab = [str(c).strip() if c is not None else "" for c in filas[0]]
        return [dict(zip(cab, f)) for f in filas[1:] if any(v not in (None, "") for v in f)]
    crudo = io.open(ruta, "rb").read()
    for cod in ("utf-8-sig", "cp1252"):
        try:
            texto = crudo.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    primera = texto.splitlines()[0] if texto else ""
    sep = ";" if primera.count(";") > primera.count(",") else ","
    return list(csv.DictReader(io.StringIO(texto), delimiter=sep))


def entero(v):
    """Convierte 4, 4.0, '4', '4,0' a entero 0..5; None si esta vacio o no es valido."""
    if v is None:
        return None
    try:
        x = float(str(v).strip().replace(",", "."))
    except ValueError:
        return None
    if not x.is_integer() or not 0 <= x <= 5:
        return None
    return int(x)


def kappa(a):
    cal = ultimas_calificaciones(a.calificaciones)
    llave_ruta = a.llave or os.path.join(os.path.dirname(a.hoja), "hoja_experta_llave.csv")
    llave = {r["id_ciego"]: r for r in csv.DictReader(io.open(llave_ruta, encoding="utf-8"))}
    pares = {e: ([], []) for e in EJES}
    detalle, incompletas = [], []
    for r in leer_hoja(a.hoja):
        idc = str(r.get("id_ciego") or "").strip()
        info = llave.get(idc)
        j = cal.get(info["clave"]) if info else None
        if not j:
            continue
        exp = {e: entero(r.get(f"{e}_0a5")) for e in EJES}
        if any(v is None for v in exp.values()):
            incompletas.append(idc)
            continue
        for e in EJES:
            pares[e][0].append(int(j[e]))
            pares[e][1].append(exp[e])
        detalle.append({"id_ciego": idc, "modelo": info["modelo"], "modo_formato": info["modo_formato"],
                        "id_tarea": info["id_tarea"], "cobertura": info["cobertura"],
                        **{f"juez_{e}": int(j[e]) for e in EJES}, **{f"experto_{e}": exp[e] for e in EJES}})
    n = len(detalle)
    res = {"n": n, "hoja": os.path.basename(a.hoja), "incompletas_o_invalidas": incompletas}
    rng = random.Random(7)
    for e in EJES:
        x, y = pares[e]
        k = kappa_ponderada(x, y)
        # intervalo de confianza del 95% por bootstrap (1000 remuestreos): con n = 30 la kappa es imprecisa
        ks = []
        for _ in range(1000):
            idx = [rng.randrange(n) for _ in range(n)] if n else []
            kb = kappa_ponderada([x[i] for i in idx], [y[i] for i in idx])
            if kb is not None:
                ks.append(kb)
        ks.sort()
        ic = [ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]] if len(ks) >= 40 else None
        res[e] = {"kappa_ponderada": k, "ic95_bootstrap": ic, "spearman": spearman(x, y) if n > 1 else None,
                  "acuerdo_exacto": round(sum(1 for p, q in zip(x, y) if p == q) / n, 3) if n else None,
                  "acuerdo_mas_menos_1": round(sum(1 for p, q in zip(x, y) if abs(p - q) <= 1) / n, 3) if n else None,
                  "media_juez": round(sum(x) / n, 3) if n else None,
                  "media_experto": round(sum(y) / n, 3) if n else None}
    res["juez_aceptado"] = bool(n and all((res[e]["kappa_ponderada"] or 0) >= 0.6 for e in EJES))
    base = os.path.dirname(a.hoja)
    io.open(os.path.join(base, "validacion_juez.json"), "w", encoding="utf-8").write(
        json.dumps(res, ensure_ascii=False, indent=2))
    if detalle:
        with io.open(os.path.join(base, "validacion_juez_detalle.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(detalle[0].keys()))
            w.writeheader()
            w.writerows(detalle)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("muestra")
    m.add_argument("--calificaciones", required=True)
    m.add_argument("--casos", required=True)
    m.add_argument("--corrida", required=True)
    m.add_argument("--n", type=int, default=30)
    m.add_argument("--semilla", type=int, default=2026)
    m.add_argument("--rubrica", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                     "conjunto_evaluacion", "rubrica.md"))
    k = sub.add_parser("kappa")
    k.add_argument("--hoja", required=True)
    k.add_argument("--calificaciones", required=True)
    k.add_argument("--llave", default="")
    a = ap.parse_args()
    muestra(a) if a.cmd == "muestra" else kappa(a)


if __name__ == "__main__":
    main()
