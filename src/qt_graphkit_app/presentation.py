"""Rule sets in the window (D65): the View card's "Show:" choice, the exception hook, the code a
rule set proposes.

App glue only: which rule sets fit, running their composite rules, the hook's store and the
proposal's diff are graphkit-core's (``perspective``), and the session's ``show_rule_set`` shows
the outcome (qt-graphkit). Here: a choice offered to the View card as a part, one entry per rule
set that fits what is shown, its intent as the entry's hint; near misses journalled once in the
app's state; a pane beside the graph with the proposed change when the chosen set proposes one:
the Revelation-renderer (D66), the code of the function with the move revealed in either tense,
linked to the graph's selection, and the diff apart as the record. Spans, moves and the state the
view paints are graphkit-core's (``revelation``); the view is qt-graphkit's. Nothing is applied
to any code.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.messages import PROBLEM, REPORT
from graphkit_core.perspective import Outcome
from graphkit_core.perspective.exception_hook import ExceptionHook
from graphkit_core.perspective.propose import Proposal, ProposalError
from graphkit_core.revelation import (
    TENSES,
    CodeChange,
    Reveal,
    SpanError,
    SpanTree,
    addresses_for,
    change_for,
    reveal,
    shown_for,
    spans_of,
)
from qt_graphkit._qt import Qt, QtCore, QtWidgets
from qt_graphkit.widgets import RevelationView

from qt_graphkit_app import state as app_state

NEAR_MISSES = "near-misses.yaml"


def hook_path() -> Path:
    """The exception hook's file, under the app's state."""
    return app_state.state_path().parent / NEAR_MISSES


class RuleSets(QtCore.QObject):
    """The "Show:" choice and the proposal pane of one window."""

    def __init__(self, window: QtWidgets.QMainWindow) -> None:
        super().__init__(window)
        self.window, self.gk = window, window.gk
        self.hook = ExceptionHook(hook_path())
        self.proposal: Proposal | None = None
        self.choice = QtWidgets.QComboBox()
        self.choice.setObjectName("rule-set-choice")
        self.choice.setToolTip("Which rule set shows the graph: each is an intent")
        self.choice.activated.connect(self._chosen)
        self.pane = RevelationPane(self.gk)
        self.page = self.pane.record  # the record: the diff, apart from the reveal
        # a surface of the window's desk (D69), docked on the right, hidden until a change
        window.desk_view.add(
            "revelation",
            "Revelation-renderer: the proposed change",
            self.pane,
            area="right",
            family="code",
            shown=False,
        )
        self.dock = window.desk_view.handle("revelation")
        self.gk.on_rule_set(self._shown)
        self.gk.trail.subscribe(lambda _step: self.refresh())
        self.refresh()

    # ---- the choice ------------------------------------------------------------------------
    def refresh(self) -> None:
        """One entry per rule set that fits what is shown, the chosen one current."""
        sets = self.gk.rule_sets()
        chosen = self.gk.perspective.chosen if self.gk.perspective is not None else None
        self.choice.blockSignals(True)
        self.choice.clear()
        for s in sets:
            self.choice.addItem(s.title, s.name)
            self.choice.setItemData(self.choice.count() - 1, s.intent, Qt.ItemDataRole.ToolTipRole)
        if not sets:
            self.choice.addItem("(no rule sets)", None)
        names = [s.name for s in sets]
        self.choice.setCurrentIndex(names.index(chosen) if chosen in names else 0)
        self.choice.setEnabled(bool(sets))
        self.choice.blockSignals(False)

    def choose(self, name: str | None) -> Outcome:
        """Show the graph with the rule set ``name`` (what the choice does)."""
        return self.gk.show_rule_set(name)

    def _chosen(self, index: int) -> None:
        name = self.choice.itemData(index)
        if name is None:
            return
        try:
            self.choose(name)
        except (RuntimeError, KeyError, ValueError) as exc:
            self.window.say(PROBLEM, f"Rule set: {exc}", "rules")

    # ---- after a set was chosen -----------------------------------------------------------
    def _shown(self, outcome: Outcome) -> None:
        p = self.gk.perspective
        new = self.hook.journal(outcome.near, p.name if p is not None else "")
        said = [f"{len(outcome.applied)} composite rule(s) applied"]
        if outcome.near:
            said.append(f"{len(outcome.near)} near miss(es), {new} new (near_misses lists them)")
        if outcome.stopped:
            said.append(outcome.stopped)
        self.window.say(REPORT, "; ".join(said), "rules")
        self.proposal = None
        change = None
        chosen = p.chosen_set if p is not None else None
        try:
            change = change_for(chosen, outcome, _read)
        except (OSError, ProposalError) as exc:
            self.window.say(PROBLEM, f"No code proposal: {exc}", "rules")
        self.proposal = change.record if change is not None else None
        self._show_proposal(change, chosen)
        self.refresh()

    def revealer(self) -> RevelationPane | None:
        """The Revelation-renderer, while it shows a change (for the ``reveal`` tool)."""
        return self.pane if self.pane.tree is not None and not self.dock.isHidden() else None

    def _show_proposal(self, change: CodeChange | None, chosen) -> None:
        if change is None or not change.record.diff:
            self.pane.clear()
            self.dock.hide()
            return
        title = chosen.title if chosen is not None else "This view"
        try:
            self.pane.show_change(change, chosen.propose["function"], title)
        except (SpanError, SyntaxError) as exc:
            self.window.say(PROBLEM, f"The code is not readable: {exc}", "rules")
        self.dock.show()


class RevelationPane(QtWidgets.QWidget):
    """The Revelation-renderer beside the graph (D66): the function's code, the move revealed
    in either tense (the History / Proposal switch), its trail, the code of what is selected in
    the graph emphasised; the Record tab holds the diff. Clicking a line selects its block."""

    def __init__(self, gk) -> None:
        super().__init__()
        self.gk = gk
        self.tree: SpanTree | None = None
        self.change: CodeChange | None = None
        self.tense, self.trail = "proposal", True
        self.emphasised: list[str] = []
        self.state: Reveal | None = None
        self._from_code = False  # a selection made by a click on a line
        self.said = QtWidgets.QLabel()
        self.said.setWordWrap(True)
        self.tenses = {}
        bar = QtWidgets.QHBoxLayout()
        group = QtWidgets.QButtonGroup(self)
        for tense, text, tip in (
            ("proposal", "Proposal", "The code as it is; the trail goes to where it would move"),
            ("history", "History", "The code as it would be; the trail comes from where it was"),
        ):
            b = QtWidgets.QToolButton()
            b.setText(text)
            b.setToolTip(tip)
            b.setCheckable(True)
            b.setObjectName(f"tense-{tense}")
            b.clicked.connect(lambda _on=False, t=tense: self.reveal(tense=t))
            group.addButton(b)
            bar.addWidget(b)
            self.tenses[tense] = b
        self.tenses["proposal"].setChecked(True)
        self.trail_box = QtWidgets.QCheckBox("Trail")
        self.trail_box.setChecked(True)
        self.trail_box.toggled.connect(lambda on: self.reveal(trail=on))
        bar.addWidget(self.trail_box)
        self.align = True  # a preference: the signature's parameters drawn aligned
        self.align_box = QtWidgets.QCheckBox("Align parameters")
        self.align_box.setToolTip(
            "Draw the parameters' annotations and defaults in columns (the code is unchanged)"
        )
        self.align_box.setChecked(True)
        self.align_box.toggled.connect(self._set_align)
        bar.addWidget(self.align_box)
        bar.addStretch(1)
        self.view = RevelationView()
        self.view.line_clicked.connect(self._line_clicked)
        reveal_page = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(reveal_page)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.addWidget(self.said)
        lay.addLayout(bar)
        lay.addWidget(self.view, 1)
        self.record = QtWidgets.QTextBrowser()
        self.record.setLineWrapMode(QtWidgets.QTextEdit.LineWrapMode.NoWrap)
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.addTab(reveal_page, "Code")
        self.tabs.addTab(self.record, "Record")
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.tabs)
        gk.on_selection(self._selected)
        gk.on_row(self._row)

    # ---- what it shows ----------------------------------------------------------------------
    def clear(self) -> None:
        self.tree = self.change = self.state = None

    def show_change(self, change: CodeChange, function: str, title: str) -> None:
        self.change = change
        self.tree = spans_of(change.source, function, change.record.file)
        self.said.setText(
            f"<b>{title}</b> shows the blocks in another order than the code has them. "
            f"To match it: {change.record.said}. Nothing is changed: this is a proposal."
        )
        self.record.setMarkdown(
            f"**{title}** shows the blocks in another order than the code has them.\n\n"
            f"To match it: {change.record.said}.\n\n"
            "Nothing is changed: this is a proposal to read, test, and take or leave.\n\n"
            f"```diff\n{change.record.diff}```\n"
        )
        self.emphasised = addresses_for(self.gk.graph, self.gk.selected)
        self._draw(animate=False)
        if self.change.moves:
            self.view.show_line(self.change.moves[0].lines[0])

    def reveal(
        self,
        addresses: list[str] | None = None,
        tense: str | None = None,
        trail: bool | None = None,
    ) -> dict:
        """Emphasise ``addresses``, set the tense, show or hide the trail (None: as it is);
        what is shown now (the ``reveal`` tool's answer)."""
        if tense is not None:
            if tense not in TENSES:
                raise ValueError(f"a tense is one of {', '.join(TENSES)}, not {tense!r}")
            self.tense = tense
            self.tenses[tense].setChecked(True)
        if trail is not None:
            self.trail = trail
            self.trail_box.blockSignals(True)
            self.trail_box.setChecked(trail)
            self.trail_box.blockSignals(False)
        if addresses is not None:
            self.emphasised = list(addresses)
        self._draw(animate=True)
        return self.shown()

    def shown(self) -> dict:
        s = self.state
        if s is None or self.tree is None:
            return {"shown": False}
        lines = sorted(s.emphasis)
        trail = None
        if s.trail is not None:
            trail = {
                "span": s.trail.span,
                "from_line": s.numbers[s.trail.origin.key],
                "to_line": s.numbers[s.trail.destination.key],
            }
        return {
            "shown": True,
            "function": self.tree.name,
            "file": self.tree.file,
            "tense": s.tense,
            "emphasised": self.emphasised,
            "emphasised_lines": [s.numbers[k] for k in lines if k in s.numbers],
            "unknown": list(s.unknown),
            "trail": trail,
            "record": self.change.record.said if self.change is not None else "",
        }

    def _draw(self, animate: bool) -> None:
        if self.tree is None:
            return
        self.state = reveal(
            self.tree,
            self.change,
            self.tense,
            emphasise=self.emphasised,
            trail=self.trail,
            align=self.align,
        )
        self.view.set_reveal(self.state, animate=animate)

    def _set_align(self, on: bool) -> None:
        self.align = on
        self._draw(animate=False)

    # ---- linked with the graph --------------------------------------------------------------
    def _selected(self, ids: list[str]) -> None:
        if self._from_code or self.tree is None:
            return
        self.reveal(addresses=addresses_for(self.gk.graph, ids))
        lines = sorted(self.state.emphasis) if self.state is not None else []
        if lines:
            self.view.show_line(lines[0])

    def _row(self, _node_id: str, _row: int, nodes: list[str]) -> None:
        if self.tree is not None and nodes:
            self.reveal(addresses=[f"span:{n}" for n in nodes])

    def _line_clicked(self, key: int) -> None:
        block = self.tree.block_at(key) if self.tree is not None else None
        if block is None:
            return
        node = shown_for(self.gk.graph, block)
        self._from_code = True
        try:
            if node is not None:
                self.gk.select(node)
        finally:
            self._from_code = False
        self.reveal(addresses=[f"span:{block}"])


def _read(file: str) -> str:
    return Path(file).expanduser().read_text(encoding="utf-8")
