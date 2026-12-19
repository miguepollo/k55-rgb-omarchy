#!/usr/bin/env python3
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from k55_omarchy import localizar

localizar.enlazar()

from k55 import efectos

DESTINO = os.path.join(RAIZ, "menu", "k55.jsonc")
ORDEN_ESTATICOS = ["tema", "fijo", "degradado"]
ESPECIALES = {
    "tema": ("Sincronizado con el tema", "Degradado del color de acento del tema", "k55 modo tema"),
    "fijo": ("Color fijo…", "Elegir de una lista o escribir un hex", "k55-omarchy fijo"),
    "degradado": ("Degradado personalizado…", "Dos colores, de izquierda a derecha", "k55-omarchy degradado"),
    "apagado": ("Apagado", "Todas las luces apagadas", "k55 modo apagado"),
}
VELOCIDADES = [("Muy lenta", 15), ("Lenta", 30), ("Normal", 50), ("Rápida", 75), ("Muy rápida", 100)]
SATURACIONES = [
    ("ninguno", "Sin refuerzo", "1.0", "Los colores del tema tal cual"),
    ("suave", "Suave", "1.25", "×1,25"),
    ("normal", "Normal", "1.5", "×1,5 (por defecto)"),
    ("fuerte", "Fuerte", "2.0", "×2"),
    ("maximo", "Máximo", "3.0", "×3"),
]
PISOS = [
    ("ninguno", "Ninguno", "0.0", "Deja los grises tal cual"),
    ("bajo", "Bajo", "0.1", "+0,1"),
    ("normal", "Normal", "0.2", "+0,2 (por defecto)"),
    ("alto", "Alto", "0.35", "+0,35"),
    ("maximo", "Máximo", "0.5", "+0,5"),
]


def cfg(ruta):
    return f"$(k55-cfg {ruta})"


def es(ruta, valor):
    return f"[[ {cfg(ruta)} == {valor} ]]"


def modo_es(nombre):
    return f"[[ {cfg('general.modo')} == {nombre} && {cfg('general.hardware')} == false ]]"


def generar():
    registro = efectos.cargar()
    filas = []

    def fila(id, icono, etiqueta, **extra):
        filas.append((id, {"icon": chr(icono), "label": etiqueta, **extra}))

    fila("k55", 0xF030C, "Teclado K55", aliases=["teclado", "k55", "rgb"], description="Iluminación del Corsair K55 CORE TKL")
    fila("k55.estado", 0xF02FD, "Estado", description="Modo, brillo, servicio y conexión", action="k55-omarchy estado")

    fila("k55.brillo", 0xF00E0, "Brillo")
    fila("k55.brillo.subir", 0xF005D, "Subir 10 %", action="k55 brillo +10; omarchy-menu summon k55.brillo")
    fila("k55.brillo.bajar", 0xF0045, "Bajar 10 %", action="k55 brillo -10; omarchy-menu summon k55.brillo")
    for n in (100, 75, 50, 25, 0):
        fila(f"k55.brillo.p{n}", 0xF00DF, f"{n} %", checked=es("general.brillo", n), action=f"k55 brillo {n}")

    fila("k55.modo", 0xF03D8, "Modo")
    estaticos = [n for n, e in registro.items() if not e.animado and n != "apagado"]
    estaticos.sort(key=lambda n: ORDEN_ESTATICOS.index(n) if n in ORDEN_ESTATICOS else len(ORDEN_ESTATICOS))
    animados = [n for n, e in registro.items() if e.animado]

    def fila_modo(prefijo, nombre):
        e = registro[nombre]
        etiqueta, descripcion, accion = ESPECIALES.get(nombre, (e.etiqueta, None, f"k55 modo {nombre}"))
        extra = {"description": descripcion} if descripcion else {}
        fila(f"{prefijo}.{nombre}", e.icono, etiqueta, **extra, checked=modo_es(nombre), action=accion)

    for nombre in estaticos:
        fila_modo("k55.modo", nombre)
    if animados:
        fila("k55.modo.efectos", 0xF0068, "Efectos animados", description="La velocidad se cambia en «Velocidad de los efectos»")
        for nombre in animados:
            fila_modo("k55.modo.efectos", nombre)
    if "apagado" in registro:
        fila_modo("k55.modo", "apagado")

    if animados:
        fila("k55.velocidad", 0xF04C5, "Velocidad de los efectos")
        fila("k55.velocidad.subir", 0xF005D, "Más rápida (+10)", action="k55 velocidad +10; omarchy-menu summon k55.velocidad")
        fila("k55.velocidad.bajar", 0xF0045, "Más lenta (−10)", action="k55 velocidad -10; omarchy-menu summon k55.velocidad")
        for etiqueta, valor in VELOCIDADES:
            fila(f"k55.velocidad.v{valor}", 0xF04C5, etiqueta, checked=es("general.velocidad", valor), action=f"k55 velocidad {valor}")

    fila("k55.tema", 0xF08B5, "Degradado del tema", description="Colores de «Sincronizado con el tema» y de los efectos que usan el acento")
    fila("k55.tema.acento", 0xF0266, "Color de acento…", description="El color de la izquierda del degradado", action="k55-omarchy tema-acento")
    fila("k55.tema.segundo", 0xF0266, "Segundo color…", description="El color de la derecha del degradado", action="k55-omarchy tema-segundo")
    fila("k55.tema.sat", 0xF058E, "Refuerzo de saturación", description="Multiplica la saturación de los colores del tema")
    for id, etiqueta, valor, descripcion in SATURACIONES:
        fila(f"k55.tema.sat.{id}", 0xF058E, etiqueta, description=descripcion, checked=es("tema.sat", f"{float(valor):g}"), action=f"k55 tema sat {valor}")
    fila("k55.tema.piso", 0xF05CC, "Saturación mínima", description="Suma saturación a los colores casi grises del tema")
    for id, etiqueta, valor, descripcion in PISOS:
        fila(f"k55.tema.piso.{id}", 0xF05CC, etiqueta, description=descripcion, checked=es("tema.piso", f"{float(valor):g}"), action=f"k55 tema piso {valor}")
    fila("k55.tema.invertir", 0xF10E7, "Invertir dirección", description="Intercambia izquierda y derecha del degradado", checked=es("tema.invertir", "true"), action="k55 tema invertir alternar")
    fila("k55.tema.restaurar", 0xF099B, "Restablecer colores del tema", action="k55 tema restaurar")

    fila("k55.hardware", 0xEF70, "Efecto interno del teclado", description="Deja de controlar las luces; el teclado usa su efecto propio", when=es("general.hardware", "false"), action="k55 hardware")
    fila("k55.software", 0xF04E1, "Volver al control por software", description="Retoma el modo elegido en el menú", when=es("general.hardware", "true"), action="k55 software")

    fila("k55.servicio", 0xF0493, "Servicio")
    fila("k55.servicio.reiniciar", 0xF0450, "Reiniciar servicio", action="k55 reiniciar")
    fila("k55.servicio.restaurar", 0xF0453, "Restaurar ajustes por defecto…", action="k55-omarchy restaurar")

    lineas = ["  // Fragmento del menú del plugin K55. Generado por tools/generar_menu.py; no lo edites a mano."]
    for id, datos in filas:
        lineas.append(f"  {json.dumps(id)}: {json.dumps(datos, ensure_ascii=False)},")
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    with open(DESTINO, "w", encoding="utf-8") as f:
        f.write(generar())
    print(f"escrito {DESTINO}")
