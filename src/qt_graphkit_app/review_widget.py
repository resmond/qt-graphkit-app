"""``ReviewPane``: judging a proposed change step by step (D45, a provisional strategy).

Thin: the files, the steps and their two orders, what each page says and the verdicts are
``graphkit_core.review``; the diff itself is in a window of its own (``changes.py``). Here is the
list; the steps, their page and the verdicts are ``judging.Judging``, as for a finding.

Everything but the verdict and its note only changes what is shown, so an agent may press it. A
verdict is written by a person's press on one of its buttons, and by nothing else.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from graphkit_core.exhibit.change_page import STANDARD
from graphkit_core.exhibit.page import event_of
from graphkit_core.fold import change_title
from graphkit_core.review import (
    VERDICT,
    VERDICTS,
    ReviewFolder,
    ReviewSession,
)
from graphkit_core.review.kinds import PROPOSED
from graphkit_core.review.page import ReviewPage
from graphkit_core.review.subject import Entry, ProposedChange
from qt_graphkit._qt import Qt, QtCore, QtWidgets, Signal
from qt_graphkit.widgets import Accordion

from qt_graphkit_app.judging import Judging

CHANGES = "change"  # the one list that folds
ROWS = 4  # of the list, at most: the page needs the room


class ReviewPane(QtWidgets.QWidget):
    changed = Signal()  # another subject or step: what is marked in the diff changes too
    place_wanted = Signal(object)  # a ChangePlace: show the change there
    order_picked = Signal(str)  # to be remembered
    given = Signal(object)  # the verdict that was written

    def __init__(
        self,
        folder: Callable[[], ReviewFolder | None],
        start: Callable[[ProposedChange], ReviewSession],
        verdicts: Callable[[str], list[Mapping[str, Any]]],
        save: Callable[[ReviewSession, str, str], dict[str, Any]],
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """``start(subject)`` reads the change; ``verdicts(name)`` gives those on it so far;
        ``save(session, verdict, note)`` writes one (ValueError or OSError: why not)."""
        super().__init__(parent)
        self.folder, self.start, self.verdicts, self.save = folder, start, verdicts, save
        self.entries: list[Entry] = []
        self.sessions: dict[ProposedChange, ReviewSession] = {}  # while the app runs
        self.session: ReviewSession | None = None
        self.colours = STANDARD  # of removed and added

        self.list = QtWidgets.QListWidget()
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.judging = j = Judging(PROPOSED)
        self.orders, self.steps, self.buttons = j.orders, j.steps, j.buttons
        self.first, self.previous, self.next, self.final = j.first, j.previous, j.next, j.final
        self.intro, self.page, self.box, self.note = j.intro, j.page, j.box, j.note
        self.note.setPlaceholderText("Your note: what has to change, or what you want to say")
        self.message = QtWidgets.QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)

        layout = QtWidgets.QVBoxLayout(self)
        self.folds = Accordion((CHANGES,), self)  # the list folds once a change is picked (D46)
        layout.addWidget(self.folds.add(CHANGES, self.list, self.list))
        layout.addWidget(self.judging, 1)
        layout.addWidget(self.message)
        layout.addStretch(0)

        self.list.itemSelectionChanged.connect(self._list_picked)
        self.judging.order_wanted.connect(self.set_order)
        self.judging.step_wanted.connect(self.go)
        self.judging.judged.connect(self._judge)
        self.judging.link.connect(self._link)
        self.refresh()

    # ---- the list ------------------------------------------------------------------------------
    def refresh(self) -> None:
        """Read the folder again; the picked change stays picked."""
        keep = self.session.subject.name if self.session else ""
        folder = self.folder()
        try:
            self.entries = folder.entries() if folder is not None else []
        except OSError as exc:
            self.entries = []
            self.say(str(exc))
        self.list.blockSignals(True)
        self.list.clear()
        for e in self.entries:
            item = QtWidgets.QListWidgetItem(e.title)
            item.setToolTip(e.problem or e.subject.summary)
            self.list.addItem(item)
            if e.name == keep:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self._fit_list()
        if folder is None:
            self.say(
                'No proposed changes: name their folder as changes = "..." for this source in '
                "sources.toml."
            )
        elif not self.entries:
            self.say("There is no proposed change in the folder.")
        else:
            self.say("" if self.list.selectedItems() else "Pick a proposed change to judge it.")
        self._picked(say=False)

    def _list_picked(self) -> None:
        self._picked()
        self.folds.picked(CHANGES)

    def choose(self, name: str) -> bool:
        """Pick the proposed change with this name; whether there is one."""
        for row, e in enumerate(self.entries):
            if e.name == name:
                if self.session is None or self.session.subject.name != name:
                    self.list.setCurrentRow(row)
                return True
        return False

    def _fit_list(self) -> None:
        rows = min(max(self.list.count(), 1), ROWS)
        high = self.list.sizeHintForRow(0) if self.list.count() else 20
        self.list.setFixedHeight(rows * max(high, 18) + 2 * self.list.frameWidth() + 4)

    def _picked(self, say: bool = True) -> None:
        row = self.list.currentRow() if self.list.selectedItems() else -1
        entry = self.entries[row] if 0 <= row < len(self.entries) else None
        before = self.session
        usable = entry is not None and entry.subject is not None
        title = change_title(row if usable else -1, len(self.entries))
        self.folds.put(CHANGES, usable, title)
        if entry is None or entry.subject is None:
            self.session = None
            if entry is not None:
                self.say(entry.problem)
        else:
            s = entry.subject
            if s not in self.sessions or self.sessions[s].change is None:
                self.sessions[s] = made = self.start(s)
                made.walk.watch(lambda what, m=made: self._moved(m, what))
            self.session = self.sessions[s]
            if before is not self.session and before is not None:
                self.note.clear()
            if say:
                self.say("")
        self._show()
        if self.session is not before:
            self.changed.emit()

    def say(self, text: str) -> None:
        self.message.setText(text)
        self.message.setVisible(bool(text))

    def set_colours(self, name: str) -> None:
        self.colours = name
        self._show()

    # ---- the steps -----------------------------------------------------------------------------
    def go(self, step: str | None) -> None:
        if self.session is None or step is None:
            return
        if not self.session.walk.go(step):  # shown again: its diff may have been closed
            self._moved(self.session, "step")

    def _moved(self, session: ReviewSession, what: str) -> None:
        """The walk is at another step or in another order, whichever window moved it (D49)."""
        if session is not self.session:
            return
        if what == "step":
            self.say("")
            self._show()
            self.changed.emit()
        elif what == "order":
            self._show()
            self.order_picked.emit(session.walk.order)

    def set_order(self, order: str) -> None:
        """The other order; the step stays."""
        if self.session is None:
            return
        if not self.session.walk.set_order(order):
            self._show()  # its button stays down

    def _show(self) -> None:
        s, j = self.session, self.judging
        j.setVisible(s is not None)
        self.layout().setStretch(self.layout().count() - 1, 0 if s is not None else 1)
        if s is None:
            return
        so_far = self.verdicts(s.subject.name) if s.walk.at == VERDICT else ()
        page = ReviewPage(
            s.subject, s.change, s.walk, j.foreign, j.dark, s.problem, so_far, self.colours
        )
        j.show_walk(s.walk, page, s.subject, s.change is not None)

    def _link(self, url: QtCore.QUrl) -> None:
        event = event_of(url.toString(QtCore.QUrl.ComponentFormattingOption.FullyEncoded))
        s = self.session
        if event is None or s is None:
            return
        if event.kind == "step" and event.id in s.walk.steps:
            self.go(event.id)
        elif event.kind == "place" and (place := s.place(event.id)) is not None:
            self.place_wanted.emit(place)
        elif event.kind == "file" and event.id.isdigit() and s.change is not None:
            if int(event.id) < len(s.change.files):
                self.place_wanted.emit(s.change.place_of_file(int(event.id)))

    # ---- the verdict ---------------------------------------------------------------------------
    def _judge(self, verdict: str) -> None:
        """A press on one of the three."""
        s = self.session
        if s is None or s.change is None:
            return
        try:
            record = self.save(s, verdict, self.note.toPlainText())
        except (ValueError, OSError) as exc:
            self.say(str(exc))
            self.note.setFocus()
            return
        self.note.clear()
        s.judged(record)
        self._show()
        self.say(f"Saved: {VERDICTS[verdict].past.lower()}. Nothing was merged.")
        self.given.emit(record)

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().changeEvent(event)
        kinds = (QtCore.QEvent.Type.PaletteChange, QtCore.QEvent.Type.FontChange)
        if event.type() in kinds and hasattr(self, "sessions"):
            QtCore.QTimer.singleShot(0, self, self._again)

    def _again(self) -> None:
        self._fit_list()
        self._show()
