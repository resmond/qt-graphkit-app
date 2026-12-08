"""``VariantsPane``: a work item's variant matrices in the Work items window (its Variants tab).

Thin: everything it does is one of graphkit-core's variant tools (``variant_tools``), called as
the person (they clicked, so the click is the approval). The matrices list shows each matrix
with its number of runs; selecting one shows its dry run. Run... starts it after a question with
the estimate; Prepare for later makes a run and gives the command (for a night queue); the
runs list follows the matrix's runs and refreshes while one is running. Selecting a run shows
its comparison, and Keep comparison... keeps it as a material of the work item.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from graphkit_core.tools import DirectTools
from graphkit_core.variants.tools import variant_tools
from graphkit_core.work_items.materials import Materials
from graphkit_core.work_items.store import WorkItemStore
from qt_graphkit._qt import Qt, QtCore, QtWidgets, Signal

POLL_MS = 2000  # how often the runs are read while one is running


class VariantError(RuntimeError):
    """A variant tool that answered with an error."""


class KeepDialog(QtWidgets.QDialog):
    """What a kept comparison says it is: a summary (needed) and why it is kept."""

    def __init__(self, run: str, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Keep the comparison of {run}")
        self.resize(560, 160)
        self.summary = QtWidgets.QLineEdit()
        self.summary.setPlaceholderText("what it shows, in one line")
        self.why = QtWidgets.QLineEdit()
        form = QtWidgets.QFormLayout(self)
        form.addRow("Summary:", self.summary)
        form.addRow("Why keep it:", self.why)
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)


class VariantsPane(QtWidgets.QWidget):
    changed = Signal()  # a comparison was kept as a material

    def __init__(
        self,
        store: Callable[[], WorkItemStore],
        author: Callable[[], str] = lambda: "",
        runs_dir: Callable[[], Path | None] = lambda: None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.tools = DirectTools(
            variant_tools(
                store,
                lambda: Materials(store().root),
                author,
                lambda: "qt-graphkit-app (Variants tab)",
                runs_dir,
            )
        )
        self.item_id: str | None = None
        self.ask = True  # tests turn the questions off

        self.matrices = QtWidgets.QListWidget()
        self.runs = QtWidgets.QListWidget()
        self.view = QtWidgets.QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setLineWrapMode(QtWidgets.QPlainTextEdit.LineWrapMode.NoWrap)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)

        self.run_button = QtWidgets.QPushButton("Run...")
        self.later_button = QtWidgets.QPushButton("Prepare for later")
        self.stop_button = QtWidgets.QPushButton("Stop")
        self.keep_button = QtWidgets.QPushButton("Keep comparison...")
        self.refresh_button = QtWidgets.QPushButton("Refresh")

        lists = QtWidgets.QSplitter(Qt.Orientation.Horizontal)
        for title, w in (("Matrices", self.matrices), ("Runs", self.runs)):
            box = QtWidgets.QWidget()
            col = QtWidgets.QVBoxLayout(box)
            col.setContentsMargins(0, 0, 0, 0)
            col.addWidget(QtWidgets.QLabel(title))
            col.addWidget(w)
            lists.addWidget(box)
        split = QtWidgets.QSplitter(Qt.Orientation.Vertical)
        split.addWidget(lists)
        split.addWidget(self.view)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 4)  # the dry run or the comparison gets the room
        split.setSizes([120, 480])
        buttons = QtWidgets.QGridLayout()
        for i, b in enumerate(
            (
                self.run_button,
                self.later_button,
                self.refresh_button,
                self.stop_button,
                self.keep_button,
            )
        ):
            buttons.addWidget(b, i // 3, i % 3)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(split, 1)
        layout.addWidget(self.status)
        layout.addLayout(buttons)

        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(POLL_MS)
        self.timer.timeout.connect(self._poll)

        self.matrices.currentRowChanged.connect(lambda _: self._matrix_chosen())
        self.runs.currentRowChanged.connect(lambda _: self._run_chosen())
        self.run_button.clicked.connect(self.ask_run)
        self.later_button.clicked.connect(self.prepare_later)
        self.stop_button.clicked.connect(self.stop_run)
        self.keep_button.clicked.connect(self.ask_keep)
        self.refresh_button.clicked.connect(lambda: self.refresh())
        self._enable()

    # ---- the tools -----------------------------------------------------------------------
    def call(self, tool: str, /, **args: Any) -> Any:
        """A variant tool's answer (JSON), or VariantError with what it said."""
        out = self.tools.call(tool, args)
        if out.is_error:
            raise VariantError(out.content)
        try:
            return json.loads(out.content)
        except ValueError:
            return out.content

    # ---- what is shown -------------------------------------------------------------------
    def set_item(self, item_id: str | None) -> None:
        self.item_id = item_id
        self.refresh()

    def count(self) -> int:
        return self.matrices.count()

    def refresh(self, matrix: str | None = None, run: str | None = None) -> None:
        keep = matrix or self.current_matrix()
        self.matrices.blockSignals(True)
        self.matrices.clear()
        if self.item_id:
            try:
                found = self.call("list_variant_matrices", id=self.item_id)["matrices"]
            except VariantError as exc:
                found = []
                self.status.setText(str(exc))
            for m in found:
                text = m["name"] + (
                    f"  ({m['runs']} runs)" if "runs" in m else "  (cannot be read)"
                )
                item = QtWidgets.QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, m["name"])
                item.setToolTip(m.get("title") or m.get("problem") or m["file"])
                self.matrices.addItem(item)
        rows = [self.matrices.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())]
        self.matrices.setCurrentRow(rows.index(keep) if keep in rows else (0 if rows else -1))
        self.matrices.blockSignals(False)
        self._matrix_chosen(run)

    def current_matrix(self) -> str | None:
        item = self.matrices.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def current_run(self) -> dict[str, Any] | None:
        item = self.runs.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _matrix_chosen(self, run: str | None = None) -> None:
        name = self.current_matrix()
        self._fill_runs(run)
        if self.current_run() is None:
            self._show_plan(name)

    def _show_plan(self, name: str | None) -> None:
        if not (self.item_id and name):
            self.view.setPlainText("")
            self.status.setText("" if self.item_id else "No work item selected.")
            if self.item_id and not self.count():
                self.status.setText(
                    "No variant matrix in this work item: one is saved with "
                    "save_variant_matrix (from the chat or Claude Code)."
                )
            return
        try:
            plan = self.call("plan_variants", id=self.item_id, name=name)
        except VariantError as exc:
            self.view.setPlainText(str(exc))
            self.status.setText(f"{name} cannot be planned.")
            return
        self.view.setPlainText(json.dumps(plan, indent=2, ensure_ascii=False))
        self.status.setText(f"{name}: the dry run. {_estimate(plan)}")

    def _fill_runs(self, keep: str | None = None) -> None:
        keep = keep or (self.current_run() or {}).get("run")
        self.runs.blockSignals(True)
        self.runs.clear()
        name = self.current_matrix()
        found: list[dict[str, Any]] = []
        if self.item_id and name:
            try:
                found = self.call("variant_runs", id=self.item_id, name=name)["runs"]
            except VariantError as exc:
                self.status.setText(str(exc))
        for r in found:
            item = QtWidgets.QListWidgetItem(f"{r['run']}  {r['state']}  {r['done']}")
            item.setData(Qt.ItemDataRole.UserRole, r)
            if r.get("notes"):
                item.setToolTip("\n".join(r["notes"]))
            self.runs.addItem(item)
        ids = [r["run"] for r in found]
        self.runs.setCurrentRow(ids.index(keep) if keep in ids else -1)
        self.runs.blockSignals(False)
        running = any(r["state"] == "running" for r in found)
        if running and not self.timer.isActive():
            self.timer.start()
        elif not running:
            self.timer.stop()
        self._enable()

    def _run_chosen(self) -> None:
        r = self.current_run()
        if r is None:
            self._show_plan(self.current_matrix())
        else:
            self._show_comparison(r)
        self._enable()

    def _show_comparison(self, r: dict[str, Any]) -> None:
        try:
            c = self.call("compare_variants", id=self.item_id, run=r["run"])
        except VariantError as exc:
            self.view.setPlainText(str(exc))
            return
        self.view.setPlainText(c["markdown"])
        failed = f", {c['failures']} cells with failures" if c["failures"] else ""
        self.status.setText(f"{r['run']}: {c['state']}, {c['done']} runs{failed}.")

    def _poll(self) -> None:
        """While a run is running: its progress, and the comparison as it grows."""
        self._fill_runs()
        r = self.current_run()
        if r is not None:
            self._show_comparison(r)

    def _enable(self) -> None:
        has_matrix = bool(self.item_id and self.current_matrix())
        r = self.current_run()
        self.run_button.setEnabled(has_matrix)
        self.later_button.setEnabled(has_matrix)
        self.stop_button.setEnabled(r is not None and r["state"] == "running")
        self.keep_button.setEnabled(r is not None and r["state"] != "running")

    # ---- actions -------------------------------------------------------------------------
    def ask_run(self) -> None:
        name = self.current_matrix()
        if not (self.item_id and name):
            return
        try:
            plan = self.call("plan_variants", id=self.item_id, name=name)
        except VariantError as exc:
            self._warn(str(exc))
            return
        notes = "".join(f"\n- {n}" for n in plan.get("notes", []))
        question = (
            f"Run {name}: {plan['runs']} runs of {len(plan['variants'])} variants.\n"
            f"{_estimate(plan)}{notes}\n\nLong matrices are better prepared for later "
            "(a night queue). Run it now?"
        )
        if self.ask and (
            QtWidgets.QMessageBox.question(self, "Run variants", question)
            != QtWidgets.QMessageBox.StandardButton.Yes
        ):
            return
        self.run_now(name)

    def run_now(self, name: str) -> dict[str, Any] | None:
        try:
            out = self.call("run_variants", id=self.item_id, name=name, when="now")
        except VariantError as exc:
            self._warn(str(exc))
            return None
        self._fill_runs(out["run"])
        self._run_chosen()
        return out

    def prepare_later(self) -> dict[str, Any] | None:
        name = self.current_matrix()
        if not (self.item_id and name):
            return None
        try:
            out = self.call("run_variants", id=self.item_id, name=name, when="later")
        except VariantError as exc:
            self._warn(str(exc))
            return None
        line = " ".join(out["command"])
        QtWidgets.QApplication.clipboard().setText(line)
        self._fill_runs(out["run"])
        self.view.setPlainText(f"{out['note']}\n\n{line}\n")
        self.status.setText(f"{out['run']} prepared; its command is on the clipboard.")
        return out

    def stop_run(self) -> None:
        r = self.current_run()
        if r is None or not self.item_id:
            return
        try:
            self.call("stop_variant_run", id=self.item_id, run=r["run"])
        except VariantError as exc:
            self._warn(str(exc))
        self._fill_runs(r["run"])

    def ask_keep(self) -> None:
        r = self.current_run()
        if r is None:
            return
        dialog = KeepDialog(r["run"], self)
        if dialog.exec() and dialog.summary.text().strip():
            self.keep(r["run"], dialog.summary.text().strip(), dialog.why.text().strip())

    def keep(self, run: str, summary: str, why: str = "") -> dict[str, Any] | None:
        try:
            out = self.call(
                "keep_variant_comparison", id=self.item_id, run=run, summary=summary, why=why
            )
        except VariantError as exc:
            self._warn(str(exc))
            return None
        self.status.setText(f"Kept as a material: {out['title']} ({out['material']})")
        self.changed.emit()
        return out

    def _warn(self, text: str) -> None:
        self.status.setText(text)
        if self.ask:
            QtWidgets.QMessageBox.warning(self, "Variants", text)


def _estimate(plan: dict[str, Any]) -> str:
    e = plan.get("estimate") or {}
    known, unknown = e.get("seconds_known", 0), e.get("runs_without_estimate", 0)
    worst = e.get("worst_case_seconds", 0)
    if unknown == 0:
        return f"Estimate: about {_duration(known)}."
    if known:
        return f"Estimate: {_duration(known)} for runs done before, {unknown} without one."
    return f"No earlier runs: at most {_duration(worst)} (every run at its timeout)."


def _duration(seconds: float) -> str:
    if seconds < 90:
        return f"{seconds:.0f} s"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min"
    return f"{seconds / 3600:.1f} h"
