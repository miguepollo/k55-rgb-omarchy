import json
import os
import unittest

from entorno import RAIZ
from k55_omarchy import menujsonc

FRAGMENTO = open(os.path.join(RAIZ, "menu", "k55.jsonc"), encoding="utf-8").read()
SOLO_COMENTARIOS = "{\n  // Extend the menu.\n  //\n  // \"personal\": {\"icon\":\"x\"},\n}\n"
CON_ENTRADA_SIN_COMA = '{\n  "personal": {"icon":"x","label":"Mio"}\n}\n'
CON_ENTRADA_Y_COMA = '{\n  "personal": {"icon":"x","label":"Mio"},\n}\n'


def entradas(texto):
    return json.loads(menujsonc.quitar_comentarios(texto))


class PruebasMenuJsonc(unittest.TestCase):
    def test_inserta_en_fichero_solo_con_comentarios_y_vuelve_identico(self):
        nuevo = menujsonc.insertar(SOLO_COMENTARIOS, FRAGMENTO)
        self.assertTrue(menujsonc.es_valido(nuevo))
        self.assertIn("k55.brillo.subir", entradas(nuevo))
        self.assertEqual(menujsonc.quitar(nuevo), SOLO_COMENTARIOS)

    def test_es_idempotente(self):
        una = menujsonc.insertar(SOLO_COMENTARIOS, FRAGMENTO)
        dos = menujsonc.insertar(una, FRAGMENTO)
        self.assertEqual(una, dos)
        self.assertEqual(una.count("BEGIN k55"), 1)

    def test_respeta_entradas_ajenas_con_y_sin_coma_final(self):
        for original in (CON_ENTRADA_SIN_COMA, CON_ENTRADA_Y_COMA):
            nuevo = menujsonc.insertar(original, FRAGMENTO)
            datos = entradas(nuevo)
            self.assertEqual(datos["personal"]["label"], "Mio")
            self.assertIn("k55", datos)
            quitado = menujsonc.quitar(nuevo)
            self.assertTrue(menujsonc.es_valido(quitado))
            self.assertEqual(entradas(quitado), {"personal": {"icon": "x", "label": "Mio"}})

    def test_fichero_inexistente_o_vacio(self):
        nuevo = menujsonc.insertar("", FRAGMENTO)
        self.assertIn("k55", entradas(nuevo))

    def test_es_valido_rechaza_json_roto(self):
        self.assertFalse(menujsonc.es_valido('{"a": }'))

    def test_todas_las_entradas_del_fragmento_tienen_icono_y_texto(self):
        datos = entradas(menujsonc.insertar(SOLO_COMENTARIOS, FRAGMENTO))
        for id, e in datos.items():
            self.assertTrue(e["icon"] and e["label"], id)
            if "action" not in e:
                self.assertTrue(any(o.startswith(id + ".") for o in datos) or id == "k55", id)


if __name__ == "__main__":
    unittest.main()
