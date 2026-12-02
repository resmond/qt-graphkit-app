"""``PreviewPane``: a read-only text and Markdown view, shown in the console's place.

It shows one thing at a time, chosen by the host: the work item version, the selected material,
the job builder's draft (as the YAML it would save) or the selected catalog part. Markdown is
rendered; every other format is shown as monospaced text. The view is one-way: edits happen in
the steps, the dialogs or the chat, never here.

The text may come from outside (a material pasted from a web page), so the view follows no
links and loads no resources: Qt's text browser only reads local resources, and link clicks are
ignored.
"""

from __future__ import annotations

from qt_graphkit._qt import QtGui, QtWidgets

MAX_CHARS = 200_000  # a long log is shown in part; the chat reads it in pages
MARKDOWN = {"md", "markdown"}


class PreviewPane(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = QtWidgets.QLabel()
        self.title.setWordWrap(True)
        self.view = QtWidgets.QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.setOpenExternalLinks(False)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.title)
        layout.addWidget(self.view, 1)
        self.fmt = ""
        self.show_text("", "", "txt")

    def show_text(self, title: str, text: str, fmt: str, render: bool = True) -> None:
        """Show ``text`` in its format: ``md`` rendered (unless ``render`` is False, as for
        materials from outside, whose rendering could hide what the source says), anything
        else as plain text."""
        fmt = fmt.lower().lstrip(".")
        cut = len(text) > MAX_CHARS
        if cut:
            text = text[:MAX_CHARS]
        note = f"  (first {MAX_CHARS:,} characters)" if cut else ""
        shown = fmt if render or fmt not in MARKDOWN else f"{fmt}, as text"
        self.title.setText(f"<b>{_escape(title)}</b>  [{shown}]{note}" if title else "")
        self.fmt = fmt
        if fmt in MARKDOWN and render:
            self.view.document().setDefaultFont(QtWidgets.QApplication.font())
            self.view.setMarkdown(text)
        else:
            self.view.document().setDefaultFont(
                QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont)
            )
            self.view.setPlainText(text)

    def text(self) -> str:
        return self.view.toPlainText()


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
