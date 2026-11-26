# -*- coding: utf-8 -*-
"""S17 C2: elige la configuración de recuperación de L12 con la regla prerregistrada en decisiones_S17.json
(antes de calificar nada): máximo acierto (alguna página de oro entregada) en los casos de T1 dentro del corpus del dev
ampliado, con falso contexto en los casos fuera del corpus menor o igual que el de L1 (modo q, k 4, τ 0.05);
desempate: mayor recall de páginas, después menos páginas entregadas, después modo q (sin la llamada extra).
Uso: python c2_elegir_l12_s17.py <malla.json> <salida_eleccion.json>
"""
import io
import json
import sys


def main():
    m = json.load(io.open(sys.argv[1], encoding="utf-8"))
    filas = m["filas"]
    ref = [f for f in filas if f["modo"] == "q" and f["k"] == 4 and abs(f["tau"] - 0.05) < 1e-9][0]
    ok = [f for f in filas if (f["falso_contexto_fuera"] or 0) <= (ref["falso_contexto_fuera"] or 0)]
    eleg = sorted(ok, key=lambda f: (-f["acierto_dentro"], -f["recall_paginas_dentro"], f["paginas_medias_dentro"],
                                     0 if f["modo"] == "q" else 1))[0]
    out = {"regla": __doc__.strip().splitlines()[1:4], "referencia_L1": ref, "elegida": eleg,
           "igual_a_L1": eleg["modo"] == "q" and eleg["k"] == 4 and abs(eleg["tau"] - 0.05) < 1e-9}
    json.dump(out, io.open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out["elegida"], ensure_ascii=False), "igual a L1:", out["igual_a_L1"])


if __name__ == "__main__":
    main()
