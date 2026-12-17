"""Rule sets in the window (D65): the View card's "Show:" choice switches the sets, a row of a
box opens in place, Fail fast proposes code in a pane, near misses go to the exception hook."""

from pathlib import Path

import pytest
from qt_graphkit._qt import QtCore

from qt_graphkit_app import presentation
from qt_graphkit_app.main import MainWindow

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "composite-rules"
SOURCE = """class Materials:
    def add(self, item_id, title, text, fmt, type, label):
        title = title.strip()
        if not title:
            raise MaterialError("a material needs a title")
        if type not in TYPES:
            raise MaterialError(f"type is one of {', '.join(TYPES)}, not {type!r}")
        label = check_label(label)
        data = check_text(text, title).encode("utf-8")
        if not (self.root / item_id).is_dir():
            raise MaterialError(f"no work item {item_id!r}")
        return data
"""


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
    item = window.mwidgets.bodies["view-card"].shown["follow"]
    assert window.follow_action.isChecked()
    item.click()  # the View card's "Follow changes", off
    assert not window.follow_action.isChecked() and not window.gk.follow_changes()
    kept = viewer.transform().m11()
    choose(window, "As written")
    assert viewer.transform().m11() == kept and not fitted()
