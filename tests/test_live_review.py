"""What a live review needs of the app: the rows of cards as targets, the graph clear of them,
Step back that says what it did, and the rehearsal's own checks. The rehearsal
itself needs a compositor."""

import argparse

import pytest
from graphkit_core.guide import CLOSED, EDITOR, HIDDEN
from graphkit_core.sequence.answers import AnswerLog
from graphkit_core.sequence.presenting import ANSWER, DO, GO_ON, GOES_ON
from graphkit_core.sequence.script import load_script, read_script
from qt_graphkit._qt import QtCore

import qt_graphkit_app.main as app_main
from qt_graphkit_app import script_check
from qt_graphkit_app import state as app_state
from qt_graphkit_app.rehearsal import checks, stand_in, tool
from qt_graphkit_app.rehearsal.play_pen import EXAMPLES, Silence, make_example, play_pen
from qt_graphkit_app.rehearsal.tool import run_test

FOLDER = EXAMPLES / "clear-links"
SCRIPT = FOLDER / "scripts" / "clear-links.toml"
ROW, BACK, VIEW = "card:view-card/clear-links", "card:view-card/step-back", "bar:view"


WORKSHOP = EXAMPLES / "speaking-box" / "graph.toml"
IN_THE_WORKSHOP = (
    "how-it-moves",
    "ends-and-depth",
    "folds-and-places",
    "lines-and-labels",
    "offered-answers",
    "select-nodes",
)
GRAPHS = dict.fromkeys(IN_THE_WORKSHOP, WORKSHOP)  # the others: clear links


@pytest.fixture
def w(qtbot, tmp_path, monkeypatch, request):
    monkeypatch.setattr(app_main, "system_player", Silence)
    folder, checkouts = make_example(tmp_path / "x")
    name = getattr(request.node, "callspec", None) and request.node.callspec.params.get("name")
    w = play_pen(folder, checkouts, graph=GRAPHS.get(name, FOLDER / "graph.toml"))
    qtbot.addWidget(w)
    w.show()
    w.open_source("demo")
    w.graph_widget.sync.animate_ms = 0
    yield w
    w.presenters.close()


def target(w, name=ROW):
    return w.guide_display.target(name)


def shown_card(w):
    w.guide_display.press(VIEW)
    assert w.view_card.presence.open


def test_a_row_of_a_card_says_what_stands_in_its_way_and_one_press_mends_it(w):
    assert target(w).stands == CLOSED and target(w).mend == "Open View"
    w.guide_display.mend(ROW)
    assert target(w).stands_so == "" and target(w).checked is False and target(w).safe
    w.mwidgets.set_hidden("view-card", "clear-links", True)
    assert target(w).stands == HIDDEN
    w.guide_display.mend(ROW)
    assert target(w).stands == ""
    w.mwidgets.edit("view-card", w)
    assert target(w).stands == EDITOR
    w.guide_display.mend(ROW)
    assert target(w).stands == "" and not w.mwidgets.editors


def test_the_card_stays_open_while_a_script_points_elsewhere_and_not_after_it(w, qtbot):
    display, guide = w.guide_display, w.guide_display.guide
    display.glide_ms = 0
    run = w.scripts.run = script_check_run(w)
    run.next()
    display.choose("Start")
    display.move_to(ROW, lambda: None)
    assert w.view_card.presence.open
    display.move_to("graph", lambda: None)
    assert guide.scripted and w.view_card.presence.open
    run.leave()
    assert not guide.scripted
    qtbot.waitUntil(lambda: not w.view_card.presence.open, timeout=5000)


def script_check_run(w):
    from graphkit_core.sequence.run import ScriptRun

    w.scripts.add_perspectives(SCRIPT.parent)
    return ScriptRun(load_script(SCRIPT), w.guide_display.guide)


def overlap(w) -> bool:
    """Whether the open card, or the panels' buttons, cover any of the nodes."""
    sync = w.graph_widget.sync
    view = sync.node_graph.viewer()
    nodes = view.mapFromScene(sync._shown_rect()).boundingRect()
    over = [w.mwidgets.cards[n].panel for n in w.mwidgets.bodies] + [w.panel_strip]
    port = view.viewport()
    boxes = [
        QtCore.QRect(port.mapFromGlobal(b.mapToGlobal(QtCore.QPoint(0, 0))), b.size())
        for b in over
        if b.isVisible()
    ]
    return any(box.intersects(nodes) for box in boxes)


def test_the_graph_stands_clear_of_the_cards_whatever_its_shape(w, qtbot):
    w.scripts.add_perspectives(SCRIPT.parent)
    press = w.guide_display.press
    shown_card(w)
    press("graph.clear")
    assert target(w, "graph.clear").checked and not overlap(w)
    press("perspective:node-in-the-middle")  # tall where the other is wide
    qtbot.waitUntil(lambda: not overlap(w), timeout=3000)
    w.go_back()
    qtbot.waitUntil(lambda: not overlap(w), timeout=3000)
    own = w.clear_of_cards._own
    press("graph.clear")
    assert (w.graph_widget.sync.fit_sides, w.graph_widget.sync.fit_bottom) == own


def test_the_graph_makes_room_when_a_card_opens(w, qtbot):
    w.guide_display.press("graph.clear")
    shown_card(w)
    qtbot.waitUntil(lambda: not overlap(w), timeout=3000)


def test_step_back_says_what_it_undid(w, monkeypatch):
    said = []
    monkeypatch.setattr(w, "say", lambda kind, text, *a, **k: said.append(text))
    w.scripts.add_perspectives(SCRIPT.parent)
    w.guide_display.press("perspective:node-in-the-middle")
    w.go_back()
    assert said[-1] == "Undid “The view Node in the middle”."


def test_the_review_of_clear_links_passes_on_every_detour(w):
    run = run_test(w, load_script(SCRIPT), folder=SCRIPT.parent)
    failed = {n: r.why for n, r in run.results.items() if r.state == "failed"}
    assert run.ended == "Finished" and not failed, run.report()
    w.scripts.close()
    assert not w.clear_of_cards.on  # it was the script's


def test_a_step_that_changes_nothing_fails(w):
    script = read_script("""
kind = "guide script"
title = "Nothing"
[[step]]
name = "look"
title = "Look"
target = "graph"
text = "Look at the graph."
[step.expect]
changes = ["graph"]
sees = "The lines move."
""")
    run = run_test(w, script)
    assert "nothing changed in graph" in run.results["look"].why


def test_a_row_that_can_be_lost_needs_its_way_back():
    text = SCRIPT.read_text()
    assert stand_in.uncaught(read_script(text)) == []
    at = text.index('[[step.detour]]\nwhen = "hidden"')
    without = text[:at] + text[text.index("[[step.detour]]", at + 5) :]
    assert stand_in.uncaught(read_script(without)) == [
        f"tick: no way back if {ROW} is lost (hidden)"
    ]


def test_what_is_cut_off_is_named(w):
    shown_card(w)
    assert stand_in.cut_off(w, BACK) == ""
    talk = w.bottom_bar.shown["talk"]
    w.bottom_bar.setFixedHeight(talk.minimumSizeHint().height() // 3)
    assert "is cut off" in stand_in.cut_off(w)


def test_a_screen_is_a_size_and_without_a_compositor_nothing_passes(monkeypatch, capsys):
    assert tool.size("2560x1440") == (2560, 1440)
    with pytest.raises(argparse.ArgumentTypeError):
        tool.size("large")
    monkeypatch.setattr(tool, "KWIN", "no-such-compositor")
    assert script_check.main([str(SCRIPT), "--screen", "2560x1440"]) == 3
    assert "no-such-compositor" in "".join(capsys.readouterr())


def test_the_presenters_window_leads_through_its_own_review(w, tmp_path):
    """One thing is amber at each step, and the button waits where a click is awaited (D96)."""
    path = EXAMPLES / "sidecar" / "scripts" / "sidecar.toml"
    script, saw = load_script(path), {}
    w.scripts.answers = AnswerLog(tmp_path / "answers.jsonl", script, path.name)

    def look(what):
        win = w.presenters.shown
        if what == "asked":
            step = w.scripts.run.cursor.at
            saw[step] = (win.attention, win.go_on.text(), win.go_on.isEnabled())

    run = run_test(w, script, saw=look, folder=path.parent)
    assert run.ended == "Finished" and not script.silent()
    assert saw["words"] == (GO_ON, GOES_ON, True)
    assert saw["click"] == (DO, "Click View", False)
    assert saw["trail"][0] == saw["comment"][0] == ANSWER
    assert saw["bar"][:2] == (ANSWER, "Finish (space bar)")


@pytest.mark.parametrize(
    "name",
    [
        "moving-box",
        "what-is-meant",
        "how-it-moves",
        "ends-and-depth",
        "folds-and-places",
        "lines-and-labels",
    ],
)
def test_the_box_that_moves_stands_clear_in_both_forms(w, name):
    path = EXAMPLES / "speaking-box" / "scripts" / f"{name}.toml"
    script, wrong, seen, asked = load_script(path), [], [], []
    w.resize(2560, 1380)

    def look(what):
        if what == "asked":
            step = script.step(w.scripts.run.cursor.at)
            asked.append(w.guide_display.speaking_box.question.isVisible())
            wrong.extend(checks.words_in_the_box(w, step))
            told = checks.box_that_strays(w, step, lambda how: seen.append((step.name, how)))
            wrong.extend(told)
            wrong.extend(checks.lines_that_fail(w, step))
            wrong.extend(checks.drag_that_fails(w, step))
            wrong.extend(checks.options_that_fail(w, step))
            wrong.extend(checks.path_that_fails(w, step))
            wrong.extend(checks.labels_that_fail(w, step))

    run = run_test(w, script, saw=look, folder=path.parent)
    assert run.ended == "Finished" and not wrong and not script.silent()
    assert seen == [(s.name, how) for s in script.steps for how in ("small", "zones")]
    assert not any(asked)  # the questions stand in the presenter's window


@pytest.mark.parametrize("name", ["offered-answers"])
def test_offered_answers_are_rehearsed_in_one_window_and_kept(w, name, tmp_path):
    from qt_graphkit_app.rehearsal.checks.box import TYPED
    from qt_graphkit_app.rehearsal.checks.options import COMMENT

    path = EXAMPLES / "speaking-box" / "scripts" / f"{name}.toml"
    script, wrong, seen = load_script(path), [], []
    log = AnswerLog(tmp_path / "answers.jsonl", script, path.name)
    w.resize(2560, 1380)
    w.scripts.keep_answers(log)  # as a rehearsal in one window does

    def look(what):
        if what == "asked":
            step = script.step(w.scripts.run.cursor.at)
            wrong.extend(checks.at_a_step(w, step, False, lambda how: seen.append(how)))

    run = run_test(w, script, saw=look, folder=path.parent, one_window=True)
    assert run.ended == "Finished" and not wrong and not script.silent()
    assert w.presenters.shown is None  # the speaking box had the questions
    took = {"yes-or-no": "Yes", "with-a-comment": "Yes", "with-a-pick": "Yes"}
    assert run.person.answered == took  # one click each, and each went on
    assert all(log.last_chosen(step) == says for step, says in took.items())
    kept = [(a.step, a.answer, a.chosen, a.comment) for a in log.read()]
    # with the pencil on, the first answer was kept, and again with what was typed to it
    assert ("with-a-comment", f"Yes: {COMMENT}", "Yes", COMMENT) in kept
    assert ("with-a-pick", f"Yes: {COMMENT}", "Yes", COMMENT) in kept
    assert ("save", TYPED, "", "") in kept and ("what-else", TYPED, "", "") in kept
    assert {"answers", "answer-chosen", "typed", "saved"} <= set(seen)


@pytest.mark.parametrize("name", ["select-nodes"])
def test_a_question_that_asks_to_select_nodes_is_rehearsed_and_kept(w, name, tmp_path):
    from qt_graphkit_app.rehearsal.checks.selecting import SAID

    path = EXAMPLES / "speaking-box" / "scripts" / f"{name}.toml"
    script, wrong, seen = load_script(path), [], []
    log = AnswerLog(tmp_path / "answers.jsonl", script, path.name)
    w.resize(2560, 1380)
    w.scripts.keep_answers(log)

    def look(what):
        if what == "asked":
            step = script.step(w.scripts.run.cursor.at)
            wrong.extend(checks.selection_that_fails(w, step, seen.append))

    run = run_test(w, script, saw=look, folder=path.parent, one_window=True)
    assert run.ended == "Finished" and not wrong and seen == ["select", "selected"]
    took = {"a": "node:shapes", "b": "node:sketch"}
    kept = [(a.answer, a.selected) for a in log.read()]
    assert kept[0] == ("ⓐ shapes, ⓑ sketch", took)  # kept as soon as two were selected
    assert kept[-1] == (SAID, took) and log.last_selected("two-parts") == took


@pytest.mark.parametrize("name", ["select-nodes"])
def test_a_stand_in_selects_as_many_as_are_asked_for_before_it_goes_on(w, name):
    path = EXAMPLES / "speaking-box" / "scripts" / f"{name}.toml"
    run = run_test(w, load_script(path), folder=path.parent)  # with both windows, no checks
    assert run.ended == "Finished"


def test_a_rehearsal_with_both_windows_offers_no_answers(w, tmp_path):
    path = EXAMPLES / "speaking-box" / "scripts" / "offered-answers.toml"
    script, wrong = load_script(path), []
    w.scripts.answers = AnswerLog(tmp_path / "answers.jsonl", script, path.name)

    def look(what):
        if what == "asked":
            step = script.step(w.scripts.run.cursor.at)
            wrong.extend(checks.save_that_fails(w, step))
            wrong.extend(checks.answers_that_fail(w, step))
            assert not w.guide_display.offered()

    run = run_test(w, script, saw=look, folder=path.parent)
    assert run.ended == "Finished" and not wrong and run.person.answered == {}
    assert w.scripts.answers.read() == []  # the presenter's window has the questions


def test_the_speaking_box_leads_and_stands_clear_of_what_it_is_about(w):
    path = EXAMPLES / "speaking-box" / "scripts" / "speaking-box.toml"
    script, wrong, seen = load_script(path), [], []

    def look(what):
        if what == "asked":
            step = script.step(w.scripts.run.cursor.at)
            said = checks.words_in_the_box(w, step, lambda how: seen.append(step.name))
            wrong.extend(said)

    run = run_test(w, script, saw=look, folder=path.parent)
    assert run.ended == "Finished" and not wrong and not script.silent()
    assert seen == [s.name for s in script.steps]
    assert w.guide_display.speaking_box.speaks == ""


def test_the_scriptpath_shows_in_the_main_window_while_a_script_runs(w, qtbot, monkeypatch):
    from qt_graphkit_app.workshop import open_workshop, workshop

    panel, show = w.path_panel, w.guide_display.target("scriptpath.show")
    assert "scriptpath" in [f.key for f in workshop(w)] and show.safe and show.checked is False
    said = []
    monkeypatch.setattr(w, "say", lambda _kind, text, *_a, **_k: said.append(text))
    open_workshop(w, "scriptpath")
    assert not panel.isVisible() and "while a guide script runs" in said[0]
    assert w.scripts.open(SCRIPT)
    w.scripts.run.next()
    w.guide_display.choose("Start")
    qtbot.waitUntil(panel.isVisible)
    assert w.guide_display.target("scriptpath.show").checked
    w.scripts.close()
    assert not panel.isVisible() and not panel.on


def test_what_is_picked_in_the_box_is_there_in_the_next_session(w):
    w.guide_display.options.pick("pace", "3")
    assert app_state.picked()["pace"] == "3"
    from qt_graphkit_app.presenting import path_panel

    assert path_panel(w).display.options.now("pace") == "3"


def test_done_on_the_folded_scriptpath_leaves_the_script(w, qtbot):
    w.scripts.start(EXAMPLES / "speaking-box" / "scripts" / "folds-and-places.toml")
    panel, run = w.path_panel, w.scripts.run
    w.guide_display.choose("Start")
    qtbot.waitUntil(lambda: bool(run.cursor.at), timeout=5000)
    assert panel.op({"op": "show", "to": "strip"})
    assert panel.isVisible() and not panel.unfolded
    panel.folded.buttons["done"].click()
    assert run.ended and run.resumable and not panel.isVisible()
