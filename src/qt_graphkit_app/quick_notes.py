"""Quick notes in the app (qt-graphkit D68): glue only. The card, the bubbles, the offer and
super-notes are qt-graphkit's (``widgets.quicknote``, ``widgets.supernotes``); the notes, the
queue, the rules that offer a note and the statement are graphkit-core's (``notes``); speech is
the settings' ``[hearing]`` server, cleaning the optional ``[cleaner]`` (S1-mini by Superwhisper,
off by default).

One entry point: **Quick note** (Ctrl+Alt+N), on the bottom bar. It first asks what the note is
about (D86): the button says **Select item**, and a click on anything in the window is attached
instead of doing what it does (in the graph it selects, as ever). That click, Esc or the button
again opens the note above the button. Its options are behind its ⋯ (D73).
With a note goes a picture of the window as it was when the note was opened, before the note stood
in it (D85): a file beside the queue, on this computer.
While the card is open and **Pick** is on, a click on a field of an MWidget card (one drawn the
unfolding way) attaches that field instead of changing it, outlined while attached.

**Each thing the note is about has a letter in a circle on it** (qt-graphkit D121): the selected
nodes, the item that was chosen first and the fields that were picked, in the order they were
attached. The card lists them with the same letters, the words of the note refer to them ("a hides
b"), and the note keeps which letter stood for which thing. The rule is
``graphkit_core.emblems``, the drawing and the card are qt-graphkit's; here the card is only told
where each thing is (``_where_thing``).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from graphkit_core.emblems import NODE
from graphkit_core.messages import REPORT
from graphkit_core.mwidget import design as D
from graphkit_core.mwidget.sharing import centred, narrowed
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
from qt_graphkit._qt import QtCore, QtGui, QtWidgets, Signal
from qt_graphkit.widgets import Bottom, Bubbles, NoteCard, OfferToast, UnfoldingBody
from qt_graphkit.widgets.look import scheme_at
from qt_graphkit.widgets.mwidget import MWidgets
from qt_graphkit.widgets.unfolding import CELL, editor

SPEC = "quick-note"
BUTTON = "bottom-bar/note"  # the bar's item it opens above
MARGIN, BIG_MARGIN, STEP = 14, 20, 60  # px: beside the card, round it when big, a narrowing
CHOOSE = "Select item"  # what the button says while it waits for a click


class QuickNotes(QtCore.QObject):
    """Quick notes over ``window`` (its central widget is where the card opens).

    ``context()`` gives what goes with a note besides the activity: nodes (selected), where,
    state. ``settings()`` gives the app's settings (for ``hearing`` and the ``[cleaner]``)."""

    shown = Signal(bool)  # a note was opened, or closed
    placed = Signal()  # it stands elsewhere, or is another size

    def __init__(
        self,
        window: QtWidgets.QMainWindow,
        mwidgets: MWidgets,
        context: Callable[[], dict],
        hearing: Callable[[], HearingConfig],
        cleaner: Callable[[], dict | None] = lambda: None,
        folder: Folder | None = None,
        bottom: Bottom | None = None,
        name_of: Callable[..., str] = lambda _w, _at=None: "",
        graph: Callable[[], QtWidgets.QWidget | None] = lambda: None,
        where: Callable[[str], QtCore.QRect | None] = lambda _name: None,
    ) -> None:
        super().__init__(window)
        self.window, self.mwidgets, self.bottom = window, mwidgets, bottom
        self.base_context, self.hearing, self.cleaner_settings = context, hearing, cleaner
        self.name_of, self.graph = name_of, graph  # a name for anything; where nodes are drawn
        self.where_named = where  # where a node is in the window, by its name as a target
        self._aimed: dict[str, QtWidgets.QWidget] = {}  # what was chosen first, by its name
        # a guide script leads: a choice set back is what it asked for, and no reason to ask why
        self.led: Callable[[], bool] = lambda: False
        self.choosing = False
        self._began: list[str] = []  # what was chosen before the open note
        self._button: QtWidgets.QToolButton | None = None  # lit while choosing
        self._aim: str | None = None  # what is pressed while choosing
        self.folder = folder or Folder(default_folder())
        self.activity = Activity()
        self.rules = [Reversal(), Failure()]
        self.card: NoteCard | None = None
        self.bubbles: Bubbles | None = None
        self.toast: OfferToast | None = None
        self._before: QtGui.QPixmap | None = None  # the window as a note was opened over it
        self.picked: dict[str, QtWidgets.QWidget] = {}
        self.values: dict[tuple[str, str], object] = {}
        self.source = f"qt-graphkit-app {revision(_here())}".strip()
        self.seen_values()
        if bottom is not None:
            bottom.company.connect(self._place)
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

    # ---- first, what it is about (D86)
    def choose(self) -> None:
        """Wait for a click on what the note is about; ``chosen`` ends it and opens the note."""
        if self.choosing or self.card is not None:
            return
        self.choosing, self._aim = True, None
        self._light()
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.CrossCursor)
        QtWidgets.QApplication.instance().installEventFilter(self)

    def chosen(self, target: str = "") -> None:
        """Choosing is over, with something or nothing: open the note."""
        if self.choosing:
            self.open(targets=[target] if target else [])

    def _stop_choosing(self) -> None:
        if not self.choosing:
            return
        self.choosing = False
        QtWidgets.QApplication.instance().removeEventFilter(self)
        QtWidgets.QApplication.restoreOverrideCursor()
        self._light()

    def _light(self) -> None:
        """The button in the colour that asks for attention, saying what to do; or as it was."""
        bar = self.mwidgets.bars.get("bottom-bar")
        button = bar.shown.get("note") if bar is not None else None
        if self.choosing and button is not None:
            scheme = scheme_at(button)
            self._button, self._said = button, button.text()
            button.setText(CHOOSE)
            button.setStyleSheet(
                f"QToolButton {{ background: {D.colour(scheme, 'mark')};"
                f" color: {D.colour(scheme, 'on-mark')}; border: none;"
                f" border-radius: {D.radius('small')}px; }}"
            )
        elif not self.choosing and self._button is not None:
            if self._button is button:  # not drawn again meanwhile
                button.setText(self._said)
                button.setStyleSheet("")
            self._button = None

    # ---- the card
    def open(
        self, trigger: str = "by hand", why: str = "", text: str = "", targets: list[str] = ()
    ) -> NoteCard:
        self._stop_choosing()
        if self.card is not None:
            self.card.open(trigger, why, text)
            return self.card
        self._before = self._picture()
        host = self.window.centralWidget() or self.window
        hearing = self.hearing()
        card = NoteCard(
            host,
            self.context,
            speech_here(hearing),
            hearing,
            listen_at_once=bool(self.mwidgets.value(SPEC, "listen")),
            cleaner=self._cleaner(),
            folder=self.folder,
            close_on_save=bool(self.mwidgets.value(SPEC, "close")),
        )
        self.card = card
        card.where = self._where_thing  # for the letter in a circle on each thing it is about
        card.targets, self._began = list(targets), list(targets)
        card.close_on_save_changed.connect(lambda on: self.mwidgets.set_value(SPEC, "close", on))
        self.bubbles = Bubbles(host)
        self.bubbles.chosen.connect(self._bubble)
        card.saved.connect(self._saved)
        card.edit_left.connect(lambda: self.bubbles and self.bubbles.mark(None))
        card.super_sent.connect(self._super_sent)
        card.expanded.connect(lambda _on: self._place())
        card.closed.connect(self.close)
        card.resized.connect(self._place)
        card.set_options(self._options())
        if self.bottom is not None and self.bottom.lists(SPEC):
            self.bottom.add(
                SPEC,
                card,
                True,
                here=lambda: not card.big and not card.by_hand,
                label=lambda: self.mwidgets.place_of(BUTTON, self.window),
            )
        QtWidgets.QApplication.instance().installEventFilter(self)  # Pick
        card.show()
        self._place()
        card.open(trigger, why, text)
        self.shown.emit(True)
        return card

    @property
    def idle(self) -> bool:
        """Whether a note is open with nothing in it that closing it would lose."""
        c = self.card
        return c is not None and not (
            c.big
            or c.editing
            or c.targets != self._began
            or c.hearer.listening
            or c.text.toPlainText().strip()
        )

    def _cleaner(self) -> CleanerConfig | None:
        on = self.mwidgets.value(SPEC, "clean")
        return CleanerConfig.read(self.cleaner_settings()) if on else None

    def _options(self) -> list[QtWidgets.QWidget]:
        """A control for each option of quick notes, in the person's order."""
        rows = []
        for p in self.mwidgets.arranged()[SPEC]:
            if not p.hidden and p.item.key != "close":  # that one is at the note's foot
                key, value = p.item.key, self.mwidgets.value(SPEC, p.item.key)
                w = editor(p.item, value, lambda v, k=key: self.mwidgets.set_value(SPEC, k, v))
                w.setObjectName(f"option:{key}")
                w.setToolTip(p.item.tip)
                w.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)  # typing stays in the note
                rows.append(w)
        return rows

    def close(self) -> None:
        if self.card is None:
            return
        if self.bottom is not None:
            self.bottom.remove(SPEC, True)
        QtWidgets.QApplication.instance().removeEventFilter(self)
        for w in (self.card, self.bubbles):
            if w is not None:
                w.hide()
                w.deleteLater()
        self.card = self.bubbles = self._before = None
        self._unpick_all()
        self._aimed.clear()
        self.shown.emit(False)

    def sizes(self) -> tuple[int, int, tuple[int, int]]:
        """The note's wished and least width and its size with super-notes open, in pixels: its
        spec says them in characters and lines (``mwidgets/quick-note.yaml``, ``register``)."""
        say = self.mwidgets.specs[SPEC].register
        wished, least = (round(say[k][0] * CELL[0]) for k in ("wished", "least"))
        return wished, least, (say["big"][0] * CELL[0], say["big"][1] * CELL[1])

    def _place(self) -> None:
        card, host = self.card, self.card.parentWidget() if self.card else None
        if card is None or host is None:
            return
        wished, least, big = self.sizes()
        room = (host.width(), host.height())
        if card.big:
            card.setGeometry(*centred(room, big, BIG_MARGIN))
        else:
            card.layout().activate()
            listed = self.bottom is not None and self.bottom.lists(SPEC)

            def fits(size: tuple[int, int]) -> bool:  # beside another open card it is narrower
                return not listed or self.bottom.fits(SPEC, QtCore.QSize(*size), True)

            wide = min(wished, room[0] - 2 * MARGIN)
            w, h = narrowed(wide, least, STEP, card.needed, fits)
            card.resize(w, h)
            if card.by_hand:
                pass  # where the person dragged it
            elif listed:
                at = self.bottom.where(SPEC, card.size(), True)
                card.move(host.mapFrom(self.window, at))
            else:
                card.move(MARGIN, room[1] - h - MARGIN)
        card.raise_()
        self._bubbles_along()
        self.placed.emit()

    def _where_thing(self, thing: str) -> QtCore.QRect | None:
        """Where a thing the note is about is in the window now (None: it cannot be seen): a
        node by the guide's display, what was chosen or picked by its widget."""
        if thing.startswith(NODE):
            return self.where_named(thing)
        w = self.picked.get(thing) or self._aimed.get(thing)
        try:
            if w is None or not w.isVisible() or not self.window.isAncestorOf(w):
                return None
            return QtCore.QRect(w.mapTo(self.window, QtCore.QPoint(0, 0)), w.size())
        except RuntimeError:  # gone with a rebuilt card
            return None

    def where(self) -> QtCore.QRect | None:
        """The open note, in the window's coordinates."""
        card = self.card
        if card is None or not card.isVisible():
            return None
        return QtCore.QRect(card.mapTo(self.window, QtCore.QPoint(0, 0)), card.size())

    def _bubbles_along(self) -> None:
        """The bubbles of the notes said so far stand on the note, wherever it goes."""
        card = self.card
        if card is not None and self.bubbles is not None:
            self.bubbles.setVisible(not card.big and bool(self.bubbles.notes))
            at = QtCore.QPoint(card.x(), card.y() - 8)
            self.bubbles.anchor(at, 0, min(card.width(), 420))

    # ---- notes out
    def _picture(self) -> QtGui.QPixmap | None:
        return self.window.grab() if self.mwidgets.value(SPEC, "picture") else None

    def _keep_picture(self, note) -> None:
        """The first note has the window before it was opened, a later one as it is now."""
        picture, self._before = self._before or self._picture(), None
        path = self.folder.pictures / f"{note.id}.png"
        if picture is None or note.picture:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return  # the note counts, not its picture
        if picture.save(str(path)):
            note.picture = str(path)

    def _saved(self, note) -> None:
        queue = self.folder.queue
        self._keep_picture(note)
        if note.edited and queue.has(note.id):
            queue.replace(note)
        else:
            queue.add(note)
        if self.bubbles is not None:
            self.bubbles.put(note)
            self.bubbles.mark(None)
        self._unpick_all()
        self._began = []
        self._place()
        if self.card is not None and self.card.close_on_save.isChecked():
            self.window.say(REPORT, "The note is saved")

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
        self.window.say(REPORT, "The statement is sent: in the notes queue and on the clipboard")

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
    def _choice(self, obj, e) -> bool:
        """An event while choosing: whether it goes no further."""
        kind, T = e.type(), QtCore.QEvent.Type  # noqa: N806
        if kind in (T.ShortcutOverride, T.KeyPress) and e.key() == QtCore.Qt.Key.Key_Escape:
            if kind == T.KeyPress:
                self.chosen()
            else:
                e.accept()  # no shortcut of the window's: the key itself comes next
            return True
        if (
            kind not in (T.MouseButtonPress, T.MouseButtonRelease)
            or not isinstance(obj, QtWidgets.QWidget)
            or e.button() != QtCore.Qt.MouseButton.LeftButton
            or obj is self._button
            or obj.window().windowType() == QtCore.Qt.WindowType.Popup
            or QtWidgets.QApplication.activeModalWidget() is not None
        ):
            return False
        if obj is self.graph():  # it selects a node, as ever; the note takes what is selected
            if kind == T.MouseButtonRelease:
                QtCore.QTimer.singleShot(0, self, self._chosen_in_graph)
            return False
        if kind == T.MouseButtonPress:
            field = self.field_at(obj)
            self._aim = field[0] if field else self.name_of(obj, e.position().toPoint())
            if self._aim:
                self._aimed[self._aim] = field[1] if field else obj
        elif self._aim is not None:  # the click ends first: no note in the middle of it
            QtCore.QTimer.singleShot(0, self, lambda name=self._aim: self.chosen(name))
        return True

    def _chosen_in_graph(self) -> None:
        self.chosen("" if self.base_context().get("nodes") else self.name_of(self.graph()))

    def eventFilter(self, obj, e) -> bool:  # noqa: N802 - Qt override
        if self.choosing:
            return self._choice(obj, e)
        card = self.card
        if card is not None and obj is card and e.type() == QtCore.QEvent.Type.Move:
            self._bubbles_along()
            return False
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
        if mwidget == SPEC and self.card is not None:
            self.card.use(bool(self.mwidgets.value(SPEC, "listen")), self._cleaner())
        if old is not None and old != value and not self.led():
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
