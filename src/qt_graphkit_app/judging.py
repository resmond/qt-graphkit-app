"""``Judging``: one thing judged step by step (D45, D50), the same for every kind: the two orders,
the steps, First, Previous, Next and Final, the page, and at the verdict the box with the note and
its buttons. What the steps, orders and verdicts are is the kind's (``graphkit_core.review.kinds``),
what a page says is its ``StepPage``; where one is is its ``Walk``.

Everything here but the note and the verdicts only changes what is shown. A verdict is written by a
person's press on one of its buttons, and by nothing else: this says which one (``judged``).
"""

from __future__ import annotations

from collections.abc import Callable

from graphkit_core.review.frame import StepPage, paper
from graphkit_core.review.kinds import VERDICT, Kind
from graphkit_core.review.steps import INTRO, Walk
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets, Signal
from qt_graphkit.widgets.markdown import markdown_html

SEEN = "\u2713"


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


class Judging(QtWidgets.QWidget):
    step_wanted = Signal(str)
    order_wanted = Signal(str)
    judged = Signal(str)  # a verdict's button was pressed
    link = Signal(QtCore.QUrl)

    def __init__(self, kind: Kind, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.kind = kind
        self.walk: Walk | None = None
        self._paged: object = None
        self.orders = {
            order: _button(order.capitalize(), " \u2192 ".join(steps), True)
            for order, steps in kind.orders.items()
        }
        self.steps = {step: _button(step, "", True) for step in kind.steps}
        self.first = _button("First", "To the first step")
        self.previous = _button("Previous", "One step back")
        self.next = _button("Next", "One step on")
        self.final = _button("Final", "Straight to the verdict: it says what you have not seen")
        self.intro, self.page = Page(), Page()
        self.pages = QtWidgets.QStackedWidget()
        self.pages.addWidget(self.intro)
        self.pages.addWidget(self.page)

        self.box = QtWidgets.QFrame()
        self.box.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        self.claim = QtWidgets.QLabel()  # what the verdict is about, just above its buttons (D44)
        self.claim.setTextFormat(Qt.TextFormat.PlainText)
        self.claim.setWordWrap(True)
        self.claim.setStyleSheet("font-weight: bold;")
        self.claim.hide()
        self.note = QtWidgets.QPlainTextEdit()
        self.note.setTabChangesFocus(True)
        self.buttons = {v.name: _button(v.says, v.means) for v in kind.verdicts.values()}

        column = QtWidgets.QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        line = Wrap()
        line.addWidget(QtWidgets.QLabel("Order:"))
        for b in self.orders.values():
            line.addWidget(b)
        column.addLayout(line)
        self.step_row = Wrap()
        for b in self.steps.values():
            self.step_row.addWidget(b)
        column.addLayout(self.step_row)
        line = QtWidgets.QHBoxLayout()
        for b in (self.first, self.previous, self.next, self.final):
            line.addWidget(b)
        column.addLayout(line)
        column.addWidget(self.pages, 1)
        self.extra = QtWidgets.QHBoxLayout()  # a host's own, below the page
        column.addLayout(self.extra)
        inside = QtWidgets.QVBoxLayout(self.box)
        inside.addWidget(self.note)
        inside.addWidget(self.claim)
        line = Wrap()
        for b in self.buttons.values():
            line.addWidget(b)
        inside.addLayout(line)
        column.addWidget(self.box)

        for order, b in self.orders.items():
            b.clicked.connect(lambda _=False, o=order: self.order_wanted.emit(o))
        for step, b in self.steps.items():
            b.clicked.connect(lambda _=False, s=step: self.step_wanted.emit(s))
        self.first.clicked.connect(lambda: self._to(lambda w: w.steps[0]))
        self.previous.clicked.connect(lambda: self._to(lambda w: w.previous))
        self.next.clicked.connect(lambda: self._to(lambda w: w.next))
        self.final.clicked.connect(lambda: self._to(lambda _w: VERDICT))
        for name, b in self.buttons.items():
            b.clicked.connect(lambda _=False, v=name: self.judged.emit(v))
        for page in (self.intro, self.page):
            page.anchorClicked.connect(self.link)

    def _to(self, step: Callable[[Walk], str | None]) -> None:
        if self.walk is not None and (there := step(self.walk)) is not None:
            self.step_wanted.emit(there)

    @property
    def dark(self) -> bool:
        return self.palette().window().color().lightness() < 128

    def show_walk(
        self, walk: Walk, page: StepPage, subject: object, usable: bool = True, claim: str = ""
    ) -> None:
        """Where ``walk`` is, and what ``page`` says there. The page stays where it was scrolled to
        while ``subject`` and the step are the same. ``usable``: a verdict can be given."""
        w = self.walk = walk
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
        self.claim.setText(claim)
        self.claim.setVisible(bool(claim))
        for b in self.buttons.values():
            b.setEnabled(usable)
        self.note.setFixedHeight(3 * self.note.fontMetrics().lineSpacing() + 14)
        self._colour()
        shown = self.intro if w.at == INTRO else self.page
        at = shown.verticalScrollBar().value() if self._paged == (subject, w.at) else 0
        self._paged = (subject, w.at)
        shown.setHtml(page.page())
        self.pages.setCurrentWidget(shown)
        shown.verticalScrollBar().setValue(at)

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

    # ---- Markdown as a piece of a page ---------------------------------------------------------
    def foreign(self, text: str) -> str:
        """A file's: no HTML, links or pictures of its own."""
        return _body(markdown_html(text, self.page.font())[0])

    def own(self, text: str) -> str:
        """``graphkit_core``'s, where what came from elsewhere is escaped: with links and tables."""
        doc = QtGui.QTextDocument()
        doc.setDefaultFont(self.page.font())
        doc.setMarkdown(text)
        plain = QtGui.QTextCharFormat()
        plain.setForeground(QtGui.QColor(paper(self.dark).link))
        plain.setFontUnderline(False)
        cursor, block = QtGui.QTextCursor(doc), doc.begin()
        links = []
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                piece = it.fragment()
                if piece.charFormat().isAnchor():
                    links.append((piece.position(), piece.length()))
                it += 1
            block = block.next()
        for start, length in links:
            cursor.setPosition(start)
            cursor.setPosition(start + length, QtGui.QTextCursor.MoveMode.KeepAnchor)
            cursor.mergeCharFormat(plain)
        return _body(doc.toHtml())


def _body(html: str) -> str:
    return html.partition("<body")[2].partition(">")[2].rpartition("</body>")[0]


__all__ = ["Judging", "Page", "Wrap"]
