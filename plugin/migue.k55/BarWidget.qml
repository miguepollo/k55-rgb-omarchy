import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "migue.k55"

  readonly property string statePath: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/k55/estado.json"
  readonly property real staleAfter: 20

  property string fileState: "missing"
  property var status: ({})
  property real now: Date.now() / 1000
  property int wheelPending: 0

  readonly property bool alive: fileState === "ok" && status.activo === true && now - (status.actualizado || 0) < staleAfter
  readonly property bool connected: alive && status.conectado === true
  readonly property bool problem: !connected

  readonly property string tooltip: {
    if (!alive) return "Teclado K55: el servicio no responde\nRevisa: systemctl --user status k55-theme"
    if (!connected) return "Teclado K55: desconectado\nEnchúfalo y se reanudará solo"
    if (status.hardware === true) return "Teclado K55\nEfecto interno del teclado"
    var lines = ["Teclado K55", status.etiqueta || status.modo]
    lines.push("Brillo: " + status.brillo + " %")
    if (status.animado === true) lines.push("Velocidad: " + status.velocidad)
    return lines.join("\n")
  }

  function load(text) {
    try {
      root.status = JSON.parse(text)
      root.fileState = "ok"
    } catch (e) {
      root.fileState = "invalid"
    }
    root.now = Date.now() / 1000
  }

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  FileView {
    id: stateFile
    path: root.statePath
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.load(text())
    onLoadFailed: root.fileState = "missing"
  }

  Timer {
    interval: 5000
    running: true
    repeat: true
    onTriggered: {
      root.now = Date.now() / 1000
      stateFile.reload()
    }
  }

  Timer {
    id: wheelTimer
    interval: 150
    onTriggered: {
      var step = root.wheelPending > 0 ? "+5" : "-5"
      root.wheelPending = 0
      root.bar.run("k55 brillo " + step)
    }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "󰌌"
    active: root.problem
    tooltipText: root.tooltip
    onPressed: function(mouseButton) { root.bar.run("omarchy-menu toggle k55") }
    onWheelMoved: function(delta) {
      root.wheelPending += delta > 0 ? 1 : -1
      wheelTimer.restart()
    }
  }
}
