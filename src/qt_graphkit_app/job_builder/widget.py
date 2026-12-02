"""``JobBuilderWidget``: the job builder's steps on one work item, beside the parts catalog.

Left, the eight steps with a mark for each (+ ready, - missing); in the middle, the current
step's panel; right, the parts catalog (by kind, with each part's notes), whose parts can be put
into the current step. Claude stays in the chat dock: **Ask Claude** fills the chat's prompt box
with the draft and the step's question (``ask_claude``), as Open in chat does for work items.

The selection step previews a named query of the view's source in the graph view now; a query
part's trial, the dry run and pilot runs wait for codegraph's runner (``RUNNER_WAITS``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from qt_graphkit._qt import Qt, QtWidgets, Signal

from qt_graphkit_app.job_builder.draft import (
    QUESTIONS,
    RUNNER_WAITS,
    STEP_PARTS,
    STEPS,
    JobDraft,
    draft_from_job,
    linked_job,
    save_job,
)
from qt_graphkit_app.job_builder.parts import KINDS, Part, PartsCatalog, PartsError, PartVersion
from qt_graphkit_app.work_items.store import Version, WorkItemError, WorkItemStore

NONE = "(none)"
STEP_NOTES = {
    "traversal": "How the job walks the graph from each target: edge, direction, order and "
    "passes. None: each target on its own.",
    "context": "What each step sees: pinned parts, a window graded by distance (full source, an "
    "earlier result, the name only), and a token budget.",
    "dry-run": "The plan preview, without the model: step order, each pack's size, how much of "
    "each prompt the server can reuse, and the expected time.",
    "pilot": "A real run on 3-5 chosen targets; the results appear in the view.",
}


class PartPicker(QtWidgets.QWidget):
    """A part of one kind: its name, then its version (newest first); the reference is always
    pinned (``name@v2-a91b``), so a saved job means the same parts later."""

    changed = Signal()

    def __init__(
        self, kind: str, parent: QtWidgets.QWidget | None = None, show_notes: bool = True
    ) -> None:
        super().__init__(parent)
        self.kind = kind
        self.parts: dict[str, Part] = {}
        self.names = QtWidgets.QComboBox()
        self.versions = QtWidgets.QComboBox()
        for box, chars in ((self.names, 12), (self.versions, 8)):
            box.setSizeAdjustPolicy(
                QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            box.setMinimumContentsLength(chars)
        self.notes = QtWidgets.QLabel()
        self.notes.setWordWrap(True)
        self.notes.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.names, 3)
        row.addWidget(self.versions, 2)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(row)
        layout.addWidget(self.notes)
        self.notes.setVisible(show_notes)
        self.names.currentIndexChanged.connect(lambda _: self._fill_versions())
        self.versions.currentIndexChanged.connect(lambda _: self._version_changed())
        self.set_parts([])

    def set_parts(self, parts: Sequence[Part], keep: str | None = None) -> None:
        keep = self.ref() if keep is None else keep
        self.parts = {p.name: p for p in parts if p.kind == self.kind}
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItem(NONE, "")
        for name, part in self.parts.items():
            self.names.addItem(f"{name}  [{part.origin}]", name)
        self.names.blockSignals(False)
        self.set_ref(keep)

    def set_ref(self, ref: str) -> None:
        name, _, version = ref.partition("@")
        index = self.names.findData(name) if name else 0
        if index < 0:  # a reference the catalog does not hold (any more): keep it visible
            self.names.addItem(f"{name}  [not found]", name)
            index = self.names.count() - 1
        self.names.blockSignals(True)
        self.names.setCurrentIndex(index)
        self.names.blockSignals(False)
        self._fill_versions(version or None)

    def ref(self) -> str:
        name, version = self.names.currentData(), self.versions.currentData()
        return f"{name}@{version}" if name and version else ""

    def _fill_versions(self, wanted: str | None = None) -> None:
        part = self.parts.get(self.names.currentData() or "")
        self.versions.blockSignals(True)
        self.versions.clear()
        if part:
            for v in reversed(part.versions):
                self.versions.addItem(v.label, v.version)
            index = self.versions.findData(wanted) if wanted else 0
            self.versions.setCurrentIndex(max(index, 0))
        elif wanted:
            self.versions.addItem(wanted, wanted)
        self.versions.setEnabled(self.versions.count() > 0)
        self.versions.blockSignals(False)
        self._version_changed()

    def _version_changed(self) -> None:
        part = self.parts.get(self.names.currentData() or "")
        version = self.versions.currentData()
        text = ""
        if part and version:
            try:
                text = part.version(version).notes.strip()
            except PartsError as exc:
                text = str(exc)
        elif self.names.currentData():
            text = "This part is not in the catalog's places."
        self.notes.setText(text)
        self.changed.emit()


class JobBuilderWidget(QtWidgets.QWidget):
    ask_claude = Signal(str)  # a prompt for the chat (not sent)
    saved = Signal(object, object)  # PartVersion of the job, the new work item Version
    draft_changed = Signal()  # any step's value changed

    def __init__(
        self,
        catalog_for: Callable[[str | None], PartsCatalog],
        store: Callable[[], WorkItemStore],
        author: Callable[[], str] = lambda: "",
        made_with: Callable[[], str] = lambda: "",
        named_queries: Callable[[], Sequence[Any]] = lambda: (),
        preview: Callable[[str, dict[str, str]], Any] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """``catalog_for(work item id)`` gives the parts catalog; ``named_queries()`` the view
        source's named queries (``QuerySpec``: name, title, params, doc); ``preview(name,
        params)`` shows a named query's result in the graph view."""
        super().__init__(parent)
        self.catalog_for = catalog_for
        self.store = store
        self.author = author
        self.made_with = made_with
        self.named_queries = named_queries
        self.preview = preview
        self.draft = JobDraft()
        self.version: Version | None = None
        self.catalog = catalog_for(None)
        self.pickers: dict[str, PartPicker] = {}
        self.job_base: tuple[str, str] | None = None  # (name, version) a reopened job came from
        self._loading = True  # panels being built or filled: the draft is not read from them

        self.heading = QtWidgets.QLabel("Open a work item in the job builder (Work items window)")
        self.heading.setWordWrap(True)
        self.name = QtWidgets.QLineEdit()
        self.name.setPlaceholderText("job name: lower case, digits and dashes")
        self.steps = QtWidgets.QListWidget()
        for _key, title in STEPS:
            self.steps.addItem(title)
        self.steps.setMaximumWidth(190)
        self.stack = QtWidgets.QStackedWidget()
        for key, _title in STEPS:
            self.stack.addWidget(self._panel(key))
        self.ask_button = QtWidgets.QPushButton("Ask Claude about this step")
        self.message = QtWidgets.QLabel()
        self.message.setWordWrap(True)

        middle = QtWidgets.QWidget()
        mid = QtWidgets.QVBoxLayout(middle)
        mid.setContentsMargins(0, 0, 0, 0)
        mid.addWidget(self.stack, 1)
        foot = QtWidgets.QHBoxLayout()
        foot.addWidget(self.ask_button)
        foot.addWidget(self.message, 1)
        mid.addLayout(foot)

        split = QtWidgets.QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self.steps)
        split.addWidget(middle)
        split.addWidget(self._catalog_pane())
        split.setStretchFactor(1, 3)
        split.setStretchFactor(2, 2)
        self.splitter = split

        self.saved_jobs = PartPicker("job", show_notes=False)
        self.saved_jobs.changed.connect(self._saved_job_changed)
        self.open_job_button = QtWidgets.QPushButton("Open")
        self.open_job_button.setToolTip("Load this saved job definition into the steps")
        self.open_job_button.clicked.connect(lambda: self.open_job())
        top = QtWidgets.QHBoxLayout()
        top.addWidget(self.heading, 3)
        top.addWidget(QtWidgets.QLabel("Job:"))
        top.addWidget(self.name, 2)
        reopen = QtWidgets.QHBoxLayout()
        reopen.addStretch(1)
        reopen.addWidget(QtWidgets.QLabel("Saved job:"))
        reopen.addWidget(self.saved_jobs, 3)
        reopen.addWidget(self.open_job_button)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(top)
        layout.addLayout(reopen)
        layout.addWidget(split, 1)

        self.steps.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.name.textChanged.connect(lambda _: self._changed())
        self.ask_button.clicked.connect(self._ask)
        self.steps.setCurrentRow(0)
        self.reload_catalog()
        self._loading = False
        self._changed()

    # ---- panels --------------------------------------------------------------------------
    def _panel(self, key: str) -> QtWidgets.QWidget:
        page = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(page)
        form.setFieldGrowthPolicy(QtWidgets.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setRowWrapPolicy(QtWidgets.QFormLayout.RowWrapPolicy.WrapLongRows)  # when narrow
        title = dict(STEPS)[key]
        head = QtWidgets.QLabel(f"<b>{title}</b>")
        form.addRow(head)
        if key == "intent":
            self.intent = QtWidgets.QPlainTextEdit()
            self.intent.setReadOnly(True)
            form.addRow(self.intent)
        elif key == "selection":
            form.addRow(
                _note(
                    "The targets the job runs on: a named query of the source in the "
                    "view (previewed there now), or a query part from the catalog."
                )
            )
            self.source_query = QtWidgets.QComboBox()
            self.source_query.currentIndexChanged.connect(lambda _: self._query_changed())
            form.addRow("Source query:", self.source_query)
            self.params_box = QtWidgets.QWidget()
            self.params_form = QtWidgets.QFormLayout(self.params_box)
            self.params_form.setContentsMargins(0, 0, 0, 0)
            self.param_edits: dict[str, QtWidgets.QLineEdit] = {}
            form.addRow(self.params_box)
            self.preview_button = QtWidgets.QPushButton("Preview in the view")
            self.preview_button.clicked.connect(self.run_preview)
            form.addRow(self.preview_button)
            self._add_pickers(form, key)
            form.addRow(_note(f"A query part's trial run {RUNNER_WAITS}."))
        elif key in ("traversal", "context"):
            form.addRow(_note(STEP_NOTES[key]))
            self._add_pickers(form, key)
        elif key == "task":
            self._add_pickers(form, key)
            self.thinking = QtWidgets.QCheckBox("Thinking (slower; for reasoning-heavy jobs)")
            self.thinking.toggled.connect(lambda _: self._changed())
            form.addRow(self.thinking)
            self.max_tokens = QtWidgets.QSpinBox()
            self.max_tokens.setRange(256, 65536)
            self.max_tokens.setSingleStep(512)
            self.max_tokens.setValue(4096)
            self.max_tokens.valueChanged.connect(lambda _: self._changed())
            form.addRow("Max tokens per answer:", self.max_tokens)
        elif key in ("dry-run", "pilot"):
            form.addRow(_note(STEP_NOTES[key]))
            button = QtWidgets.QPushButton("Dry run" if key == "dry-run" else "Pilot run")
            button.setEnabled(False)
            button.setToolTip(RUNNER_WAITS.capitalize())
            form.addRow(button)
            form.addRow(_note(f"This step {RUNNER_WAITS}."))
        elif key == "save":
            self.summary = QtWidgets.QPlainTextEdit()
            self.summary.setReadOnly(True)
            form.addRow(self.summary)
            self.notes = QtWidgets.QPlainTextEdit()
            self.notes.setPlaceholderText("Notes: what this job is for, and what was learned")
            self.notes.setMaximumHeight(90)
            self.notes.textChanged.connect(self._changed)
            form.addRow("Notes:", self.notes)
            self.save_button = QtWidgets.QPushButton("Save job definition")
            self.save_button.clicked.connect(self.save)
            run = QtWidgets.QPushButton("Run now")
            sweep = QtWidgets.QPushButton("Queue sweep...")
            for b in (run, sweep):
                b.setEnabled(False)
                b.setToolTip(RUNNER_WAITS.capitalize())
            row = QtWidgets.QGridLayout()  # two rows: the builder may get a third of the row
            row.addWidget(self.save_button, 0, 0, 1, 2)
            row.addWidget(run, 1, 0)
            row.addWidget(sweep, 1, 1)
            form.addRow(row)
        return page

    def _add_pickers(self, form: QtWidgets.QFormLayout, key: str) -> None:
        for kind, _attr in STEP_PARTS[key]:
            picker = PartPicker(kind)
            picker.changed.connect(self._changed)
            self.pickers[kind] = picker
            form.addRow(f"{kind.replace('-', ' ').capitalize()}:", picker)

    def _catalog_pane(self) -> QtWidgets.QWidget:
        pane = QtWidgets.QWidget()
        self.places = QtWidgets.QLabel()
        self.places.setWordWrap(True)
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Parts catalog", "Place"])
        self.tree.currentItemChanged.connect(lambda *_: self._show_part())
        self.tree.itemDoubleClicked.connect(lambda *_: self.use_selected_part())
        self.part_notes = QtWidgets.QPlainTextEdit()
        self.part_notes.setReadOnly(True)
        self.use_button = QtWidgets.QPushButton("Use in this step")
        self.use_button.clicked.connect(self.use_selected_part)
        refresh = QtWidgets.QPushButton("Refresh")
        refresh.clicked.connect(self.reload_catalog)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.use_button)
        row.addWidget(refresh)
        row.addStretch(1)
        layout = QtWidgets.QVBoxLayout(pane)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.places)
        layout.addWidget(self.tree, 2)
        layout.addWidget(self.part_notes, 1)
        layout.addLayout(row)
        return pane

    # ---- a work item ---------------------------------------------------------------------
    def open(self, version: Version, draft: JobDraft | None = None) -> None:
        """Start (or continue, with ``draft``) a job definition for a work item version."""
        self.version = version
        self.intent.setPlainText(version.body)
        self._show_heading()
        self.job_base = None
        self.set_draft(draft or JobDraft(version.item_id, version.name[:-3]), "intent")
        ref = linked_job(version) if draft is None else None
        if ref:  # the job this version links: carry on with it
            self.open_job(ref, step="intent")

    def open_job(self, ref: str | None = None, step: str = "save") -> bool:
        """Load a saved job definition (default: the one picked under Saved job) into the
        steps, for the work item open here. Saving it again makes its next version."""
        if self.version is None:
            return False
        ref = ref or self.saved_jobs.ref()
        if not ref:
            self._say("Pick a saved job first.")
            return False
        try:
            job = self.catalog.resolve("job", ref)
            draft = draft_from_job(job, self.version)
        except PartsError as exc:
            self._say(f"Cannot open {ref}: {exc}")
            return False
        self.job_base = (job.name, job.version) if job.origin == "work item" else None
        self.set_draft(draft, step)
        self.saved_jobs.set_ref(job.ref)
        source = job.spec.get("work_item", {}).get("id") if isinstance(job.spec, dict) else None
        note = ""
        if source and source != self.version.item_id:
            note = f" (made for work item {source}; reused here)"
        elif job.origin != "work item":
            note = f" (from the {job.origin} parts; saving makes a copy beside this work item)"
        missing = draft.check_parts(self.catalog)
        if missing:
            note += ". Not found: " + "; ".join(missing)
        self._say(f"Opened {job.ref}{note}.")
        return True

    def base_job(self) -> PartVersion | None:
        """What a Save would change: the job version reopened here, else the latest saved
        version of a job with the draft's name (None for a new job, or a tie)."""
        name = self.draft.name
        if not name:
            return None
        try:
            if self.job_base and self.job_base[0] == name:
                return self.catalog.resolve("job", f"{name}@{self.job_base[1]}")
            return self.catalog.resolve("job", name)
        except PartsError:
            return None

    def _saved_job_changed(self) -> None:
        self.open_job_button.setEnabled(self.version is not None and bool(self.saved_jobs.ref()))

    def set_draft(self, draft: JobDraft, step: str | None = None) -> None:
        """Show ``draft`` in the panels (the chat's fill_job_step comes here), at ``step``."""
        self._loading = True
        self.draft = draft
        self.name.setText(draft.name)
        self.notes.setPlainText(draft.notes)
        self.reload_catalog()
        self._fill_source_queries()
        for kind, attr in (p for pairs in STEP_PARTS.values() for p in pairs):
            self.pickers[kind].set_ref(getattr(draft, attr))
        self.thinking.setChecked(draft.thinking)
        self.max_tokens.setValue(draft.max_tokens)
        if step is not None:
            self.steps.setCurrentRow([k for k, _ in STEPS].index(step))
        self._loading = False
        self._changed()

    def _show_heading(self) -> None:
        v = self.version
        self.heading.setText(f"<b>{v.title}</b> ({v.item_id}, {v.label})" if v else "")

    def reload_catalog(self) -> None:
        self.catalog = self.catalog_for(self.draft.work_item or None)
        parts = self.catalog.parts()
        for picker in self.pickers.values():
            picker.set_parts(parts)
        self.saved_jobs.set_parts(parts)
        self.places.setText("Places, nearest first: " + ", ".join(self.catalog.places))
        tip = "\n".join(f"{o}: {d}" for o, d in self.catalog.places.items())
        self.tree.clear()
        by_kind = {k: QtWidgets.QTreeWidgetItem([k]) for k in KINDS}
        for part in parts:
            child = QtWidgets.QTreeWidgetItem([part.name, part.origin])
            child.setData(0, Qt.ItemDataRole.UserRole, (part.kind, part.name))
            if part.hides:
                child.setToolTip(0, "hides the same name in: " + ", ".join(part.hides))
            by_kind[part.kind].addChild(child)
        for kind in KINDS:
            item = by_kind[kind]
            item.setText(0, f"{kind} ({item.childCount()})")
            self.tree.addTopLevelItem(item)
            item.setExpanded(item.childCount() > 0)
        self.tree.resizeColumnToContents(0)
        if self.catalog.problems:
            tip += "\n\nCould not be read:\n" + "\n".join(self.catalog.problems)
        self.places.setToolTip(tip)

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

    def use_selected_part(self) -> bool:
        """Put the selected catalog part (its latest version) into the current step."""
        part = self.selected_part()
        if part is None:
            return False
        key = STEPS[self.steps.currentRow()][0]
        kinds = [k for k, _ in STEP_PARTS.get(key, ())]
        if part.kind not in kinds:
            owner = next((s for s, pairs in STEP_PARTS.items() if part.kind in dict(pairs)), None)
            where = f": it belongs in {dict(STEPS)[owner]}" if owner else ""
            self._say(f"A {part.kind} is not used in this step{where}.")
            return False
        try:
            ref = part.latest.ref
        except PartsError as exc:
            self._say(str(exc))
            return False
        self.pickers[part.kind].set_ref(ref)
        return True

    # ---- selection preview ---------------------------------------------------------------
    def _fill_source_queries(self) -> None:
        self.source_query.blockSignals(True)
        self.source_query.clear()
        self.source_query.addItem(NONE, None)
        offered = list(self.named_queries())
        for spec in offered:
            self.source_query.addItem(spec.title or spec.name, spec)
        wanted = self.draft.source_query
        if wanted and wanted not in {q.name for q in offered}:
            # a reopened job's query that the open source does not offer: kept, not previewed
            stand_in = _Missing(wanted, tuple(self.draft.source_params))
            self.source_query.addItem(f"{wanted}  [not in this source]", stand_in)
        count = self.source_query.count()
        names = [s.name if s else "" for s in map(self.source_query.itemData, range(count))]
        index = names.index(self.draft.source_query) if self.draft.source_query in names else 0
        self.source_query.setCurrentIndex(index)
        self.source_query.blockSignals(False)
        self._query_changed(self.draft.source_params)

    def _query_changed(self, values: dict[str, str] | None = None) -> None:
        while self.params_form.rowCount():
            self.params_form.removeRow(0)
        self.param_edits = {}
        spec = self.source_query.currentData()
        for p in spec.params if spec else ():
            edit = QtWidgets.QLineEdit((values or {}).get(p, ""))
            edit.textChanged.connect(lambda _: self._changed())
            self.param_edits[p] = edit
            self.params_form.addRow(f"{p}:", edit)
        if spec is not None and spec.doc:
            self.source_query.setToolTip(spec.doc)
        self.preview_button.setEnabled(
            spec is not None and self.preview is not None and not isinstance(spec, _Missing)
        )
        self._changed()

    def run_preview(self) -> bool:
        spec = self.source_query.currentData()
        if spec is None or self.preview is None:
            return False
        params = {k: e.text().strip() for k, e in self.param_edits.items()}
        self.preview(spec.name, params)
        self._say(f"Showing {spec.title or spec.name} in the graph view.")
        return True

    # ---- the draft -----------------------------------------------------------------------
    def _changed(self) -> None:
        if self._loading:
            return
        d = self.draft
        d.name = self.name.text().strip()
        spec = self.source_query.currentData()
        d.source_query = spec.name if spec is not None else ""
        d.source_params = {k: e.text().strip() for k, e in self.param_edits.items()}
        for kind, attr in (p for pairs in STEP_PARTS.values() for p in pairs):
            setattr(d, attr, self.pickers[kind].ref())
        d.thinking = self.thinking.isChecked()
        d.max_tokens = self.max_tokens.value()
        d.notes = self.notes.toPlainText().strip()
        for row, (key, title) in enumerate(STEPS):
            ok, what = d.step_state(key)
            item = self.steps.item(row)
            item.setText(f"{'+' if ok else '-'} {row + 1}. {title}")
            item.setToolTip(what)
        self.summary.setPlainText(d.describe())
        self.save_button.setEnabled(self.version is not None and not d.problems())
        self.ask_button.setEnabled(self.version is not None)
        self.draft_changed.emit()

    def prompt_for_step(self, key: str | None = None) -> str:
        key = key or STEPS[self.steps.currentRow()][0]
        title = dict(STEPS)[key]
        v = self.version
        about = f'the work item "{v.title}" ({v.item_id}, version {v.name[:-3]})' if v else ""
        return (
            f"We are building a job definition for {about} in the job builder, at the step "
            f"{title}. Read the work item with read_work_item and look at the parts catalog "
            f"with list_parts and read_part where useful. The draft so far:\n\n"
            f"{self.draft.describe()}\n\n{QUESTIONS[key]}"
        )

    def _ask(self) -> None:
        if self.version is not None:
            self.ask_claude.emit(self.prompt_for_step())

    def save(self) -> bool:
        backend = self.made_with()
        try:
            job, version = save_job(
                self.draft,
                self.catalog,
                self.store(),
                self.draft.notes or f"Job for {self.version.title}.",
                self.author(),
                {"backend": backend} if backend else None,
                self.job_base[1] if self.job_base and self.job_base[0] == self.draft.name else None,
            )
        except (PartsError, WorkItemError) as exc:
            self._say(str(exc))
            return False
        self.version = version
        self.draft.work_item_version = version.name[:-3]
        self.job_base = (job.name, job.version)
        self._show_heading()
        self.reload_catalog()
        self.saved_jobs.set_ref(job.ref)
        self._say(f"Saved {job.ref}; work item version {version.label} links it.")
        self.saved.emit(job, version)
        return True

    def _say(self, text: str) -> None:
        self.message.setText(text)


@dataclass(frozen=True)
class _Missing:
    """A source query a job names but the open source does not offer (shaped as QuerySpec)."""

    name: str
    params: tuple[str, ...] = ()
    title: str = ""
    doc: str = "The source open in the view does not offer this query."


def _note(text: str) -> QtWidgets.QLabel:
    label = QtWidgets.QLabel(text)
    label.setWordWrap(True)
    return label
