"""``LensesPane``: the Lenses dock (D26, lenses step 3): pick lenses, see their members in the
graph, and review a model's answers one node at a time.

Thin: lens files, membership, combining, results and verdicts are graphkit-core's ``lens``. The
pane lists the saved lenses (several may be picked: together they are the nodes in all of them,
or in any); the members list shows each node with its review state, and Show in view shows
them alone (``show_members``). Picking a member selects it in the graph
(``show_member``) and shows its record: the model's answer, the fields as reviewed and the
latest verdict, as one formatted page (``graphkit_core.lens.page``); with no member picked the
page is about the lens.

A member with an answer is a **finding**, judged in the same steps as a proposed change (D50):
``judging.Judging`` with ``review.kinds.FINDING``, its pages from ``graphkit_core.lens.finding``.
The code opens at Evidence (the host opens it, ``open_code``); who counts as another opinion can be
unticked at Doubt; three buttons at Verdict record the person's (a review record beside the
results, with the order and the steps seen; the run never changes), with the claim just above them
(D44). The rule it is judged by folds open at Claim, and Doubt begins with the verdicts given on
similar claims; following one of them can lead to a member outside the picked lens, which is listed
for as long as it is looked at.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from graphkit_core.exhibit import ExhibitError, Lines, parse_place
from graphkit_core.exhibit.page import event_of
from graphkit_core.fold import lens_title, member_title
from graphkit_core.lens import (
    FindingPage,
    LensError,
    LensStore,
    Results,
    ResultsError,
    beside,
    claim_line,
    combine,
    combined_page,
    doubt_page,
    doubts,
    lens_page,
    members,
    most_doubtful,
    opinions,
    rule_of,
    rule_page,
    similar,
    similar_page,
)
from graphkit_core.lens.doubt import Opinion
from graphkit_core.lens.page import RULE_HEAD
from graphkit_core.lens.results import SourceLines
from graphkit_core.review.kinds import CLAIM, DOUBT, EVIDENCE, FINDING
from graphkit_core.review.steps import INTRO, Walk
from qt_graphkit._qt import Qt, QtCore, QtWidgets, Signal
from qt_graphkit.widgets import Accordion

from qt_graphkit_app.judging import Judging

NEW_LENS = """\
name = "New lens"
description = ""
tags = []

[results]
run = "{run}"
where = {{ directness = "direct" }}
review = "not-rejected"     # accepted | not-rejected | any
"""


LENS, MEMBER = "lens", "member"  # the two lists, the outer first


def _no_code_here(results: Results | None, uid: str) -> str:
    return "this window has no code to show"


class CorrectDialog(QtWidgets.QDialog):
    """The answer's fields, each as JSON; OK gives those that differ from the model's ``answer``
    (they are shown as a person last left them, so an earlier correction is kept)."""

    def __init__(
        self, symbol: str, fields: Mapping[str, Any], parent=None, answer: Mapping | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Correct the answer for {symbol}")
        self.resize(620, 320)
        self.fields = dict(fields)
        self.answer = self.fields if answer is None else answer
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
        """The fields whose value is not the model's (ValueError: one is not JSON)."""
        out = {}
        for name, edit in self.edits.items():
            text = edit.text().strip()
            try:
                value = json.loads(text)
            except ValueError:
                raise ValueError(f"{name}: not JSON (text goes in quotes)") from None
            if name not in self.answer or value != self.answer[name]:
                out[name] = value
        return out

    def _check(self) -> None:
        try:
            if not self.changed():
                self.problem.setText('This is what the model answered: use "Right".')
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
    member_changed = Signal(str)  # the member whose page is shown now ("": none)
    moved = Signal()  # another member, step or order
    order_picked = Signal(str)  # the order of the steps, to be remembered

    def __init__(
        self,
        store: Callable[[], LensStore],
        results_for: Callable[[str], Results],
        runs: Callable[[], list[str]] = lambda: [],
        source_lines: Callable[[Results], SourceLines | None] = lambda r: None,
        run_query: Callable[[str, Mapping[str, Any]], list[str]] | None = None,
        author: Callable[[], str] = lambda: "",
        is_stale: Callable[[Results, str], bool] = lambda results, uid: False,
        no_code: Callable[[Results | None, str], str] = _no_code_here,
        open_code: Callable[[str, Lines | None], None] | None = None,
        rule_folders: Callable[[], Iterable[str | Path]] = lambda: (),
        first_order: Callable[[], str] = lambda: "",
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """``no_code(results, uid)``: why a member's code cannot be shown ("": it can).
        ``open_code(uid, place)`` shows it (ExhibitError: why not). ``first_order()``: the order of
        the steps a finding begins with. ``rule_folders()``: where a claim's rule may be, besides
        the results."""
        super().__init__(parent)
        self.store = store
        self.results_for = results_for
        self.runs = runs
        self.source_lines = source_lines
        self.run_query = run_query
        self.author = author
        self.is_stale = is_stale  # judged at another revision than the graph's
        self.no_code, self.open_code = no_code, open_code
        self.rule_folders, self.first_order = rule_folders, first_order
        self.rule_open = False  # the person's choice, for every member
        self.guest = ""  # a member outside the picked lens, listed while it is looked at
        self.came_from = ""  # the member whose similar claims led to this one
        self._visiting = False
        self.walks: dict[tuple[str, str], Walk] = {}  # by collection and member, while it runs
        self._member: tuple[str, str] = ("", "")  # the one shown: collection, uid
        self._no_code = ""  # why its code cannot be shown
        self.unticked: set[str] = set()  # other opinions the person left out, by collection
        self._found: tuple[str, list[Opinion], list[str]] = ("", [], [])  # for one collection
        self._menu_for: list[Opinion] | None = None  # the opinions its menu lists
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
        self.order = QtWidgets.QComboBox()
        self.order.addItem("in the lens's order", "")
        self.order.addItem("most doubtful first", "doubt")
        self.order.setToolTip(
            "Most doubtful first: those with the most reasons for doubt (other opinions that "
            "differ, evidence that is missing or outside the function)"
        )
        self.members = QtWidgets.QListWidget()
        for rows in (self.lenses, self.members):  # a long name keeps its end: the function
            rows.setTextElideMode(Qt.TextElideMode.ElideLeft)
            rows.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.detail = QtWidgets.QTextBrowser()  # the page: about the lens, or the member
        self.detail.setOpenLinks(False)
        self.summary = QtWidgets.QLabel()  # what went wrong, or what to do first
        self.summary.setWordWrap(True)
        self.highlight = QtWidgets.QCheckBox("Highlight")
        self.highlight.setChecked(True)
        self.highlight.setToolTip(
            "Draw the members with a highlight border in the view, and show the results' "
            "answers on the nodes (property panel, cards, perspective rules)"
        )

        self.show_button = QtWidgets.QPushButton("Show in view")
        self.new_button = QtWidgets.QPushButton("New lens...")
        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.code_button = QtWidgets.QPushButton("Show code")  # of a member without an answer
        self.judging = j = Judging(FINDING)
        self.steps, self.orders, self.page, self.intro = j.steps, j.orders, j.page, j.intro
        self.claim, self.note, self.verdicts = j.claim, j.note, j.buttons
        self.note.setPlaceholderText("Your note (optional)")
        self.opinions_button = QtWidgets.QPushButton("Other opinions")
        self.opinions_menu = QtWidgets.QMenu(self.opinions_button)
        self.opinions_menu.setToolTipsVisible(True)
        self.opinions_button.setMenu(self.opinions_menu)
        self.accept_button = self.verdicts["accepted"]
        self.reject_button = self.verdicts["rejected"]
        self.correct_button = self.verdicts["corrected"]

        j.extra.addWidget(self.opinions_button)
        j.extra.addStretch(1)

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
        filters = row(self.combine, self.state, self.order, self.highlight)
        filters.addStretch(1)
        # a list folds to its title once something is picked in it (D46)
        self.previous_button, self.next_button = QtWidgets.QToolButton(), QtWidgets.QToolButton()
        for b, arrow, tip, by in (
            (self.previous_button, Qt.ArrowType.UpArrow, "The previous member", -1),
            (self.next_button, Qt.ArrowType.DownArrow, "The next member", 1),
        ):
            b.setArrowType(arrow)
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.clicked.connect(lambda _=False, by=by: self.next_member(by))
        self.folds = Accordion((LENS, MEMBER), self)
        lens_part = part(self.lenses, row(self.show_button, self.new_button, self.refresh_button))
        member_part = part(filters, self.members)
        split = QtWidgets.QSplitter(Qt.Orientation.Vertical)
        split.setChildrenCollapsible(False)
        split.addWidget(self.folds.add(LENS, self.lenses, lens_part))
        beside = self.previous_button, self.next_button
        split.addWidget(self.folds.add(MEMBER, self.members, member_part, beside))
        self.about_part = part(self.detail, row(self.code_button))
        self.pages = QtWidgets.QStackedWidget()  # about the lens, or the finding's steps
        self.pages.addWidget(self.about_part)
        self.pages.addWidget(self.judging)
        split.addWidget(self.pages)
        for i, share in enumerate((2, 4, 6)):
            split.setStretchFactor(i, share)
        self.split = split
        self._shares: dict[str | None, list[int]] = {}  # heights the person gave, by open list
        split.splitterMoved.connect(
            lambda *_: self._shares.update({self.folds.levels.open: split.sizes()})
        )
        self.folds.changed.connect(self._share_height)
        self._share_height()
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(split, 1)
        layout.addWidget(self.summary)

        self.lenses.itemSelectionChanged.connect(self._lens_chosen)
        self.combine.currentIndexChanged.connect(lambda _: self.pick())
        self.state.currentIndexChanged.connect(lambda _: self._fill_members())
        self.order.currentIndexChanged.connect(lambda _: self._fill_members())
        self.code_button.clicked.connect(lambda: self.show_code())
        self.detail.anchorClicked.connect(self._link)
        self.highlight.toggled.connect(lambda _: self._tell_view())
        self.members.currentRowChanged.connect(lambda _: self._member_picked())
        self.show_button.clicked.connect(lambda: self.show_members.emit(list(self.uids)))
        self.new_button.clicked.connect(self.ask_new_lens)
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.judging.judged.connect(self._judge)
        self.judging.step_wanted.connect(self.go)
        self.judging.order_wanted.connect(self.set_order)
        self.judging.link.connect(self._link)
        self.refresh()

    # ---- lists that fold -------------------------------------------------------------------
    def _share_height(self) -> None:
        """The open list gets a good half, the page the rest; with none open, all of it."""
        now, high = self.folds.levels.open, max(self.split.height(), 600)
        sizes = self._shares.get(now)
        if sizes is None:
            part = round(high * 0.55)
            sizes = [part if now == name else 30 for name in (LENS, MEMBER)]
            sizes.append(high - sum(sizes))
        self.split.setSizes(sizes)

    def _titles(self) -> None:
        """What is picked, on the two lists' titles."""
        names = [i.text().split("  (")[0] for i in self.lenses.selectedItems()]
        title = lens_title(names, len(self.uids), self.lenses.count(), self.combine.currentData())
        self.folds.put(LENS, bool(names), title)
        uid, res, row = self.current_uid(), self.results, self.members.currentRow()
        known = self._record(uid)
        title = member_title(
            (res.records[uid].symbol if known else uid or ""),
            res.state(uid) if known else "",
            row if uid is not None else -1,
            self.members.count(),
            self.state.currentData() or "",
            self.order.currentText() if self.order.currentData() else "",
        )
        self.folds.put(MEMBER, uid is not None, title)
        self.previous_button.setEnabled(row > 0)
        self.next_button.setEnabled(row + 1 < self.members.count())

    def _lens_chosen(self) -> None:
        self.pick()
        self.folds.picked(LENS)

    def _member_picked(self) -> None:
        self._member_chosen()
        self.folds.picked(MEMBER)

    def next_member(self, by: int) -> None:
        """The next member (1) or the previous one (-1), in the order listed."""
        row = self.members.currentRow() + by
        if 0 <= row < self.members.count():
            self.members.setCurrentRow(row)

    # ---- lenses ----------------------------------------------------------------------------
    def refresh(self, keep: list[str] | None = None) -> None:
        self._found = ("", [], [])  # a collection may have come beside the picked one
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
        self.guest = self.came_from = ""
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
        self._list_members()
        self._member_chosen(emit=False)

    def _list_members(self) -> None:
        keep = self.current_uid()
        wanted = self.state.currentData()
        res = self.results
        self.members.blockSignals(True)
        self.members.clear()
        uids = self.uids
        if self.order.currentData() and res is not None:
            uids = most_doubtful(res, uids, self.asked())
        if self.guest:
            uids = [*uids, self.guest]
        for uid in uids:
            state = res.state(uid) if res is not None and uid in res.records else ""
            if wanted and state != wanted and uid != self.guest:
                continue
            symbol = res.records[uid].symbol if res is not None and uid in res.records else uid
            item = QtWidgets.QListWidgetItem(f"{symbol}  [{state}]" if state else symbol)
            item.setData(Qt.ItemDataRole.UserRole, uid)
            item.setToolTip(uid)
            if uid == self.guest:
                item.setText(f"{item.text()}  (not in this lens)")
            self.members.addItem(item)
        rows = [
            self.members.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.members.count())
        ]
        self.members.setCurrentRow(rows.index(keep) if keep in rows else -1)
        self.members.blockSignals(False)

    def _say(self, text: str) -> None:
        """What went wrong, or what to do first; nothing to say takes no room."""
        if not text and not self.picked():
            text = "Pick a lens (Ctrl+click for several)."
        self.summary.setText(text)
        self.summary.setVisible(bool(text))

    def _page(self) -> str:
        """The page when there is no finding to judge: the lens, or a member without an answer."""
        uid = self.current_uid()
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
        if emit and not self._visiting:  # the person went elsewhere by themselves
            self.came_from = ""
        if self.guest and uid != self.guest:  # looked at no more: it leaves the list
            gone, self.guest = self.guest, ""
            for i in range(self.members.count() - 1, -1, -1):
                if self.members.item(i).data(Qt.ItemDataRole.UserRole) == gone:
                    self.members.blockSignals(True)
                    self.members.takeItem(i)
                    self.members.blockSignals(False)
                    break
        self.show_button.setEnabled(bool(self.uids))
        self._titles()
        if self.opinions()[0] is not self._menu_for:
            self._fill_opinions()
        member = (str(res.run_dir) if res is not None else "", uid or "")
        if member != self._member:  # the same node in another collection is another claim
            self._member = member
            self._no_code = self._why_no_code(uid)
            self.member_changed.emit(uid or "")
            self._show_step()
            self.moved.emit()
        else:
            self._show_step()
        if uid is not None and emit:
            self.show_member.emit(uid)

    # ---- the steps before a verdict ----------------------------------------------------------
    def _record(self, uid: str | None) -> bool:
        return uid is not None and self.results is not None and uid in self.results.records

    def _why_no_code(self, uid: str | None) -> str:
        if uid is None or self.open_code is None:
            return _no_code_here(self.results, uid or "")
        return self.no_code(self.results, uid)

    @property
    def walk(self) -> Walk | None:
        """Where the review of the picked member is (None: there is no finding to judge)."""
        uid = self.current_uid()
        if not self._record(uid):
            return None
        key = (str(self.results.run_dir), uid)
        if key not in self.walks:
            self.walks[key] = w = Walk(self.first_order(), kind=FINDING)
            w.watch(lambda what, w=w: self._walked(w, what))
        return self.walks[key]

    def go(self, step: str) -> None:
        w = self.walk
        if w is not None and not w.go(step):
            self._walked(w, "step")  # shown again: its code may have been closed

    def set_order(self, order: str) -> None:
        """The other order of the steps; the step stays."""
        w = self.walk
        if w is not None and not w.set_order(order):
            self._show_step()  # its button stays down

    def _walked(self, w: Walk, what: str) -> None:
        if w is not self.walk:
            return
        self._say("")
        self._show_step()
        if what == "order":
            self.order_picked.emit(w.order)
        elif w.at == EVIDENCE and not self._no_code:
            self.show_code()
        self.moved.emit()

    def where(self) -> dict[str, Any] | None:
        """For an agent: the finding that is judged now, the order and the step."""
        w = self.walk
        if w is None:
            return None
        return {"finding": self.results.records[self.current_uid()].symbol} | w.describe()

    def _show_step(self) -> None:
        """The page for what is picked: a finding's step, else what there is to say about the
        lens."""
        uid, w, res = self.current_uid(), self.walk, self.results
        if w is None:
            self.code_button.setVisible(uid is not None)
            self.code_button.setEnabled(uid is not None and not self._no_code)
            self.code_button.setToolTip(self._no_code or "The function")
            self.detail.setMarkdown(self._page())
            self.pages.setCurrentWidget(self.about_part)
            return
        self.opinions_button.setVisible(w.at == DOUBT)
        rec, j = res.records[uid], self.judging
        page = FindingPage(
            res,
            uid,
            w,
            j.own,
            j.dark,
            stale=self.is_stale(res, uid),
            no_code=self._no_code,
            rule=rule_page(rule_of(res, uid, self.rule_folders()), self.rule_open)
            if w.at == CLAIM
            else "",
            doubt=self._doubt(res, uid) if w.at == DOUBT else "",
            back=self.came_from,
        )
        j.show_walk(w, page, (str(res.run_dir), uid), claim=claim_line(rec))
        self.pages.setCurrentWidget(j)

    def show_code(self, place: Lines | None = None) -> bool:
        """The member's code, in the host's window."""
        uid = self.current_uid()
        if uid is None or self.open_code is None:
            return False
        try:
            self.open_code(uid, place)
        except (ExhibitError, ValueError) as exc:
            self._say(f"No code: {exc}")
            return False
        self._say("")
        return True

    def _link(self, url) -> None:
        """An evidence line on the page: its code, there. The rule: open or folded. A member with
        a similar claim: that one. No other address does anything."""
        event = event_of(url.toString(QtCore.QUrl.ComponentFormattingOption.FullyEncoded))
        if event is None:
            return
        if event.kind == "lines":
            self.show_code(parse_place(f"lines={event.id}"))
        elif event.kind == "code":
            self.show_code()
        elif event.kind == "step" and event.id in FINDING.steps:
            self.go(event.id)
        elif event.kind == "rule":
            self.rule_open = not self.rule_open
            self._show_step()
            if self.rule_open:
                self._scroll_to(RULE_HEAD)
        elif event.kind == "member" and self._record(event.id):
            self.visit(event.id)

    def visit(self, uid: str) -> None:
        """A member with a similar claim, also one outside the picked lens; its page leads back to
        the one the person came from, which is still at its step."""
        first = self.came_from or self.current_uid() or ""
        back = uid == first
        if uid not in self.uids and self.guest != uid:
            self.guest = uid
            self._list_members()
        self.came_from = "" if back else first
        self._visiting = True
        try:
            self.choose(uid)
        finally:
            self._visiting = False
        w = self.walk
        if not back and w is not None and w.at == INTRO:  # they follow a claim: straight to it
            w.go(CLAIM)

    def _scroll_to(self, words: str) -> None:
        """The part of the page that begins with these words, to the top."""
        doc = self.page.document()
        block = doc.begin()
        while block.isValid():
            if block.text().startswith(words):
                top = doc.documentLayout().blockBoundingRect(block).top()
                self.page.verticalScrollBar().setValue(int(top) - 8)
                return
            block = block.next()

    def _doubt(self, res: Results, uid: str) -> str:
        asked, left_out = self.asked(), self.opinions()[1]
        unticked = len(self.opinions()[0]) - len(asked)
        earlier = similar_page(similar(res, uid))  # first: the others' answers can be long
        return f"{earlier}\n\n{doubt_page(doubts(res, uid, asked), left_out, unticked)}"

    def opinions(self) -> tuple[list[Opinion], list[str]]:
        """The other opinions on the picked collection, and the collections left out; read once
        a collection (Refresh reads them again)."""
        if self.results is None:
            return [], []
        key = str(self.results.run_dir)
        if self._found[0] != key:
            self._found = (key, *opinions(self.results, beside(self.results)))
        return self._found[1], self._found[2]

    def asked(self) -> list[Opinion]:
        """The other opinions that are ticked."""
        return [o for o in self.opinions()[0] if o.results.name not in self.unticked]

    def _fill_opinions(self) -> None:
        found, left_out = self.opinions()
        self._menu_for = found
        self.opinions_menu.clear()
        head = self.opinions_menu.addAction("Compared with (agreement is not proof):")
        head.setEnabled(False)
        for o in found:
            act = self.opinions_menu.addAction(o.title)
            act.setCheckable(True)
            act.setChecked(o.results.name not in self.unticked)
            act.toggled.connect(lambda on, name=o.results.name: self.tick(name, on))
        for name in left_out:
            act = self.opinions_menu.addAction(f"{name}: does not say what made it")
            act.setEnabled(False)
        self.opinions_button.setEnabled(bool(found or left_out))
        self._count_opinions()

    def _count_opinions(self) -> None:
        found = self.opinions()[0]
        n = len(self.asked())
        text = f"{n} of {len(found)}" if n != len(found) else str(n)
        self.opinions_button.setText(f"Other opinions: {text if found else 'none'}")
        self.opinions_button.setToolTip(
            "" if found else "No other collection beside this one did the same job"
        )

    def tick(self, name: str, on: bool) -> None:
        """Count another opinion, or leave it out."""
        (self.unticked.discard if on else self.unticked.add)(name)
        self._count_opinions()
        if self.order.currentData():
            self._fill_members()
        else:
            self._show_step()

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
                self.note.toPlainText().strip() if note is None else note,
                self.author(),
                self.source_lines(res),
                steps=self.walk.record() if self.walk is not None else None,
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
        elif not self.came_from:  # else its page leads back to where the person was
            self._next(row)
        self._say(f"Saved: {FINDING.verdicts[verdict].past.lower()}, {out['symbol']}.")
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
        mine = {*self.uids, self.guest}
        return next((k for k in keys if k in mine and k in res.records), None)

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
        for verdict, v in FINDING.verdicts.items():
            act = menu.addAction(v.alone)
            act.triggered.connect(lambda _=False, v=verdict: self.choose(uid) and self._judge(v))

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().changeEvent(event)
        kinds = (QtCore.QEvent.Type.PaletteChange, QtCore.QEvent.Type.FontChange)
        if event.type() in kinds and hasattr(self, "pages"):
            QtCore.QTimer.singleShot(0, self, self._show_step)

    def _judge(self, verdict: str) -> None:
        """A verdict's button, or the same in a node's menu."""
        if verdict == "corrected":
            self.ask_correct()
        else:
            self.review(verdict)

    def ask_correct(self) -> None:
        uid, res = self.current_uid(), self.results
        if uid is None or res is None:
            return
        dialog = CorrectDialog(
            res.records[uid].symbol, res.fields(uid), self, res.records[uid].answer
        )
        dialog.note.setText(self.note.toPlainText())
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
