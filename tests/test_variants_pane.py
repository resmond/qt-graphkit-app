"""The Variants tab: a work item's matrices, their dry run, a run started from the window, its
progress and comparison, and the comparison kept as a material."""

import subprocess
import sys

import pytest
from graphkit_core.work_items import WorkItemStore

SCRIPT = """\
import os, sys, json
x = float(open(os.environ["INPUT"]).read())
if x < 0:
    raise SystemExit("negative input")
print("MEASURE " + json.dumps({"value": x * float(os.environ["FACTOR"])}))
"""


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.work_items.widget import WorkItemsWidget

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))  # where runs are kept
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README").write_text("x\n")
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one")
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    for name, value in (("one.txt", "1"), ("neg.txt", "-1")):
        (inputs / name).write_text(value)
    store = WorkItemStore(tmp_path / ".work-items")
    w = WorkItemsWidget(store, author=lambda: "Ada")
    qtbot.addWidget(w)
    w.variants_pane.ask = False
    item = w.new_item("Calc", "Compare factors")
    toml = f"""\
title = "factors"
repository = "{repo}"
repeats = 2
command = ["{sys.executable}", "{{matrix_dir}}/calc/run.py"]

[env]
INPUT = "{{input}}"
FACTOR = "{{factor}}"

[[variants]]
name = "base"

[inputs]
files = ["{inputs}/*.txt"]

[[axes]]
name = "factor"
values = ["2", "3"]

[[measures]]
name = "value"
"""
    w.variants_pane.call(
        "save_variant_matrix",
        id=item.item_id,
        name="calc",
        toml=toml,
        files=[{"path": "run.py", "text": SCRIPT}],
    )
    w.refresh_button.click()  # written by another process (the chat, Claude Code)
    return w


def test_the_variants_tab(window, qtbot):
    pane = window.variants_pane
    assert window.tabs.tabText(2) == "Variants (1)" and pane.current_matrix() == "calc"
    assert '"runs": 8' in pane.view.toPlainText()  # the dry run: 1 variant x 2 inputs x 2 x 2
    assert "No earlier runs" in pane.status.text()
    assert pane.run_button.isEnabled() and not pane.keep_button.isEnabled()

    out = pane.run_now("calc")
    assert out["started"] and pane.current_run()["run"] == out["run"]

    def finished():
        pane._poll()
        return pane.current_run()["state"] == "finished"

    qtbot.waitUntil(finished, timeout=20_000)
    text = pane.view.toPlainText()
    assert "| `one.txt [factor=3]` | 3 |" in text and "negative input" in text
    assert pane.keep_button.isEnabled() and not pane.stop_button.isEnabled()
    assert not pane.timer.isActive()

    kept = pane.keep(out["run"], "factor 3 triples one")
    assert kept["title"].startswith("variants: factors")
    assert window.tabs.tabText(1) == "Materials (1)"  # the materials list was read again

    pane.runs.setCurrentRow(-1)  # no run chosen: the dry run again, now with an estimate
    assert "Estimate: about" in pane.status.text()


def test_prepare_for_later(window):
    pane = window.variants_pane
    out = pane.prepare_later()
    assert not out["started"] and "graphkit_core.variants.runner" in pane.view.toPlainText()
    assert pane.runs.count() == 1 and pane.current_run()["state"] != "running"
    from qt_graphkit._qt import QtWidgets

    assert QtWidgets.QApplication.clipboard().text().endswith(out["run"])


def test_no_matrix_says_how_to_make_one(qtbot, tmp_path):
    from qt_graphkit_app.work_items.widget import WorkItemsWidget

    w = WorkItemsWidget(WorkItemStore(tmp_path / ".work-items"))
    qtbot.addWidget(w)
    w.new_item("Empty", "nothing")
    assert (
        w.tabs.tabText(2) == "Variants" and "save_variant_matrix" in w.variants_pane.status.text()
    )
    assert not w.variants_pane.run_button.isEnabled()
