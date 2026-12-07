"""``MaterialsPane``: a work item's materials in the Work items window (its Materials tab).

The list shows each material's title, type and whether it is private; the view shows its
provenance and then its text, never rendered. Add file (or drop files on the pane) and Paste
keep new materials, private by default; Edit notes saves a new provenance version; Share moves a
material out of ``private/``; Open in chat asks the host to start a conversation that reads it
with ``read_material``; Show in view asks the host to show its anchored nodes.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from graphkit_core.work_items.materials import (
    FORMATS,
    TYPES,
    Material,
    MaterialError,
    Materials,
)
from graphkit_core.work_items.native import NATIVE
from qt_graphkit._qt import Qt, QtWidgets, Signal

SPELLED = {"fcstd": "FCStd", "fcbak": "FCBak", "fcmacro": "FCMacro", "fcmat": "FCMat"}


def _globs(formats) -> str:
    """Both spellings: Linux file dialogs match case."""
    return " ".join(f"*.{x}" for f in formats for x in dict.fromkeys((f, SPELLED.get(f, f))))


FILE_FILTER = ";;".join(
    [
        f"Materials ({_globs((*FORMATS, *NATIVE))})",
        f"FreeCAD documents ({_globs(NATIVE)})",
        f"Text ({_globs(FORMATS)})",
    ]
)


def describe_material(m: Material) -> str:
    meta = m.meta
    who = f" by {meta['author']}" if meta.get("author") else ""
    head = [
        f"{m.title}  [{meta.get('type', '')}; {'shared' if m.shared else 'private'}]",
        f"{m.latest.name}{who}, {str(meta.get('created', ''))[:16]}",
    ]
    for key in ("summary", "why", "rights"):
        if meta.get(key):
            head.append(f"{key}: {meta[key]}")
    origin = meta.get("origin") or {}
    if origin:
        head.append("origin: " + "; ".join(f"{k} {v}" for k, v in origin.items()))
    head.append(f"captured: {str(m.versions[0].meta.get('captured', ''))[:16]}")
    if meta.get("tags"):
        head.append("tags: " + ", ".join(map(str, meta["tags"])))
    anchors = [str(a.get("node")) for a in meta.get("anchors") or [] if isinstance(a, dict)]
    if anchors:
        head.append("anchors: " + "; ".join(anchors))
    if m.tie:
        head.append("note: two latest versions after a merge: " + ", ".join(v.name for v in m.tie))
    return "\n".join(head) + f"\n{'-' * 60}\n" + m.text()


class PasteDialog(QtWidgets.QDialog):
    """Keep pasted text as a material: what it is, where it came from, and why."""

    def __init__(self, parent: QtWidgets.QWidget | None = None, text: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Add material")
        self.resize(720, 600)
        self.title = QtWidgets.QLineEdit()
        self.type = QtWidgets.QComboBox()
        self.type.addItems(TYPES)
        self.format = QtWidgets.QComboBox()
        self.format.addItems(["md", "txt", "log", "yaml", "json"])
        self.url = QtWidgets.QLineEdit()
        self.url.setPlaceholderText("where it came from (recorded only; nothing is fetched)")
        self.why = QtWidgets.QLineEdit()
        self.summary = QtWidgets.QLineEdit()
        self.rights = QtWidgets.QLineEdit()
        self.rights.setPlaceholderText("e.g. excerpt; cite with the link")
        self.text = QtWidgets.QPlainTextEdit(text)
        self.shared = QtWidgets.QCheckBox("Shared now (otherwise private: kept out of git)")
        form = QtWidgets.QFormLayout(self)
        form.addRow("Title:", self.title)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.type)
        row.addWidget(QtWidgets.QLabel("Format:"))
        row.addWidget(self.format)
        form.addRow("Type:", row)
        form.addRow("Origin URL:", self.url)
        form.addRow("Why keep it:", self.why)
        form.addRow("Summary:", self.summary)
        form.addRow("Rights:", self.rights)
        form.addRow(self.text)
        form.addRow(self.shared)
        form.addRow(_ok_cancel(self))


class NotesDialog(QtWidgets.QDialog):
    """Change a material's notes; OK saves a new provenance version (the text stays)."""

    def __init__(self, m: Material, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Notes on {m.title}")
        self.resize(620, 300)
        meta = m.meta
        self.title = QtWidgets.QLineEdit(m.title)
        self.type = QtWidgets.QComboBox()
        self.type.addItems(TYPES)
        self.type.setCurrentText(str(meta.get("type", "excerpt")))
        self.why = QtWidgets.QLineEdit(str(meta.get("why", "")))
        self.summary = QtWidgets.QLineEdit(str(meta.get("summary", "")))
        self.rights = QtWidgets.QLineEdit(str(meta.get("rights", "")))
        self.tags = QtWidgets.QLineEdit(", ".join(map(str, meta.get("tags") or [])))
        form = QtWidgets.QFormLayout(self)
        for label, w in (
            ("Title:", self.title),
            ("Type:", self.type),
            ("Why keep it:", self.why),
            ("Summary:", self.summary),
            ("Rights:", self.rights),
            ("Tags:", self.tags),
        ):
            form.addRow(label, w)
        form.addRow(_ok_cancel(self))

    def changes(self, m: Material) -> dict[str, object]:
        new = {
            "title": self.title.text().strip(),
            "type": self.type.currentText(),
            "why": self.why.text().strip(),
            "summary": self.summary.text().strip(),
            "rights": self.rights.text().strip(),
            "tags": [t.strip() for t in self.tags.text().split(",") if t.strip()],
        }
        return {k: v for k, v in new.items() if v != (m.meta.get(k) or ([] if k == "tags" else ""))}


def _ok_cancel(dialog: QtWidgets.QDialog) -> QtWidgets.QDialogButtonBox:
    buttons = QtWidgets.QDialogButtonBox(
        QtWidgets.QDialogButtonBox.StandardButton.Ok
        | QtWidgets.QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


class MaterialsPane(QtWidgets.QWidget):
    open_in_chat = Signal(str, object)  # work item id, Material
    show_nodes = Signal(list)  # anchored node ids
    keep_view = Signal(str)  # work item id: keep what the graph view shows as a material
    changed = Signal()

    def __init__(
        self,
        materials: Callable[[], Materials],
        author: Callable[[], str] = lambda: "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.materials = materials
        self.author = author
        self.item_id: str | None = None
        self.setAcceptDrops(True)

        self.list = QtWidgets.QListWidget()
        self.view = QtWidgets.QPlainTextEdit()
        self.view.setReadOnly(True)
        self.add_button = QtWidgets.QPushButton("Add file...")
        self.paste_button = QtWidgets.QPushButton("Paste...")
        self.notes_button = QtWidgets.QPushButton("Edit notes...")
        self.share_button = QtWidgets.QPushButton("Share")
        self.share_button.setToolTip("Move out of private/: git sees it from now on")
        self.chat_button = QtWidgets.QPushButton("Open in chat")
        self.show_button = QtWidgets.QPushButton("Show in view")
        self.keep_button = QtWidgets.QPushButton("Keep view...")
        self.keep_button.setToolTip(
            "Keep what the graph view shows (nodes, edges, the query, the revision) as a material"
        )
        self.problems = QtWidgets.QLabel()
        self.problems.setWordWrap(True)

        split = QtWidgets.QSplitter(Qt.Orientation.Vertical)  # list above text: a narrow dock
        split.addWidget(self.list)
        split.addWidget(self.view)
        split.setStretchFactor(1, 3)
        buttons = QtWidgets.QGridLayout()  # two rows, for a narrow dock
        for i, b in enumerate(
            (
                self.add_button,
                self.paste_button,
                self.notes_button,
                self.share_button,
                self.chat_button,
                self.show_button,
                self.keep_button,
            )
        ):
            buttons.addWidget(b, i // 3, i % 3)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(split, 1)
        layout.addWidget(self.problems)
        layout.addLayout(buttons)

        self.list.currentRowChanged.connect(lambda _: self._show())
        self.add_button.clicked.connect(self.ask_add_file)
        self.paste_button.clicked.connect(self.ask_paste)
        self.notes_button.clicked.connect(self.ask_notes)
        self.share_button.clicked.connect(self.share_current)
        self.chat_button.clicked.connect(self._open_in_chat)
        self.show_button.clicked.connect(self._show_nodes)
        self.keep_button.clicked.connect(lambda: self.item_id and self.keep_view.emit(self.item_id))
        self.set_item(None)

    def set_item(self, item_id: str | None, select: str | None = None) -> None:
        self.item_id = item_id
        self.refresh(select)

    def refresh(self, select: str | None = None) -> None:
        keep = select or (self.current().id if self.current() else None)
        self.list.blockSignals(True)
        self.list.clear()
        found: list[Material] = []
        if self.item_id:
            mats = self.materials()
            try:
                found = mats.list(self.item_id)
            except MaterialError as exc:
                mats.problems = [str(exc)]
            self.problems.setText(
                f"{len(mats.problems)} could not be read" if mats.problems else ""
            )
            self.problems.setToolTip("\n".join(mats.problems))
        for m in found:
            item = QtWidgets.QListWidgetItem(m.label())
            item.setData(Qt.ItemDataRole.UserRole, m)
            item.setToolTip(str(m.meta.get("summary", "")))
            self.list.addItem(item)
        ids = [m.id for m in found]
        self.list.setCurrentRow(ids.index(keep) if keep in ids else (0 if found else -1))
        self.list.blockSignals(False)
        for b in (self.add_button, self.paste_button, self.keep_button):
            b.setEnabled(self.item_id is not None)
        self._show()

    def current(self) -> Material | None:
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _show(self) -> None:
        m = self.current()
        try:
            self.view.setPlainText(describe_material(m) if m else "")
        except OSError as exc:
            self.view.setPlainText(str(exc))
        for b in (self.notes_button, self.chat_button):
            b.setEnabled(m is not None)
        self.share_button.setEnabled(m is not None and not m.shared)
        self.show_button.setEnabled(m is not None and bool(m.meta.get("anchors")))

    # ---- actions -------------------------------------------------------------------------
    def add_files(self, paths: list[Path]) -> list[Material]:
        """Import text files (private); the ones that are not text are reported, not kept."""
        added, refused = [], []
        for path in paths:
            try:
                added.append(self.materials().import_file(self.item_id, path, author=self.author()))
            except (MaterialError, OSError) as exc:
                refused.append(str(exc))
        if added:
            self.refresh(added[-1].id)
            self.changed.emit()
        if refused:
            QtWidgets.QMessageBox.warning(self, "Materials", "\n".join(refused))
        return added

    def ask_add_file(self) -> None:
        if self.item_id is None:
            return
        files, _ = QtWidgets.QFileDialog.getOpenFileNames(self, "Add materials", "", FILE_FILTER)
        self.add_files([Path(f) for f in files])

    def ask_paste(self) -> None:
        if self.item_id is None:
            return
        clip = QtWidgets.QApplication.clipboard().text()
        dialog = PasteDialog(self, clip)
        if dialog.exec():
            self._try(lambda: self.add_pasted(dialog))

    def add_pasted(self, d: PasteDialog) -> Material:
        url = d.url.text().strip()
        m = self.materials().add(
            self.item_id,
            d.title.text(),
            d.text.toPlainText(),
            d.format.currentText(),
            d.type.currentText(),
            {"url": url} if url else {},
            d.why.text(),
            d.summary.text(),
            d.rights.text(),
            author=self.author(),
            shared=d.shared.isChecked(),
        )
        self.refresh(m.id)
        self.changed.emit()
        return m

    def ask_notes(self) -> None:
        m = self.current()
        if m is None:
            return
        dialog = NotesDialog(m, self)
        if dialog.exec():
            changes = dialog.changes(m)
            if changes:
                self._try(lambda: self._annotate(m, changes))

    def _annotate(self, m: Material, changes: dict[str, object]) -> None:
        self.materials().annotate(m.item_id, m.id, self.author(), **changes)
        self.refresh(m.id)
        self.changed.emit()

    def share_current(self) -> bool:
        m = self.current()
        if m is None or m.shared:
            return False
        answer = QtWidgets.QMessageBox.question(
            self,
            "Share material",
            f"Share {m.title!r}? It moves out of private/, so git sees it from now on. Check it "
            "holds no secrets, personal paths or text you may not publish.",
        )
        if answer != QtWidgets.QMessageBox.StandardButton.Yes:
            return False
        self._try(lambda: self.materials().share(m.item_id, m.id, self.author()))
        self.refresh(m.id)
        self.changed.emit()
        return True

    def _open_in_chat(self) -> None:
        m = self.current()
        if m is not None:
            self.open_in_chat.emit(m.item_id, m)

    def _show_nodes(self) -> None:
        m = self.current()
        if m is not None:
            nodes = [str(a["node"]) for a in m.meta.get("anchors") or [] if a.get("node")]
            self.show_nodes.emit(nodes)

    def _try(self, action: Callable[[], object]) -> None:
        try:
            action()
        except (MaterialError, OSError) as exc:
            QtWidgets.QMessageBox.warning(self, "Materials", str(exc))

    # ---- dropping files ------------------------------------------------------------------
    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self.item_id and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt override
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.add_files(paths)
            event.acceptProposedAction()
