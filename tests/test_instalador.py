import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from entorno import RAIZ
from k55_omarchy import localizar, menujsonc

MENU_ORIGINAL = """{
  // Mi menú de siempre
  // "about": {"icon":"","label":"About"},
}
"""
SHELL_ORIGINAL = {
    "bar": {
        "layout": {
            "left": [{"id": "omarchy.workspaces"}],
            "right": [{"id": "omarchy.keyboard-layout"}, {"id": "otro.plugin", "ajuste": 3}, "cadena-suelta"],
            "tray": [],
        }
    },
    "idle": {"lock": 600},
}

FALSO_OMARCHY = """#!/bin/bash
echo "omarchy $*" >> "$K55_REGISTRO"
if [[ $1 == plugin && $2 == enable ]]; then
  tmp="$(mktemp)"
  jq --arg id "$3" '.bar.layout.right += [{"id": $id}]' "$HOME/.config/omarchy/shell.json" > "$tmp"
  cat "$tmp" > "$HOME/.config/omarchy/shell.json"
  rm -f "$tmp"
fi
"""
FALSO_GENERICO = '#!/bin/bash\necho "{nombre} $*" >> "$K55_REGISTRO"\nexit 0\n'
FALSO_SHELL = """#!/bin/bash
echo "omarchy-shell $*" >> "$K55_REGISTRO"
[[ -n ${K55_SHELL_MUERTO:-} ]] && exit 1
if [[ $1 == shell && $2 == setPluginEnabled && $4 == false ]]; then
  tmp="$(mktemp)"
  jq --arg id "$3" '.bar.layout |= with_entries(.value |= map(select((type == "object" and .id == $id) | not)))' "$HOME/.config/omarchy/shell.json" > "$tmp"
  cat "$tmp" > "$HOME/.config/omarchy/shell.json"
  rm -f "$tmp"
  echo ok
fi
exit 0
"""
FALSO_K55 = "#!/bin/bash\nexit 0\n"
HERRAMIENTAS = ("bash", "env", "python3", "jq", "sed", "grep", "cat", "cp", "mkdir", "rm", "ln", "install", "find", "sleep", "date", "mktemp", "dirname", "readlink", "chmod", "mv")


class PruebasInstalador(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="k55-omarchy-inst-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.home = os.path.join(self.dir, "home")
        self.falsos = os.path.join(self.dir, "falsos")
        self.registro = os.path.join(self.dir, "registro.txt")
        os.makedirs(self.falsos)
        open(self.registro, "w").close()
        self.fake("omarchy", FALSO_OMARCHY)
        self.fake("omarchy-shell", FALSO_SHELL)
        self.fake("omarchy-menu", FALSO_GENERICO.replace("{nombre}", "omarchy-menu"))
        self.herramientas = os.path.join(self.dir, "herramientas")
        os.makedirs(self.herramientas)
        for nombre in HERRAMIENTAS:
            destino = shutil.which(nombre)
            self.assertIsNotNone(destino, nombre)
            os.symlink(destino, os.path.join(self.herramientas, nombre))
        self.env = {
            "HOME": self.home,
            "PATH": f"{self.falsos}:{self.herramientas}",
            "K55_REGISTRO": self.registro,
            "XDG_STATE_HOME": os.path.join(self.home, ".local", "state"),
            "LANG": "C.UTF-8",
        }
        self.menu = self.ruta(".config/omarchy/extensions/omarchy-menu.jsonc")
        self.shell = self.ruta(".config/omarchy/shell.json")
        self.escribir(".local/bin/k55", FALSO_K55, 0o755)
        self.escribir(".config/omarchy/extensions/omarchy-menu.jsonc", MENU_ORIGINAL)
        self.escribir(".config/omarchy/shell.json", json.dumps(SHELL_ORIGINAL, indent=2) + "\n")

    def fake(self, nombre, texto):
        ruta = os.path.join(self.falsos, nombre)
        with open(ruta, "w") as f:
            f.write(texto)
        os.chmod(ruta, os.stat(ruta).st_mode | stat.S_IXUSR)

    def ruta(self, relativa):
        return os.path.join(self.home, relativa)

    def escribir(self, relativa, texto, modo=None):
        ruta = self.ruta(relativa)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w") as f:
            f.write(texto)
        if modo:
            os.chmod(ruta, modo)

    def leer(self, relativa):
        with open(self.ruta(relativa)) as f:
            return f.read()

    def lanzar(self, script, *args, env=None):
        return subprocess.run(["bash", os.path.join(RAIZ, script), *args], env=env or self.env, capture_output=True, text=True, cwd=self.dir)

    def correr(self, script, *args):
        r = self.lanzar(script, *args)
        self.assertEqual(r.returncode, 0, f"{script}: {r.stdout}\n{r.stderr}")
        return r.stdout + r.stderr

    def llamadas(self):
        with open(self.registro) as f:
            return f.read().splitlines()

    def entradas_k55(self):
        with open(self.shell) as f:
            datos = json.load(f)
        return [e for lista in datos["bar"]["layout"].values() for e in lista if isinstance(e, dict) and e.get("id") == "migue.k55"]

    def test_instalacion_completa(self):
        self.correr("install.sh")
        destino = self.ruta(".local/share/k55-omarchy")
        for relativa in ("k55_omarchy/menu.py", "k55_omarchy/menujsonc.py", "bin/k55-omarchy", "bin/k55-cfg", "menu/k55.jsonc", "copias/omarchy-menu.jsonc.orig"):
            self.assertTrue(os.path.exists(os.path.join(destino, relativa)), relativa)
        for nombre in ("k55-omarchy", "k55-cfg"):
            self.assertEqual(os.path.realpath(self.ruta(f".local/bin/{nombre}")), os.path.realpath(os.path.join(destino, "bin", nombre)))
        menu = self.leer(".config/omarchy/extensions/omarchy-menu.jsonc")
        self.assertTrue(menujsonc.es_valido(menu))
        self.assertIn('"k55.tema.sat"', menu)
        self.assertIn("k55-omarchy tema-acento", menu)
        self.assertEqual(len(self.entradas_k55()), 1)
        self.assertTrue(os.path.isfile(self.ruta(".config/omarchy/plugins/migue.k55/BarWidget.qml")))
        self.assertIn("omarchy plugin enable migue.k55 --after omarchy.keyboard-layout", self.llamadas())

    def test_el_comando_instalado_arranca_y_localiza_k55_rgb(self):
        self.correr("install.sh")
        env = {**self.env, "K55_RAIZ": localizar.raiz_k55()}
        r = subprocess.run([self.ruta(".local/bin/k55-omarchy")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("uso: k55-omarchy", r.stderr)

    def test_el_comando_instalado_explica_que_falta_k55_rgb(self):
        self.correr("install.sh")
        r = subprocess.run([self.ruta(".local/bin/k55-omarchy"), "estado"], env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("k55-rgb", r.stderr)

    def test_instalar_dos_veces_no_duplica_nada(self):
        self.correr("install.sh")
        menu_1, shell_1 = self.leer(".config/omarchy/extensions/omarchy-menu.jsonc"), self.leer(".config/omarchy/shell.json")
        self.correr("install.sh")
        self.assertEqual(self.leer(".config/omarchy/extensions/omarchy-menu.jsonc"), menu_1)
        self.assertEqual(self.leer(".config/omarchy/shell.json"), shell_1)
        self.assertEqual(menu_1.count("BEGIN k55"), 1)
        self.assertEqual(self.llamadas().count("omarchy plugin enable migue.k55 --after omarchy.keyboard-layout"), 1)
        self.assertEqual(self.leer(".local/share/k55-omarchy/copias/omarchy-menu.jsonc.orig"), MENU_ORIGINAL)

    def test_no_instala_sin_k55_rgb(self):
        os.remove(self.ruta(".local/bin/k55"))
        r = self.lanzar("install.sh")
        self.assertEqual(r.returncode, 1)
        self.assertIn("k55-rgb", r.stderr)
        self.assertFalse(os.path.exists(self.ruta(".local/share/k55-omarchy")))
        self.assertEqual(self.leer(".config/omarchy/extensions/omarchy-menu.jsonc"), MENU_ORIGINAL)

    def test_no_instala_sin_omarchy(self):
        os.remove(os.path.join(self.falsos, "omarchy-shell"))
        r = self.lanzar("install.sh")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Omarchy", r.stderr)
        self.assertFalse(os.path.exists(self.ruta(".local/share/k55-omarchy")))

    def test_no_pisa_un_fichero_ajeno_con_el_mismo_nombre(self):
        self.escribir(".local/bin/k55-cfg", "#!/bin/bash\necho mio\n", 0o755)
        salida = self.correr("install.sh")
        self.assertEqual(self.leer(".local/bin/k55-cfg"), "#!/bin/bash\necho mio\n")
        self.assertIn("no lo toco", salida)
        self.correr("uninstall.sh")
        self.assertEqual(self.leer(".local/bin/k55-cfg"), "#!/bin/bash\necho mio\n")

    def test_desinstalar_deja_todo_como_estaba(self):
        self.correr("install.sh")
        self.correr("uninstall.sh")
        self.assertEqual(self.leer(".config/omarchy/extensions/omarchy-menu.jsonc"), MENU_ORIGINAL)
        with open(self.shell) as f:
            self.assertEqual(json.load(f), SHELL_ORIGINAL)
        for sobra in (".local/bin/k55-omarchy", ".local/bin/k55-cfg", ".local/share/k55-omarchy", ".config/omarchy/plugins/migue.k55"):
            self.assertFalse(os.path.lexists(self.ruta(sobra)), sobra)
        self.assertTrue(os.path.exists(self.ruta(".local/bin/k55")))
        self.assertIn("omarchy-shell shell setPluginEnabled migue.k55 false", self.llamadas())

    def test_con_el_shell_en_marcha_solo_le_pide_desactivar_y_no_escribe_su_json(self):
        self.correr("install.sh")
        self.correr("uninstall.sh")
        llamadas = self.llamadas()
        self.assertIn("omarchy-shell shell setPluginEnabled migue.k55 false", llamadas)
        self.assertNotIn("omarchy-shell shell reloadConfig", llamadas)

    def test_sin_el_shell_edita_shell_json_de_forma_atomica_y_conserva_lo_demas(self):
        self.correr("install.sh")
        antes = os.stat(self.shell)
        env = {**self.env, "K55_SHELL_MUERTO": "1"}
        r = self.lanzar("uninstall.sh", env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        despues = os.stat(self.shell)
        self.assertNotEqual(antes.st_ino, despues.st_ino)
        self.assertEqual(stat.S_IMODE(despues.st_mode), stat.S_IMODE(antes.st_mode))
        with open(self.shell) as f:
            self.assertEqual(json.load(f), SHELL_ORIGINAL)
        self.assertIn("omarchy-shell shell reloadConfig", self.llamadas())
        sobras = [n for n in os.listdir(os.path.dirname(self.shell)) if n.startswith(".shell.json")]
        self.assertEqual(sobras, [])

    def test_shell_json_nunca_queda_vacio_ni_a_medias(self):
        with open(os.path.join(RAIZ, "uninstall.sh")) as f:
            texto = f.read()
        self.assertNotIn('>"$SHELL_JSON"', texto)
        self.assertNotIn('> "$SHELL_JSON"', texto)

    def test_desinstalar_sin_instalar_o_dos_veces_no_rompe_nada(self):
        self.correr("uninstall.sh")
        self.correr("install.sh")
        self.correr("uninstall.sh")
        self.correr("uninstall.sh")
        self.assertEqual(self.leer(".config/omarchy/extensions/omarchy-menu.jsonc"), MENU_ORIGINAL)
        with open(self.shell) as f:
            self.assertEqual(json.load(f), SHELL_ORIGINAL)


if __name__ == "__main__":
    unittest.main()
