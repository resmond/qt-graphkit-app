"""Panels (app glue): the switches that show a panel from its button over the graph, and a
console that takes typing. The panels themselves are surfaces of the window's MPanels desk
(qt-graphkit D69): their bars, buttons and edges are drawn there.
"""

from __future__ import annotations

from qt_graphkit._qt import QtCore, QtGui, QtWidgets, Signal
from qt_graphkit.widgets.mpanels import MPanels


def theme_icon(names: tuple[str, ...], fallback: QtWidgets.QStyle.StandardPixmap) -> QtGui.QIcon:
    """The first of ``names`` the desktop's icon theme has, else a Qt standard icon."""
    for name in names:
        if QtGui.QIcon.hasThemeIcon(name):
            return QtGui.QIcon.fromTheme(name)
    return QtWidgets.QApplication.style().standardIcon(fallback)


class PanelSwitch(QtCore.QObject):
    """A panel shown and hidden by its button over the graph (D28), now a surface of the
    window's MPanels desk (D69): floating over the graph (the default) or docked in its area.
    The panel's ⇱ / ⇲ button floats or docks it; every change is an op on the desk."""

    shown_changed = Signal(bool)
    placement_changed = Signal(str)  # "floating" or "docked"

    def __init__(
        self,
        name: str,
        desk_view: MPanels,
        button: QtWidgets.QToolButton,
        placement: str = "floating",
    ) -> None:
        super().__init__(desk_view)
        self.name, self.desk_view, self.button = name, desk_view, button
        self.dock = desk_view.handle(name)  # its title and the dock-like calls
        self.card = desk_view.panel(name)  # the panel itself: MakeRoom places it as a card
        self.content = self.dock.widget()
        self.folded = False  # open, but a strip now (qt_graphkit_app.room)
        self.placement = self._placement()
        button.clicked.connect(self.set_shown)
        desk_view.shown_changed.connect(self._shown)
        desk_view.changed.connect(self._changed)
        if placement != self.placement:  # where it was last; shown or hidden as it was made
            shown = self.shown()
            op = "float" if placement == "floating" else "dock"
            desk_view.op({"op": op, "surface": name}, animate=False)
            if not shown:
                desk_view.op({"op": "hide", "surface": name}, animate=False)
        self._sync()

    def _placement(self) -> str:
        s = self.desk_view.desk.surface(self.name)
        return "docked" if s.placement == "docked" else "floating"

    def shown(self) -> bool:
        return self.desk_view.desk.surface(self.name).shown

    def toggle(self) -> None:
        self.set_shown(not self.shown())

    def set_folded(self, folded: bool) -> None:
        """MakeRoom folded it into a strip (or opened it again): still shown in the model."""
        self.folded = folded
        self.desk_view.hold(self.name, folded)

    def set_shown(self, shown: bool) -> None:
        if self.folded:
            self.set_folded(False)
        dv = self.desk_view
        if shown != self.shown():
            dv.op({"op": "show" if shown else "hide", "surface": self.name})
        elif shown:
            dv.op({"op": "raise", "surface": self.name}, quiet=True)
        self._sync()

    def set_placement(self, placement: str) -> None:
        """Move the panel to ``placement`` and show it there."""
        if placement not in ("floating", "docked"):
            raise ValueError(f"placement: floating or docked, not {placement!r}")
        if placement != self.placement:
            op = "float" if placement == "floating" else "dock"
            self.desk_view.op({"op": op, "surface": self.name})
        self.set_shown(True)

    def _shown(self, sid: str, on: bool) -> None:
        if sid == self.name:
            if not on and self.folded:
                self.set_folded(False)
            self._sync()

    def _changed(self) -> None:
        placement = self._placement()
        if placement != self.placement:
            self.placement = placement
            self.placement_changed.emit(placement)

    def _sync(self) -> None:
        shown = self.shown()
        if self.button.isChecked() != shown:
            self.button.setChecked(shown)
        self.shown_changed.emit(shown)


class TypeIntoInput(QtCore.QObject):
    """A console's output is read-only; what is typed or pasted there goes to its input line,
    and a click that selects nothing puts the cursor in the input. Copying a selection from
    the output still works."""

    def __init__(self, output: QtWidgets.QWidget, line: QtWidgets.QLineEdit) -> None:
        super().__init__(output)
        self.output = output
        self.line = line
        output.installEventFilter(self)
        output.viewport().installEventFilter(self)

    def _selected(self) -> bool:
        return self.output.textCursor().hasSelection()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        t = event.type()
        if t == QtCore.QEvent.Type.KeyPress:
            seq = QtGui.QKeySequence.StandardKey
            if event.matches(seq.Copy) or event.matches(seq.SelectAll):
                return False
            if (
                event.matches(seq.Paste)
                or event.text().strip()
                or event.key()
                in (
                    QtCore.Qt.Key.Key_Return,
                    QtCore.Qt.Key.Key_Enter,
                    QtCore.Qt.Key.Key_Backspace,
                    QtCore.Qt.Key.Key_Space,
                )
            ):
                self.line.setFocus()
                if event.matches(seq.Paste):
                    self.line.paste()
                else:
                    QtWidgets.QApplication.sendEvent(self.line, event)
                return True
        elif (
            t == QtCore.QEvent.Type.MouseButtonRelease
            and obj is self.output.viewport()
            and event.button() == QtCore.Qt.MouseButton.LeftButton
            and not self._selected()
        ):
            self.line.setFocus()
        return False
