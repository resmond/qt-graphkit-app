"""The console laid out for room (app glue): a multi-line input on top, the output below.

pyqtgraph's ``ConsoleWidget`` still runs the code, keeps the history and catches exceptions;
this panel only arranges its parts. The input is an editor of its own (``CodeInput``), with the
output under it in a splitter, the input taking three quarters at first (the output starts
empty). The history list and the exception panel open under the output when their buttons
(``history_button``, ``exceptions_button``, placed by the host) are checked.

Given less room it turns into its smaller forms (graphkit-core ``mwidget.forms``, the owner's
ladder, 2026-12-19): constrained and empty, only the input line; after a run, one input line and
the output; while running (and after a run made while constrained, until the panel is clicked),
the input slides up and hides; below one input line and three output lines, its content-anchor
alone. ``motion`` gives the slide's time in ms (0: no slide; the host follows the desk's look).
"""

from __future__ import annotations

import ast
import code

from graphkit_core.mwidget.forms import ALL, ConsoleState, Form, console_form
from pyqtgraph.console import ConsoleWidget
from qt_graphkit._qt import QtCore, QtGui, QtWidgets

PLACEHOLDER = (
    "Python: gk.show(...). Enter runs a complete statement, Shift+Enter adds a line, "
    "Ctrl+Enter always runs; Up and Down go through the history."
)


SHORT_PLACEHOLDER = "Python: gk.show(...)  Enter runs"  # one line, for its smaller forms


def complete(text: str) -> bool:
    """Whether ``text`` is ready to run: a complete statement, or one with a syntax error (to
    show the error); an open block or bracket is not."""
    try:
        return code.compile_command(text) is not None
    except (SyntaxError, ValueError, OverflowError):
        return True


class CodeInput(QtWidgets.QPlainTextEdit):
    """A multi-line Python input with the console's history."""

    run = QtCore.Signal(str)

    def __init__(self, history: list[str], parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.history = history  # the console's: [current draft, newest, ..., oldest]
        self.ptr = 0
        self.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont))
        self.setPlaceholderText(PLACEHOLDER)
        self.setTabChangesFocus(False)

    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:  # noqa: N802 - Qt override
        key, mods = event.key(), event.modifiers()
        Mod = QtCore.Qt.KeyboardModifier
        cursor = self.textCursor()
        if key in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter):
            text = self.toPlainText()
            blank_line = self.blockCount() > 1 and not cursor.block().text().strip()
            if mods & Mod.ControlModifier or (
                not mods & Mod.ShiftModifier
                and cursor.atEnd()
                and (complete(text) or blank_line)  # an empty line ends an open block
            ):
                self.submit()
                return
            super().keyPressEvent(event)
            self._indent_like_previous()
            return
        if key == QtCore.Qt.Key.Key_Tab and not mods:
            self.insertPlainText("    ")
            return
        if key == QtCore.Qt.Key.Key_Up and cursor.blockNumber() == 0:
            self._recall(self.ptr + 1)
            return
        if key == QtCore.Qt.Key.Key_Down and cursor.blockNumber() == self.blockCount() - 1:
            self._recall(self.ptr - 1)
            return
        super().keyPressEvent(event)

    def _indent_like_previous(self) -> None:
        prev = self.textCursor().block().previous().text()
        indent = prev[: len(prev) - len(prev.lstrip())]
        if prev.rstrip().endswith(":"):
            indent += "    "
        self.insertPlainText(indent)

    def _recall(self, ptr: int) -> None:
        if not 0 <= ptr < len(self.history):
            return
        if self.ptr == 0:
            self.history[0] = self.toPlainText()  # keep the draft
        self.ptr = ptr
        self.setPlainText(self.history[ptr])
        self.moveCursor(QtGui.QTextCursor.MoveOperation.End)

    def submit(self) -> None:
        text = self.toPlainText().rstrip()
        if not text.strip():
            return
        if len(self.history) == 1 or text != self.history[1]:
            self.history.insert(1, text)
        self.history[0] = ""
        self.ptr = 0
        self.clear()
        self.run.emit(text)


class ConsolePanel(QtWidgets.QWidget):
    """``console``'s input on top, its output, history and exceptions below, in a splitter."""

    def __init__(self, console: ConsoleWidget, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.console = console
        self.input = CodeInput(console.input.history, self)
        self.output = console.output
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical, self)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.addWidget(self.input)
        self.splitter.addWidget(self.output)  # taken out of pyqtgraph's layout
        self.output.setMinimumHeight(3 * self.fontMetrics().height())  # can be dragged small
        self.input.setMinimumHeight(self.fontMetrics().lineSpacing() + 12)  # one line at least
        self.splitter.addWidget(console.historyList)
        self.splitter.addWidget(console.excHandler)
        self.splitter.setStretchFactor(0, 3)  # the input three quarters, the output one
        self.splitter.setStretchFactor(1, 1)
        console.repl.inputWidget.hide()  # its one-line input and buttons: replaced here
        console.hide()
        self.history_button = console.historyBtn
        self.exceptions_button = console.exceptionBtn
        for b, tip in (
            (self.history_button, "The commands run so far (click one to edit it again)"),
            (self.exceptions_button, "Exceptions: their stacks, and catching them"),
        ):
            b.setToolTip(tip)
            b.setMaximumWidth(16777215)  # pyqtgraph's form caps it: larger text was cut off
        self.exceptions_button.setText("Exceptions")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.splitter, 1)
        layout.addStretch(0)  # an input-only form stands at the top, not in the middle
        self.input.run.connect(self._run)
        console.historyList.itemClicked.disconnect()
        console.historyList.itemDoubleClicked.disconnect()
        console.historyList.itemClicked.connect(self._edit_again)
        console.historyList.itemDoubleClicked.connect(lambda item: self._run(item.text()))
        console.repl._thread.sigCommandExecuted.connect(self._refocus)
        console.repl.sigCommandRaisedException.connect(lambda *_: self._refocus())
        self.state = ConsoleState()
        self.form: Form | None = None
        self.motion = lambda: 220  # ms of the input's slide; the host follows the desk's look
        self._slide: QtCore.QPropertyAnimation | None = None
        for w in (self, self.input, self.output, self.output.viewport()):
            w.installEventFilter(self)

    # ---- the form ladder ------------------------------------------------------------------------
    def line(self) -> int:
        return max(1, self.input.fontMetrics().lineSpacing())

    def lines(self) -> float:
        """The room the panel has, in lines of its text."""
        return self.height() / self.line()

    def constrained(self) -> bool:
        return console_form(self.lines(), self.state).name != "full"

    def apply_form(self) -> None:
        """Show the parts the form for this room and this state names."""
        f = console_form(self.lines(), self.state)
        if f == self.form:
            return
        before, self.form = self.form, f
        one = self.line() + 2 * self.input.frameWidth() + 8  # one line, its frame and margins
        wrap = QtWidgets.QPlainTextEdit.LineWrapMode
        # constrained, the input is one line: it scrolls sideways rather than wrapping
        self.input.setLineWrapMode(wrap.WidgetWidth if f.output_lines == ALL else wrap.NoWrap)
        self.input.setPlaceholderText(PLACEHOLDER if f.output_lines == ALL else SHORT_PLACEHOLDER)
        if f.output_lines == ALL:  # full: as it always was
            self.input.setMaximumHeight(16777215)
            self.input.setMinimumHeight(one)  # not its scroll bars' hint: it may get small
            self.input.show()
            self.output.setMinimumHeight(3 * self.line())
            self.output.show()
            if before is not None and before.output_lines != ALL:
                total = sum(self.splitter.sizes()[:2])
                self.splitter.setSizes([total * 3 // 4, total - total * 3 // 4, 0, 0])
            return
        self.output.setMinimumHeight(self.line())  # the room decides; the form says what fits
        self.splitter.setMinimumHeight(0)
        self.output.setVisible(f.output_lines > 0)
        if f.input:
            self._stop_slide()
            self.input.setMinimumHeight(min(one, self.height()))
            self.input.setMaximumHeight(one)
            self.input.show()
        elif self.input.isVisible():
            self._slide_up(one)
        if f.input and f.output_lines > 0:
            self.splitter.setSizes([one, max(1, self.height() - one), 0, 0])
        elif not f.input and f.output_lines > 0:
            self.splitter.setSizes([0, self.height(), 0, 0])  # the output takes the input's room
        self._settle()

    def _settle(self) -> None:
        """The splitter's limits follow its shown parts now (it keeps old ones otherwise)."""
        self.splitter.updateGeometry()
        self.layout().invalidate()
        self.layout().activate()

    def _slide_up(self, one: int) -> None:
        """The input slides up and hides (at once with reduced motion)."""
        ms = self.motion()
        self.input.setMinimumHeight(0)
        if ms <= 0:
            self.input.hide()
            return
        self._stop_slide()
        a = self._slide = QtCore.QPropertyAnimation(self.input, b"maximumHeight", self)
        a.setDuration(ms)
        a.setStartValue(min(one, max(1, self.input.height())))
        a.setEndValue(0)
        a.finished.connect(self._slid)
        a.start()

    def _slid(self) -> None:
        """The slide is over: the input hides and the output takes its room."""
        self.input.hide()
        if self.output.isVisible():
            self.splitter.setSizes([0, self.height(), 0, 0])
        self._settle()

    def _stop_slide(self) -> None:
        if self._slide is not None:
            self._slide.stop()
            self._slide = None

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self.apply_form()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        if event.type() == QtCore.QEvent.Type.MouseButtonPress and self.state.input_hidden:
            self.state.clicked()  # a click brings the input back
            self.apply_form()
            self._refocus()
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        if not getattr(self, "_split", False):  # once: three quarters for the input
            self._split = True
            total = sum(self.splitter.sizes()[:2])
            self.splitter.setSizes([total * 3 // 4, total - total * 3 // 4, 0, 0])

    def _run(self, text: str) -> None:
        """Run the whole input as one block, the last statement as at a prompt (an
        expression's value is shown), in pyqtgraph's console: its namespace, output and
        exception handling."""
        repl = self.console.repl
        t = repl._thread  # pyqtgraph's runner: namespace, output capture, exception display
        lines = text.split("\n")
        echo = "".join((t.ps1 if i == 0 else t.ps2) + ln + "\n" for i, ln in enumerate(lines))
        # after text with no line end, start a line (in the command's write: pyqtgraph's
        # output style fails before the first command)
        t.write(("\n" if self._open_line() else "") + echo, "command")
        self.state.start(constrained=self.constrained())
        self.apply_form()
        t.sigCommandEntered.emit(repl, text)
        try:
            tree = ast.parse(text, "<console>", "exec")
            body, last = tree.body[:-1], tree.body[-1:]
            with t._stdoutInterceptor:
                if body:
                    exec(
                        compile(ast.Module(body, []), "<console>", "exec"),
                        t._globals(),
                        t._locals(),
                    )
                if last:
                    exec(
                        compile(ast.Interactive(last), "<console>", "single"),
                        t._globals(),
                        t._locals(),
                    )
            t.sigCommandExecuted.emit()
        except Exception as exc:  # noqa: BLE001 - shown in the console, as pyqtgraph does
            t.displayException()
            t.sigCommandRaisedException.emit(exc)
        if self._open_line():
            t.write("\n")
        self.state.finish()
        self.apply_form()
        self._refocus()

    def _open_line(self) -> bool:
        return bool(self.output.document().lastBlock().text())

    def _refocus(self) -> None:
        if self.input.isVisible():
            QtCore.QTimer.singleShot(0, self.input.setFocus)

    def _edit_again(self, item: QtWidgets.QListWidgetItem) -> None:
        self.input.setPlainText(item.text())
        self.input.moveCursor(QtGui.QTextCursor.MoveOperation.End)
        self.input.setFocus()
