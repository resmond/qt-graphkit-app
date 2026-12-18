"""Quick notes in the app (qt-graphkit D68): glue only. The card, the bubbles, the offer and
super-notes are qt-graphkit's (``widgets.quicknote``, ``widgets.supernotes``); the notes, the
queue, the rules that offer a note and the statement are graphkit-core's (``notes``); speech is
the settings' ``[hearing]`` server, cleaning the optional ``[cleaner]`` (S1-mini by Superwhisper,
off by default).

One entry point: **New quick note** (Ctrl+Alt+N), on the bottom bar and the Quick notes card.
While the card is open and **Pick** is on, a click on a field of an MWidget card (one drawn the
unfolding way) attaches that field instead of changing it, outlined while attached.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from graphkit_core.notes import (
    SUPER,
    Activity,
    Failure,
    Folder,
    Reversal,
    default_folder,
    make_note,
    offered,
    revision,
)
from graphkit_core.talk.cleaning import CleanerConfig
from graphkit_core.talk.dictation import speech_here
from graphkit_core.talk.hearing import HearingConfig
from qt_graphkit._qt import QtCore, QtWidgets
from qt_graphkit.widgets import Bubbles, NoteCard, OfferToast, UnfoldingBody
from qt_graphkit.widgets.mwidget import MWidgets

SPEC = "quick-note"
WIDTH, BIG = 520, (1100, 700)


class QuickNotes(QtCore.QObject):
    """Quick notes over ``window`` (its central widget is where the card opens).

    ``context()`` gives what goes with a note besides the activity: nodes (selected), where,
    state. ``settings()`` gives the app's settings (for ``hearing`` and the ``[cleaner]``)."""

    def __init__(
        self,
        window: QtWidgets.QMainWindow,
        mwidgets: MWidgets,
        context: Callable[[], dict],
        hearing: Callable[[], HearingConfig],
        cleaner: Callable[[], dict | None] = lambda: None,
        folder: Folder | None = None,
    ) -> None:
        super().__init__(window)
        self.window, self.mwidgets = window, mwidgets
        self.base_context, self.hearing, self.cleaner_settings = context, hearing, cleaner
        self.folder = folder or Folder(default_folder())
        self.activity = Activity()
        self.rules = [Reversal(), Failure()]
        self.card: NoteCard | None = None
        self.bubbles: Bubbles | None = None
        self.toast: OfferToast | None = None
        self.picked: dict[str, QtWidgets.QWidget] = {}
        self.values: dict[tuple[str, str], object] = {}
        self.source = f"qt-graphkit-app {revision(_here())}".strip()
        self.seen_values()
        mwidgets.value_changed.connect(self._value_changed)

    def seen_values(self) -> None:
        """What each choice is now, so a change knows what it was before (call again once the
        host has offered its toggles)."""
        for spec in self.mwidgets.specs.values():
            for item in spec.items:
                if item.kind in ("choice", "slider", "toggle"):
                    self.values[(spec.id, item.key)] = self.mwidgets.value(spec.id, item.key)

    # ---- what goes with a note
    def titles(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for spec in self.mwidgets.specs.values():
            out[spec.id] = spec.title
            for item in spec.items:
                out.setdefault(item.key, item.label)
        return out

    def context(self) -> dict:
        c = dict(self.base_context())
        c.setdefault("nodes", [])
        c.update(activity=self.activity, titles=self.titles(), source=self.source)
        return c

    def did(self, what: str) -> None:
        self.activity.did(what)

    # ---- the card
    def open(self, trigger: str = "by hand", why: str = "", text: str = "") -> NoteCard:
        if self.card is not None:
            self.card.open(trigger, why, text)
            return self.card
        host = self.window.centralWidget() or self.window
        value = self.mwidgets.value
        cleaner = CleanerConfig.read(self.cleaner_settings()) if value(SPEC, "clean") else None
        hearing = self.hearing()
        card = NoteCard(
            host,
            self.context,
            speech_here(hearing),
            hearing,
            listen_at_once=bool(value(SPEC, "listen")),
            cleaner=cleaner,
            folder=self.folder,
        )
        self.card = card
        self.bubbles = Bubbles(host)
        self.bubbles.chosen.connect(self._bubble)
        card.saved.connect(self._saved)
        card.edit_left.connect(lambda: self.bubbles and self.bubbles.mark(None))
        card.super_sent.connect(self._super_sent)
        card.expanded.connect(lambda _on: self._place())
        card.closed.connect(self.close)
        QtWidgets.QApplication.instance().installEventFilter(self)  # Pick
        card.show()
        self._place()
        card.open(trigger, why, text)
        return card

    def close(self) -> None:
        QtWidgets.QApplication.instance().removeEventFilter(self)
        for w in (self.card, self.bubbles):
            if w is not None:
                w.hide()
                w.deleteLater()
        self.card = self.bubbles = None
        self._unpick_all()

    def _place(self) -> None:
        card, host = self.card, self.card.parentWidget() if self.card else None
        if card is None or host is None:
            return
        if card.big:
            w, h = min(BIG[0], host.width() - 40), min(BIG[1], host.height() - 40)
            card.setGeometry((host.width() - w) // 2, (host.height() - h) // 2, w, h)
        else:
            card.layout().activate()
            w = min(WIDTH, host.width() - 28)
            h = card.needed(w)
            card.setGeometry(14, host.height() - h - 44, w, h)  # clear of the View card's label
        card.raise_()
        if self.bubbles is not None:
            self.bubbles.setVisible(not card.big and bool(self.bubbles.notes))
            self.bubbles.anchor(QtCore.QPoint(14, card.y() - 8), 0, min(card.width(), 420))

    # ---- notes out
    def _saved(self, note) -> None:
        queue = self.folder.queue
        if note.edited and queue.has(note.id):
            queue.replace(note)
        else:
            queue.add(note)
        if self.bubbles is not None:
            self.bubbles.put(note)
            self.bubbles.mark(None)
        self._unpick_all()
        self._place()

    def _super_sent(self, markdown: str) -> None:
        c = self.context()
        note = make_note(
            markdown,
            nodes=c["nodes"],
            tags=[SUPER],
            activity=self.activity,
            where=c.get("where", ""),
            state=c.get("state", {}),
            source=self.source,
            trigger="super-note",
        )
        self.folder.queue.add(note)
        self.window.statusBar().showMessage(
            "The statement is sent: in the notes queue and on the clipboard", 6000
        )

    def _bubble(self, kind: str, note) -> None:
        if self.card is None or self.bubbles is None:
            return
        if kind == "delete":
            self.folder.queue.remove(note.id)
            self.bubbles.drop(note.id)
            self._place()
            return
        self.bubbles.mark(note.id)
        self.card.edit(note, add=kind == "add")

    # ---- Pick: a click on a card's field attaches it
    def eventFilter(self, obj, e) -> bool:  # noqa: N802 - Qt override
        card = self.card
        if (
            card is None
            or not card.picking
            or e.type() != QtCore.QEvent.Type.MouseButtonPress
            or not isinstance(obj, QtWidgets.QWidget)
            or card.isAncestorOf(obj)
            or obj is card
        ):
            return False
        target = self.field_at(obj)
        if target is None:
            return False
        name, widget, body = target
        if name in self.picked:
            self.picked.pop(name)
            widget.setProperty("picked", False)
        else:
            self.picked[name] = widget
            widget.setProperty("picked", True)
        body._mark()
        card.toggle_target(name)
        return True

    @staticmethod
    def field_at(w: QtWidgets.QWidget):
        """The field a widget belongs to, on a card drawn the unfolding way: (target, the
        field's widget, the card's body), or None."""
        field = None
        while w is not None:
            if field is None and w.property("field") is not None:
                field = w
            if isinstance(w, UnfoldingBody):
                if field is None:
                    return None
                return f"{w.id}/{field.property('field')}", field, w
            w = w.parentWidget()
        return None

    def _unpick_all(self) -> None:
        for w in self.picked.values():
            try:
                w.setProperty("picked", False)
                w.style().unpolish(w)
                w.style().polish(w)
            except RuntimeError:  # gone with a rebuilt card
                pass
        self.picked.clear()

    # ---- offers: the rules see what happens
    def _value_changed(self, mwidget: str, key: str, value) -> None:
        old = self.values.get((mwidget, key))
        self.values[(mwidget, key)] = value
        self.did(f"{mwidget}: {key} = {value}")
        if old is not None and old != value:
            title = f"{self.titles().get(mwidget, mwidget)} › {self.titles().get(key, key)}"
            self.seen(
                "option", {"key": f"{mwidget}/{key}", "old": old, "new": value, "title": title}
            )

    def error(self, text: str) -> None:
        """Something went wrong inside the app (its exception hook calls this)."""
        self.did(f"error: {text[:60]}")
        self.seen("error", {"error": text[:120]})

    def seen(self, event: str, data: dict, now: float | None = None) -> None:
        if self.card is not None or not self.mwidgets.value(SPEC, "offers"):
            return
        offer = offered(self.rules, event, data, time.time() if now is None else now)
        if offer is None:
            return
        if self.toast is not None:
            try:
                self.toast.deleteLater()
            except RuntimeError:
                pass
        host = self.window.centralWidget() or self.window
        toast = OfferToast(host, offer)
        toast.accepted.connect(lambda o: self.open(f"rule: {o.rule}", o.prompt, o.text))
        toast.adjustSize()
        toast.move((host.width() - toast.width()) // 2, 12)
        toast.show()
        toast.raise_()
        self.toast = toast


def _here() -> Path:
    return Path(__file__).resolve().parent
