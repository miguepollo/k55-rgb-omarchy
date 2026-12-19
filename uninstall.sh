#!/bin/bash
set -euo pipefail

DESTINO="${K55_OMARCHY_DESTINO:-$HOME/.local/share/k55-omarchy}"
BIN="$HOME/.local/bin"
MENU="$HOME/.config/omarchy/extensions/omarchy-menu.jsonc"
PLUGINS="$HOME/.config/omarchy/plugins"
SHELL_JSON="$HOME/.config/omarchy/shell.json"
ID_WIDGET="migue.k55"

for arg in "$@"; do
  case "$arg" in
    -h | --help)
      echo "Uso: ./uninstall.sh   (quita el icono y el menú; k55-rgb no se toca)"
      exit 0
      ;;
    *) echo "opción desconocida: $arg" >&2; exit 2 ;;
  esac
done

paso() { printf '\033[1m==> %s\033[0m\n' "$*"; }

quitar_widget() {
  paso "Quitando el icono de la barra"
  if [[ -f $SHELL_JSON ]] && jq -e --arg id "$ID_WIDGET" '[.bar.layout[]?[]? | select(type == "object" and .id == $id)] | length > 0' "$SHELL_JSON" >/dev/null 2>&1; then
    local tmp
    tmp="$(mktemp)"
    jq --arg id "$ID_WIDGET" '.bar.layout |= with_entries(.value |= (if type == "array" then map(select((type == "object" and .id == $id) | not)) else . end))' "$SHELL_JSON" >"$tmp"
    cat "$tmp" >"$SHELL_JSON"
    rm -f "$tmp"
    echo "   entrada eliminada de $SHELL_JSON"
  fi
  omarchy-shell shell setPluginEnabled "$ID_WIDGET" false >/dev/null 2>&1 || true
  rm -rf "${PLUGINS:?}/$ID_WIDGET"
  omarchy-shell shell rescanPlugins >/dev/null 2>&1 || true
}

quitar_menu() {
  paso "Quitando el menú de $MENU"
  [[ -f $MENU ]] || return 0
  if [[ -d $DESTINO/k55_omarchy ]] && (cd "$DESTINO" && python3 -m k55_omarchy.menujsonc quitar "$MENU"); then
    :
  else
    sed -i '/BEGIN k55/,/END k55/d' "$MENU"
  fi
  omarchy-menu refresh >/dev/null 2>&1 || true
}

quitar_enlace() {
  local ruta="$BIN/$1"
  if [[ -L $ruta && $(readlink "$ruta") == "$DESTINO"/* ]]; then
    rm -f "$ruta"
    echo "   eliminado $ruta"
  fi
}

quitar_widget
quitar_menu

paso "Quitando los comandos y borrando $DESTINO"
quitar_enlace k55-omarchy
quitar_enlace k55-cfg
rm -rf "$DESTINO"
paso "Hecho"
