"""Paso 4 del flujo: coteja tablas escaneadas contra los datos esperados, campo por campo.

Uso:
    python cotejo_tabla.py CARPETA_SALIDA --config config.json --esperado esperado.json

Requiere haber corrido antes preparar_ocr.py sobre la misma CARPETA_SALIDA.

- Toma las páginas clasificadas con el tipo `cfg["tabla"]["tipo_de_pagina"]`.
- Lee cada tabla celda por celda (celdas.py) y guarda la lectura en _evidencia/celdas/ (caché).
- Compara cada renglón i con el renglón i esperado del mismo expediente (identidad leída del contenido),
  normalizando cada columna según la configuración: "digitos" (solo dígitos) o "rumbo" (dígitos y N/S/E/W).
- Escribe cotejo.json y cotejo.xlsx (si openpyxl está instalado) con las diferencias.

Toda diferencia es candidata a REVISIÓN VISUAL: el OCR propone, la persona o el agente confirma mirando la
imagen. Las diferencias confirmadas se resuelven según el contrato documental (AGENTS.md §0).
"""
import argparse, json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import celdas  # noqa: E402

NORMAS = {
    "digitos": lambda s: re.sub(r"\D", "", s or ""),
    "rumbo": lambda s: re.sub(r"[^0-9NSEW]", "", (s or "").upper().replace("O", "0")),
    "texto": lambda s: re.sub(r"\s+", " ", (s or "").strip().upper()),
}


def _leer(args):
    png, destino, t = args
    if not Path(destino).exists():
        r = celdas.extraer(png, t["columnas"], t.get("listas_blancas"), t.get("lista_blanca_pie"))
        Path(destino).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("salida"); ap.add_argument("--config", required=True); ap.add_argument("--esperado", required=True)
    ap.add_argument("--procesos", type=int, default=2)
    a = ap.parse_args()
    out = Path(a.salida)
    cfg = json.load(open(a.config, encoding="utf-8")); t = cfg["tabla"]
    esperado = json.load(open(a.esperado, encoding="utf-8"))
    ocr = json.load(open(out / "ocr_paginas.json", encoding="utf-8"))
    (out / "_evidencia" / "celdas").mkdir(parents=True, exist_ok=True)
    pags = [p for p in ocr["clasificacion"] if p["tipo"] == t["tipo_de_pagina"]]
    trabajos = [(str(out / "_evidencia" / "pag" / f"p-{p['pagina']:03d}.png"),
                 str(out / "_evidencia" / "celdas" / f"p-{p['pagina']:03d}.json"), t) for p in pags]
    with ProcessPoolExecutor(a.procesos) as ex:
        list(ex.map(_leer, trabajos))

    cols = t["columnas_a_comparar"]          # {"nombre": [indice_columna, "norma"]}
    ancla = t["columna_ancla"]                # índice de una columna que siempre trae dato en filas de datos
    inc, resumen = [], []
    vistos = set()
    for p in pags:
        ident = p["identidad"]
        if ident in vistos:
            inc.append(dict(identidad=ident, pagina=p["pagina"], campo="identidad", leido="página repetida", esperado=""))
        vistos.add(ident)
        e = esperado.get(ident)
        if e is None:
            inc.append(dict(identidad=ident, pagina=p["pagina"], campo="identidad", leido=ident, esperado="(no existe)"))
            continue
        r = json.load(open(out / "_evidencia" / "celdas" / f"p-{p['pagina']:03d}.json", encoding="utf-8"))
        filas = [f for f in r.get("filas", []) if len(NORMAS["digitos"](f[ancla])) >= t.get("digitos_minimos_ancla", 1)]
        filas = filas[-len(e["filas"]):] if len(filas) > len(e["filas"]) else filas  # descarta renglones iniciales sin dato
        if len(filas) != len(e["filas"]):
            inc.append(dict(identidad=ident, pagina=p["pagina"], campo="número de renglones",
                            leido=str(len(filas)), esperado=str(len(e["filas"]))))
        ok = 0
        for i, (fila_leida, fila_esp) in enumerate(zip(filas, e["filas"]), 1):
            for nombre, (idx, norma) in cols.items():
                f = NORMAS[norma]
                if f(fila_leida[idx]) != f(fila_esp[nombre]):
                    inc.append(dict(identidad=ident, pagina=p["pagina"], campo=f"{nombre} renglón {i}",
                                    leido=fila_leida[idx], esperado=fila_esp[nombre]))
                else:
                    ok += 1
        if "pie" in e:
            leido = " ".join(r.get("pie", []))
            if NORMAS["digitos"](e["pie"]) not in NORMAS["digitos"](leido):
                inc.append(dict(identidad=ident, pagina=p["pagina"], campo="pie", leido=leido, esperado=e["pie"]))
            else:
                ok += 1
        resumen.append(dict(identidad=ident, pagina=p["pagina"], campos_que_coinciden=ok))
    faltan = sorted(set(esperado) - vistos)
    json.dump(dict(incidencias=inc, resumen=resumen, esperados_sin_pagina=faltan),
              open(out / "cotejo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Diferencias"
        ws.append(["Identidad", "Página", "Campo", "Leído (OCR)", "Esperado", "Revisión visual"])
        for x in inc:
            ws.append([x["identidad"], x["pagina"], x["campo"], x["leido"], x["esperado"], "PENDIENTE"])
        ws2 = wb.create_sheet("Resumen"); ws2.append(["Identidad", "Página", "Campos que coinciden"])
        for x in resumen:
            ws2.append([x["identidad"], x["pagina"], x["campos_que_coinciden"]])
        wb.save(out / "cotejo.xlsx")
    except ImportError:
        pass
    print(f"tablas {len(pags)} · diferencias {len(inc)} · campos que coinciden "
          f"{sum(x['campos_que_coinciden'] for x in resumen)} · esperados sin página {faltan}")


if __name__ == "__main__":
    main()
