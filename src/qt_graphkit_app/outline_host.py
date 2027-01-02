"""The outline panel in this window (app glue): a draft of an axis (``graphkit_core.outline``) as a
panel of the desk, with the design anchors of ``qt_graphkit.widgets.outline_panel``. It is opened
from the Source menu (``open``), and shown and hidden through the door as every panel is
(``MainWindow.show_panel``).

Its parts are targets of a guide, and what a guide, a script or an agent may press is what only
changes the view. Two things are the person's alone: a standing mark, which agrees a row in the
draft, and the clause card's Accept, which keeps a cascade.

- ``outline:<row>`` is a row, by its words, its mini-id or its key; ``outline:<row>/fold`` a piece
  of it (``id``, ``standing``, ``fold``, ``hint``, ``count``, ``box``, ``anchor`` for its "@",
  ``words`` for its open definition). ``+shift`` or ``+ctrl`` behind it: with that key held.
- ``clause:card`` is the clause card, ``clause:<slot>`` a bubble of its strip (``match``: which
  rows), ``clause:<part>=<choice>`` a choice that is shown, ``clause:accept`` and
  ``clause:cancel`` its buttons.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.cascade import rows as R
from graphkit_core.cascade.design import Table
from graphkit_core.components import words as W
from graphkit_core.outline.draft import OutlineError
from graphkit_core.outline.file import DRAFT, DraftFile
from graphkit_core.outline.state import WORDS
from qt_graphkit._qt import QtCore, QtWidgets
from qt_graphkit.widgets import GuideDisplay, OutlinePanel
from qt_graphkit.widgets.clause_card import ACCEPT
from qt_graphkit.widgets.guide import Found

PANEL = "outline"
ROWS, CLAUSE, CARD = "outline", "clause", "card"  # the targets' prefixes, and the card itself
SHIFT, CTRL = "+shift", "+ctrl"
PIECES = {
    R.ID: "The mini-id of",
    R.STANDING: "The standing mark of",
    R.FOLD: "The fold mark of",
    R.HINT: "The definition hint of",
    R.COUNT: "The count of",
    R.BOX: "The selection box of",
    R.ANCHOR: "The design anchor of",
    WORDS: "The definition of",
}


class OutlineHost(QtCore.QObject):
    def __init__(self, window: QtWidgets.QMainWindow) -> None:
        super().__init__(window)
        self.window = window
        self.table = Table()  # one clause open at a time, of all the panels that have anchors
        self.panel = OutlinePanel(table=self.table, around=self.around)
        self.dock = window.add_panel(PANEL, self.panel)
        window.desk_view.extras[PANEL] = self.panel.options

    def around(self) -> QtWidgets.QWidget:
        """The panel of the desk that it stands in: the clause card goes beside all of that."""
        dv = self.window.desk_view
        sid = dv.panel_of(self.panel)
        return dv.panel(sid) if sid else self.panel

    # ---- a draft
    def open(self, path: str | Path, by: str = W.HAND) -> None:
        """Show this draft. Raises ``OutlineError`` for what is no draft, or cannot be read."""
        file = DraftFile(path)
        name = file.read().name  # first: what cannot be read changes nothing
        self.panel.open(file)
        self.dock.setWindowTitle(f"Outline: {name}")
        self.window.show_panel(PANEL, by=by)

    def ask_open(self) -> None:
        file = self.panel.outline.file.path.parent if self.panel.outline is not None else ""
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self.window, "Open a draft", str(file), f"Drafts (*{DRAFT})"
        )
        if not path:
            return
        try:
            self.open(path)
        except OutlineError as exc:
            QtWidgets.QMessageBox.warning(self.window, "Open a draft", str(exc))

    # ---- its parts, for a guide
    def targets(self, display: GuideDisplay) -> None:
        p, spec = self.panel, self.window.panel_specs[PANEL]
        menu = self.window.desk_view.panel(PANEL).more_b
        for key, widget, press, checked in (
            ("definitions", p.definitions, None, None),
            ("fold-all", p.fold, None, None),
            ("anchors", menu, self._turn, self._anchored),
            ("root-anchor", p.at, None, None),
        ):
            item = spec.item(key)
            display.add(
                f"{PANEL}.{key}",
                item.label,
                widget,
                safe=item.others_may_press,
                press=press,
                checked=checked,
            )
        display.add_found(ROWS, self._row, self._rows)
        display.add_found(CLAUSE, self._clause, self._parts)
        display.in_use.append(self.card_at)
        display.painted.append(self.words_at)
        p.told.connect(display.room_changed)

    def _anchored(self) -> bool:
        return self.panel.outline is not None and self.panel.outline.design.on

    def _turn(self) -> None:
        self.panel.set_anchors(not self._anchored())

    def _row(self, name: str) -> Found | None:
        shift, ctrl = name.endswith(SHIFT), name.endswith(CTRL)
        key, role = self.panel.named(name.removesuffix(SHIFT).removesuffix(CTRL))
        rows = self.panel.rows
        row = rows.state.row(key)
        if row is None or (role != R.ROW and rows.spot(key, role).isEmpty()):
            return None
        title = f"{PIECES[role]} {row.name}" if role in PIECES else row.name
        checked = None
        if role == R.FOLD:
            checked = row.folded
        elif role == R.BOX:
            checked = row.picked

        def press() -> None:
            rows.press(key, role, shift, ctrl)

        def meant(*told) -> bool:
            return told == (key, role, shift, ctrl)

        return Found(
            title,
            rows.viewport(),
            press if row.answers.get(role) not in (None, R.AGREE) else None,
            checked,
            lambda: rows.show_row(key),
            hand=(press, rows.pressed),
            part=rows.spot(key, role),
            meant=meant,
        )

    def _rows(self) -> list[str]:
        state = self.panel.rows.state
        return [
            name
            for r in state.rows
            for name in (r.label, *(f"{r.label}/{role}" for role in PIECES if role in r.answers))
        ]

    def _clause(self, name: str) -> Found | None:
        card = self.panel.card
        if card is None or card.shown is None:
            return None
        if name == CARD:
            return Found(card.title.text(), card)
        b = card.part(name)
        if b is None:
            return None
        words = b.text().replace("&&", "&").partition("\n")[0]
        checked = b.property("state") == "on" if "=" in name else None
        return Found(words, b, b.click if name != ACCEPT else None, checked)

    def _parts(self) -> list[str]:
        card = self.panel.card
        return [CARD, *card.parts()] if card is not None and card.shown is not None else []

    def card_at(self) -> QtCore.QRect | None:
        """Where the clause card stands in the window: no speaking box goes over it."""
        card = self.panel.card
        if card is None or not card.isVisible():
            return None
        return QtCore.QRect(card.mapTo(self.window, QtCore.QPoint(0, 0)), card.size())

    def words_at(self) -> list[QtCore.QRect]:
        """Where the rows have their words, in the window."""
        rows = self.panel.rows
        if not rows.isVisible():
            return []
        by = rows.viewport().mapTo(self.window, QtCore.QPoint(0, 0))
        return [r.translated(by) for r in rows.words()]


__all__ = ["PANEL", "OutlineHost"]
