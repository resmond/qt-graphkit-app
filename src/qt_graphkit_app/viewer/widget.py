"""``ViewerWidget``: the page a model published (``viewer.model``), formatted, or as its Cypher
text to read and edit.

A row on top: the page's title, its versions (newest first), **Cypher text** (the mode) and
**Copy**. Formatted, the page is rendered Markdown; links are not followed (the page comes from
a model). In Cypher text, the ```cypher blocks are shown in a plain editor; what the person
types is kept for the model (``read_view``), never written to the page's files. An older version
is shown read-only.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.viewer.model import Views, cypher_of, strip_stamp
from qt_graphkit._qt import QtCore, QtGui, QtWidgets, Signal

EMPTY = (
    "# Viewer\n\nNothing published yet. Ask Claude (in Claude Code, connected through the "
    "MCP bridge, or the app's chat) to work on a query: it shows its page here with "
    "`publish_view`, and reads what you did with `read_view`."
)


class ViewerWidget(QtWidgets.QWidget):
    changed = Signal()  # the person switched mode or edited the text

    def __init__(self, views: Views, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.views = views
        self.title = QtWidgets.QLabel()
        self.title.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.versions = QtWidgets.QComboBox()
        self.versions.setSizeAdjustPolicy(
            QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.versions.setMinimumContentsLength(6)
        self.mode = QtWidgets.QToolButton()
        self.mode.setText("Cypher text")
        self.mode.setCheckable(True)
        self.mode.setToolTip("Show only the Cypher, as plain text you can edit")
        self.copy = QtWidgets.QToolButton()
        self.copy.setText("Copy")
        self.copy.setToolTip("Copy what is shown")

        self.page = QtWidgets.QTextBrowser()
        self.page.setOpenLinks(False)  # a model's page: no link is followed from here
        self.page.setOpenExternalLinks(False)
        self.text = QtWidgets.QPlainTextEdit()
        self.text.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont))
        self.text.setLineWrapMode(QtWidgets.QPlainTextEdit.LineWrapMode.NoWrap)
        self.stack = QtWidgets.QStackedWidget()
        self.stack.addWidget(self.page)
        self.stack.addWidget(self.text)
        self.status = QtWidgets.QLabel()

        # the controls in a row of their own, which a host may move (a dock's title row)
        self.controls = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(self.controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.title, 1)
        row.addWidget(self.versions)
        row.addWidget(self.mode)
        row.addWidget(self.copy)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.controls)
        layout.addWidget(self.stack, 1)
        layout.addWidget(self.status)

        self._edit_timer = QtCore.QTimer(self)
        self._edit_timer.setSingleShot(True)
        self._edit_timer.setInterval(600)
        self._edit_timer.timeout.connect(self._keep_text)
        self._filling = False
        self.shown_markdown = ""
        self.versions.currentIndexChanged.connect(lambda _: self._show_selected())
        self.mode.toggled.connect(self._mode_toggled)
        self.copy.clicked.connect(self._copy)
        self.text.textChanged.connect(self._text_changed)
        self.refresh()

    # ---- what is shown -------------------------------------------------------------------
    def refresh(self) -> None:
        """Show the active view's latest page (after a publish)."""
        board = self.views.board()
        self._filling = True
        self.versions.clear()
        for path in reversed(self.views.history()):
            self.versions.addItem(path.stem, str(path))
        self.versions.setEnabled(self.versions.count() > 1)
        self.mode.setChecked(board.mode == "text")
        self._filling = False
        self.title.setText(board.title or board.name)
        self._show_selected()

    def latest_shown(self) -> bool:
        return self.versions.currentIndex() <= 0

    def _show_selected(self) -> None:
        board = self.views.board()
        path = self.versions.currentData()
        if path is None:
            markdown = EMPTY
        elif self.latest_shown():
            markdown = board.markdown
        else:
            markdown = strip_stamp(Path(path).read_text(encoding="utf-8"))
        self._filling = True
        self.shown_markdown = markdown
        self.page.setMarkdown(markdown)
        latest_edit = self.latest_shown() and board.edited
        self.text.setPlainText(board.user_text if latest_edit else cypher_of(markdown))
        self.text.setReadOnly(not self.latest_shown() or path is None)
        self.stack.setCurrentIndex(1 if self.mode.isChecked() else 0)
        self._filling = False
        self._show_status()

    def _show_status(self) -> None:
        board = self.views.board()
        parts = []
        if board.path is None:
            parts.append("read only: nothing to edit until Claude publishes a page")
        if board.path is not None:
            parts.append(board.path.stem if self.latest_shown() else "an older version")
        if board.edited:
            parts.append("Cypher edited: Claude reads it with read_view")
        if board.events:
            parts.append(f"{len(board.events)} event(s) since it was published")
        self.status.setText(" · ".join(parts))

    # ---- what the person does ------------------------------------------------------------
    def _mode_toggled(self, on: bool) -> None:
        self.stack.setCurrentIndex(1 if on else 0)
        if not self._filling:
            self.views.set_mode("text" if on else "formatted")
            self._show_status()
            self.changed.emit()

    def _text_changed(self) -> None:
        if not self._filling and not self.text.isReadOnly():
            self._edit_timer.start()

    def _keep_text(self) -> None:
        self.views.set_user_text(self.text.toPlainText())
        self._show_status()
        self.changed.emit()

    def _copy(self) -> None:
        shown = self.text.toPlainText() if self.mode.isChecked() else self.shown_markdown
        QtWidgets.QApplication.clipboard().setText(shown)
