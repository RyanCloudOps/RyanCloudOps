"""Pruebas de update_streak.key, que decide si hay que regenerar el panel. Uso: python -m unittest discover tools"""
import unittest

from update_streak import key

# [fecha, día de la semana (0 = domingo), contribuciones, nivel]
DAYS = [["2026-12-20", 0, 0, 0], ["2026-12-21", 1, 3, 2]]

class Key(unittest.TestCase):
    def test_dia_vacio_no_cambia(self):
        self.assertEqual(key(3, DAYS), key(3, DAYS + [["2026-12-22", 2, 0, 0]]))

    def test_contribucion_nueva_cambia(self):
        self.assertNotEqual(key(3, DAYS), key(4, DAYS + [["2026-12-22", 2, 1, 1]]))

    def test_semana_nueva_cambia(self):
        self.assertNotEqual(key(3, DAYS), key(3, DAYS + [["2026-12-27", 0, 0, 0]]))

if __name__ == "__main__": unittest.main()
