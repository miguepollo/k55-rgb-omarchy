import json
import os
import re
import subprocess
import unittest
from unittest import mock

from entorno import RAIZ, Entorno
from k55 import config
from k55_omarchy import menu, menujsonc

BIN = os.path.join(RAIZ, "bin")


class PruebasSelectores(Entorno):
    def setUp(self):
        super().setUp()
        self.avisos = []
        p = mock.patch.object(menu, "notificar", lambda texto, urgencia="normal", **kw: self.avisos.append((urgencia, texto)))
        p.start()
        self.addCleanup(p.stop)

    def con_respuestas(self, seleccion=(), texto=()):
        s, t = iter(seleccion), iter(texto)
        for nombre, it in (("seleccionar", s), ("pedir_texto", t)):
            p = mock.patch.object(menu, nombre, lambda *a, _it=it, **k: next(_it, None))
            p.start()
            self.addCleanup(p.stop)

    def test_elegir_un_preset_devuelve_su_hex(self):
        self.con_respuestas(["●\tVerde\t#00ff00".split("\t", 1)[1]])
        self.assertEqual(menu.elegir_color("x", tema={}), "#00ff00")

    def test_elegir_color_del_tema(self):
        self.con_respuestas(["accent\t#ad2222"])
        self.assertEqual(menu.elegir_color("x", tema={"accent": "#ad2222"}), "#ad2222")

    def test_escribir_hex_valido_e_invalido(self):
        self.con_respuestas([menu.ESCRIBIR_HEX], ["FF8800"])
        self.assertEqual(menu.elegir_color("x", tema={}), "#ff8800")
        self.con_respuestas([menu.ESCRIBIR_HEX], ["rojo"])
        self.assertIsNone(menu.elegir_color("x", tema={}))
        self.assertEqual(self.avisos[-1][0], "critical")

    def test_cancelar_no_cambia_nada(self):
        self.con_respuestas([None])
        menu.menu_fijo()
        self.assertEqual(config.cargar()["general"]["modo"], "tema")

    def test_menu_fijo_aplica_el_modo(self):
        self.con_respuestas(["Azul\t#0040ff"])
        menu.menu_fijo()
        cfg = config.cargar()
        self.assertEqual((cfg["general"]["modo"], cfg["fijo"]["color"]), ("fijo", "#0040ff"))

    def test_menu_degradado_pide_dos_colores(self):
        self.con_respuestas(["Rojo\t#ff0000", "Cian\t#00ffff"])
        menu.menu_degradado()
        cfg = config.cargar()
        self.assertEqual(cfg["general"]["modo"], "degradado")
        self.assertEqual((cfg["degradado"]["desde"], cfg["degradado"]["hasta"]), ("#ff0000", "#00ffff"))

    def test_degradado_cancelado_a_medias_no_cambia_nada(self):
        self.con_respuestas(["Rojo\t#ff0000", None])
        menu.menu_degradado()
        self.assertEqual(config.cargar()["general"]["modo"], "tema")

    def test_restaurar_pide_confirmacion(self):
        config.actualizar(lambda c: c["general"].update(brillo=10))
        self.con_respuestas(["No, cancelar"])
        menu.menu_restaurar()
        self.assertEqual(config.cargar()["general"]["brillo"], 10)
        self.con_respuestas(["Sí, restaurar los ajustes por defecto"])
        menu.menu_restaurar()
        self.assertEqual(config.cargar()["general"]["brillo"], 100)


class PruebasFragmento(Entorno):
    def setUp(self):
        super().setUp()
        with open(os.path.join(RAIZ, "menu", "k55.jsonc"), encoding="utf-8") as f:
            self.entradas = json.loads(menujsonc.quitar_comentarios("{\n" + f.read() + "\n}"))

    def condicion(self, texto):
        env = {**os.environ, "PATH": f"{BIN}:{os.environ['PATH']}", "K55_CONFIG": config.rutas.CONFIG}
        return subprocess.run(["bash", "-c", texto], env=env, capture_output=True, text=True)

    def test_las_condiciones_se_ejecutan_sin_errores_de_shell(self):
        config.asegurar()
        n = 0
        for id, e in self.entradas.items():
            for campo in ("when", "checked"):
                if campo in e:
                    r = self.condicion(e[campo])
                    self.assertIn(r.returncode, (0, 1), f"{id}.{campo}: {r.stderr}")
                    n += 1
        self.assertGreater(n, 10)

    def test_checked_refleja_la_configuracion(self):
        config.asegurar()
        config.actualizar(lambda c: c["general"].update(brillo=75, modo="fijo"))
        self.assertEqual(self.condicion(self.entradas["k55.brillo.p75"]["checked"]).returncode, 0)
        self.assertEqual(self.condicion(self.entradas["k55.brillo.p50"]["checked"]).returncode, 1)
        self.assertEqual(self.condicion(self.entradas["k55.modo.fijo"]["checked"]).returncode, 0)
        self.assertEqual(self.condicion(self.entradas["k55.modo.tema"]["checked"]).returncode, 1)
        config.actualizar(lambda c: c["general"].update(hardware=True))
        self.assertEqual(self.condicion(self.entradas["k55.modo.fijo"]["checked"]).returncode, 1)
        self.assertEqual(self.condicion(self.entradas["k55.software"]["when"]).returncode, 0)
        self.assertEqual(self.condicion(self.entradas["k55.hardware"]["when"]).returncode, 1)

    def test_las_acciones_usan_comandos_que_existen(self):
        comandos = set()
        for e in self.entradas.values():
            for trozo in re.split(r";|&&", e.get("action", "")):
                if trozo.strip():
                    comandos.add(trozo.split()[0])
        self.assertLessEqual(comandos, {"k55", "k55-omarchy", "omarchy-menu"})
        for sub in re.findall(r"k55-omarchy ([\w-]+)", json.dumps(self.entradas)):
            self.assertIn(sub, menu.ACCIONES)


if __name__ == "__main__":
    unittest.main()
