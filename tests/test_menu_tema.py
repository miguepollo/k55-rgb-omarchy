import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import unittest
from unittest import mock

from entorno import RAIZ, Entorno
from k55 import cli, config
from k55_omarchy import menu, menujsonc

BIN = os.path.join(RAIZ, "bin")


def ejecutar_cli(*argv):
    salida, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(error):
        try:
            codigo = cli.main(list(argv))
        except SystemExit as e:
            codigo = e.code
    return codigo, salida.getvalue(), error.getvalue()


class PruebasSelectoresTema(Entorno):
    def con_seleccion(self, respuesta):
        vistas = []

        def falso(titulo, opciones):
            vistas.append((titulo, opciones))
            return respuesta

        p = mock.patch.object(menu, "seleccionar", falso)
        p.start()
        self.addCleanup(p.stop)
        return vistas

    def test_las_opciones_tienen_icono_etiqueta_y_hex_separados_por_tabulador(self):
        vistas = self.con_seleccion(None)
        menu.elegir_clave_tema("x", "pista", actual="color4", tema={"accent": "#ad2222", "color4": "#ad2222", "mode": "dark"})
        opciones = vistas[0][1]
        self.assertTrue(all(len(o.split("\t")) == 3 for o in opciones))
        self.assertEqual(opciones[0].split("\t")[1:], [menu.AUTOMATICO, "pista"])
        self.assertEqual([o.split("\t")[1] for o in opciones[1:]], ["accent", "color4"])
        self.assertIn("actual", opciones[2])
        self.assertNotIn("actual", opciones[1])

    def test_devuelve_la_clave_elegida_o_auto(self):
        tema = {"accent": "#ad2222"}
        self.con_seleccion("accent\t#ad2222")
        self.assertEqual(menu.elegir_clave_tema("x", "p", tema=tema), "accent")
        self.con_seleccion("accent")
        self.assertEqual(menu.elegir_clave_tema("x", "p", tema=tema), "accent")
        self.con_seleccion(f"{menu.AUTOMATICO}\tpista")
        self.assertEqual(menu.elegir_clave_tema("x", "p", tema=tema), "auto")
        self.con_seleccion(None)
        self.assertIsNone(menu.elegir_clave_tema("x", "p", tema=tema))

    def test_menu_acento_y_segundo_aplican_y_cancelar_no_cambia_nada(self):
        self.con_seleccion("color4\t#ad2222")
        menu.menu_tema_acento()
        self.assertEqual(config.cargar()["tema"]["acento"], "color4")
        self.con_seleccion("blue\t#ad2222")
        menu.menu_tema_segundo()
        self.assertEqual(config.cargar()["tema"]["segundo"], ["blue"])
        self.con_seleccion(None)
        menu.menu_tema_acento()
        menu.menu_tema_segundo()
        t = config.cargar()["tema"]
        self.assertEqual((t["acento"], t["segundo"]), ("color4", ["blue"]))
        self.con_seleccion(f"{menu.AUTOMATICO}\tx")
        menu.menu_tema_segundo()
        self.assertEqual(config.cargar()["tema"]["segundo"], config.DEFECTOS["tema"]["segundo"])

    def test_el_titulo_pide_el_color_correcto(self):
        vistas = self.con_seleccion(None)
        menu.menu_tema_acento()
        menu.menu_tema_segundo()
        self.assertIn("acento", vistas[0][0].lower())
        self.assertIn("segundo", vistas[1][0].lower())


class PruebasFilasDelMenu(Entorno):
    def setUp(self):
        super().setUp()
        with open(os.path.join(RAIZ, "menu", "k55.jsonc"), encoding="utf-8") as f:
            self.entradas = json.loads(menujsonc.quitar_comentarios("{\n" + f.read() + "\n}"))

    def condicion(self, texto):
        env = {**os.environ, "PATH": f"{BIN}:{os.environ['PATH']}", "K55_CONFIG": config.rutas.CONFIG}
        return subprocess.run(["bash", "-c", texto], env=env, capture_output=True, text=True).returncode

    def hijos(self, prefijo):
        return {k: v for k, v in self.entradas.items() if k.startswith(prefijo + ".") and k.count(".") == prefijo.count(".") + 1}

    def test_cada_accion_k55_tema_del_menu_se_ejecuta_de_verdad(self):
        acciones_tema = [(k, e["action"]) for k, e in self.entradas.items() if e.get("action", "").startswith("k55 tema")]
        self.assertGreaterEqual(len(acciones_tema), 12)
        for id, accion in acciones_tema:
            codigo, _, error = ejecutar_cli(*shlex.split(accion)[1:])
            self.assertEqual(codigo, 0, f"{id}: {accion}: {error}")

    def test_las_acciones_de_menu_apuntan_a_selectores_que_existen(self):
        for id, e in self.entradas.items():
            for sub in re.findall(r"k55-omarchy ([\w-]+)", e.get("action", "")):
                self.assertIn(sub, menu.ACCIONES, id)

    def test_con_la_configuracion_por_defecto_solo_los_valores_por_defecto_estan_marcados(self):
        config.asegurar()
        for grupo, normal in (("k55.tema.sat", "normal"), ("k55.tema.piso", "normal")):
            filas = self.hijos(grupo)
            self.assertEqual(len(filas), 5)
            marcadas = [k for k, e in filas.items() if self.condicion(e["checked"]) == 0]
            self.assertEqual(marcadas, [f"{grupo}.{normal}"])
        self.assertEqual(self.condicion(self.entradas["k55.tema.invertir"]["checked"]), 1)

    def test_cada_preset_se_marca_al_aplicarse_y_los_demas_no(self):
        config.asegurar()
        for grupo, campo in (("k55.tema.sat", "sat"), ("k55.tema.piso", "piso")):
            for id, e in self.hijos(grupo).items():
                codigo, _, _ = ejecutar_cli(*shlex.split(e["action"])[1:])
                self.assertEqual(codigo, 0)
                marcadas = [k for k, f in self.hijos(grupo).items() if self.condicion(f["checked"]) == 0]
                self.assertEqual(marcadas, [id], f"tras {e['action']}")

    def test_una_config_editada_a_mano_tambien_marca_el_preset(self):
        os.makedirs(os.path.dirname(config.rutas.CONFIG), exist_ok=True)
        with open(config.rutas.CONFIG, "w") as f:
            f.write("[tema]\nsat = 2\npiso = 0\n")
        self.assertEqual(self.condicion(self.entradas["k55.tema.sat.fuerte"]["checked"]), 0)
        self.assertEqual(self.condicion(self.entradas["k55.tema.piso.ninguno"]["checked"]), 0)
        self.assertEqual(self.condicion(self.entradas["k55.tema.sat.normal"]["checked"]), 1)

    def test_invertir_alterna_su_marca(self):
        config.asegurar()
        accion = shlex.split(self.entradas["k55.tema.invertir"]["action"])[1:]
        ejecutar_cli(*accion)
        self.assertEqual(self.condicion(self.entradas["k55.tema.invertir"]["checked"]), 0)
        ejecutar_cli(*accion)
        self.assertEqual(self.condicion(self.entradas["k55.tema.invertir"]["checked"]), 1)


if __name__ == "__main__":
    unittest.main()
