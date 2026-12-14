"""Proposed changes in this window (D45; app glue): the Review panel, the change window beside it,
where verdicts and comments go. The rules are ``graphkit_core.review``, the diff is
``graphkit_core.exhibit.change`` drawn by qt-graphkit's ``ChangeWindows``.
"""

from __future__ import annotations

from typing import Any

from graphkit_core.exhibit import CommentStore, ExhibitError, Lines
from graphkit_core.exhibit.change import ChangePlace
from graphkit_core.exhibit.change_desk import ChangeDesk
from graphkit_core.review import (
    CHANGE,
    CHANGE_FIRST,
    INTRO,
    ReviewFolder,
    ReviewSession,
    VerdictStore,
)
from qt_graphkit._qt import QtCore
from qt_graphkit.widgets import ChangeWindows

from qt_graphkit_app import state as app_state
from qt_graphkit_app.review_widget import ReviewPane


class ProposedChanges:
    def __init__(self, window) -> None:
        self.window = window
        self.windows: ChangeWindows | None = None
        self._shown = ""  # the name of the change whose window is open or was
        self.pane = ReviewPane(self.folder, self.start, self._verdicts, self._save)
        self.pane.changed.connect(self._step)
        self.pane.place_wanted.connect(self.show)
        self.pane.order_picked.connect(lambda order: app_state.remember(review_order=order))

    def connect(self) -> None:
        """Once the window has its guide and its code window."""
        w = self.window
        self.desk = ChangeDesk(CommentStore(app_state.data_dir() / "comments"))
        self.windows = ChangeWindows(w, self.desk, w.code.checkouts, w.code.person)
        self.windows.restore(**app_state.code_window("change_window"))
        self.windows.beside = self._beside
        self.windows.remembered.connect(
            lambda kept: app_state.remember_code_window(kept, "change_window")
        )
        self.set_colours(w.settings.change_colours)
        w.guide_display.add_places(self.windows)
        w.guide_display.stand_clear(self.pane, self.pane.box)

    def set_colours(self, name: str) -> None:
        self.windows.set_colours(name)
        self.pane.set_colours(name)

    def _beside(self) -> QtCore.QRect | None:
        pane = self.pane
        if not pane.isVisible() or pane.window() is not self.window:
            return None
        return QtCore.QRect(pane.mapTo(self.window, QtCore.QPoint(0, 0)), pane.size())

    # ---- what the panel needs --------------------------------------------------------------------
    def folder(self) -> ReviewFolder | None:
        entry = self.window._source_entry()
        return ReviewFolder(entry.changes) if entry and entry.changes else None

    def start(self, subject) -> ReviewSession:
        order = app_state.load().get("review_order", CHANGE_FIRST)
        return ReviewSession(subject, self.window.code.checkouts(), order)

    def where(self) -> dict[str, Any] | None:
        """For an agent: the change that is judged now, the order and the step (None: none is)."""
        s = self.pane.session
        if s is None or not self.window.panel_switches["review"].shown():
            return None
        return {"change": s.subject.title} | s.walk.describe()

    def _store(self) -> VerdictStore | None:
        folder = self.folder()
        return VerdictStore(folder.root) if folder is not None else None

    def _verdicts(self, name: str) -> list[dict[str, Any]]:
        store = self._store()
        return store.of(name) if store is not None else []

    def _save(self, session: ReviewSession, verdict: str, note: str) -> dict[str, Any]:
        store = self._store()
        if store is None:
            raise ValueError("this source has no folder for proposed changes")
        person = self.window.code.person()
        return store.add(
            session.subject,
            session.change,
            verdict,
            note,
            person,
            session.walk,
            self.window.tag(),
        )

    # ---- the diff --------------------------------------------------------------------------------
    def _open(self) -> bool:
        w = self.windows.current()
        return w is not None and bool(w.number)

    def _step(self) -> None:
        """Another step or another change: the window opens at Change, and what is marked in it is
        the step's. It goes at the introduction and with the last change."""
        s = self.pane.session
        name = s.subject.name if s is not None else ""
        if self._open() and (name != self._shown or s.walk.at == INTRO):
            self.close()
        if s is None or s.change is None:
            return
        if s.walk.at == CHANGE:
            self.show()
        elif self._open():
            marks = s.exhibit().marks
            self.desk.mark(marks)
            if marks:  # the first one comes into view
                first = marks[0].rows
                self.windows.current().go(Lines(first[0], first[-1]), 250)

    def show(self, place: ChangePlace | None = None) -> None:
        """The change's window, at ``place``."""
        s = self.pane.session
        if s is None:
            return
        try:
            ex = s.exhibit()
            self._shown = s.subject.name
            self.desk.show(ex, ex.change.rows_of(place) if place is not None else None)
        except (ExhibitError, ValueError) as exc:
            self.pane.say(f"It cannot be shown: {exc}")

    def close(self) -> None:
        for w in self.windows.windows:
            if w.number and not w.has_draft:
                self.desk.close(w.number)

    def refresh(self) -> None:
        """Another source is open, or the panel is shown again."""
        if self.windows is not None:
            self.pane.refresh()
