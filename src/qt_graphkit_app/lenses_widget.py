"""``LensesPane``: the Lenses dock (D26, lenses step 3): pick lenses, see their members in the
graph, and review a model's answers one node at a time.

Thin: lens files, membership, combining, results and verdicts are graphkit-core's ``lens``. The
pane lists the saved lenses (several may be picked: together they are the nodes in all of them,
or in any); the members list shows each node with its review state, and Show in view shows
them alone (``show_members``). Picking a member selects it in the graph
(``show_member``) and shows its record: the model's answer, the fields as reviewed and the
latest verdict, as one formatted page (``graphkit_core.lens.page``); with no member picked the
page is about the lens. Accept, Reject and Correct... record the person's verdict (a review record
beside the results; the run never changes).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from graphkit_core.lens import (
    LensError,
    LensStore,
    Results,
    ResultsError,
    combine,
    combined_page,
    lens_page,
    member_page,
    members,
)
from graphkit_core.lens.results import SourceLines
from qt_graphkit._qt import Qt, QtWidgets, Signal

NEW_LENS = """\
name = "New lens"
description = ""
tags = []

[results]
run = "{run}"
where = {{ directness = "direct" }}
review = "not-rejected"     # accepted | not-rejected | any
"""


class CorrectDialog(QtWidgets.QDialog):
    """The answer's fields, each as JSON; OK gives the fields that changed."""

    def __init__(self, symbol: str, fields: Mapping[str, Any], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Correct the answer for {symbol}")
        self.resize(620, 320)
        self.fields = dict(fields)
        self.edits: dict[str, QtWidgets.QLineEdit] = {}
        form = QtWidgets.QFormLayout(self)
        for name, value in self.fields.items():
            edit = QtWidgets.QLineEdit(json.dumps(value, ensure_ascii=False))
            self.edits[name] = edit
            form.addRow(f"{name}:", edit)
        self.note = QtWidgets.QLineEdit()
        form.addRow("Note:", self.note)
        self.problem = QtWidgets.QLabel()
        form.addRow(self.problem)
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._check)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def changed(self) -> dict[str, Any]:
        """The fields whose value was edited (ValueError: one is not JSON)."""
        out = {}
        for name, edit in self.edits.items():
            text = edit.text().strip()
            try:
                value = json.loads(text)
            except ValueError:
                raise ValueError(f"{name}: not JSON (text goes in quotes)") from None
            if value != self.fields[name]:
                out[name] = value
        return out

    def _check(self) -> None:
        try:
            if not self.changed():
                self.problem.setText("Nothing changed: use Accept instead.")
                return
        except ValueError as exc:
            self.problem.setText(str(exc))
            return
        self.accept()


class LensesPane(QtWidgets.QWidget):
    show_members = Signal(object)  # list of node uids: show them, in place of the rest
    show_member = Signal(str)  # one node uid: select and frame it
    reviewed = Signal(object)  # the review record written
    # the picked lenses changed, or a verdict: (member ids to highlight, their results
    # collections for the overlay); no ids when the highlight is off
    picked_changed = Signal(object, object)

    def __init__(
        self,
        store: Callable[[], LensStore],
        results_for: Callable[[str], Results],
        runs: Callable[[], list[str]] = lambda: [],
        source_lines: Callable[[Results], SourceLines | None] = lambda r: None,
        run_query: Callable[[str, Mapping[str, Any]], list[str]] | None = None,
        author: Callable[[], str] = lambda: "",
        is_stale: Callable[[Results, str], bool] = lambda results, uid: False,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.store = store
        self.results_for = results_for
        self.runs = runs
        self.source_lines = source_lines
        self.run_query = run_query
        self.author = author
        self.is_stale = is_stale  # judged at another revision than the graph's
        self.uids: list[str] = []  # the members shown
        self.results: Results | None = None  # their results collection (one lens or several)
        self.collections: list[Results] = []  # every results collection behind the picked

        self.lenses = QtWidgets.QListWidget()
        self.lenses.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
        self.combine = QtWidgets.QComboBox()
        self.combine.addItem("in all picked lenses", "all")
        self.combine.addItem("in any picked lens", "any")
        self.state = QtWidgets.QComboBox()
        self.state.addItem("every member", None)
        for s in ("unreviewed", "accepted", "corrected", "rejected"):
            self.state.addItem(s, s)
        self.members = QtWidgets.QListWidget()
        for rows in (self.lenses, self.members):  # a long name keeps its end: the function
            rows.setTextElideMode(Qt.TextElideMode.ElideLeft)
            rows.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.detail = QtWidgets.QTextBrowser()  # the page: about the lens, or the member
        self.detail.setOpenLinks(False)
        self.summary = QtWidgets.QLabel()  # what went wrong, or what to do first
        self.summary.setWordWrap(True)
        self.note = QtWidgets.QLineEdit()
        self.note.setPlaceholderText("a note with the verdict (optional)")
        self.highlight = QtWidgets.QCheckBox("Highlight")
        self.highlight.setChecked(True)
        self.highlight.setToolTip(
            "Draw the members with a highlight border in the view, and show the results' "
            "answers on the nodes (property panel, cards, perspective rules)"
        )

        self.show_button = QtWidgets.QPushButton("Show in view")
        self.new_button = QtWidgets.QPushButton("New lens...")
        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.accept_button = QtWidgets.QPushButton("Accept")
        self.reject_button = QtWidgets.QPushButton("Reject")
        self.correct_button = QtWidgets.QPushButton("Correct...")

        def row(*widgets) -> QtWidgets.QHBoxLayout:
            line = QtWidgets.QHBoxLayout()
            for w in widgets:
                line.addWidget(w)
            return line

        def part(*things) -> QtWidgets.QWidget:
            box = QtWidgets.QWidget()
            column = QtWidgets.QVBoxLayout(box)
            column.setContentsMargins(0, 0, 0, 0)
            for t in things:
                if isinstance(t, QtWidgets.QLayout):
                    column.addLayout(t)
                else:
                    column.addWidget(t, int(isinstance(t, QtWidgets.QAbstractScrollArea)))
            return box

        # each part with the controls that act on it: the lenses, their members, the answer
        filters = row(self.combine, self.state, self.highlight)
        filters.addStretch(1)
        split = QtWidgets.QSplitter(Qt.Orientation.Vertical)
        split.addWidget(
            part(self.lenses, row(self.show_button, self.new_button, self.refresh_button))
        )
        split.addWidget(part(filters, self.members))
        split.addWidget(
            part(
                self.detail,
                self.note,
                row(self.accept_button, self.reject_button, self.correct_button),
            )
        )
        for i, share in enumerate((2, 4, 6)):
            split.setStretchFactor(i, share)
        split.setSizes([160, 320, 480])
        self.split = split
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(split, 1)
        layout.addWidget(self.summary)

        self.lenses.itemSelectionChanged.connect(self.pick)
        self.combine.currentIndexChanged.connect(lambda _: self.pick())
        self.state.currentIndexChanged.connect(lambda _: self._fill_members())
        self.highlight.toggled.connect(lambda _: self._tell_view())
        self.members.currentRowChanged.connect(lambda _: self._member_chosen())
        self.show_button.clicked.connect(lambda: self.show_members.emit(list(self.uids)))
        self.new_button.clicked.connect(self.ask_new_lens)
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.accept_button.clicked.connect(lambda: self.review("accepted"))
        self.reject_button.clicked.connect(lambda: self.review("rejected"))
        self.correct_button.clicked.connect(self.ask_correct)
        self.refresh()

    # ---- lenses ----------------------------------------------------------------------------
    def refresh(self, keep: list[str] | None = None) -> None:
        keep = keep if keep is not None else self.picked()
        self.lenses.blockSignals(True)
        self.lenses.clear()
        try:
            entries = self.store().entries()
        except OSError as exc:
            entries = []
            self._say(str(exc))
        for e in entries:
            text = e.get("name", e["file"]) + (f"  ({e['kind']})" if "kind" in e else "")
            item = QtWidgets.QListWidgetItem(text if "error" not in e else f"{e['file']} (error)")
            item.setData(Qt.ItemDataRole.UserRole, e["file"])
            item.setToolTip(e.get("error") or e.get("description") or "")
            self.lenses.addItem(item)
            item.setSelected(e["file"] in keep)
        self.lenses.blockSignals(False)
        self.pick()
        if not entries:
            self._say(
                f"No lenses in {self.store().root}: New lens... writes one from a results "
                "collection."
            )

    def picked(self) -> list[str]:
        return [i.data(Qt.ItemDataRole.UserRole) for i in self.lenses.selectedItems()]

    def pick(self) -> None:
        """The members of the picked lenses, combined; their results collection when they
        share one."""
        names = self.picked()
        self.uids, self.results = [], None
        sets, problems, collections = [], [], {}
        for name in names:
            try:
                lens = self.store().load(name)
                m = members(lens, self.results_for, self.run_query)
            except (LensError, ResultsError, KeyError, OSError) as exc:
                problems.append(f"{name}: {exc}")
                continue
            sets.append(m.uids)
            if m.results is not None:
                collections[str(m.results.run_dir)] = m.results
        if sets:
            self.uids = combine(sets, self.combine.currentData())
        if len(collections) == 1:
            self.results = next(iter(collections.values()))
        self.collections = list(collections.values())
        self.combine.setVisible(len(names) > 1)  # it says something about several only
        self._fill_members()
        self._say("\n".join(problems))
        self._tell_view()

    def _tell_view(self) -> None:
        on = self.highlight.isChecked()
        self.picked_changed.emit(
            list(self.uids) if on else [], list(self.collections) if on else []
        )

    # ---- members ---------------------------------------------------------------------------
    def _fill_members(self) -> None:
        keep = self.current_uid()
        wanted = self.state.currentData()
        res = self.results
        self.members.blockSignals(True)
        self.members.clear()
        for uid in self.uids:
            state = res.state(uid) if res is not None and uid in res.records else ""
            if wanted and state != wanted:
                continue
            symbol = res.records[uid].symbol if res is not None and uid in res.records else uid
            item = QtWidgets.QListWidgetItem(f"{symbol}  [{state}]" if state else symbol)
            item.setData(Qt.ItemDataRole.UserRole, uid)
            item.setToolTip(uid)
            self.members.addItem(item)
        rows = [
            self.members.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.members.count())
        ]
        self.members.setCurrentRow(rows.index(keep) if keep in rows else -1)
        self.members.blockSignals(False)
        self._member_chosen(emit=False)

    def _say(self, text: str) -> None:
        """What went wrong, or what to do first; nothing to say takes no room."""
        if not text and not self.picked():
            text = "Pick a lens (Ctrl+click for several)."
        self.summary.setText(text)
        self.summary.setVisible(bool(text))

    def _page(self) -> str:
        """The page for what is picked: a member's answer, else the lens, else nothing."""
        uid, res = self.current_uid(), self.results
        if uid is not None and res is not None and uid in res.records:
            return member_page(res, uid, self.is_stale(res, uid))
        if uid is not None:
            return f"`{uid}`"
        titles = [i.text().split("  (")[0] for i in self.lenses.selectedItems()]
        if not titles:
            return ""
        if len(titles) > 1:
            return combined_page(titles, len(self.uids), self.combine.currentData())
        return lens_page(titles[0], self.about(), len(self.uids), self.results)

    def about(self) -> str:
        """What the picked lens says it selects (its description), when one is picked."""
        items = self.lenses.selectedItems()
        return items[0].toolTip().strip() if len(items) == 1 else ""

    def picked_title(self) -> str:
        """The picked lenses by name, for a message."""
        items = self.lenses.selectedItems()
        return f'"{items[0].text()}"' if len(items) == 1 else f"{len(items)} lenses"

    def current_uid(self) -> str | None:
        item = self.members.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _member_chosen(self, emit: bool = True) -> None:
        uid, res = self.current_uid(), self.results
        can_review = uid is not None and res is not None and uid in res.records
        for b in (self.accept_button, self.reject_button, self.correct_button):
            b.setEnabled(can_review)
        self.show_button.setEnabled(bool(self.uids))
        self.detail.setMarkdown(self._page())
        if uid is not None and emit:
            self.show_member.emit(uid)

    # ---- reviewing -------------------------------------------------------------------------
    def review(
        self, verdict: str, corrected: Mapping[str, Any] | None = None, note: str | None = None
    ) -> dict | None:
        uid, res = self.current_uid(), self.results
        if uid is None or res is None:
            return None
        try:
            out = res.review(
                uid,
                verdict,
                corrected,
                self.note.text().strip() if note is None else note,
                self.author(),
                self.source_lines(res),
            )
        except (ResultsError, OSError) as exc:
            self._say(str(exc))
            return None
        self.note.clear()
        self.reviewed.emit(out)
        self._tell_view()  # the overlay shows the new review state
        row = self.members.currentRow()
        self._fill_members()
        if self.members.currentItem() is None and self.members.count():  # filtered away
            self.members.setCurrentRow(min(row, self.members.count() - 1))
        else:
            self._next(row)
        return out

    def _next(self, row: int) -> None:
        """After a verdict: the next member, to walk a sample."""
        if row + 1 < self.members.count():
            self.members.setCurrentRow(row + 1)

    # ---- from the view's node menu -------------------------------------------------------
    def member_for(self, node_id: str, node_type: str = "") -> str | None:
        """The picked member a view node is, with a record to review: by its id, or by its
        bare key when the id is ``<type>:<key>`` (a Neo4j source's)."""
        res = self.results
        if res is None:
            return None
        prefix = f"{node_type}:" if node_type else ""
        keys = [node_id] + (
            [node_id[len(prefix) :]] if prefix and node_id.startswith(prefix) else []
        )
        return next((k for k in keys if k in self.uids and k in res.records), None)

    def choose(self, uid: str) -> bool:
        """Make ``uid`` the current member (clearing the state filter if it hides it)."""
        for attempt in range(2):
            for i in range(self.members.count()):
                if self.members.item(i).data(Qt.ItemDataRole.UserRole) == uid:
                    self.members.setCurrentRow(i)
                    return True
            if attempt == 0 and self.state.currentIndex() != 0:
                self.state.setCurrentIndex(0)
        return False

    def fill_node_menu(self, menu: QtWidgets.QMenu, node_id: str, node_type: str = "") -> None:
        """Review actions on a node that is a member of the picked lens (D26: the view is the
        review tool)."""
        uid = self.member_for(node_id, node_type)
        if uid is None:
            return
        res = self.results
        menu.addSeparator()
        head = menu.addAction(f"{res.job}: {res.state(uid)}")
        head.setEnabled(False)
        for label, verdict in (("Accept", "accepted"), ("Reject", "rejected")):
            act = menu.addAction(label)
            act.triggered.connect(
                lambda _=False, v=verdict: self.choose(uid) and self.review(v) is not None
            )
        act = menu.addAction("Correct...")
        act.triggered.connect(lambda _=False: self.choose(uid) and self.ask_correct())

    def ask_correct(self) -> None:
        uid, res = self.current_uid(), self.results
        if uid is None or res is None:
            return
        dialog = CorrectDialog(res.records[uid].symbol, res.fields(uid), self)
        dialog.note.setText(self.note.text())
        if dialog.exec():
            self.review("corrected", dialog.changed(), dialog.note.text().strip())

    def ask_new_lens(self) -> None:
        runs = self.runs()
        text = NEW_LENS.format(run=runs[-1] if runs else "<a results collection>")
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("New lens")
        dialog.resize(620, 360)
        edit = QtWidgets.QPlainTextEdit(text)
        problem = QtWidgets.QLabel(
            "Results collections: "
            + (
                ", ".join(runs)
                if runs
                else 'none (the source names no results folder: results = "..." in sources.toml)'
            )
        )
        problem.setWordWrap(True)
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Save
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        form = QtWidgets.QVBoxLayout(dialog)
        form.addWidget(edit)
        form.addWidget(problem)
        form.addWidget(buttons)

        def save() -> None:
            try:
                path = self.store().save(edit.toPlainText())
            except (LensError, OSError) as exc:
                problem.setText(str(exc))
                return
            dialog.accept()
            self.refresh(keep=[path.stem])

        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        dialog.exec()
