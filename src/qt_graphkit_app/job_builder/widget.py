"""``JobBuilderWidget``: the job graphkit-core holds (D23), shown read-only, beside the parts
catalog.

The job is built in VS Code's Job Builder, or by Claude (here in the chat, or in Claude Code)
with ``read_job_draft`` and ``fill_job_step``; graphkit-core applies its rules and is the only
one that writes (proposal B5, D24). Left, the job's tree as the core describes it, each node with
its state and what is set; selecting a node tells the core (it shows that part of the job in the
graph). **Ask Claude** puts a question about the node in the chat's prompt box. Right, the
parts catalog, with each part's notes.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from graphkit_core.job_builder.parts import KINDS, Part, PartsCatalog, PartsError
from qt_graphkit._qt import Qt, QtWidgets, Signal

from qt_graphkit_app.core_client import CoreClient, CoreError

STATE_MARKS = {"filled": "✓", "empty": "○", "problem": "⚠"}
HOW = (
    "Edit the job in VS Code's Job Builder, or ask Claude in the chat. This window shows the job "
    "graphkit-core holds."
)
_ITALIC = re.compile(r"(?<!\\)_(.+?)(?<!\\)_")
_ESCAPED = re.compile(r"\\(.)")


def plain(markdown: str) -> str:
    """A core tooltip (Markdown with people's text escaped) as plain text."""
    text = _ITALIC.sub(r"\1", markdown.replace("**", ""))
    return _ESCAPED.sub(r"\1", text)


class JobBuilderWidget(QtWidgets.QWidget):
    ask_claude = Signal(str)  # a prompt for the chat (not sent)
    shown = Signal()  # the job was described again

    def __init__(
        self,
        core: CoreClient,
        catalog_for: Callable[[str | None], PartsCatalog],
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.core = core
        self.catalog_for = catalog_for
        self.catalog = catalog_for(None)
        self.described: list[dict[str, Any]] = []

        self.heading = QtWidgets.QLabel()
        self.heading.setWordWrap(True)
        how = QtWidgets.QLabel(HOW)
        how.setWordWrap(True)
        self.nodes = QtWidgets.QTreeWidget()
        self.nodes.setHeaderLabels(["Job", "What is set"])
        self.nodes.currentItemChanged.connect(lambda *_: self._node_selected())
        self.details = QtWidgets.QPlainTextEdit()
        self.details.setReadOnly(True)
        self.ask_button = QtWidgets.QPushButton("Ask Claude about this node")
        self.ask_button.clicked.connect(self._ask)
        refresh = QtWidgets.QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.ask_button)
        row.addWidget(refresh)
        row.addStretch(1)
        left = QtWidgets.QWidget()
        col = QtWidgets.QVBoxLayout(left)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.nodes, 3)
        col.addWidget(self.details, 1)
        col.addLayout(row)

        split = QtWidgets.QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(left)
        split.addWidget(self._catalog_pane())
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        self.splitter = split
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.heading)
        layout.addWidget(how)
        layout.addWidget(split, 1)

        core.changed.connect(self.refresh)
        self.refresh()

    # ---- the job, as the core describes it ------------------------------------------------
    def refresh(self) -> None:
        """Describe the job again (the core said something changed, or Refresh)."""
        current = self.current_node()
        self.nodes.blockSignals(True)
        self.nodes.clear()
        self.described = []
        if not self.core.connected:
            self.heading.setText(
                "graphkit-core is not running: open a work item in the job builder to start it."
            )
        else:
            problem = ""
            try:
                tree = self.core.call("describe.tree", start=False, panel="builder")
                self.described = tree["nodes"]
            except CoreError as exc:
                problem = f"graphkit-core: {exc}"
            job = self.core.job
            if problem:
                self.heading.setText(problem)
            elif job:
                name = job.get("name") or "(no name yet)"
                self.heading.setText(f"<b>Job {name}</b> for work item {job.get('work_item')}")
            else:
                self.heading.setText("No job open: a work item's Open in job builder opens one.")
        for node in self.described:
            self.nodes.addTopLevelItem(self._item(node))
        self.nodes.expandAll()
        self.nodes.resizeColumnToContents(0)
        self.nodes.blockSignals(False)
        if current:
            self.select_node(current, tell=False)
        self._show_details()
        self.reload_catalog()
        self.shown.emit()

    def _item(self, node: dict[str, Any]) -> QtWidgets.QTreeWidgetItem:
        mark = STATE_MARKS.get(node.get("state", ""), "")
        item = QtWidgets.QTreeWidgetItem(
            [f"{mark} {node['label']}".strip(), str(node.get("description", ""))]
        )
        item.setData(0, Qt.ItemDataRole.UserRole, node["id"])
        tip = plain(str(node.get("tooltip", "")))
        item.setData(1, Qt.ItemDataRole.UserRole, tip)
        for col in (0, 1):
            item.setToolTip(col, tip)
        for child in node.get("children") or []:
            item.addChild(self._item(child))
        return item

    def current_node(self) -> str | None:
        item = self.nodes.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def select_node(self, node_id: str, tell: bool = True) -> bool:
        found = self.nodes.findItems("", Qt.MatchFlag.MatchContains | Qt.MatchFlag.MatchRecursive)
        for item in found:
            if item.data(0, Qt.ItemDataRole.UserRole) == node_id:
                if not tell:
                    self.nodes.blockSignals(True)
                self.nodes.setCurrentItem(item)
                self.nodes.blockSignals(False)
                self._show_details()
                return True
        return False

    def _node_selected(self) -> None:
        self._show_details()
        node = self.current_node()
        if node and self.core.connected:
            try:  # the core makes it the focus and shows its part of the job in the graph
                self.core.call("events.select", start=False, panel="builder", node=node)
            except CoreError:
                pass

    def _show_details(self) -> None:
        item = self.nodes.currentItem()
        self.details.setPlainText(item.data(1, Qt.ItemDataRole.UserRole) if item else "")

    def _ask(self) -> None:
        item = self.nodes.currentItem()
        about = (
            f" About {item.text(0).lstrip('✓○⚠ ')}: {self.details.toPlainText()}" if item else ""
        )
        self.ask_claude.emit(
            "We are building a job in the Job Builder. Read it with read_job_draft, and the work "
            f"item with read_work_item.{about}\n\nWhat should change? Fill it with fill_job_step."
        )

    # ---- the parts catalog ----------------------------------------------------------------
    def _catalog_pane(self) -> QtWidgets.QWidget:
        pane = QtWidgets.QWidget()
        self.places = QtWidgets.QLabel()
        self.places.setWordWrap(True)
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Parts catalog", "Place"])
        self.tree.currentItemChanged.connect(lambda *_: self._show_part())
        self.part_notes = QtWidgets.QPlainTextEdit()
        self.part_notes.setReadOnly(True)
        refresh = QtWidgets.QPushButton("Refresh")
        refresh.clicked.connect(self.reload_catalog)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(refresh)
        row.addStretch(1)
        layout = QtWidgets.QVBoxLayout(pane)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.places)
        layout.addWidget(self.tree, 2)
        layout.addWidget(self.part_notes, 1)
        layout.addLayout(row)
        return pane

    def reload_catalog(self) -> None:
        job = self.core.job
        self.catalog = self.catalog_for(job.get("work_item") or None if job else None)
        parts = self.catalog.parts()
        kept = self.selected_part()
        self.places.setText("Places, nearest first: " + ", ".join(self.catalog.places))
        tip = "\n".join(f"{o}: {d}" for o, d in self.catalog.places.items())
        self.tree.blockSignals(True)
        self.tree.clear()
        by_kind = {k: QtWidgets.QTreeWidgetItem([k]) for k in KINDS}
        for part in parts:
            child = QtWidgets.QTreeWidgetItem([part.name, part.origin])
            child.setData(0, Qt.ItemDataRole.UserRole, (part.kind, part.name))
            if part.hides:
                child.setToolTip(0, "hides the same name in: " + ", ".join(part.hides))
            by_kind[part.kind].addChild(child)
            if kept is not None and (kept.kind, kept.name) == (part.kind, part.name):
                self.tree.setCurrentItem(child)
        for kind in KINDS:
            item = by_kind[kind]
            item.setText(0, f"{kind} ({item.childCount()})")
            self.tree.addTopLevelItem(item)
            item.setExpanded(item.childCount() > 0)
        self.tree.resizeColumnToContents(0)
        self.tree.blockSignals(False)
        if self.catalog.problems:
            tip += "\n\nCould not be read:\n" + "\n".join(self.catalog.problems)
        self.places.setToolTip(tip)
        self._show_part()

    def selected_part(self) -> Part | None:
        item = self.tree.currentItem()
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not data:
            return None
        try:
            return self.catalog.part(*data)
        except PartsError:
            return None

    def _show_part(self) -> None:
        part = self.selected_part()
        if part is None:
            self.part_notes.clear()
            return
        v = part.versions[-1]
        head = f"{part.kind} {part.name} ({part.origin}), {len(part.versions)} version(s)"
        self.part_notes.setPlainText(f"{head}\n{v.label}\n\n{v.notes}")
