#!/bin/bash
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESTINO="${K55_OMARCHY_DESTINO:-$HOME/.local/share/k55-omarchy}"
BIN="$HOME/.local/bin"
MENU="$HOME/.config/omarchy/extensions/omarchy-menu.jsonc"
PLUGINS="$HOME/.config/omarchy/plugins"
SHELL_JSON="$HOME/.config/omarchy/shell.json"
ID_WIDGET="migue.k55"

for arg in "$@"; do
  case "$arg" in
    -h | --help)
      echo "Uso: ./install.sh   (necesita Omarchy y k55-rgb ya instalado)"
      exit 0
      ;;
    *) echo "opción desconocida: $arg" >&2; exit 2 ;;
  esac
done

paso() { printf '\033[1m==> %s\033[0m\n' "$*"; }
aviso() { printf '   AVISO: %s\n' "$*" >&2; }
fallo() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

comprobar_requisitos() {
  command -v omarchy-shell >/dev/null 2>&1 || fallo "no encuentro omarchy-shell: esto es un plugin de Omarchy"
  command -v jq >/dev/null 2>&1 || fallo "falta jq"
  if ! command -v k55 >/dev/null 2>&1 && [[ ! -x "$BIN/k55" ]]; then
    fallo "falta k55-rgb; instálalo primero: https://github.com/miguepollo/k55-rgb"
  fi
}

copiar_codigo() {
  paso "Copiando el código a $DESTINO"
  mkdir -p "$DESTINO/bin" "$DESTINO/menu" "$DESTINO/copias" "$BIN"
  rm -rf "$DESTINO/k55_omarchy"
  cp -r "$AQUI/k55_omarchy" "$DESTINO/k55_omarchy"
  find "$DESTINO/k55_omarchy" -name __pycache__ -type d -prune -exec rm -rf {} +
  install -m 755 "$AQUI/bin/k55-omarchy" "$AQUI/bin/k55-cfg" "$DESTINO/bin/"
  install -m 644 "$AQUI/menu/k55.jsonc" "$DESTINO/menu/k55.jsonc"
}

enlazar() {
  local ruta="$BIN/$1"
  if [[ -e $ruta && ! -L $ruta ]]; then
    aviso "$ruta ya existe y no es un enlace; no lo toco"
    return
  fi
  ln -sf "$DESTINO/bin/$1" "$ruta"
}

instalar_menu() {
  paso "Añadiendo el menú «Teclado K55» a $MENU"
  mkdir -p "$(dirname "$MENU")"
  if [[ -f $MENU && ! -e "$DESTINO/copias/omarchy-menu.jsonc.orig" ]] && ! grep -q "BEGIN k55" "$MENU"; then
    cp -p "$MENU" "$DESTINO/copias/omarchy-menu.jsonc.orig"
    echo "   copia de seguridad: $DESTINO/copias/omarchy-menu.jsonc.orig"
  fi
  (cd "$DESTINO" && python3 -m k55_omarchy.menujsonc insertar "$MENU" "$DESTINO/menu/k55.jsonc")
  omarchy-menu refresh >/dev/null 2>&1 || true
}

widget_en_barra() {
  [[ -f $SHELL_JSON ]] && jq -e --arg id "$ID_WIDGET" '[.bar.layout[]?[]? | select(type == "object" and .id == $id)] | length > 0' "$SHELL_JSON" >/dev/null 2>&1
}

instalar_widget() {
  paso "Instalando el icono de la barra ($ID_WIDGET)"
  mkdir -p "$PLUGINS"
  rm -rf "${PLUGINS:?}/$ID_WIDGET"
  cp -r "$AQUI/plugin/$ID_WIDGET" "$PLUGINS/$ID_WIDGET"
  omarchy-shell shell rescanPlugins >/dev/null 2>&1 || true
  sleep 1
  if widget_en_barra; then
    echo "   ya estaba en la barra"
    return
  fi
  local copia="${XDG_STATE_HOME:-$HOME/.local/state}/omarchy/agent-backups/$(date +%Y%m%d-%H%M%S)-k55"
  mkdir -p "$copia" && cp -p "$SHELL_JSON" "$copia/shell.json" && echo "   copia de seguridad: $copia/shell.json"
  omarchy plugin enable "$ID_WIDGET" --after omarchy.keyboard-layout >/dev/null
  if widget_en_barra; then
    echo "   icono añadido a la barra (muévelo con: omarchy bar move $ID_WIDGET --section left)"
  else
    aviso "no pude colocarlo en la barra; prueba: omarchy plugin enable $ID_WIDGET --section right"
  fi
}

comprobar_requisitos
copiar_codigo
enlazar k55-omarchy
enlazar k55-cfg
instalar_menu
instalar_widget
paso "Hecho. Haz clic en el icono del teclado de la barra"
