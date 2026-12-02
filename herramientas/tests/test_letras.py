import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from letras import num, rumbo, pesos, entero


class TestLetras(unittest.TestCase):
    def test_num(self):
        self.assertEqual(num("412.098"), "cuatrocientos doce punto cero noventa y ocho")
        self.assertEqual(num("25.00"), "veinticinco")
        self.assertEqual(num("25.02"), "veinticinco punto cero dos")
        self.assertEqual(num("506.870"), "quinientos seis punto ochocientos setenta")
        self.assertEqual(num("2,347,776.770"), "dos millones trescientos cuarenta y siete mil setecientos setenta y seis punto setecientos setenta")

    def test_rumbo(self):
        self.assertEqual(rumbo('S 86°19\'00.25" E'),
                         "Sur ochenta y seis grados diecinueve minutos cero segundos veinticinco centésimas Este")
        self.assertEqual(rumbo('N 05°54\'01.24" W'),
                         "Norte cinco grados cincuenta y cuatro minutos un segundo veinticuatro centésimas Oeste")
        self.assertEqual(rumbo('N 90°00\'00" E'), "Norte noventa grados cero minutos cero segundos Este")

    def test_pesos(self):
        self.assertEqual(pesos("54.85"), "$54.85 (CINCUENTA Y CUATRO PESOS 85/100 MONEDA NACIONAL)")
        self.assertEqual(pesos("1109.80"), "$1,109.80 (MIL CIENTO NUEVE PESOS 80/100 MONEDA NACIONAL)")
        self.assertEqual(pesos("381.01"), "$381.01 (TRESCIENTOS OCHENTA Y UN PESOS 01/100 MONEDA NACIONAL)")
        self.assertEqual(pesos("21.00"), "$21.00 (VEINTIÚN PESOS 00/100 MONEDA NACIONAL)")
        self.assertEqual(entero(100), "cien")


if __name__ == "__main__":
    unittest.main()
