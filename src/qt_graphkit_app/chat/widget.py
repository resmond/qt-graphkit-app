"""``ChatWidget``: transcript, prompt box and buttons over a ``ChatSession``.

Enter sends, Shift+Enter starts a new line. The transcript shows the user's prompts, the
reply as it streams, each tool call with its result, and failures. Text is inserted as plain
text (never parsed as HTML), whatever the model or a tool returns.

A host may say what the conversation is about (``set_subject``), show a line over the prompt box
(``set_notice``), and be asked before a message goes out (``before_send``), where it may begin a new
conversation (``start_over``).
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable, Mapping
from typing import Any

from graphkit_core.chat.backend import ChatBackend, Failed, Finished, Notice, TextDelta
from graphkit_core.tools import ToolOutcome, ToolSpec, words_for
from qt_graphkit._qt import Qt, QtGui, QtWidgets, Signal
from qt_graphkit.widgets import ask

from qt_graphkit_app.chat.bridge import ToolBox
from qt_graphkit_app.chat.session import ChatSession

TOOL_RESULT_CHARS = 300  # longer tool results are cut in the transcript (the model gets all)


class PromptEdit(QtWidgets.QPlainTextEdit):
    """Enter submits; Shift+Enter is a new line."""

    submitted = Signal()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if enter and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.submitted.emit()
            return
        super().keyPressEvent(event)


class ChatWidget(QtWidgets.QWidget):
    cleared = Signal()  # the person cleared the conversation
    sent = Signal(str)  # what the person said

    def __init__(
        self,
        backend: ChatBackend,
        tools: ToolBox | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.tools = tools if tools is not None else ToolBox(parent=self)
        if self.tools.approver is None:
            self.tools.approver = self.ask_approval
        self.session = ChatSession(backend, self.tools, parent=self)

        self.before_send: Callable[[], None] | None = None  # a message is about to go out
        self.subject = QtWidgets.QLabel()
        self.subject.setTextFormat(Qt.TextFormat.RichText)
        self.subject.hide()
        self.notice = QtWidgets.QLabel()
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setMinimumWidth(1)
        self.notice.hide()
        self.transcript = QtWidgets.QTextBrowser()
        self.transcript.setOpenLinks(False)
        self.transcript.setPlaceholderText(
            "Ask about the graph, or have it show, save or change something. "
            "It asks before it writes."
        )
        self.prompt = PromptEdit()
        self.prompt.setPlaceholderText("Message (Enter sends, Shift+Enter new line)")
        self.prompt.setFixedHeight(self.prompt.fontMetrics().lineSpacing() * 4 + 12)
        self.send_button = QtWidgets.QPushButton("Send")
        self.stop_button = QtWidgets.QPushButton("Stop")
        self.clear_button = QtWidgets.QPushButton("Clear")
        self.status = QtWidgets.QLabel(backend.title)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.status, 1)
        for b in (self.clear_button, self.stop_button, self.send_button):
            buttons.addWidget(b)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self.subject)
        layout.addWidget(self.transcript, 1)
        layout.addWidget(self.notice)
        layout.addWidget(self.prompt)
        layout.addLayout(buttons)

        self.prompt.submitted.connect(self.submit)
        self.send_button.clicked.connect(self.submit)
        self.stop_button.clicked.connect(self.session.stop)
        self.clear_button.clicked.connect(self.clear)
        self.session.event.connect(self._on_event)
        self.session.busy_changed.connect(self._on_busy)
        self.tools.called.connect(self._on_tool_called)
        self._bottom = 0  # where the transcript's end was when it was last written to
        self.transcript.verticalScrollBar().rangeChanged.connect(self._range_changed)
        self._on_busy(False)
        self._in_reply = False  # the transcript's last block is reply text

    # ---- actions -----------------------------------------------------------------------
    def submit(self) -> bool:
        text = self.prompt.toPlainText().strip()
        if not text or self.session.busy:
            return False
        if self.before_send is not None:
            self.before_send()
        if not self.session.send(text):
            return False
        self.sent.emit(text)
        self.prompt.clear()
        self._block("You", text, "#2a6")
        self._in_reply = False
        return True

    def clear(self) -> None:
        self.session.reset()
        self.transcript.clear()
        self._in_reply = False
        self.cleared.emit()

    def set_subject(self, name: str, colour: str = "") -> None:
        """What the conversation is about, over the transcript; "" for nothing."""
        self.subject.setText(f"{_stripe(colour)}<b>{html.escape(name)}</b>" if name else "")
        self.subject.setVisible(bool(name))
        # in a low panel the line takes its room from the transcript, not from the buttons
        two_lines = 2 * self.transcript.fontMetrics().lineSpacing()
        self.transcript.setMinimumHeight(two_lines if name else 0)

    def set_notice(self, text: str) -> None:
        """A line over the prompt box, about the next message; "" takes it away."""
        self.notice.setText(text)
        self.notice.setToolTip(text)
        self.notice.setVisible(bool(text))

    def start_over(self, backend: ChatBackend, name: str = "", colour: str = "") -> None:
        """A new conversation, with ``backend``; what was said stays in the transcript, with a line
        that names the new one (``name``) after it."""
        self.session.replace_backend(backend)
        self._on_busy(False)
        self._in_reply = False
        if name and not self.transcript.document().isEmpty():
            cursor = self._end()
            cursor.insertHtml("<hr>")
            cursor = self._end()
            cursor.insertBlock(QtGui.QTextBlockFormat(), QtGui.QTextCharFormat())
            cursor.insertHtml(f"{_stripe(colour)}<b>{html.escape(name)}</b>")
            self._scroll()

    def set_backend(self, backend: ChatBackend) -> None:
        """Talk to ``backend`` from now on; the old conversation is forgotten."""
        self.session.replace_backend(backend)
        self._on_busy(False)
        self._block("", f"(now talking to {backend.title})", "#888")
        self._in_reply = False

    def ask_approval(self, spec: ToolSpec, args: Mapping[str, Any]) -> bool:
        """In a window with no place for questions that wait: a dialog, now."""
        w = words_for(spec, args)
        return ask(self, "The assistant asks", w.question, w.yes, w.no, "\n".join(w.details), True)

    def note(self, text: str) -> None:
        """A quiet line in the transcript, from the host."""
        self._block("", text, "#888")
        self._in_reply = False

    def shutdown(self) -> None:
        """Stop the reply and release the worker thread. A host whose window closes calls
        this (a child widget gets no close event of its own when its window closes)."""
        self.tools.close()
        self.session.shutdown()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.shutdown()
        super().closeEvent(event)

    # ---- session events (GUI thread) ---------------------------------------------------
    def _on_event(self, ev) -> None:
        if isinstance(ev, TextDelta):
            if not self._in_reply:
                self._block(self.session.backend.title, "", "#36a")
                self._in_reply = True
            self._append(ev.text)
        elif isinstance(ev, Notice):
            self._block("", ev.text, "#888")
            self._in_reply = False
        elif isinstance(ev, Failed):
            self._block("Failed", ev.message, "#c33")
            self._in_reply = False
        elif isinstance(ev, Finished):
            if ev.reason != "done":
                self._block("", f"({ev.reason})", "#888")
            self._in_reply = False

    def _on_tool_called(self, name: str, args: dict, outcome: ToolOutcome) -> None:
        result = outcome.content
        if len(result) > TOOL_RESULT_CHARS:
            result = result[:TOOL_RESULT_CHARS] + " ..."
        colour = "#c33" if outcome.is_error else "#888"
        self._block("", f"-> {name}({_args_text(args)}): {result}", colour)
        self._in_reply = False

    def _on_busy(self, busy: bool) -> None:
        self.send_button.setEnabled(not busy)
        self.stop_button.setEnabled(busy)
        title = self.session.backend.title
        self.status.setText(f"{title}: replying..." if busy else title)

    # ---- transcript --------------------------------------------------------------------
    def _block(self, who: str, text: str, colour: str) -> None:
        cursor = self._end()
        if not self.transcript.document().isEmpty():
            cursor.insertBlock()
        if who:
            bold = QtGui.QTextCharFormat()
            bold.setFontWeight(QtGui.QFont.Weight.Bold)
            bold.setForeground(QtGui.QColor(colour))
            cursor.insertText(f"{who}: ", bold)
        fmt = QtGui.QTextCharFormat()
        fmt.setForeground(QtGui.QColor(colour if not who else self._text_colour()))
        cursor.insertText(text, fmt)
        self._scroll()

    def _append(self, text: str) -> None:
        fmt = QtGui.QTextCharFormat()
        fmt.setForeground(QtGui.QColor(self._text_colour()))
        self._end().insertText(text, fmt)
        self._scroll()

    def _end(self) -> QtGui.QTextCursor:
        cursor = self.transcript.textCursor()
        cursor.movePosition(QtGui.QTextCursor.MoveOperation.End)
        return cursor

    def _scroll(self) -> None:
        bar = self.transcript.verticalScrollBar()
        self._bottom = bar.maximum()
        bar.setValue(self._bottom)

    def _range_changed(self, _least: int, most: int) -> None:
        """The transcript is lower or higher now: at its end, it stays there."""
        bar = self.transcript.verticalScrollBar()
        if bar.value() >= min(self._bottom, most):
            self._bottom = most
            bar.setValue(most)

    def _text_colour(self) -> QtGui.QColor:
        return self.palette().color(QtGui.QPalette.ColorRole.Text)

    def transcript_text(self) -> str:
        return self.transcript.toPlainText()


def _stripe(colour: str) -> str:
    return f'<span style="color:{html.escape(colour)}">\u258c</span>' if colour else ""


def _args_text(args: Mapping[str, Any]) -> str:
    return ", ".join(f"{k}={json.dumps(v, default=str)}" for k, v in args.items())
