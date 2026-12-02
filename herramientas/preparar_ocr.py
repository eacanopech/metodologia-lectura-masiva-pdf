"""Paso 2 del flujo: convierte cada página de un PDF en imagen, le aplica OCR y la clasifica.

Uso:
    python preparar_ocr.py ARCHIVO.pdf CARPETA_SALIDA --config config.json [--dpi 300] [--hilos 2]

- Renderiza la página completa con pdftoppm (no extrae la imagen incrustada).
- OCR con Tesseract (modo --psm 6, idioma de la configuración).
- Guarda el texto por página en CARPETA_SALIDA/_evidencia/ocr/ (caché: si existe, no se repite).
- Clasifica cada página según palabras clave y extrae la identidad con una expresión regular.
- Escribe CARPETA_SALIDA/ocr_paginas.json con huella SHA-256 del PDF.

La identidad se toma del CONTENIDO de la página, nunca de su número.
"""
import argparse, hashlib, json, os, re, subprocess, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def normalizar(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper()


def paginas(pdf):
    salida = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", salida).group(1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf"); ap.add_argument("salida")
    ap.add_argument("--config", required=True)
    ap.add_argument("--dpi", default="300"); ap.add_argument("--hilos", type=int, default=2)
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    pdf, out = Path(a.pdf), Path(a.salida)
    (out / "_evidencia" / "ocr").mkdir(parents=True, exist_ok=True)
    (out / "_evidencia" / "pag").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    if cfg.get("tessdata"):
        env["TESSDATA_PREFIX"] = cfg["tessdata"]
    lang = cfg.get("idioma_ocr", "spa")

    def ocr(i):
        txt = out / "_evidencia" / "ocr" / f"p-{i:03d}.txt"
        if txt.exists():
            return txt.read_text(encoding="utf-8")
        png = out / "_evidencia" / "pag" / f"p-{i:03d}"
        subprocess.run(["pdftoppm", "-r", a.dpi, "-gray", "-png", "-f", str(i), "-l", str(i),
                        "-singlefile", str(pdf), str(png)], check=True)
        t = subprocess.run(["tesseract", str(png) + ".png", "-", "-l", lang, "--psm", "6"],
                           capture_output=True, text=True, env=env).stdout
        txt.write_text(t, encoding="utf-8")
        return t

    n = paginas(pdf)
    with ThreadPoolExecutor(a.hilos) as ex:
        textos = list(ex.map(ocr, range(1, n + 1)))

    resultado = []
    for i, t in enumerate(textos, 1):
        T = normalizar(t)
        tipo = "otro"
        for nombre, claves in cfg["tipos_de_pagina"].items():  # el orden importa: el primero que coincida
            if any(normalizar(c) in T for c in claves):
                tipo = nombre
                break
        m = re.search(cfg["regex_identidad"], T)
        extra = {k: (re.search(rx, T).group(1) if re.search(rx, T) else "")
                 for k, rx in cfg.get("regex_campos", {}).items()}
        resultado.append(dict(pagina=i, tipo=tipo, identidad=m.group(1) if m else "", **extra))

    sin_identidad = [p["pagina"] for p in resultado if not p["identidad"]]
    json.dump(dict(pdf=pdf.name, sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(), paginas=n,
                   paginas_sin_identidad=sin_identidad, clasificacion=resultado),
              open(out / "ocr_paginas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"páginas {n} · sin identidad {sin_identidad}")


if __name__ == "__main__":
    main()
