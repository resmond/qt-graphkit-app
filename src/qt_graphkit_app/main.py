"""Main window: GraphWidget (scene, property panel, status), Source and View menus, and a Python
console whose ``gk`` drives the same widget the user sees.

    qt-graphkit-app [--source demo|<configured>] [--script examples/expand_callers.py]
                    [--config ~/.config/qt-graphkit-app/sources.toml]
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

from qt_graphkit_app.chat import ChatWidget, EchoBackend, ToolBox
from qt_graphkit_app.claude_chat import ClaudeBackend
from qt_graphkit_app.graph_tools import SYSTEM_PROMPT, graph_tools
from qt_graphkit_app.local_llm import LocalLLMBackend, LocalLLMConfig
from qt_graphkit_app.sources import SourceEntry, load_llms, registry

CONSOLE_HELP = (
    "qt-graphkit console. gk drives the graph above, e.g.:\n"
    "  gk.show('PartDesign::Pad'); gk.expand('PartDesign::Pad'); gk.selected\n"
    "  gk.on_selection(print); run('examples/expand_callers.py')\n"
    "Names: gk, app_window, qt_graphkit, run, and the qt_graphkit.api types."
)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(
        self,
        sources: dict[str, SourceEntry] | None = None,
        llms: dict[str, LocalLLMConfig] | None = None,
    ) -> None:
        super().__init__()
        self.sources = sources if sources is not None else registry()
        self.llms = llms if llms is not None else load_llms()
        self.setWindowTitle(f"qt-graphkit app {qt_graphkit.__version__}")
        self.resize(1400, 900)

        # property panel far left, graph in the middle, chat dock on the right
        self.graph_widget = GraphWidget(properties_side="left")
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

        # Chat dock: the shared chat widget; the Chat menu picks its backend (plan: "Queued:
        # chat windows in the app"): Claude (default), each [llm.<name>] in the local config,
        # and the model-free echo backend.
        self.chat_backends = {"claude": (lambda: ClaudeBackend(system=SYSTEM_PROMPT), "Claude")}
        for name, cfg in self.llms.items():
            self.chat_backends[f"llm:{name}"] = (
                lambda c=cfg: LocalLLMBackend(c, system=SYSTEM_PROMPT),
                cfg.title or f"Local LLM: {name}",
            )
        self.chat_backends["echo"] = (EchoBackend, "Echo (no model)")
        self.chat_backend_name = "claude"
        self.chat = ChatWidget(self.chat_backends["claude"][0](), ToolBox(graph_tools(self.gk)))
        self.namespace["chat"] = self.chat
        chat_dock = QtWidgets.QDockWidget("Chat", self)
        chat_dock.setObjectName("chat-dock")
        chat_dock.setWidget(self.chat)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, chat_dock)

        self._build_menus()
        self.bindings = _qt.check_bindings()
        self.statusBar().showMessage(
            "Qt bindings: " + ", ".join(f"{k}={v}" for k, v in self.bindings.items())
        )

    def _build_menus(self) -> None:
        source_menu = self.menuBar().addMenu("&Source")
        for name in self.sources:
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

        self.query_menu = self.menuBar().addMenu("&Query")
        self.query_menu.setEnabled(False)

        chat_menu = self.menuBar().addMenu("&Chat")
        group = QtGui.QActionGroup(self)
        self.chat_actions = {}
        for name, (_, title) in self.chat_backends.items():
            act = chat_menu.addAction(title)
            act.setCheckable(True)
            act.setChecked(name == "claude")
            group.addAction(act)
            act.triggered.connect(lambda _=False, n=name: self.use_chat_backend(n))
            self.chat_actions[name] = act

    def _build_query_menu(self) -> None:
        """One action per named query of the open source; parameters asked for in a dialog."""
        self.query_menu.clear()
        queries = self.graph_widget.explorer.source.describe().queries
        for spec in queries:
            act = self.query_menu.addAction(spec.title or spec.name)
            act.setToolTip(spec.doc)
            act.triggered.connect(lambda _=False, sp=spec: self.ask_query(sp))
        self.query_menu.setEnabled(bool(queries))
        self.query_menu.setToolTipsVisible(True)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.chat.shutdown()
        super().closeEvent(event)

    # ---- actions -----------------------------------------------------------------------
    def open_source(self, name: str) -> None:
        """Switch to a registered source and show its starting point. A named-query start runs
        off the GUI thread (a database); seeds load at once (built-in, in memory)."""
        entry = self.sources[name]
        try:
            source = entry.factory()
        except Exception as exc:  # noqa: BLE001 - shown to the user; the old source stays
            self.graph_widget.status.setText(f"{name}: cannot open: {type(exc).__name__}: {exc}")
            return
        self.gk.open(source)
        self.source_name = name
        self._build_query_menu()
        # what a source could not read (a HAL file not found, a Tcl file skipped, ...)
        warnings = list(getattr(source, "warnings", ()))
        if warnings:
            text = "".join(f"  {w}\n" for w in warnings)
            # style "output_first_line": "output" fails before the first command is typed
            # (pyqtgraph 0.14 ReplWidget._lastCommandRow is None until then)
            self.console.repl.write(
                f"\n{name}: {len(warnings)} warning(s)\n{text}", style="output_first_line"
            )
        start = entry.start
        if start.query:
            self.graph_widget.load_async(named=start.query, params=dict(start.params))
        elif start.seeds:
            self.gk.show(*start.seeds, depth=1)

    def use_chat_backend(self, name: str) -> None:
        """Switch the chat dock to a backend in ``chat_backends``; starts a new conversation."""
        self.chat.set_backend(self.chat_backends[name][0]())
        self.chat_backend_name = name
        self.chat_actions[name].setChecked(True)

    def ask_query(self, spec) -> bool:
        """Ask for a named query's parameters, then run it off the GUI thread."""
        params = {}
        for p in spec.params:
            text, ok = QtWidgets.QInputDialog.getText(self, spec.title or spec.name, f"{p}:")
            if not ok:
                return False
            params[p] = text.strip()
        return self.run_query(spec.name, **params)

    def run_query(self, name: str, **params) -> bool:
        return self.graph_widget.load_async(named=name, params=params)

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
    ap.add_argument("--source", help="source to open at start (demo, or one in the config)")
    ap.add_argument("--config", type=Path, help="sources config (default: see sources.py)")
    ap.add_argument("--script", help="Python script to run once the window is up (names: gk ...)")
    return ap.parse_args(argv)


def build_window(args: argparse.Namespace) -> MainWindow:
    sources = registry(args.config)
    if args.source and args.source not in sources:
        raise SystemExit(f"unknown source {args.source!r}; known: {', '.join(sources)}")
    window = MainWindow(sources, load_llms(args.config))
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
