"""Room for what is in focus, in this window (D43; app glue): the Lenses panel and the code window
over the graph. The rules and the plan are ``graphkit_core.space``, the doing is qt-graphkit's
``MakeRoom``; here the two panels say when they open and how large they need to be.

Off unless the setting *Make room for what is in focus* is on.
"""

from __future__ import annotations

from collections.abc import Sequence

from graphkit_core.space import Plan, review_plan
from qt_graphkit._qt import QtGui
from qt_graphkit.widgets import MakeRoom
from qt_graphkit.widgets.room import MOVE_MS

PART, FULL, WISH = (60, 12), (100, 25), (120, 60)  # characters and lines of code
LENSES = (46, 22)  # characters and lines the Lenses panel needs


class Room:
    def __init__(self, window) -> None:
        self.window, self.windows = window, window.code.windows
        self.switch = window.panel_switches["lenses"]
        self.make = make = MakeRoom(window.graph_widget, window.guide_display, self.plan)
        make.add("lenses", "Lenses", folded=self.switch.set_folded)
        make.add("code", "Code", held=lambda w: w.has_draft or w.pin.isChecked())
        self.switch.shown_changed.connect(self._lenses)
        self.windows.shown.connect(lambda _exhibit: self._code())
        self.windows.gone.connect(lambda _number: self._code_gone())
        self.windows.pinned.connect(make.keep)
        self._lenses(self.switch.shown())

    def apply(self, on: bool, movement: bool) -> None:
        self.make.move_ms = MOVE_MS if movement else 0
        self.make.set_on(on)
        self.make.refresh(glide=False)  # the text may have another size

    def _lenses(self, shown: bool) -> None:
        if shown and self.switch.placement == "floating":
            if self.make.card("lenses") is None:
                self.make.opened("lenses", self.switch.card)
        else:
            self.make.closed("lenses")

    def _code(self) -> None:
        w = self.windows.current()
        self.make.opened("code", w, w.title.text())

    def _code_gone(self) -> None:
        card = self.make.card("code")
        if card is not None and not card.number:
            self.make.closed("code")

    def plan(self, names: Sequence[str]) -> Plan:
        code = {}
        if "code" in names:
            w = self.make.card("code")
            for form, size in (("part", PART), ("full", FULL), ("wish", WISH)):
                needs = w.size_for(*size)
                code[form] = needs.width(), needs.height()
        card = self.switch.card
        text, least = QtGui.QFontMetrics(card.font()), card.minimumSizeHint()
        lenses = (
            max(LENSES[0] * text.averageCharWidth(), least.width()),
            max(LENSES[1] * text.lineSpacing(), least.height()),
        )
        return review_plan({n: self.make.strip_size(n) for n in names}, code, lenses)
