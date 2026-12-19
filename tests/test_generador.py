import json
import os
import sys
import unittest

from entorno import RAIZ
from k55 import efectos
from k55_omarchy import menujsonc

sys.path.insert(0, os.path.join(RAIZ, "tools"))
import generar_menu


class PruebasGeneradorMenu(unittest.TestCase):
    def test_el_fragmento_del_repo_esta_al_dia(self):
        with open(os.path.join(RAIZ, "menu", "k55.jsonc"), encoding="utf-8") as f:
            self.assertEqual(f.read(), generar_menu.generar(), "ejecuta: python3 tools/generar_menu.py")

    def test_cada_efecto_animado_tiene_su_fila(self):
        datos = json.loads(menujsonc.quitar_comentarios("{\n" + generar_menu.generar() + "\n}"))
        for nombre, e in efectos.cargar().items():
            if e.animado:
                self.assertIn(f"k55.modo.efectos.{nombre}", datos)
                self.assertEqual(datos[f"k55.modo.efectos.{nombre}"]["action"], f"k55 modo {nombre}")


if __name__ == "__main__":
    unittest.main()
