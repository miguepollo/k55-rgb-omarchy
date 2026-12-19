# k55-rgb-omarchy

Integración con [Omarchy](https://omarchy.org) para [k55-rgb](https://github.com/miguepollo/k55-rgb): un icono en la barra y un menú «Teclado K55» para controlar la iluminación del Corsair K55 CORE TKL sin abrir la terminal.

Requisitos: Omarchy, **k55-rgb ya instalado y con el servicio en marcha**, `jq` y `python3`.

## Qué añade

**Icono de teclado en la barra** (a la derecha de la distribución de teclado):

- Clic: abre el menú.
- Rueda del ratón: sube y baja el brillo de 5 en 5.
- Tooltip con el modo y el brillo. Si el demonio no da señales, el icono se pone en color de alerta.

**Menú «Teclado K55»** (también con `omarchy-menu summon k55`):

- Estado.
- Brillo: subir/bajar 10 % y presets 100/75/50/25/0.
- Modo: sincronizado con el tema, color fijo (lista de colores, colores del tema o hex), degradado de dos colores, efectos animados y apagado.
- Velocidad de los efectos.
- Degradado del tema: color de acento, segundo color, saturación, saturación mínima, invertir y restablecer.
- Efecto interno del teclado / volver al control por software.
- Servicio: reiniciar y restaurar ajustes.

## Instalar

Primero [k55-rgb](https://github.com/miguepollo/k55-rgb), luego:

```bash
./install.sh
```

Es idempotente. Copia el código a `~/.local/share/k55-omarchy`, enlaza `k55-omarchy` y `k55-cfg` en `~/.local/bin`, añade el menú a `~/.config/omarchy/extensions/omarchy-menu.jsonc` entre marcadores `BEGIN k55` / `END k55` (con copia de seguridad en `copias/`), instala el widget en `~/.config/omarchy/plugins/migue.k55` y lo coloca en la barra (guarda antes una copia de `shell.json`). No toca nada de `/usr/share/omarchy`.

Se niega a instalar si falta Omarchy o k55-rgb, y no pisa ningún fichero ajeno que se llame igual que sus comandos.

Para mover el icono: `omarchy bar move migue.k55 --section left`.

## Desinstalar

```bash
./uninstall.sh
```

Quita el icono, el menú y los comandos. k55-rgb no se toca.

## Cómo funciona

- El icono no habla con el teclado: lee `$XDG_RUNTIME_DIR/k55/estado.json`, que publica el demonio de k55-rgb.
- Las acciones del menú ejecutan la línea de comandos `k55` de k55-rgb (`k55 brillo +10`, `k55 modo onda`, `k55 tema sat 2`…).
- Los selectores interactivos (color, confirmación, estado) son `k55-omarchy {fijo,degradado,tema-acento,tema-segundo,estado,restaurar}`, que usan `omarchy-menu-select`, `omarchy-menu-input` y las notificaciones de Omarchy.
- Las marcas ✓ y las filas que aparecen o no (efecto interno / software) las evalúa `k55-cfg`, un lector de la configuración que tarda unos 5 ms.
- `k55-omarchy` localiza k55-rgb por el `k55` del `PATH`, por `~/.local/share/k55` o por la variable `K55_RAIZ`.

## Desarrollo

Las pruebas necesitan el código de k55-rgb:

```bash
git clone https://github.com/miguepollo/k55-rgb
K55_RAIZ=$PWD/k55-rgb python3 -m unittest discover -s tests
```

Si k55-rgb añade efectos, se regenera el menú y se commitea el fragmento:

```bash
K55_RAIZ=/ruta/a/k55-rgb python3 tools/generar_menu.py
```

El id del plugin sigue la convención de Omarchy `<usuario>.<nombre>`. Para usar otro, cambia `ID_WIDGET` en `install.sh` y `uninstall.sh`, y `id` y `name` en `plugin/migue.k55/manifest.json` (y el nombre de la carpeta).

## Licencia

MIT. Ver [LICENSE](LICENSE).
