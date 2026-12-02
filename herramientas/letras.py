"""Conversión de números, rumbos, distancias e importes a las expresiones en letras de un instrumento notarial.

Ejemplos:
    num("412.098")            -> "cuatrocientos doce punto cero noventa y ocho"
    num("25.00")              -> "veinticinco"
    rumbo('S 86°19\'00.25" E') -> "Sur ochenta y seis grados diecinueve minutos cero segundos veinticinco centésimas Este"
    pesos("1109.80")          -> "$1,109.80 (MIL CIENTO NUEVE PESOS 80/100 MONEDA NACIONAL)"

`cuadro_en_letras(lados, superficie, importe, encabezado)` arma un párrafo completo de descripción por
rumbos y distancias a partir de un cuadro de construcción (lista de dicts con EST, PV, RUMBO, DISTANCIA y,
opcionalmente, Colindancia).

Antes de usar este generador para textos nuevos, valídalo reproduciendo LETRA POR LETRA los textos que ya
estén aprobados en tu proyecto (ver docs/METODOLOGIA.md, lecciones aprendidas).
"""
import re
from decimal import Decimal

U = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce",
     "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno",
     "veintidós", "veintitrés", "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho",
     "veintinueve"]
DEC = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
CEN = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos", "seiscientos", "setecientos",
       "ochocientos", "novecientos"]


def _c99(n):
    if n < 30:
        return U[n]
    d, u = divmod(n, 10)
    return DEC[d] + (" y " + U[u] if u else "")


def _c999(n):
    if n == 100:
        return "cien"
    c, r = divmod(n, 100)
    return " ".join(x for x in [CEN[c], _c99(r) if r else ""] if x)


def entero(n):
    """Entero en letras (minúsculas): 1109 -> 'mil ciento nueve'."""
    if n == 0:
        return "cero"
    m, r = divmod(n, 1000000)
    k, u = divmod(r, 1000)
    out = []
    if m:
        out.append("un millón" if m == 1 else _c999(m) + " millones")
    if k:
        out.append("mil" if k == 1 else _c999(k) + " mil")
    if u:
        out.append(_c999(u))
    return " ".join(out)


def num(s):
    """Número con decimales: la parte decimal se lee como entero, con 'cero' por cada cero inicial;
    si la parte decimal es cero, se omite."""
    s = str(s).replace(",", "")
    e, d = (s.split(".") + [""])[:2]
    w = entero(int(e))
    if d and int(d):
        lead = len(d) - len(d.lstrip("0"))
        w += " punto " + " ".join(["cero"] * lead + [entero(int(d))])
    return w


def rumbo(r):
    m = re.match(r"([NS])\s*(\d+)°\s*(\d+)'\s*(\d+)(?:\.(\d+))?\"\s*([EWO])",
                 r.replace("%%d", "°").replace("´", "'").replace("''", '"'))
    if not m:
        raise ValueError(f"Rumbo no reconocido: {r}")
    ns, g, mi, se, ce, ew = m.groups()
    g, mi, se = int(g), int(mi), int(se)
    partes = ["Norte" if ns == "N" else "Sur",
              "un grado" if g == 1 else entero(g) + " grados",
              "un minuto" if mi == 1 else entero(mi) + " minutos",
              "un segundo" if se == 1 else entero(se) + " segundos"]
    if ce is not None:
        partes.append(entero(int(ce)) + (" centésimas" if len(ce) == 2 else " décimas"))
    partes.append("Este" if ew == "E" else "Oeste")
    return " ".join(partes)


def pesos(v):
    v = Decimal(str(v).replace(",", "").replace("$", ""))
    e = int(v); c = int((v - e) * 100)
    t = entero(e).upper()
    t = re.sub(r"\bVEINTIUNO$", "VEINTIÚN", t)
    t = re.sub(r"\bUNO$", "UN", t)
    t = t.replace("UNO MIL", "UN MIL")
    sufijo = "DE PESOS" if e and e % 1000000 == 0 else "PESOS"
    return f"${e:,}.{c:02d} ({t} {sufijo} {c:02d}/100 MONEDA NACIONAL)"


def vertice(n):
    return f"{entero(int(n))} ({n})"


def cuadro_en_letras(lados, superficie, importe_en_letras, encabezado, con_colindancias=True):
    partes = []
    for i, s in enumerate(lados):
        c = f", colindando con {s['Colindancia']}" if con_colindancias and s.get("Colindancia") else ""
        partes.append(f"{'Del' if i == 0 else 'del'} punto vértice {vertice(s['EST'])}, con rumbo astronómico "
                      f"{rumbo(s['RUMBO'])}, y distancia de {num(s['DISTANCIA'])} ({s['DISTANCIA']}) metros, "
                      f"se llega al punto vértice {vertice(s['PV'])}{c}")
    return (encabezado + "; ".join(partes) +
            f"; y cierra el perímetro con una superficie de {num(superficie)} ({superficie}) metros cuadrados; "
            f"el cual posee un valor catastral por la cantidad de {importe_en_letras}.")
