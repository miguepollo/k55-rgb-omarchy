import os
import shutil
import sys


def raiz_k55():
    candidatos = []
    if os.environ.get("K55_RAIZ"):
        candidatos.append(os.environ["K55_RAIZ"])
    ejecutable = shutil.which("k55") or os.path.expanduser("~/.local/bin/k55")
    if os.path.exists(ejecutable):
        candidatos.append(os.path.dirname(os.path.dirname(os.path.realpath(ejecutable))))
    candidatos.append(os.path.expanduser("~/.local/share/k55"))
    for candidato in candidatos:
        if os.path.isfile(os.path.join(candidato, "k55", "__init__.py")):
            return candidato
    return None


def enlazar():
    raiz = raiz_k55()
    if raiz is None:
        raise SystemExit(
            "k55-omarchy: no encuentro k55-rgb; instálalo primero "
            "(https://github.com/miguepollo/k55-rgb) o define K55_RAIZ"
        )
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    return raiz
