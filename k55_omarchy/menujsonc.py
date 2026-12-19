import json
import os
import re
import sys

INICIO = "  // BEGIN k55 (lo gestiona install.sh; no lo edites a mano)"
FIN = "  // END k55"


def quitar_comentarios(texto):
    texto = re.sub(r"^\s*//[^\n]*(\n|$)", "", texto, flags=re.M)
    return re.sub(r",(\s*[}\]])", r"\1", texto)


def es_valido(texto):
    limpio = quitar_comentarios(texto)
    if not limpio.strip():
        return True
    try:
        return isinstance(json.loads(limpio), dict)
    except ValueError:
        return False


def quitar(texto):
    salida, dentro = [], False
    for linea in texto.split("\n"):
        if linea.strip() == INICIO.strip():
            dentro = True
        elif dentro and linea.strip() == FIN.strip():
            dentro = False
        elif not dentro:
            salida.append(linea)
    return "\n".join(salida)


def _asegurar_coma(antes):
    lineas = antes.rstrip().split("\n")
    for i in range(len(lineas) - 1, -1, -1):
        s = lineas[i].rstrip()
        if not s.strip() or s.strip().startswith("//"):
            continue
        if s[-1] not in "{,":
            lineas[i] = s + ","
        break
    return "\n".join(lineas)


def insertar(texto, fragmento):
    texto = quitar(texto)
    cierre = texto.rstrip().rfind("}")
    if cierre < 0:
        texto = "{\n}\n"
        cierre = texto.rfind("}")
    antes = _asegurar_coma(texto[:cierre]) + "\n"
    despues = texto[cierre:]
    bloque = INICIO + "\n" + fragmento.rstrip("\n") + "\n" + FIN + "\n"
    return antes + bloque + despues


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "{\n}\n"


def _escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = f"{ruta}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, ruta)


def main(argv):
    if len(argv) >= 3 and argv[0] == "insertar":
        ruta, fragmento = argv[1], argv[2]
        with open(fragmento, encoding="utf-8") as f:
            nuevo = insertar(_leer(ruta), f.read())
    elif len(argv) >= 2 and argv[0] == "quitar":
        ruta = argv[1]
        if not os.path.exists(ruta):
            return 0
        nuevo = quitar(_leer(ruta))
    else:
        print("uso: menujsonc insertar FICHERO FRAGMENTO | quitar FICHERO", file=sys.stderr)
        return 2
    if not es_valido(nuevo):
        print("el resultado no sería un JSONC válido; no toco el fichero", file=sys.stderr)
        return 1
    _escribir(ruta, nuevo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
