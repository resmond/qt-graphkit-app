"""Main window: GraphWidget (scene, property panel, status), Source and View menus, and a Python
console whose ``gk`` drives the same widget the user sees.

    qt-graphkit-app [--source demo] [--script examples/expand_callers.py]
"""

# ruff: noqa: I001  (qt_graphkit._qt must load before pyqtgraph so both pick PySide6)
from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path

import qt_graphkit
from qt_graphkit import _qt, api
from qt_graphkit._qt import Qt, QtGui, QtWidgets
from qt_graphkit.api import Graphkit
from qt_graphkit.widgets import GraphWidget

from pyqtgraph.console import ConsoleWidget

from qt_graphkit_app.sources import DEFAULT_SEEDS, REGISTRY

CONSOLE_HELP = (
    "qt-graphkit console. gk drives the graph above, e.g.:\n"
    "  gk.show('PartDesign::Pad'); gk.expand('PartDesign::Pad'); gk.selected\n"
    "  gk.on_selection(print); run('examples/expand_callers.py')\n"
    "Names: gk, app_window, qt_graphkit, run, and the qt_graphkit.api types."
)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"qt-graphkit app {qt_graphkit.__version__}")
        self.resize(1400, 900)

        self.graph_widget = GraphWidget()
        self.setCentralWidget(self.graph_widget)
        self.gk = Graphkit(widget=self.graph_widget)
        self.source_name: str | None = None

        self.namespace = {name: getattr(api, name) for name in api.__all__}
        self.namespace |= {
            "gk": self.gk,
            "app_window": self,
            "qt_graphkit": qt_graphkit,
            "run": self.run_script,
        }
        self.console = ConsoleWidget(namespace=self.namespace, text=CONSOLE_HELP)
        dock = QtWidgets.QDockWidget("Console", self)
        dock.setObjectName("console-dock")
        dock.setWidget(self.console)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)

        self._build_menus()
        self.bindings = _qt.check_bindings()
        self.statusBar().showMessage(
            "Qt bindings: " + ", ".join(f"{k}={v}" for k, v in self.bindings.items())
        )

    def _build_menus(self) -> None:
        source_menu = self.menuBar().addMenu("&Source")
        for name in REGISTRY:
            act = source_menu.addAction(name)
            act.triggered.connect(lambda _=False, n=name: self.open_source(n))

        view = self.menuBar().addMenu("&View")
        for text, keys, slot in [
            ("&Layout", "Ctrl+L", self.gk.layout),
            ("&Expand selected", "Ctrl+E", self.expand_selected),
            ("&Hide selected", "Delete", self.hide_selected),
        ]:
            act = view.addAction(text)
            act.setShortcut(QtGui.QKeySequence(keys))
            act.triggered.connect(lambda _=False, s=slot: s())

    # ---- actions -----------------------------------------------------------------------
    def open_source(self, name: str) -> None:
        """Switch to a registered source and show its default starting point."""
        self.gk.open(REGISTRY[name]())
        self.source_name = name
        if seeds := DEFAULT_SEEDS.get(name):
            self.gk.show(*seeds, depth=1)

    def expand_selected(self) -> None:
        for node_id in self.gk.selected:
            self.gk.expand(node_id)

    def hide_selected(self) -> None:
        self.gk.hide(*self.gk.selected)

    def run_script(self, path: str | Path) -> dict:
        """Run a Python script with this window's console names (gk, ...); returns its globals."""
        return runpy.run_path(str(path), init_globals=dict(self.namespace))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="qt-graphkit-app",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--source", choices=sorted(REGISTRY), help="source to open at start")
    ap.add_argument("--script", help="Python script to run once the window is up (names: gk ...)")
    return ap.parse_args(argv)


def build_window(args: argparse.Namespace) -> MainWindow:
    window = MainWindow()
    if args.source:
        window.open_source(args.source)
    if args.script:
        window.run_script(args.script)
    return window


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    window = build_window(args)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
