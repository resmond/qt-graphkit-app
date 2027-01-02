"""The outline panel in the window: opened on a draft, asked through the door, its parts as targets
of a guide, and a quick note that names a row."""

import ast
from pathlib import Path

import pytest
from graphkit_core.cascade import rows as R
from graphkit_core.components import words as W
from graphkit_core.outline.draft import AGREED, Axis, OutlineError
from graphkit_core.outline.file import DraftFile
from qt_graphkit._qt import QtCore, QtWidgets

import qt_graphkit_app.main as app_main
import qt_graphkit_app.outline_host as outline_host
from qt_graphkit_app.main import MainWindow
from qt_graphkit_app.rehearsal.play_pen import Silence, make_example, play_pen
from qt_graphkit_app.rehearsal.stage import set_stage


@pytest.fixture
def draft(tmp_path):
    a = Axis("plan", "What are we doing?")
    a.add("Purposes", definition="More than one.", standing=AGREED)  # a
    a.add("Building", under="a")  # b
    a.add("Sorting", under="a")  # c
    a.add("Refining")  # d
    d = DraftFile(tmp_path / "plan.draft.yaml")
    d.write(a)
    return d


@pytest.fixture
def w(qtbot, draft):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(2200, 1300)
    w.show()
    w.outline.open(draft.path)
    w.outline.panel.rows.settle()
    return w


def press(w, name):
    w.guide_display.press(name)


def target(w, name):
    return w.guide_display.target(name)


def test_a_draft_is_opened_in_a_panel_of_the_desk(w):
    s = w.desk.surface("outline")
    assert s.shown and w.outline.dock.windowTitle() == "Outline: plan"
    assert [r.label for r in w.outline.panel.rows.state.rows][0] == "Purposes"


def test_what_is_no_draft_is_refused_and_changes_nothing(w, tmp_path):
    (tmp_path / "x.yaml").write_text("a: 1")
    (tmp_path / "bad.draft.yaml").write_text("[")
    for name in ("x.yaml", "bad.draft.yaml", "none.draft.yaml"):
        with pytest.raises(OutlineError):
            w.outline.open(tmp_path / name)
    assert w.outline.dock.windowTitle() == "Outline: plan"


def test_it_is_asked_through_the_door_as_other_panels_are(w):
    assert w.show_panel("outline", False)  # the person closes it
    assert not w.show_panel("outline", by=W.AGENT)  # so an agent does not open it
    assert not w.desk.surface("outline").shown
    assert w.show_panel("outline") and w.desk.surface("outline").shown


def test_its_parts_are_targets_and_only_what_changes_the_view_may_be_pressed(w):
    for name, safe in (
        ("outline:Building", True),  # its definition opens: none here, but a click is answered
        ("outline:Purposes/fold", True),
        ("outline:Purposes/standing", False),  # it writes to the draft
        ("outline.definitions", True),
        ("outline.anchors", True),
    ):
        t = target(w, name)
        assert t is not None, name
        if name != "outline:Building":
            assert t.safe == safe, name
    assert target(w, "outline:Purposes/anchor") is None and target(w, "outline:Nothing") is None
    assert "Purposes" in target(w, "outline:a/fold").title  # by its key as well


def test_a_target_lies_where_its_piece_is_drawn(w):
    d, rows = w.guide_display, w.outline.panel.rows
    at = d.where("outline:Purposes/fold")
    spot = rows.spot("a", R.FOLD)
    assert at.size() == spot.size()
    assert at.topLeft() == rows.viewport().mapTo(w, spot.topLeft())


def test_a_script_goes_through_design_anchors_by_name(w):
    panel = w.outline.panel
    press(w, "outline.anchors")
    assert target(w, "outline.anchors").checked and target(w, "outline.root-anchor").visible
    press(w, "outline:Purposes/anchor")
    card = panel.card
    frame = w.desk_view.panel("outline")
    at = QtCore.QRect(frame.mapTo(w, QtCore.QPoint(0, 0)), frame.size())
    assert card.isVisible() and not w.outline.card_at().intersects(at)
    press(w, "clause:signs")
    choice = "clause:signs.standing=end"
    assert target(w, choice).safe and not target(w, choice).checked
    press(w, choice)
    assert target(w, choice).checked
    assert not target(w, "clause:accept").safe  # what is kept is the person's to keep
    press(w, "clause:accept")
    assert target(w, "clause:card") is None and not card.isVisible()
    row = panel.rows.state.row("b")
    assert [p.role for p in row.pieces[R.END]] == [R.STANDING]
    press(w, "outline.anchors")
    assert not panel.outline.design.on


def test_waiting_for_a_press_hears_that_piece_and_no_other(w):
    heard = []
    stop = w.guide_display.watch("outline:Purposes/fold", lambda: heard.append(1))
    rows = w.outline.panel.rows
    rows.press("a", R.ROW)
    rows.press("d", R.ROW)
    assert heard == []
    rows.press("a", R.FOLD)
    assert heard == [1]
    stop()
    rows.press("a", R.FOLD)
    assert heard == [1]


def test_a_quick_note_on_a_row_names_the_row(w):
    rows = w.outline.panel.rows
    port = rows.viewport()
    at = rows.spot("b").center()
    name = w.note_context.name_of(port, at)
    assert name.startswith("Outline") and name.endswith("B ) Building")
    below = QtCore.QPoint(at.x(), port.height() - 2)
    assert "Building" not in w.note_context.name_of(port, below)
    assert w.note_context.name_of(port)  # without a place: the panel


def test_the_rows_count_as_words_that_no_speaking_box_covers_while_there_is_room(w):
    rows, at = w.outline.panel.rows, w.outline.words_at()
    assert len(at) == 4 and at[1].contains(w.guide_display.where("outline:Building/id"))
    w.show_panel("outline", False)
    assert w.outline.words_at() == [] and rows.state.rows


def test_the_option_stands_in_the_panels_own_menu(w):
    menu = QtWidgets.QMenu(w)
    w.desk_view.extras["outline"](menu)
    assert [a.text() for a in menu.actions()] == ["Design anchors"]


def test_a_play_pen_opens_a_copy_of_the_draft_beside_its_graph(qtbot, tmp_path, monkeypatch, draft):
    monkeypatch.setattr(app_main, "system_player", Silence)
    (tmp_path / "graph.toml").write_text(
        'title = "t"\n[types]\nA = "#808080"\n[nodes]\nn = ["A", "N", 1]\n[uses]\n'
    )
    folder, checkouts = make_example(tmp_path / "x")
    w = play_pen(folder, checkouts, graph=tmp_path / "graph.toml")
    qtbot.addWidget(w)
    w.show()
    set_stage(w)
    before = draft.text()
    assert w.outline.panel.outline.file.path != draft.path
    press(w, "draft:Sorting before Building")
    rows = w.outline.panel.rows
    qtbot.waitUntil(lambda: [r.key for r in rows.state.rows] == ["a", "c", "b", "d"])
    assert rows.state.row("c").mini_id.startswith("C") and draft.text() == before


def test_the_host_replaces_nothing_and_reads_nothing_private_of_another():
    found = []
    for node in ast.walk(ast.parse(Path(outline_host.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Attribute) and not (
            isinstance(node.value, ast.Name) and node.value.id == "self"
        ):
            private = node.attr.startswith("_") and not node.attr.startswith("__")
            if private or isinstance(node.ctx, ast.Store):
                found.append(f"{node.lineno}: {ast.unparse(node)}")
        if isinstance(node, ast.Name) and node.id == "setattr":
            found.append(f"{node.lineno}: setattr")
    assert not found, found
