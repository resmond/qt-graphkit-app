"""Rule sets in the window (D65): the View card's "Show:" choice, the exception hook, the code a
rule set proposes.

App glue only: which rule sets fit, running their composite rules, the hook's store and the
proposal's diff are graphkit-core's (``perspective``), and the session's ``show_rule_set`` shows
the outcome (qt-graphkit). Here: a choice offered to the View card as a part, one entry per rule
set that fits what is shown, its intent as the entry's hint; near misses journalled once in the
app's state; a pane beside the graph with the proposed change when the chosen set proposes one.
Nothing is applied to any code.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.perspective import Outcome
from graphkit_core.perspective.exception_hook import ExceptionHook
from graphkit_core.perspective.propose import Proposal, ProposalError, proposal_for
from qt_graphkit._qt import Qt, QtCore, QtWidgets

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
        self.page = QtWidgets.QTextBrowser()
        self.page.setLineWrapMode(QtWidgets.QTextEdit.LineWrapMode.NoWrap)
        self.dock = QtWidgets.QDockWidget("Proposed change to the code", window)
        self.dock.setObjectName("proposal-dock")
        self.dock.setWidget(self.page)
        window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)
        self.dock.hide()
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
            self.window.statusBar().showMessage(f"Rule set: {exc}", 10000)

    # ---- after a set was chosen -----------------------------------------------------------
    def _shown(self, outcome: Outcome) -> None:
        p = self.gk.perspective
        new = self.hook.journal(outcome.near, p.name if p is not None else "")
        said = [f"{len(outcome.applied)} composite rule(s) applied"]
        if outcome.near:
            said.append(f"{len(outcome.near)} near miss(es), {new} new (near_misses lists them)")
        if outcome.stopped:
            said.append(outcome.stopped)
        self.window.statusBar().showMessage("; ".join(said), 10000)
        self.proposal = None
        try:
            chosen = p.chosen_set if p is not None else None
            self.proposal = proposal_for(chosen, outcome, _read)
        except (OSError, ProposalError) as exc:
            self.window.statusBar().showMessage(f"No code proposal: {exc}", 10000)
        self._show_proposal()
        self.refresh()

    def _show_proposal(self) -> None:
        if self.proposal is None or not self.proposal.diff:
            self.dock.hide()
            return
        chosen = self.gk.perspective.chosen_set
        title = chosen.title if chosen is not None else "This view"
        self.page.setMarkdown(
            f"**{title}** shows the blocks in another order than the code has them.\n\n"
            f"To match it: {self.proposal.said}.\n\n"
            "Nothing is changed: this is a proposal to read, test, and take or leave.\n\n"
            f"```diff\n{self.proposal.diff}```\n"
        )
        self.dock.show()


def _read(file: str) -> str:
    return Path(file).expanduser().read_text(encoding="utf-8")
