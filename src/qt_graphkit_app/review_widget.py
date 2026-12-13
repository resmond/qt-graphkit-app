"""``ReviewPane``: judging a proposed change step by step (D45, a provisional strategy).

Thin: the files, the steps and their two orders, what each page says and the verdicts are
``graphkit_core.review``; the diff itself is in a window of its own (``changes.py``). Here are the
list, the order, the steps, the page, the way through them and the box with the three verdicts.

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
    INTRO,
    ORDERS,
    VERDICT,
    VERDICTS,
    ReviewFolder,
    ReviewSession,
)
from graphkit_core.review.page import ReviewPage, paper
from graphkit_core.review.subject import Entry, ProposedChange
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets, Signal
from qt_graphkit.widgets import Accordion
from qt_graphkit.widgets.guide import markdown_html

SEEN = "\u2713"
CHANGES = "change"  # the one list that folds
ROWS = 4  # of the list, at most: the page needs the room


class Page(QtWidgets.QTextBrowser):
    """A page of ours: nothing is opened by it, and no picture is read."""

    def __init__(self) -> None:
        super().__init__()
        self.setOpenLinks(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def loadResource(self, _kind, _name):  # noqa: N802 - Qt override
        return None


class Wrap(QtWidgets.QLayout):
    """Widgets side by side, on as many lines as they need."""

    def __init__(self, gap: int = 4) -> None:
        super().__init__()
        self.gap, self._items = gap, []
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:  # noqa: N802 - Qt override
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, i):  # noqa: N802 - Qt override
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):  # noqa: N802 - Qt override
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):  # noqa: N802 - Qt override
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802 - Qt override
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802 - Qt override
        return self._place(QtCore.QRect(0, 0, width, 0), False)

    def setGeometry(self, rect) -> None:  # noqa: N802 - Qt override
        super().setGeometry(rect)
        self._place(rect, True)

    def sizeHint(self) -> QtCore.QSize:  # noqa: N802 - Qt override
        return self.minimumSize()

    def minimumSize(self) -> QtCore.QSize:  # noqa: N802 - Qt override
        sizes = [i.sizeHint() for i in self._items]
        return QtCore.QSize(
            max((s.width() for s in sizes), default=0), max((s.height() for s in sizes), default=0)
        )

    def _place(self, rect: QtCore.QRect, really: bool) -> int:
        x, y, high = rect.x(), rect.y(), 0
        for item in self._items:
            size = item.sizeHint()
            if x > rect.x() and x + size.width() > rect.right() + 1:
                x, y, high = rect.x(), y + high + self.gap, 0
            if really:
                item.setGeometry(QtCore.QRect(QtCore.QPoint(x, y), size))
            x, high = x + size.width() + self.gap, max(high, size.height())
        return y + high - rect.y()


def _button(text: str, tip: str = "", checkable: bool = False) -> QtWidgets.QPushButton:
    b = QtWidgets.QPushButton(text)
    b.setAutoDefault(False)
    b.setCheckable(checkable)
    b.setToolTip(tip)
    return b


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
        self.orders = {
            order: _button(order.capitalize(), " → ".join(steps), True)
            for order, steps in ORDERS.items()
        }
        self.steps = {step: _button(step, "", True) for step in next(iter(ORDERS.values()))}
        self.first = _button("First", "To the first step")
        self.previous = _button("Previous", "One step back")
        self.next = _button("Next", "One step on")
        self.final = _button("Final", "Straight to the verdict: it says what you have not seen")
        self.intro, self.page = Page(), Page()
        self.pages = QtWidgets.QStackedWidget()
        self.pages.addWidget(self.intro)
        self.pages.addWidget(self.page)
        self.message = QtWidgets.QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)

        self.box = QtWidgets.QFrame()
        self.box.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        self.note = QtWidgets.QPlainTextEdit()
        self.note.setPlaceholderText("Your note: what has to change, or what you want to say")
        self.note.setTabChangesFocus(True)
        self.buttons = {v.name: _button(v.says, v.means) for v in VERDICTS.values()}

        self.parts = QtWidgets.QWidget()  # what there is once a change is picked
        column = QtWidgets.QVBoxLayout(self.parts)
        column.setContentsMargins(0, 0, 0, 0)
        for some, title in ((self.orders, "Order:"), (self.steps, "")):
            line = Wrap()
            if title:
                label = QtWidgets.QLabel(title)
                line.addWidget(label)
            for b in some.values():
                line.addWidget(b)
            column.addLayout(line)
            if not title:
                self.step_row = line
        line = QtWidgets.QHBoxLayout()
        for b in (self.first, self.previous, self.next, self.final):
            line.addWidget(b)
        column.addLayout(line)
        column.addWidget(self.pages, 1)
        inside = QtWidgets.QVBoxLayout(self.box)
        inside.addWidget(self.note)
        line = Wrap()
        for b in self.buttons.values():
            line.addWidget(b)
        inside.addLayout(line)
        column.addWidget(self.box)
        layout = QtWidgets.QVBoxLayout(self)
        self.folds = Accordion((CHANGES,), self)  # the list folds once a change is picked (D46)
        layout.addWidget(self.folds.add(CHANGES, self.list, self.list))
        layout.addWidget(self.parts, 1)
        layout.addWidget(self.message)
        layout.addStretch(0)

        self.list.itemSelectionChanged.connect(self._list_picked)
        for order, b in self.orders.items():
            b.clicked.connect(lambda _=False, o=order: self.set_order(o))
        for step, b in self.steps.items():
            b.clicked.connect(lambda _=False, s=step: self.go(s))
        self.first.clicked.connect(lambda: self.go(self.session.walk.steps[0]))
        self.previous.clicked.connect(lambda: self.go(self.session.walk.previous))
        self.next.clicked.connect(lambda: self.go(self.session.walk.next))
        self.final.clicked.connect(lambda: self.go(VERDICT))
        for name, b in self.buttons.items():
            b.clicked.connect(lambda _=False, v=name: self._judge(v))
        for page in (self.intro, self.page):
            page.anchorClicked.connect(self._link)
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
        title = change_title(entry.title if usable else "", len(self.entries))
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

    @property
    def dark(self) -> bool:
        return self.palette().window().color().lightness() < 128

    def _show(self) -> None:
        s = self.session
        self.parts.setVisible(s is not None)
        self.layout().setStretch(self.layout().count() - 1, 0 if s is not None else 1)
        if s is None:
            return
        w = s.walk
        for order, b in self.orders.items():
            b.setChecked(order == w.order)
        while self.step_row.count():
            self.step_row.takeAt(0)
        for n, step in enumerate(w.steps, 1):
            b = self.steps[step]
            seen = step in w.seen and step != w.at
            b.setText(f"{SEEN if seen else n} {step}")
            b.setChecked(step == w.at)
            b.setToolTip("Seen" if step in w.seen else "Not seen yet")
            self.step_row.addWidget(b)
        self.step_row.invalidate()
        self.first.setEnabled(w.at != w.steps[0])
        self.previous.setEnabled(w.previous is not None)
        self.next.setEnabled(w.next is not None)
        self.final.setEnabled(w.at != VERDICT)
        self.next.setToolTip(f"To {w.next}" if w.next else "This is the last step")
        self.box.setVisible(w.at == VERDICT)
        for b in self.buttons.values():
            b.setEnabled(s.change is not None)
        self.note.setFixedHeight(3 * self.note.fontMetrics().lineSpacing() + 14)
        self._colour()
        page = self.intro if w.at == INTRO else self.page
        same = getattr(self, "_paged", None) == (s.subject, w.at)
        at = page.verticalScrollBar().value() if same else 0
        self._paged = (s.subject, w.at)
        so_far = self.verdicts(s.subject.name) if w.at == VERDICT else ()
        looks = (self._render, self.dark, s.problem, so_far, self.colours)
        page.setHtml(ReviewPage(s.subject, s.change, w, *looks).page())
        self.pages.setCurrentWidget(page)
        page.verticalScrollBar().setValue(at)

    def _colour(self) -> None:
        """The pages have the diff's own background; the pressed and the next button stand out."""
        c = paper(self.dark)
        for page in (self.intro, self.page):
            p = page.palette()
            p.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor(c.back))
            p.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor(c.text))
            page.setPalette(p)
        pressed = f"background: {c.link}; color: {c.back}; border-radius: 4px; padding: 4px 5px;"
        for b in (*self.orders.values(), *self.steps.values()):
            b.setStyleSheet(
                f"QPushButton {{ padding: 4px 5px; }} QPushButton:checked {{ {pressed} }}"
            )
        self.next.setStyleSheet(f"QPushButton:enabled {{ {pressed} }}")

    def _render(self, text: str) -> str:
        """The review file's Markdown as a piece of a page: no HTML, links or pictures of its."""
        html, _ = markdown_html(text, self.page.font())
        return html.partition("<body")[2].partition(">")[2].rpartition("</body>")[0]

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
