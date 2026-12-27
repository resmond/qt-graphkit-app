"""Room for what is in focus, in this window (D43; app glue): the Lenses panel and the code window
over the graph. The rules and the plan are ``graphkit_core.space``, the doing is qt-graphkit's
``MakeRoom``; here the two panels say when they open, and their spec files how large they need
to be (``mwidgets/panels``: ``lenses``, ``code``).

Off unless the setting *Make room for what is in focus* is on.
"""

from __future__ import annotations

from collections.abc import Sequence

from graphkit_core.space import Plan, review_plan
from qt_graphkit._qt import QtGui
from qt_graphkit.widgets import MakeRoom
from qt_graphkit.widgets.room import MOVE_MS


class Room:
    def __init__(self, window) -> None:
        self.window = window
        # a review's panel and its code: Lenses with the code window, or Review with the change's
        # (D45). One of each kind is open at a time, so they share a place in the plan.
        self.switches = [window.panel_switches[n] for n in ("lenses", "review")]
        # their sizes, in characters and lines, are their specs' (mwidgets/panels)
        code, lenses = window.panel_specs["code"], window.panel_specs["lenses"]
        self.code_sizes = {
            "part": code.description.least,
            "full": tuple(code.register["middle"]),
            "wish": code.description.wished,
        }
        self.lenses_least = lenses.description.least
        self.make = make = MakeRoom(window.graph_widget, window.guide_display, self.plan)
        make.add("lenses", "Lenses", folded=self._folded)
        make.add("code", "Code", held=lambda w: w.has_draft or w.pin.isChecked())
        for switch in self.switches:
            switch.shown_changed.connect(lambda shown, s=switch: self._panel(s, shown))
        for windows in (window.code.windows, window.changes.windows):
            windows.shown.connect(lambda _exhibit, w=windows: self._code(w))
            windows.gone.connect(lambda _number: self._code_gone())
            windows.rested.connect(lambda on, w=windows: self._rested(w, on))
            windows.pinned.connect(make.keep)
        for switch in self.switches:
            self._panel(switch, switch.shown())

    def apply(self, on: bool, movement: bool) -> None:
        self.make.move_ms = MOVE_MS if movement else 0
        self.make.set_on(on)
        self.make.refresh(glide=False)  # the text may have another size

    def _folded(self, on: bool) -> None:
        """The room maker folded the panel into a strip (or opened it again): it is still shown
        in the desk's model, which is told to keep it out of sight."""
        for switch in self.switches:
            if self.make.card("lenses") is switch.card:
                self.window.desk_view.hold(switch.name, on)

    def _panel(self, switch, shown: bool) -> None:
        here = self.make.card("lenses")
        if shown and switch.placement == "floating":
            if here is not switch.card:
                self.make.opened("lenses", switch.card, switch.card.title.text())
        elif here is switch.card:
            self.make.closed("lenses")
            self.window.desk_view.hold(switch.name, False)  # out of the plan: no strip keeps it

    def _code(self, windows) -> None:
        w = windows.current()
        self.make.opened("code", w, w.title.text())

    def _code_gone(self) -> None:
        card = self.make.card("code")
        if card is not None and not card.number:
            self.make.closed("code")

    def _rested(self, windows, on: bool) -> None:
        """The code left with its stage, or came back with it (D47)."""
        card = self.make.card("code")
        if on and card is not None and card.resting:
            self.make.closed("code")
        elif not on and windows.current() is not None:
            self._code(windows)

    def plan(self, names: Sequence[str]) -> Plan:
        code = {}
        if "code" in names:
            w = self.make.card("code")
            for form, size in self.code_sizes.items():
                needs = w.size_for(*size)
                code[form] = needs.width(), needs.height()
        card = self.make.card("lenses") or self.switches[0].card
        text, least = QtGui.QFontMetrics(card.font()), card.minimumSizeHint()
        lenses = (
            max(self.lenses_least[0] * text.averageCharWidth(), least.width()),
            max(self.lenses_least[1] * text.lineSpacing(), least.height()),
        )
        graph = not self.window.graph_widget.aside
        return review_plan({n: self.make.strip_size(n) for n in names}, code, lenses, graph)
