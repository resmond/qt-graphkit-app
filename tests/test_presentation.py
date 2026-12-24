"""Rule sets in the window (D65): the View card's "Show:" choice switches the sets, a row of a
box opens in place, Fail fast proposes code in a pane, near misses go to the exception hook."""

from pathlib import Path

import pytest
from qt_graphkit._qt import QtCore, QtWidgets

from qt_graphkit_app import presentation
from qt_graphkit_app.main import MainWindow

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "composite-rules"
SOURCE = (Path(__file__).parent / "materials_add_source.txt").read_text(encoding="utf-8")


@pytest.fixture
def window(qtbot, monkeypatch):
    read = []
    monkeypatch.setattr(presentation, "_read", lambda f: read.append(f) or SOURCE)
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1500, 950)
    w.run_script(EXAMPLE / "materials_add.py")
    w.read = read
    return w


def choose(window, title):
    choice = window.rule_sets.choice
    i = choice.findText(title)
    assert i >= 0, title
    choice.setCurrentIndex(i)
    choice.activated.emit(i)


def test_the_choice_offers_one_entry_per_rule_set(window):
    choice = window.rule_sets.choice
    assert window.mwidgets.parts["view-card/show"] is choice  # a part of the View card
    assert [choice.itemText(i) for i in range(choice.count())] == [
        "As written",
        "Check, then do",
        "Main path",
        "Fail fast",
    ]
    hint = choice.itemData(2, QtCore.Qt.ItemDataRole.ToolTipRole)
    assert hint.startswith("the way through when all is well")
    assert choice.currentText() == "Check, then do"  # the script chose it


def test_switching_the_sets(window):
    counts = {}
    for title in ("As written", "Main path", "Fail fast", "Check, then do"):
        choose(window, title)
        counts[title] = len(window.gk.graph)
        assert window.rule_sets.dock.isHidden() == (title != "Fail fast")
    assert counts == {"As written": 27, "Main path": 23, "Fail fast": 17, "Check, then do": 17}
    assert len(window.gk.facts) == 27


def test_fail_fast_proposes_the_code_and_marks_the_moved_row(window):
    choose(window, "Fail fast")
    assert window.read == ["~/src/graphkit-core/src/graphkit_core/work_items/materials.py"]
    box = window.graph_widget.sync.scene_node("checks-cheapest-first:body-0").view
    assert [r.moved for r in box.graphkit_rows] == [None, None, "up", None]
    page = window.rule_sets.page.toPlainText()
    assert "'no work item?' (2 lines) moved before label = check_label(label)" in page
    assert "Nothing is changed" in page


def still(qtbot, viewer, box) -> None:
    """Wait until the view and the box have stood still for 600 ms: fits and glides are
    animated, and a glide may start a few hundred ms after it is asked for."""
    last, same = None, 0
    for _ in range(100):
        qtbot.wait(100)
        now = (viewer.transform().m11(), viewer.mapFromScene(box.scenePos()))
        same = same + 1 if now == last else 0
        if same >= 6:
            return
        last = now


def test_a_click_on_a_row_opens_it_in_place(window, qtbot):
    window.show()
    qtbot.waitExposed(window)
    box = window.graph_widget.sync.scene_node("checks-first:body-0").view
    viewer = window.graph_widget.sync.node_graph.viewer()
    still(qtbot, viewer, box)
    window.gk.frame("checks-first:body-0")
    still(qtbot, viewer, box)
    h0 = box.height
    band = box._repeat().bands[1]

    def click() -> None:
        at = viewer.mapFromScene(box.mapToScene(QtCore.QPointF(60, band.y + band.height / 2)))
        qtbot.mouseClick(viewer.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=at)

    click()
    assert box.open_rows == {1} and box.height > h0
    still(qtbot, viewer, box)
    click()
    assert box.open_rows == frozenset() and box.height == h0


def test_near_misses_through_the_tools(window):
    names = {t.name for t in window.toolbox.specs}
    assert {"near_misses", "review_near_miss"} <= names
    # the as-written check phase widened (2026-12-17): nothing is left out of the four sets
    for title in ("Check, then do", "Main path", "Fail fast"):
        choose(window, title)
    assert window.rule_sets.hook.entries() == []
    assert presentation.hook_path().parent.is_dir() or not presentation.hook_path().exists()


def test_switching_sets_refits_the_view_and_follow_changes_turns_it_off(window, qtbot):
    window.show()
    qtbot.waitExposed(window)
    sync = window.graph_widget.sync
    sync.animate_ms = 0  # no glides: each step lands at once
    viewer = sync.node_graph.viewer()

    def fitted() -> bool:
        scale, _ = sync._fit_target(sync._shown_rect())
        return viewer.transform().m11() == pytest.approx(scale, rel=1e-3)

    window.gk.fit_all()
    for title in ("As written", "Main path", "Check, then do"):
        choose(window, title)
        assert fitted(), title  # the view followed the change
    item = window.mwidgets.bodies["view-card"].shown["view-card/follow"]
    assert window.follow_action.isChecked()
    item.findChild(QtWidgets.QCheckBox).click()  # the View card's "Follow changes", off
    assert not window.follow_action.isChecked() and not window.gk.follow_changes()
    kept = viewer.transform().m11()
    choose(window, "As written")
    assert viewer.transform().m11() == kept and not fitted()


# ---- the Revelation-renderer (D66) ----------------------------------------------------------
def test_fail_fast_shows_the_revelation_renderer(window, qtbot):
    choose(window, "Fail fast")
    pane = window.rule_sets.pane
    assert not window.rule_sets.dock.isHidden() and window.rule_sets.dock.widget() is pane
    state = pane.state
    assert pane.tree.name == "Materials.add" and state.tense == "proposal"
    check = pane.tree.lines("body-7")[0]
    assert state.trail.span == "body-7" and state.trail.origin.key == check
    assert pane.tabs.tabText(1) == "Record" and "moved before" in pane.record.toPlainText()
    pane.tenses["history"].click()  # the History / Proposal switch
    qtbot.waitUntil(lambda: not pane.view.gliding, timeout=3000)
    assert pane.state.tense == "history" and pane.view.rows() == list(pane.state.order)
    assert pane.state.trail.destination.key == check


def test_selecting_a_block_emphasises_its_code_and_back(window, qtbot):
    choose(window, "Fail fast")
    pane = window.rule_sets.pane
    window.gk.select("body-8")  # "private?", shown as itself
    first, last = pane.tree.lines("body-8")
    assert set(pane.state.emphasis) == set(range(first, last + 1))
    window.gk.select("checks-cheapest-first:body-0")  # the box: the code of all it holds
    assert set(pane.tree.resolve("span:body-7")[0][:1]) <= set(pane.state.emphasis)
    # a click on a line selects its block, or the box that holds it
    pane._line_clicked(pane.tree.lines("body-8")[0])
    assert window.gk.selected == ["body-8"]
    pane._line_clicked(pane.tree.lines("body-3")[0])
    assert window.gk.selected == ["checks-cheapest-first:body-0"]
    assert pane.emphasised == ["span:body-3"]  # the block clicked, not the whole box


def test_a_repeat_row_emphasises_its_spans(window):
    choose(window, "Fail fast")
    pane = window.rule_sets.pane
    window.gk.widget.sync.row_listeners[0]("checks-cheapest-first:body-0", 2)
    assert pane.emphasised == ["span:body-7"]
    assert pane.tree.lines("body-7")[0] in pane.state.emphasis


def test_the_reveal_tool(window, qtbot):
    tool = next(t for t in window.toolbox.specs if t.name == "reveal")
    assert "error" in tool.handler(tense="history")  # no code shown yet
    choose(window, "Fail fast")
    got = tool.handler(addresses=["span:body-0", "span:nowhere"], tense="history", trail=False)
    assert got["tense"] == "history" and got["trail"] is None
    assert got["unknown"] == ["span:nowhere"] and got["emphasised_lines"]
    assert window.rule_sets.pane.tenses["history"].isChecked()
    got = tool.handler(trail=True)
    assert got["trail"]["span"] == "body-7" and got["tense"] == "history"


def test_the_signature_is_drawn_aligned_by_preference(window):
    choose(window, "Fail fast")
    pane = window.rule_sets.pane
    n = next(k for k, c in pane.state.lines.items() if c.text.strip().startswith("origin:"))
    drawn = pane.view.items[n].line.text  # what the view paints
    assert drawn != pane.tree.text(n) and pane.state.lines[n].source == pane.tree.text(n)
    fmt = next(k for k, c in pane.state.lines.items() if c.text.strip().startswith("fmt:"))
    assert drawn.index("dict") == pane.view.items[fmt].line.text.index("str")  # one column
    assert drawn.index(" = ") == pane.view.items[fmt].line.text.index(" = ")
    assert pane.align_box.isChecked()
    pane.align_box.setChecked(False)  # the preference off: the code as it is written
    assert pane.view.items[n].line.text == pane.tree.text(n)
