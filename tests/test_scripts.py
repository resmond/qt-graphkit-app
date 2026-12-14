"""Guide scripts started in the app itself (D49, proposed): from the source's folder, over its own
changes, without a presenter's window; left and taken up again; the voices of the settings."""

import dataclasses

import pytest
from graphkit_core.guide import DRIVING, IDLE
from graphkit_core.settings.store import Settings
from graphkit_core.source_config import BUILTIN
from graphkit_core.talk import COMPUTER, read_voices
from test_guide import Agent, press
from test_review import changes, click, pick  # noqa: F401 - changes: a fixture
from test_talk import narrator  # noqa: F401 - a fixture

from qt_graphkit_app.script_check import make_example, play_pen

SCRIPT = """
kind = "guide script"
title = "More words"
about = "It is short."
spoken = "May I show you a change?"

[[step]]
name = "intro"
title = "What it is"
press = ["panel.review", "review.list:Say more"]
target = "review.intro"
text = "This is the change."
spoken = "This is the change."
spoken_more = "It is a small one."

[[step]]
name = "change"
title = "The change"
press = ["panel.review", "review.list:Say more", "review.step:Change"]
target = "change:a.cpp;new=2"
text = "One line."
spoken = "It is only one line."

[[step]]
name = "doubt"
title = "The doubt"
press = ["panel.review", "review.list:Say more", "review.step:Doubt"]
target = "review.page"
text = "Too much?"
spoken = "Is it too much?"
"""


@pytest.fixture
def window(qtbot, changes, narrator, monkeypatch, tmp_path):  # noqa: F811
    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "more-words.toml").write_text(SCRIPT)
    entry = dataclasses.replace(
        BUILTIN["demo"],
        checkouts={"small": changes.parent / "small"},
        changes=changes,
        scripts=folder,
    )
    kept = Settings(
        work_items_dir=str(tmp_path / ".work-items"), voices=read_voices({"narrator": narrator})
    )
    w = MainWindow({"demo": entry}, llms={}, settings=kept)
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    w.open_source("demo")
    w.guide_display.glide_ms = 20
    yield w
    w.set_editor_link(False)
    w.scripts.close()


def menu(window):
    """The Journey menu as it is when it opens: its entries by their words."""
    window._build_journey_menu()
    return {a.text(): a for a in window.journey_menu.actions()}


def choose(window, words):
    (act,) = [a for text, a in menu(window).items() if text.startswith(words)]
    act.trigger()


def waits_at(qtbot, window, step):
    run = window.scripts.run
    qtbot.waitUntil(lambda: run.cursor.at == step and window.guide_display.guide.asking)
    return run


def begun(qtbot, window):
    choose(window, "more-words")
    press(qtbot, window, "Start")
    return waits_at(qtbot, window, "intro")


def test_it_is_started_from_the_journey_menu_over_the_real_source(qtbot, window):
    run = begun(qtbot, window)
    assert window.presenters.shown is None  # it opens only when it is asked for
    assert window.review.session.subject.title == "Say more"
    for step in ("change", "doubt"):
        press(qtbot, window, "Next")
        waits_at(qtbot, window, step)
    press(qtbot, window, "Next")
    assert run.ended == "Finished" and window.guide_display.guide.state == IDLE


def test_it_is_left_and_taken_up_again_where_the_person_is(qtbot, window):
    run = begun(qtbot, window)
    win = window.presenters.open()
    choose(window, "Leave the script")
    assert run.ended == "Left" and "left at What it is" in window.statusBar().currentMessage()
    pick(window)
    click(qtbot, window.review.next)
    win.close()  # the script does not need it
    choose(window, "Go on with the script, at: The change")
    waits_at(qtbot, window, "change")
    assert window.scripts.run is run
    choose(window, "Close the script")
    assert window.scripts.run is None and window.guide_display.guide.state == IDLE
    assert not any(t.startswith(("Leave", "Go on", "Prepare")) for t in menu(window))


def test_it_follows_the_review_that_the_person_moves(qtbot, window):
    run = begun(qtbot, window)
    pane, box = window.review, window.guide_display.callout_box
    click(qtbot, pane.steps["Doubt"])
    waits_at(qtbot, window, "doubt")
    click(qtbot, pane.steps["Evidence"])
    qtbot.waitUntil(lambda: "Back to the script" in box.buttons)
    assert run.cursor.at == "doubt" and "Evidence" in run.problem
    press(qtbot, window, "Back to the script")
    waits_at(qtbot, window, "doubt")
    qtbot.waitUntil(lambda: pane.session.walk.at == "Doubt")


def test_an_agent_on_the_link_cannot_move_it(qtbot, window, tmp_path):
    window.set_editor_link(True)
    agent = Agent(qtbot, tmp_path)
    try:
        run = begun(qtbot, window)
        guide = window.guide_display.guide
        for name, args in (
            ("guide_press", {"target": "review.step:Doubt"}),
            ("guide_point", {"target": "review.page"}),
            ("guide_ask", {"text": "Well?"}),
            ("guide_answer", {"wait": 1}),
            ("guide_start", {"title": "Mine"}),
            ("guide_stop", {}),
        ):
            assert "More words" in str(agent.call(name, **args)), name
        assert run.cursor.at == "intro" and guide.state == DRIVING and guide.asking
        assert agent.call("guide_targets", within="panel.")["script"]["step"] == "What it is"
        choose(window, "Leave the script")
        out = agent.begin("guide_start", title="On from here", wait=8)
        press(qtbot, window, "Start")  # allowed now, and from here on it may
        assert agent.end(out) == {"started": True}
        assert agent.call("guide_press", target="review.step:Doubt")["pressed"] is True
        assert run.cursor.at == "intro" and not run.running
    finally:
        agent.bridge.app.drop()


def test_the_voice_is_prepared_on_request_and_speaks_in_the_script(qtbot, window):
    talk = window.guide_display.guide.talk
    talk.choose("speaking", "on")
    assert window.scripts.open(window.scripts.files()[0]) and not window.recordings.all()
    words = [t for t in menu(window) if t.startswith("Prepare the voice: 5 lines, ")]
    assert words and "money" in words[0]
    choose(window, "Prepare the voice")
    qtbot.waitUntil(lambda: window.scripts.ahead.done, timeout=10000)
    assert "5 of 5 lines are recorded" in window.statusBar().currentMessage()
    assert "money" not in "".join(menu(window))
    sent = window.recordings.sent()
    begun(qtbot, window)
    qtbot.waitUntil(lambda: len(talk.speaker.player.played) == 2)  # the start, and the first step
    assert talk.speaker.title(talk.last[1]) == "Narrator" and window.recordings.sent() == sent


def test_script_check_has_only_this_computers_voice(qtbot, tmp_path):
    w = play_pen(*make_example(tmp_path / "example"))
    qtbot.addWidget(w)
    assert w.guide_display.guide.talk.speaker.chain() == [COMPUTER]
    w.open_source("demo")
    assert [p.stem for p in w.scripts.files()] == ["proposed-change"]


def test_what_is_wrong_is_said_in_the_main_window(window):
    bad = window.scripts.folder() / "bad.toml"
    bad.write_text("kind = 3")
    choose(window, "bad")
    assert "bad.toml" in window.statusBar().currentMessage() and window.scripts.run is None
    window.guide_display.guide.start("An agent's")
    window.guide_display.callout_box.buttons["Start"].click()
    if window.guide_display.guide.state != DRIVING:  # the button is deaf at first
        window.guide_display.guide._answered("choice", "Start")
    choose(window, "more-words")
    assert "An agent is guiding now" in window.statusBar().currentMessage()
    window.scripts.close()
    assert window.guide_display.guide.state == DRIVING  # closing it does not end the agent's
