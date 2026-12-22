"""Claude Code's writes in the app (milestone Approved writes): glue only.

A write from Claude Code (``host-agent``, through the MCP bridge) is approved in Claude Code's
own prompt and not asked again here; the app shows each one as it happens (a status bar notice)
and lists them (Work items > Agent writes...). The entry, its one line and the log are
graphkit-core's (``graphkit_core.agent_writes``); this module only draws them.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from graphkit_core.agent_writes import AgentWrites, line
from graphkit_core.sidecar import MADE_WITH
from qt_graphkit._qt import QtCore, QtWidgets

NOTICE_MS = 8000  # how long a write's notice stays in the status bar
WHO = MADE_WITH["host-agent"]  # the core's own words for Claude Code
COLUMNS = ("Time", "Write", "Work item")


def at_text(entry: Mapping[str, Any]) -> str:
    """The entry's time as a person reads it: ``2026-12-22 14:31:05`` (its stamp otherwise)."""
    at = str(entry.get("at") or "")
    return at[:19].replace("T", " ") if len(at) >= 19 else at


class AgentWritesWindow(QtWidgets.QDialog):
    """The last writes Claude Code made, newest first; a row with a work item opens it."""

    def __init__(
        self,
        writes: Callable[[], AgentWrites],
        open_item: Callable[[str], None],
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Agent writes")
        self.resize(760, 380)
        self._writes, self._open_item = writes, open_item
        layout = QtWidgets.QVBoxLayout(self)
        self.where = QtWidgets.QLabel()
        self.where.setWordWrap(True)
        layout.addWidget(self.where)
        self.table = QtWidgets.QTreeWidget()
        self.table.setHeaderLabels(list(COLUMNS))
        self.table.setRootIsDecorated(False)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self._picked)
        layout.addWidget(self.table, 1)
        row = QtWidgets.QHBoxLayout()
        again = QtWidgets.QPushButton("Refresh")
        again.clicked.connect(self.refresh)
        close = QtWidgets.QPushButton("Close")
        close.clicked.connect(self.close)
        row.addStretch(1)
        row.addWidget(again)
        row.addWidget(close)
        layout.addLayout(row)

    def refresh(self) -> None:
        writes = self._writes()
        entries = writes.recent()
        self.where.setText(
            f"{len(entries)} write(s) Claude Code made, newest first; from {writes.file}"
            if entries
            else f"No writes from Claude Code yet (log: {writes.file})"
        )
        self.table.blockSignals(True)
        self.table.clear()
        for entry in entries:
            item = QtWidgets.QTreeWidgetItem(
                [at_text(entry), line(entry), str(entry.get("work_item") or "")]
            )
            item.setData(0, QtCore.Qt.ItemDataRole.UserRole, entry.get("work_item") or "")
            if entry.get("error"):
                item.setToolTip(1, f"Failed: {entry['error']}")
            self.table.addTopLevelItem(item)
        for i in range(len(COLUMNS)):
            self.table.resizeColumnToContents(i)
        self.table.blockSignals(False)

    def open(self) -> None:  # noqa: A003 - QDialog's own name, shown without blocking
        self.refresh()
        self.show()
        self.raise_()
        self.activateWindow()

    def _picked(self) -> None:
        rows = self.table.selectedItems()
        item = rows[0].data(0, QtCore.Qt.ItemDataRole.UserRole) if rows else ""
        if item:
            self._open_item(str(item))
