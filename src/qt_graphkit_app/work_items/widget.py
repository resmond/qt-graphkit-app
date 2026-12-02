"""``WorkItemsWidget``: the work items list, each one's versions, and what to do with them.

Two drop-downs: the work items (filtered by status), then the selected one's versions. The
version is shown as plain text, never rendered: the body first, then a short summary of its
front matter (``describe``). New and New version
write new files; Open in chat asks the host to start a conversation about the version
(``open_in_chat``); Export and Import move one work item as a single file. No git: the user
commits the directory as they see fit.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from qt_graphkit._qt import QtWidgets, Signal

from qt_graphkit_app.work_items.materials import Materials
from qt_graphkit_app.work_items.materials_widget import MaterialsPane
from qt_graphkit_app.work_items.store import (
    STATUSES,
    TEMPLATE,
    Version,
    WorkItemError,
    WorkItemStore,
)

ALL = "all"
NO_ITEM = "--- Select Item ---"  # first in the list: no work item, the window cleared


def describe(v: Version) -> str:
    """A version for reading: its body, then one line per front matter group."""
    m = v.meta
    head = [v.label, v.status]
    if m.get("based_on"):
        head.append(f"based on {m['based_on']}")
    if m.get("made_with"):
        head.append(f"drafted with {m['made_with'].get('backend', '?')}")
    lines = [" | ".join(head), f"id: {v.item_id}"]
    links = [f"{x.get('kind')} {x.get('ref')}" for x in m.get("links") or [] if isinstance(x, dict)]
    if links:
        lines.append("links: " + "; ".join(links))
    anchors = [str(x.get("node")) for x in m.get("anchors") or [] if isinstance(x, dict)]
    if anchors:
        lines.append("anchors: " + "; ".join(anchors))
    if m.get("relates_to"):
        lines.append("relates to: " + "; ".join(map(str, m["relates_to"])))
    return f"{v.body.rstrip()}\n\n{'-' * 60}\n" + "\n".join(lines) + "\n"


class NewItemDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New work item")
        self.resize(560, 360)
        self.title = QtWidgets.QLineEdit()
        self.title.setPlaceholderText("a short title")
        self.intent = QtWidgets.QPlainTextEdit()
        self.intent.setPlaceholderText(
            "What should be done, and why. The background can be added now or in the chat."
        )
        form = QtWidgets.QFormLayout(self)
        form.addRow("Title:", self.title)
        form.addRow("Intent:", self.intent)
        form.addRow(_ok_cancel(self))


class VersionDialog(QtWidgets.QDialog):
    """Edit a copy of a version; OK saves it as a new version."""

    def __init__(self, base: Version, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"New version of {base.title or base.item_id}")
        self.resize(720, 560)
        self.title = QtWidgets.QLineEdit(base.title)
        self.status = QtWidgets.QComboBox()
        self.status.addItems(STATUSES)
        self.status.setCurrentText(base.status)
        self.body = QtWidgets.QPlainTextEdit(base.body)
        form = QtWidgets.QFormLayout(self)
        form.addRow("Title:", self.title)
        form.addRow("Status:", self.status)
        form.addRow(QtWidgets.QLabel(f"Based on {base.label}"))
        form.addRow(self.body)
        form.addRow(_ok_cancel(self))


def button_grid(buttons: list[QtWidgets.QPushButton], columns: int) -> QtWidgets.QGridLayout:
    """Buttons in rows of ``columns``, each column sharing the width."""
    grid = QtWidgets.QGridLayout()
    for i, b in enumerate(buttons):
        grid.addWidget(b, i // columns, i % columns)
    return grid


def _ok_cancel(dialog: QtWidgets.QDialog) -> QtWidgets.QDialogButtonBox:
    buttons = QtWidgets.QDialogButtonBox(
        QtWidgets.QDialogButtonBox.StandardButton.Ok
        | QtWidgets.QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


class WorkItemsWidget(QtWidgets.QWidget):
    open_in_chat = Signal(object)  # Version
    open_in_builder = Signal(object)  # Version: start a job definition from it
    changed = Signal()  # a work item or version was written or imported
    version_shown = Signal(object)  # the version now shown (Version or None)

    def __init__(
        self,
        store: WorkItemStore,
        author: Callable[[], str] = lambda: "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.author = author

        self.where = QtWidgets.QLabel()
        self.where.setWordWrap(True)
        self.status_filter = QtWidgets.QComboBox()
        self.status_filter.addItems([ALL, *STATUSES])
        self.items_box = QtWidgets.QComboBox()
        self.items_box.setSizeAdjustPolicy(
            QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.items_box.setMinimumContentsLength(12)
        self.versions_box = QtWidgets.QComboBox()
        self.versions_box.setSizeAdjustPolicy(
            QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.versions_box.setMinimumContentsLength(8)
        self.view = QtWidgets.QPlainTextEdit()
        self.view.setReadOnly(True)
        self.materials_pane = MaterialsPane(lambda: Materials(self.store.root), author)
        self.materials_pane.changed.connect(self._materials_changed)
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.addTab(self.view, "Version")
        self.tabs.addTab(self.materials_pane, "Materials")

        self.new_button = QtWidgets.QPushButton("New...")
        self.version_button = QtWidgets.QPushButton("New version...")
        self.chat_button = QtWidgets.QPushButton("Open in chat")
        self.builder_button = QtWidgets.QPushButton("Open in job builder")
        self.export_button = QtWidgets.QPushButton("Export...")
        self.import_button = QtWidgets.QPushButton("Import...")
        self.refresh_button = QtWidgets.QPushButton("Refresh")

        pick = QtWidgets.QHBoxLayout()
        pick.addWidget(self.status_filter)
        pick.addWidget(self.items_box, 3)
        pick.addWidget(self.versions_box, 1)
        # two rows, so the window fits a narrow dock (top left of the app)
        buttons = button_grid(
            [
                self.new_button,
                self.version_button,
                self.chat_button,
                self.builder_button,
                self.export_button,
                self.import_button,
                self.refresh_button,
            ],
            3,  # three columns: the work items dock can be narrowed to about 300 px
        )
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.where)
        layout.addLayout(pick)
        layout.addWidget(self.tabs, 1)
        layout.addLayout(buttons)

        self.status_filter.currentIndexChanged.connect(lambda _: self.refresh())
        self.items_box.currentIndexChanged.connect(lambda _: self._fill_versions())
        self.versions_box.currentIndexChanged.connect(lambda _: self._show_version())
        self.new_button.clicked.connect(self.ask_new_item)
        self.version_button.clicked.connect(self.ask_new_version)
        self.chat_button.clicked.connect(self._open_in_chat)
        self.builder_button.clicked.connect(self._open_in_builder)
        self.export_button.clicked.connect(self.ask_export)
        self.import_button.clicked.connect(self.ask_import)
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.refresh()

    # ---- what is shown -------------------------------------------------------------------
    def set_store(self, store: WorkItemStore) -> None:
        self.store = store
        self.materials_pane.item_id = None  # read again from the new directory
        self.refresh()

    def refresh(self, select: str | None = None, version: str | None = None) -> None:
        """Read the directory again; keep (or move to) the selected work item."""
        keep = select or self.current_item_id()
        status = self.status_filter.currentText()
        items = self.store.items(None if status == ALL else status)
        where = f"Work items in {self.store.root}"
        if not self.store.root.exists():
            where += " (made when the first one is saved)"
        if self.store.problems:
            where += f"; {len(self.store.problems)} could not be read"
            self.where.setToolTip("\n".join(self.store.problems))
        self.where.setText(where)
        self._version_wanted = version
        self.items_box.blockSignals(True)
        self.items_box.clear()
        self.items_box.addItem(NO_ITEM, None)
        for item in items:
            self.items_box.addItem(f"{item.title}  [{item.status}]", item.id)
        index = self.items_box.findData(keep) if keep else -1
        self.items_box.setCurrentIndex(max(index, 0))  # nothing kept: no work item selected
        self.items_box.blockSignals(False)
        self._fill_versions()

    def current_item_id(self) -> str | None:
        return self.items_box.currentData()

    def clear_selection(self) -> None:
        """Select no work item: the versions, the text and the materials are cleared."""
        self.items_box.setCurrentIndex(0)

    def current_version(self) -> Version | None:
        item_id, name = self.current_item_id(), self.versions_box.currentData()
        if not item_id or not name:
            return None
        try:
            return self.store.version(item_id, name)
        except WorkItemError:
            return None

    def _fill_versions(self) -> None:
        item_id = self.current_item_id()
        self.versions_box.blockSignals(True)
        self.versions_box.clear()
        if item_id:
            versions = self.store.item(item_id).versions
            for v in reversed(versions):  # newest first
                self.versions_box.addItem(v.label, v.name)
            wanted = getattr(self, "_version_wanted", None)
            index = self.versions_box.findData(wanted) if wanted else -1
            self.versions_box.setCurrentIndex(max(index, 0))
        self._version_wanted = None
        self.versions_box.blockSignals(False)
        self._show_version()

    def _show_version(self) -> None:
        v = self.current_version()
        self.view.setPlainText(describe(v) if v else "")
        item_id = v.item_id if v else None
        if item_id != self.materials_pane.item_id:
            self.materials_pane.set_item(item_id)
        self._count_materials()
        self.version_shown.emit(v)
        for b in (self.version_button, self.chat_button, self.builder_button, self.export_button):
            b.setEnabled(v is not None)

    def _count_materials(self) -> None:
        n = self.materials_pane.list.count()
        self.tabs.setTabText(1, f"Materials ({n})" if n else "Materials")

    def _materials_changed(self) -> None:
        self._count_materials()
        self.changed.emit()

    def refresh_materials(self) -> None:
        self.materials_pane.refresh()
        self._count_materials()

    # ---- actions -------------------------------------------------------------------------
    def new_item(self, title: str, intent: str) -> Version:
        v = self.store.create(title, TEMPLATE.format(intent=intent.strip()), self.author())
        self.status_filter.setCurrentText(ALL)
        self.refresh(select=v.item_id)
        self.changed.emit()
        return v

    def new_version(self, body: str, title: str, status: str) -> Version:
        base = self.current_version()
        if base is None:
            raise WorkItemError("no work item selected")
        v = self.store.add_version(base.item_id, body, self.author(), base.name[:-3], title, status)
        self.refresh(select=v.item_id, version=v.name)
        self.changed.emit()
        return v

    def ask_new_item(self) -> None:
        dialog = NewItemDialog(self)
        if dialog.exec():
            self._try(lambda: self.new_item(dialog.title.text(), dialog.intent.toPlainText()))

    def ask_new_version(self) -> None:
        base = self.current_version()
        if base is None:
            return
        dialog = VersionDialog(base, self)
        if dialog.exec():
            self._try(
                lambda: self.new_version(
                    dialog.body.toPlainText(), dialog.title.text(), dialog.status.currentText()
                )
            )

    def _open_in_builder(self) -> None:
        v = self.current_version()
        if v is not None:
            self.open_in_builder.emit(v)

    def _open_in_chat(self) -> None:
        v = self.current_version()
        if v is not None:
            self.open_in_chat.emit(v)

    def ask_export(self) -> None:
        item_id = self.current_item_id()
        if not item_id:
            return
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export work item", f"{item_id}.work-item.md", "Markdown (*.md)"
        )
        if path:
            self._try(lambda: Path(path).write_text(self.store.export(item_id), encoding="utf-8"))

    def ask_import(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Import work item", "", "Markdown (*.md);;All files (*)"
        )
        if path:
            self._try(lambda: self.import_file(Path(path)))

    def import_file(self, path: Path) -> list[str]:
        item_id, added = self.store.import_text(path.read_text(encoding="utf-8"))
        self.status_filter.setCurrentText(ALL)
        self.refresh(select=item_id)
        if added:
            self.changed.emit()
        return added

    def _try(self, action: Callable[[], object]) -> None:
        try:
            action()
        except (WorkItemError, OSError) as exc:
            QtWidgets.QMessageBox.warning(self, "Work items", str(exc))
