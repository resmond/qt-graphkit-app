"""Panels (app glue): the one way a panel is shown or hidden (``show_panel``), the switches
that show one from its button over the graph, and a console that takes typing. The panels
themselves are surfaces of the window's MPanels desk (qt-graphkit D69): their bars, buttons and
edges are drawn there.
"""

from __future__ import annotations

from graphkit_core.components import words as W
from qt_graphkit._qt import QtCore, QtGui, QtWidgets, Signal
from qt_graphkit.widgets.mpanels import MPanels


def show_panel(desk_view: MPanels, name: str, on: bool = True, by: str = W.HAND) -> bool:
    """The one way a panel of the window is shown or hidden (qt-graphkit D90): an op through the
    desk's door, saying who it is ``by``. One that shows already comes to the front. The desk
    tells that it was asked for, so one folded to a strip gets its room back whoever asks, and
    refuses a script or an agent what the person set (False: nothing was done)."""
    if on != desk_view.desk.surface(name).shown:
        return desk_view.op({"op": "show" if on else "hide", "surface": name, "by": by})
    return not on or desk_view.op({"op": "raise", "surface": name, "by": by}, quiet=True)


class PanelSwitch(QtCore.QObject):
    """A panel shown and hidden by its button over the graph (D28), now a surface of the
    window's MPanels desk (D69): floating over the graph or docked in its area, as its spec says
    until the person changes it. The panel's ⇱ / ⇲ button floats or docks it; every change is an
    op on the desk, which keeps where it stands (the one place that is remembered: D90). The
    switch is a view of the desk: it keeps nothing of its own."""

    shown_changed = Signal(bool)
    placement_changed = Signal(str)  # "floating" or "docked"

    def __init__(self, name: str, desk_view: MPanels, button: QtWidgets.QToolButton) -> None:
        super().__init__(desk_view)
        self.name, self.desk_view, self.button = name, desk_view, button
        self.dock = desk_view.handle(name)  # its title and the dock-like calls
        self.card = desk_view.panel(name)  # the panel itself: MakeRoom places it as a card
        self.content = self.dock.widget()
        self.placement = self._placement()  # as its spec says, then as the desk keeps it
        button.clicked.connect(lambda on: self.set_shown(on))
        desk_view.shown_changed.connect(self._shown)
        desk_view.changed.connect(self._changed)
        self._sync()

    def _placement(self) -> str:
        s = self.desk_view.desk.surface(self.name)
        return "docked" if s.placement == "docked" else "floating"

    def shown(self) -> bool:
        return self.desk_view.desk.surface(self.name).shown

    @property
    def folded(self) -> bool:
        """Open, but a strip now: the room maker keeps it out of sight (``room``)."""
        return self.name in self.desk_view.held

    def toggle(self) -> None:
        self.set_shown(not self.shown())

    def set_shown(self, shown: bool, by: str = W.HAND) -> None:
        show_panel(self.desk_view, self.name, shown, by)
        self._sync()

    def set_placement(self, placement: str) -> None:
        """Move the panel to ``placement`` and show it there."""
        if placement not in ("floating", "docked"):
            raise ValueError(f"placement: floating or docked, not {placement!r}")
        if placement != self.placement:
            op = "float" if placement == "floating" else "dock"
            self.desk_view.op({"op": op, "surface": self.name})
        self.set_shown(True)

    def _shown(self, sid: str, _on: bool) -> None:
        if sid == self.name:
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
