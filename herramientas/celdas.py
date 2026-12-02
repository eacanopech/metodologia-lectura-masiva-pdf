"""Lee una tabla escaneada CELDA POR CELDA.

Detecta la rejilla (líneas horizontales y verticales) con OpenCV, recorta cada celda y le aplica OCR por
separado (Tesseract --psm 7, una línea, con lista blanca de caracteres por columna). Es mucho más confiable
que el OCR de página completa para tablas numéricas (cuadros de construcción, estados de cuenta, etc.).

Uso como módulo:
    from celdas import extraer
    r = extraer("pagina.png", columnas=7, listas_blancas=[...])
    r["filas"]  -> lista de filas, cada una con `columnas` valores de texto
    r["pie"]    -> texto de los renglones de una sola celda (p. ej. "SUPERFICIE = 330.038 M2")

Uso en línea de comandos (diagnóstico):
    python celdas.py pagina.png 7
"""
import json, os, subprocess, sys

import cv2
import numpy as np


def _lineas(mascara, eje, fraccion_minima):
    suma = mascara.sum(axis=eje) / 255.0
    idx = np.where(suma > fraccion_minima * mascara.shape[eje])[0]
    grupos = []
    for i in idx:
        if grupos and i - grupos[-1][-1] <= 3:
            grupos[-1].append(i)
        else:
            grupos.append([i])
    return [int(np.mean(g)) for g in grupos]


def _ocr_celda(img, lista_blanca, idioma="eng"):
    img = cv2.copyMakeBorder(img, 15, 15, 15, 15, cv2.BORDER_CONSTANT, value=255)
    ok, buf = cv2.imencode(".png", img)
    cfg = ["--psm", "7"] + (["-c", f"tessedit_char_whitelist={lista_blanca}"] if lista_blanca else [])
    r = subprocess.run(["tesseract", "stdin", "stdout", "-l", idioma] + cfg, input=buf.tobytes(),
                       capture_output=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    return r.stdout.decode("utf-8", "ignore").strip()


def extraer(png, columnas, listas_blancas=None, lista_pie=None, idioma="eng"):
    g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
    if g is None:
        return {"error": "no se pudo abrir la imagen"}
    bw = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    H, W = bw.shape
    horiz = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (W // 8, 1)))
    ys = _lineas(horiz, 1, 0.3)
    if len(ys) < 3:
        return {"error": "no se detectó una tabla"}
    listas_blancas = listas_blancas or [""] * columnas
    filas, pie = [], []
    for a, b in zip(ys[:-1], ys[1:]):
        if b - a < 25:
            continue
        franja = bw[a + 3:b - 3]
        vert = cv2.morphologyEx(franja, cv2.MORPH_OPEN,
                                cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(5, (b - a) // 2))))
        cx = _lineas(vert, 0, 0.6)
        if len(cx) >= columnas + 1:
            cx = cx[:columnas + 1]
            filas.append([_ocr_celda(g[a + 4:b - 4, cx[i] + 5:cx[i + 1] - 5], listas_blancas[i], idioma)
                          for i in range(columnas)])
        elif 2 <= len(cx) <= 3 and b - a < 150:
            pie.append(_ocr_celda(g[a + 4:b - 4, cx[0] + 5:cx[1] - 5], lista_pie, idioma))
    return {"filas": filas, "pie": [p for p in pie if p]}


if __name__ == "__main__":
    print(json.dumps(extraer(sys.argv[1], int(sys.argv[2])), ensure_ascii=False, indent=1))
