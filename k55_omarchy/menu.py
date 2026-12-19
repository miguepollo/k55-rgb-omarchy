import subprocess
import sys

from k55 import acciones, colores, config, estado

PRESETS = [
    ("Rojo", "#ff0000"),
    ("Naranja", "#ff7a00"),
    ("Amarillo", "#ffd000"),
    ("Verde", "#00ff00"),
    ("Turquesa", "#00ffa0"),
    ("Cian", "#00ffff"),
    ("Azul", "#0040ff"),
    ("Violeta", "#8000ff"),
    ("Magenta", "#ff00ff"),
    ("Rosa", "#ff0080"),
    ("Blanco", "#ffffff"),
]
ICONO_COLOR = "●"
ICONO_TEMA = chr(0xF0E0C)
ICONO_EDITAR = chr(0xF044)
ESCRIBIR_HEX = "Escribir hex…"
ICONO_AUTO = chr(0xF0068)
AUTOMATICO = "Automático"


def notificar(texto, urgencia="normal", titulo="Teclado K55", ms=7000):
    subprocess.run(
        ["omarchy-notification-send", "-u", urgencia, "-t", str(ms), titulo, texto],
        capture_output=True,
    )


def seleccionar(titulo, opciones):
    r = subprocess.run(["omarchy-menu-select", titulo, *opciones], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout.rstrip("\n") or None


def pedir_texto(titulo):
    r = subprocess.run(["omarchy-menu-input", titulo], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def datos_del_tema():
    try:
        return colores.cargar_tema()
    except (OSError, ValueError):
        return {}


def elegir_color(titulo, tema=None):
    tema = datos_del_tema() if tema is None else tema
    opciones = [f"{ICONO_COLOR}\t{nombre}\t{valor}" for nombre, valor in PRESETS]
    opciones += [f"{ICONO_TEMA}\t{k}\t{tema[k]}" for k in colores.claves_de_color(tema)]
    opciones.append(f"{ICONO_EDITAR}\t{ESCRIBIR_HEX}")
    elegido = seleccionar(titulo, opciones)
    if elegido is None:
        return None
    partes = elegido.split("\t")
    if partes[0] == ESCRIBIR_HEX:
        return escribir_color(titulo)
    valor = partes[1] if len(partes) > 1 else dict(PRESETS).get(partes[0]) or tema.get(partes[0])
    return config.normalizar_color(valor) if valor else None


def escribir_color(titulo):
    texto = pedir_texto(f"{titulo} (RRGGBB)")
    if texto is None:
        return None
    try:
        return config.normalizar_color(texto)
    except ValueError:
        notificar(f"«{texto}» no es un color válido. Usa 6 cifras hexadecimales, p. ej. ff8800.", "critical")
        return None


def menu_fijo():
    color = elegir_color("Color fijo")
    if color:
        acciones.poner_modo("fijo", [color])


def menu_degradado():
    desde = elegir_color("Degradado: color inicial (izquierda)")
    if not desde:
        return
    hasta = elegir_color("Degradado: color final (derecha)")
    if hasta:
        acciones.poner_modo("degradado", [desde, hasta])


def elegir_clave_tema(titulo, pista_automatico, actual=None, tema=None):
    tema = datos_del_tema() if tema is None else tema
    opciones = [f"{ICONO_AUTO}\t{AUTOMATICO}\t{pista_automatico}"]
    for clave in colores.claves_de_color(tema):
        marca = "  ← actual" if clave == actual else ""
        opciones.append(f"{ICONO_TEMA}\t{clave}\t{tema[clave]}{marca}")
    elegido = seleccionar(titulo, opciones)
    if elegido is None:
        return None
    etiqueta = elegido.split("\t")[0]
    return "auto" if etiqueta == AUTOMATICO else etiqueta


def menu_tema_acento():
    ajustes = config.cargar()["tema"]
    clave = elegir_clave_tema(
        "Color de acento del degradado",
        f"{config.DEFECTOS['tema']['acento']} (el acento del tema)",
        actual=ajustes["acento"],
    )
    if clave:
        acciones.poner_tema("acento", clave)


def menu_tema_segundo():
    ajustes = config.cargar()["tema"]
    clave = elegir_clave_tema(
        "Segundo color del degradado",
        "el primero que exista de " + ", ".join(config.DEFECTOS["tema"]["segundo"]),
        actual=ajustes["segundo"][0],
    )
    if clave:
        acciones.poner_tema("segundo", clave)


def menu_estado():
    notificar(estado.formatear(estado.recoger()), ms=9000)


def menu_restaurar():
    si = "Sí, restaurar los ajustes por defecto"
    elegido = seleccionar("¿Restaurar los ajustes por defecto?", [si, "No, cancelar"])
    if elegido == si:
        config.restaurar()
        notificar("Ajustes restaurados a los valores por defecto.")


ACCIONES = {
    "fijo": menu_fijo,
    "degradado": menu_degradado,
    "tema-acento": menu_tema_acento,
    "tema-segundo": menu_tema_segundo,
    "estado": menu_estado,
    "restaurar": menu_restaurar,
}


def ejecutar(nombre):
    ACCIONES[nombre]()


def principal(argv):
    if len(argv) != 1 or argv[0] not in ACCIONES:
        print("uso: k55-omarchy {" + ",".join(sorted(ACCIONES)) + "}", file=sys.stderr)
        return 2
    try:
        ejecutar(argv[0])
    except (OSError, ValueError) as error:
        print(f"k55-omarchy: {error}", file=sys.stderr)
        return 1
    return 0
