"""Windows > Arrangement (qt-graphkit D70): a layered graph flat, melded or as stacked planes.

App glue only: the rules are graphkit-core's ``arrangement``, the view qt-graphkit's
``ArrangedView``. ``Arrangements`` owns the window (made when first asked for), the menu and what
the arrangement tools need (``arranger``, ``arrange``, ``choose``), so the person and a model ask
the same way and both are logged. "Stack in space" is absent from the menu when the settings'
``arrangements_space`` is off; a stack asked for then (by a model) is shown flat with the reason.

The layered graph is the example's five-layer chain (``examples/arrangements/chain.json``) until
another is given (``show``).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path

from graphkit_core.arrangement import FLAT, MELD, STACK, STACKED, WOVEN, Asked, Layered
from qt_graphkit._qt import QtCore, QtGui, QtWidgets
from qt_graphkit.widgets import ArrangedView

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "arrangements" / "chain.json"

#: The menu's entries: (key, text, arrangement, meld style).
ENTRIES = (
    ("flat", "&Flat: one layer", FLAT, None),
    ("meld-stacked", "&Meld two layers, stacked", MELD, STACKED),
    ("meld-woven", "Meld two layers, &woven", MELD, WOVEN),
    ("stack", "&Stack in space", STACK, None),
)


class ArrangementsWindow(QtWidgets.QMainWindow):
    """The arranged view, with the layer a flat view or a meld starts from."""

    def __init__(self, layered: Layered, space_on: bool, parent=None) -> None:
        super().__init__(parent, QtCore.Qt.WindowType.Window)
        self.setWindowTitle("Arrangements")
        self.view = ArrangedView(layered, space_on=space_on)
        self.setCentralWidget(self.view)
        bar = self.addToolBar("Arrangement")
        bar.setMovable(False)
        bar.addWidget(QtWidgets.QLabel(" Layer (one flat, or the upper of two): "))
        self.layer = QtWidgets.QComboBox()
        for name in layered.layers:
            self.layer.addItem(name)
        start = self.view.arranger.shown
        if start.kind != STACK and start.depths:
            self.layer.setCurrentText(layered.layer_at(max(start.depths)))
        else:
            self.layer.setCurrentText(layered.layer_at(min(2, len(layered.layers) - 1)))
        bar.addWidget(self.layer)
        self.resize(1400, 900)

    def upper_layers(self, kind: str) -> list[str]:
        """The layers the toolbar's choice means for ``kind``."""
        if kind == STACK:
            return []
        upper = self.layer.currentText()
        if kind == FLAT:
            return [upper]
        g = self.view.layered
        k = g.depth(upper)
        lower = k - 1 if k > 0 else k + 1
        return [upper, g.layer_at(lower)] if 0 <= lower < len(g.layers) else [upper]


class Arrangements:
    """The window, the Windows > Arrangement menu, and the host the arrangement tools use."""

    def __init__(
        self,
        parent: QtWidgets.QWidget,
        space_on: Callable[[], bool],
        say: Callable[[str], None] = lambda _t: None,
    ) -> None:
        self.parent, self.space_on, self.say = parent, space_on, say
        self.window: ArrangementsWindow | None = None
        self.layered: Layered | None = None
        self.menu: QtWidgets.QMenu | None = None
        self.actions: dict[str, QtGui.QAction] = {}

    # ---- the window ------------------------------------------------------------------------
    def show(self, layered: Layered | None = None) -> ArrangementsWindow:
        """Open the window (on ``layered``, else the one shown, else the example) in front."""
        if layered is not None and self.window is not None and layered is not self.layered:
            self.window.close()
            self.window.deleteLater()
            self.window = None
        if self.window is None:
            self.layered = layered or self.layered or Layered.load(EXAMPLE)
            self.window = ArrangementsWindow(self.layered, self.space_on(), self.parent)
            self.window.view.arranged.connect(self._arranged)
            self._mark()
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()
        return self.window

    def _arranged(self, asked: Asked) -> None:
        self._mark()
        by = " (asked by a model)" if asked.by == "model" else ""
        reason = f": {asked.reason}" if asked.reason else ""
        self.say(f"Arrangement: {asked.shown.says(self.window.view.layered)}{by}{reason}")

    def _mark(self) -> None:
        if self.window is None:
            return
        s = self.window.view.arranger.shown
        key = {FLAT: "flat", STACK: "stack"}.get(s.kind) or f"meld-{s.style}"
        for k, act in self.actions.items():
            act.setChecked(k == key)

    def apply_space(self, on: bool) -> None:
        """The settings' switch changed: the menu and an open window follow."""
        if self.menu is not None:
            self.fill_menu(self.menu)
        if self.window is not None:
            self.window.view.set_space(on)

    # ---- the menu ----------------------------------------------------------------------------
    def fill_menu(self, menu: QtWidgets.QMenu) -> None:
        """Windows > Arrangement: open the window, then one entry per arrangement on offer."""
        self.menu = menu
        menu.clear()
        self.actions = {}
        act = menu.addAction("&Open the arrangements window")
        act.setToolTip("A layered graph shown flat, melded, or as planes in space")
        act.triggered.connect(lambda _=False: self.show())
        menu.addSeparator()
        group = QtGui.QActionGroup(menu)
        for key, text, kind, style in ENTRIES:
            if kind == STACK and not self.space_on():
                continue  # switched off: not offered at all
            act = menu.addAction(text)
            act.setCheckable(True)
            group.addAction(act)
            act.triggered.connect(lambda _=False, k=kind, s=style: self.by_person(k, s))
            self.actions[key] = act
        self._mark()

    def by_person(self, kind: str, style: str | None) -> Asked:
        window = self.show()
        return window.view.arrange(kind, window.upper_layers(kind), style)

    # ---- what the arrangement tools need --------------------------------------------------------
    @property
    def arranger(self):
        return self.show().view.arranger

    def arrange(
        self, kind: str, layers: Iterable[str] = (), style: str | None = None, by: str = ""
    ) -> Asked:
        return self.show().view.arrange(kind, layers, style, by=by)

    def choose(self, element: str | None) -> None:
        self.show().view.choose(element)
