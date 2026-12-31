"""The stage of a play-pen: somebody else who asks, for a walkthrough that needs one, and the
walkthrough of the panels that describe themselves, which is the first to use it."""

from types import SimpleNamespace

import pytest
from graphkit_core.sequence.script import load_script
from qt_graphkit.widgets.refused import RefusedLine

import qt_graphkit_app.main as app_main
from qt_graphkit_app.rehearsal.play_pen import EXAMPLES, Silence, make_example, play_pen
from qt_graphkit_app.rehearsal.stage import set_stage
from qt_graphkit_app.rehearsal.tool import run_test

FOLDER = EXAMPLES / "components"
SCRIPT = FOLDER / "scripts" / "components.toml"


@pytest.fixture
def w(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(app_main, "system_player", Silence)
    folder, checkouts = make_example(tmp_path / "x")
    w = play_pen(folder, checkouts, graph=FOLDER / "graph.toml")
    qtbot.addWidget(w)
    w.show()
    w.open_source("demo")
    w.graph_widget.sync.animate_ms = 0
    set_stage(w)
    yield w
    w.presenters.close()


def shown(w, name="cypher"):
    return w.desk.surface(name).shown


def test_the_stage_is_for_a_play_pen_only():
    with pytest.raises(ValueError, match="play-pen"):
        set_stage(SimpleNamespace(settings=SimpleNamespace(play_pen=False)))


def test_an_agent_on_the_stage_is_refused_what_the_person_closed_until_they_allow_it(w):
    d, line = w.guide_display, w.findChild(RefusedLine)
    d.press("panel.cypher")
    d.press("panel.cypher")  # the person opened it and closed it again
    assert not shown(w) and line.isHidden()
    d.press("stage.agent-shows.cypher")
    assert not shown(w) and not line.isHidden() and "Cypher viewer" in line.words.text()
    assert d.target("refused.allow").visible and not d.target("refused.allow").safe
    line.allow.click()  # the person's own act
    assert shown(w) and line.isHidden()


def test_a_step_that_points_at_the_line_after_it_went_has_the_agent_ask_once_more(w):
    d, line = w.guide_display, w.findChild(RefusedLine)
    assert not d.reveal("refused.allow")  # nobody asked yet: nothing to bring back
    d.press("panel.cypher")
    d.press("panel.cypher")
    d.press("stage.agent-shows.cypher")
    line.hide()  # as it does by itself after a while
    assert d.reveal("refused.allow") and not line.isHidden() and not shown(w)


def test_what_arrives_on_the_stage_marks_the_button_that_shows_the_console(w):
    d, switch = w.guide_display, w.panel_switches["console"].button
    d.press("stage.console-output")
    assert switch.level == "news" and not shown(w, "console")
    d.press("panel.console")
    assert switch.level == "" and shown(w, "console")


def test_the_stage_sets_motion_and_where_the_property_panel_stands(w):
    d = w.guide_display
    d.press("stage.motion.reduced")
    assert w.desk.look["motion"] == "reduced"
    d.press("stage.motion.on")
    assert w.desk.look["motion"] == "on"
    d.press("stage.properties.docked")
    assert w.graph_widget.properties_mode == "docked"
    d.press("stage.properties.floating")
    assert w.graph_widget.properties_mode == "floating"


def test_the_walkthrough_of_the_panels_runs_to_its_end_and_every_step_is_seen(w):
    script = load_script(SCRIPT)
    w.resize(2560, 1380)
    run = run_test(w, script, folder=SCRIPT.parent)
    failed = {name: r.why for name, r in run.results.items() if r.state != "passed"}
    assert run.ended == "Finished" and not failed and not script.silent()
    assert len(run.results) == len(script.steps) == 19
