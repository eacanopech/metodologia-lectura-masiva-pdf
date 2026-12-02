"""Prepara imágenes para la REVISIÓN VISUAL: junta recortes de varias páginas en una sola imagen.

Uso:
    python recortes.py CARPETA_SALIDA --paginas 3,7,12 --caja 0.04,0.11,0.96,0.62 --por-imagen 2

--caja: fracciones (izquierda, arriba, derecha, abajo) de la página que se recortan.
Las imágenes quedan en CARPETA_SALIDA/_evidencia/revision/ con la página anotada en la esquina.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("salida"); ap.add_argument("--paginas", required=True)
    ap.add_argument("--caja", default="0,0,1,1"); ap.add_argument("--por-imagen", type=int, default=2)
    ap.add_argument("--ancho", type=int, default=1400)
    a = ap.parse_args()
    out = Path(a.salida); dest = out / "_evidencia" / "revision"; dest.mkdir(parents=True, exist_ok=True)
    l, t, r, b = map(float, a.caja.split(","))
    pags = [int(x) for x in a.paginas.split(",")]
    for k in range(0, len(pags), a.por_imagen):
        tiles = []
        for p in pags[k:k + a.por_imagen]:
            im = Image.open(out / "_evidencia" / "pag" / f"p-{p:03d}.png").convert("L")
            w, h = im.size
            c = im.crop((int(w * l), int(h * t), int(w * r), int(h * b))); c.thumbnail((a.ancho, a.ancho))
            ImageDraw.Draw(c).text((8, 8), f"pag {p}", fill=0); tiles.append(c)
        W = max(x.size[0] for x in tiles); H = sum(x.size[1] for x in tiles) + 10 * len(tiles)
        lienzo = Image.new("L", (W, H), 255); y = 0
        for x in tiles:
            lienzo.paste(x, (0, y)); y += x.size[1] + 10
        nombre = dest / f"revision_{pags[k]:03d}.jpg"; lienzo.save(nombre, quality=85); print(nombre)


if __name__ == "__main__":
    main()
