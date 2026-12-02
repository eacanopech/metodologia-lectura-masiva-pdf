"""Crea un PDF ficticio de 4 páginas (2 expedientes: hoja de presentación + cuadro de construcción)
para probar las herramientas. Los datos son inventados."""
import json
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

aqui = Path(__file__).parent
esp = json.load(open(aqui / "esperado_ejemplo.json", encoding="utf-8"))
c = canvas.Canvas(str(aqui / "ejemplo.pdf"), pagesize=letter)
W, H = letter
for ident, e in esp.items():
    c.setFont("Helvetica-Bold", 14); c.drawString(72, H - 90, "CERTIFICADO DE MEDIDAS Y COLINDANCIAS")
    c.setFont("Helvetica", 12); c.drawString(72, H - 120, f"FOLIO {ident}")
    c.drawString(72, H - 150, "Documento ficticio para pruebas.")
    c.showPage()
    c.setFont("Helvetica-Bold", 12); c.drawString(72, H - 80, f"CUADRO DE CONSTRUCCION DEL FOLIO {ident}")
    xs = [60, 100, 140, 270, 340, 370, 460, 552]
    y = H - 110; alto = 20
    filas = [["EST", "PV", "RUMBO", "DISTANCIA", "V", "Y", "X"]] + \
            [[f["EST"], f["PV"], f["RUMBO"], f["DISTANCIA"], f["PV"], f["Y"], f["X"]] for f in e["filas"]]
    c.setFont("Helvetica", 9)
    for fila in filas:
        for x0, x1, v in zip(xs[:-1], xs[1:], fila):
            c.rect(x0, y - alto, x1 - x0, alto); c.drawCentredString((x0 + x1) / 2, y - 14, v)
        y -= alto
    c.rect(xs[0], y - alto, xs[-1] - xs[0], alto); c.drawCentredString((xs[0] + xs[-1]) / 2, y - 14, e["pie"])
    c.showPage()
c.save(); print("ejemplo.pdf creado")
