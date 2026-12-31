"""The presenter's window (D49, proposed): it shows the review of the main window and moves it, it
stays private, and a guide script is presented or run as a test."""

import pytest
from graphkit_core.review import REASONS_FIRST
from graphkit_core.sequence import DONE, NOW
from graphkit_core.sequence.run import ScriptRun
from graphkit_core.sequence.script import load_script, read_script
from qt_graphkit._qt import Qt
from test_guide import press
from test_review import changes, click, lines, make_window, pick  # noqa: F401 - changes: a fixture

from qt_graphkit_app import state as app_state
from qt_graphkit_app.rehearsal.play_pen import SCRIPT, Silence, make_example, play_pen
from qt_graphkit_app.rehearsal.stand_in import StandIn
from qt_graphkit_app.rehearsal.tool import run_test


@pytest.fixture
def window(qtbot, changes):  # noqa: F811
    w = make_window(qtbot, changes)
    yield w
    w.presenters.close()


def test_nothing_is_there_before_it_is_opened(window):
    presenters = window.presenters
    assert presenters.shown is None and presenters.run is None
    pick(window)
    assert presenters.shown is None and "presenter_window" not in app_state.load()


def test_both_windows_show_one_cursor_and_either_moves_it(qtbot, window):
    win = window.presenters.open()
    assert win.pages.currentWidget() is win.empty
    pane = pick(window)
    assert win.pages.currentWidget() is win.parts and win.title.text() == "Say more"
    moves = []
    pane.changed.connect(lambda: moves.append(pane.session.walk.at))
    click(qtbot, win.strip.buttons["next"])  # here: the main window follows, with its diff
    assert pane.steps["Change"].isChecked() and window.changes._open()
    click(qtbot, pane.next)  # there: this one follows
    assert win.strip.line.strip.at == "Reason" and win.step.text() == "Why should it change?"
    assert moves == ["Change", "Reason"]  # once each: nothing echoes
    click(qtbot, pane.orders[REASONS_FIRST])
    assert [m.key for m in win.strip.line.strip.marks][:3] == ["Reason", "Evidence", "Change"]
    assert [m.state for m in win.strip.line.strip.marks][:3] == [NOW, "ahead", DONE]
    assert "Last pressed in the main window: Reasons first" in win.pressed.text()
    window.panel_switches["review"].set_shown(False)
    assert win.pages.currentWidget() is win.empty


def test_the_verdict_is_given_in_the_main_window_only(qtbot, window, changes):  # noqa: F811
    win, pane = window.presenters.open(), pick(window)
    click(qtbot, win.strip.buttons["end"])
    assert "main window" in win.beside.toPlainText() and not lines(changes)
    words = [b.text() for b in win.findChildren(type(win.again))]
    assert not {"Approve", "Request changes", "Comment"} & set(words)
    click(qtbot, pane.buttons["approved"])
    assert "Approved" in win.beside.toPlainText() and win.strip.line.strip.end == "Approved"
    assert len(lines(changes)) == 1


def test_it_is_private(qtbot, window):
    win = window.presenters.open()
    display = window.guide_display
    assert win.parentWidget() is None and not window.isAncestorOf(win)
    assert not any("presenter" in t.name for t in display.targets("", 500))


def test_an_agent_that_guides_pauses_when_the_review_is_moved_there(qtbot, window):
    win = window.presenters.open()
    pick(window)
    guide = window.guide_display.guide
    guide.start("A tour")
    press(qtbot, window, "Start")
    click(qtbot, win.again)  # the time is no business of the guide's
    assert guide.state == "driving"
    click(qtbot, win.strip.buttons["next"])
    assert guide.state == "paused"


def test_it_remembers_its_place_and_stops_listening(qtbot, window):
    win = window.presenters.open()
    win.resize(700, 500)
    win.close()
    assert {"geometry", "screen"} <= set(app_state.presenter_window())
    click(qtbot, pick(window).next)
    assert win.strip.track is None and win.pressed.text() == ""
    assert window.presenters.open() is win and win.size().width() == 700
    assert win.strip.line.strip.at == "Change"
    window.close()
    assert not win.isVisible()


# ---- scripts ----
@pytest.fixture
def example(qtbot, tmp_path):
    w = play_pen(*make_example(tmp_path / "example"))
    qtbot.addWidget(w)
    w.show()
    w.open_source("demo")
    w.guide_display.glide_ms = 20
    yield w
    w.presenters.close()


def test_a_script_is_presented(qtbot, example):
    win, guide = example.presenters.open(), example.guide_display.guide
    example.presenters._fill_menu()
    assert "proposed-change" in [a.text() for a in win.menu.actions()]
    assert example.scripts.files() == [SCRIPT] and example.scripts.open(SCRIPT)
    run, buttons = example.presenters.run, win.strip.buttons
    assert win.strip.line.strip.title == "Judging a proposed change"
    click(qtbot, buttons["next"])
    assert guide.state == "offered"  # accepted in the main window, not here
    press(qtbot, example, "Start")
    qtbot.waitUntil(lambda: guide.asking)
    assert example.panel_switches["review"].shown()
    press(qtbot, example, "Next")
    qtbot.waitUntil(lambda: run.cursor.at == "pick" and guide.asking)
    row = example.review.list.visualItemRect(example.review.list.item(0)).center()
    port = example.review.list.viewport()
    qtbot.mouseClick(port, Qt.MouseButton.LeftButton, pos=row)  # what it waits for
    qtbot.waitUntil(lambda: run.cursor.at == "intro" and guide.asking)
    click(qtbot, buttons["next"])  # a presenter's Next is a Next, and pauses nothing
    assert run.cursor.at == "change" and guide.state == "driving"
    click(qtbot, buttons["end"])
    example.scripts.close()
    assert guide.state == "idle" and win.strip.track is not run
    assert not example.review.verdicts("stop-the-pump")  # nobody gave one


def test_the_example_passes_as_a_test(qtbot, example):
    run = run_test(example, load_script(SCRIPT))
    assert run.strip().says == "Finished: 9 passed", run.report()
    (verdict,) = example.review.verdicts("stop-the-pump")
    assert verdict["verdict"] == "approved" and verdict["play_pen"] is True


def test_a_wrong_expectation_fails_and_so_does_a_press_that_is_the_persons(example):
    text = SCRIPT.read_text().replace('step = "Doubt"', 'step = "Reason"')
    text = text.replace('target = "review.message"', 'press = ["review.comment"]')
    run = run_test(example, read_script(text))
    failed = {name: r.why for name, r in run.results.items() if r.state == "failed"}
    assert set(failed) == {"doubt", "after"} and "only the person may press" in failed["after"]


def test_a_test_needs_a_play_pen(window):
    with pytest.raises(ValueError, match="play-pen"):
        StandIn(window)
    window.presenters.open()
    assert window.scripts.open(SCRIPT)
    assert isinstance(window.presenters.run, ScriptRun) and window.presenters.run.person is None
    assert Silence().available()


def test_a_script_that_cannot_be_read_says_so(window, tmp_path):
    win = window.presenters.open()
    (tmp_path / "bad.toml").write_text('kind = "guide script"')
    assert not window.scripts.open(tmp_path / "bad.toml")
    assert "bad.toml" in win.pressed.text() and window.presenters.run is None


def test_a_script_that_goes_on_by_itself_and_its_pause(qtbot, changes):  # noqa: F811
    """D59: continuous, with the marker's Pause, Esc, and the choice kept for the next time."""
    from graphkit_core.guide import DRIVING, PAUSED
    from graphkit_core.sequence.advance import CONTINUOUS, STEP_BY_STEP

    window = make_window(qtbot, changes)
    window.guide_display.glide_ms = 0
    display, scripts = window.guide_display, window.scripts
    display.speaking_box.deaf_ms = 0
    assert scripts.advance == STEP_BY_STEP
    scripts.set_advance(CONTINUOUS)
    text = 'kind = "guide script"\ntitle = "T"\n' + "".join(
        f'[[step]]\nname = "{n}"\ntitle = "{n}"\ntext = "Step {n}."\n' for n in "abc"
    )
    path = changes.parent / "t.toml"
    path.write_text(text)
    assert scripts.open(path)
    run = scripts.run
    run.next()
    click(qtbot, display.speaking_box.buttons["Start"])
    bar = display.marker_bar
    assert bar.pause.isVisible() and not bar.carry_on.isVisible() and not display.guide.asking
    click(qtbot, bar.pause)
    assert display.guide.state == PAUSED and not bar.pause.isVisible()
    assert list(display.speaking_box.buttons) == ["Carry on", "Ask", "Step by step", "Stop"]
    run.hurry = 0.02
    qtbot.wait(150)
    assert run.cursor.at == "a"
    click(qtbot, display.speaking_box.buttons["Carry on"])
    qtbot.waitUntil(lambda: run.cursor.at == "c", timeout=3000)
    assert display.guide.state == DRIVING and display.guide.asking  # the last one waits
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    assert display.guide.state == PAUSED
    click(qtbot, display.speaking_box.buttons["Step by step"])
    assert app_state.advance() == STEP_BY_STEP and display.guide.asking
    scripts.close()
    assert scripts.advance == STEP_BY_STEP
    window.close()


def test_the_example_also_passes_continuously(qtbot, tmp_path, monkeypatch):
    from graphkit_core.sequence.advance import CONTINUOUS

    import qt_graphkit_app.main as app_main

    monkeypatch.setattr(app_main, "system_voice", Silence)
    monkeypatch.setattr(app_main, "system_player", Silence)
    folder, checkouts = make_example(tmp_path / "x")
    window = play_pen(folder, checkouts)
    qtbot.addWidget(window)
    window.show()
    window.open_source("demo")
    run = run_test(window, load_script(SCRIPT), advance=CONTINUOUS)
    assert run.ended == "Finished", run.report()
    assert not [r for r in run.results.values() if r.state == "failed"], run.report()
    window.close()


def test_the_perspectives_beside_a_script_can_be_pressed(qtbot, changes):  # noqa: F811
    window = make_window(qtbot, changes)
    folder = changes.parent / "walk"
    (folder / "perspectives").mkdir(parents=True)
    (folder / "perspectives" / "plain.toml").write_text('name = "Plain one"\n')
    (folder / "perspectives" / "broken.toml").write_text("name = 3\nwhat = 1\n")
    path = folder / "w.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n[[step]]\nname = "a"\ntitle = "A"\ntext = "A."\n'
        'press = ["perspective:plain"]\n'
    )
    assert window.scripts.open(path)
    display = window.guide_display
    assert [t.name for t in display.targets("perspective:")] == ["perspective:plain"]
    target = display.target("perspective:plain")
    assert target.safe and target.checked is False
    display.press("perspective:plain")
    assert window.gk.perspective.name == "Plain one"
    assert display.target("perspective:plain").checked
    window.scripts.close()
    assert display.target("perspective:plain") is None
    window.close()


def test_a_script_is_opened_for_the_pass_the_host_was_told(qtbot, window, tmp_path):
    from graphkit_core.sequence.telling import Telling

    path = tmp_path / "twice.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\nlevel = "journeyman"\n[[step]]\nname = "a"\n'
        'title = "A"\ntext = "Look here. <first>It is new.</first>"\n'
    )
    assert window.scripts.telling is None and window.scripts.open(path)
    assert window.scripts.run.script.step("a").text == "Look here. It is new."
    window.scripts.close()
    window.scripts.telling = Telling("shipwright", "repeat")
    assert window.scripts.open(path)
    script = window.scripts.run.script
    assert script.step("a").text == "Look here." and script.left_out("a")
    assert (script.level, script.telling.level) == ("journeyman", "shipwright")
    window.scripts.close()


def test_a_rehearsal_looks_for_explain_again_where_a_repeat_left_something_out(
    qtbot, window, tmp_path
):
    from graphkit_core.sequence.telling import Telling

    from qt_graphkit_app.rehearsal.checks import again_that_fails

    path = tmp_path / "twice.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n'
        '[[step]]\nname = "a"\ntitle = "A"\ntext = "Look here. <first>It is new.</first>"\n'
        '[[step]]\nname = "b"\ntitle = "B"\ntext = "And here."\n'
    )
    scripts, box = window.scripts, window.guide_display.speaking_box
    scripts.telling = Telling(pass_="repeat")
    assert scripts.open(path)
    scripts.run.next()
    window.guide_display.choose("Start")
    qtbot.waitUntil(lambda: box.isVisible() and box.markdown == "Look here.")
    a, b = scripts.run.script.steps
    assert box.again.isVisible() and again_that_fails(window, a) == []
    box.again.hide()  # as if it were not offered
    assert again_that_fails(window, a) == [
        "a: something is left out here, and the box does not offer to explain it"
    ]
    scripts.run.next()
    qtbot.waitUntil(lambda: box.markdown == "And here.")
    assert not box.again.isVisible() and again_that_fails(window, b) == []
    box.again.show()  # as if it were offered where nothing is left out
    assert again_that_fails(window, b) == [
        "b: the box offers to explain again, and nothing is left out here"
    ]
    scripts.close()


def test_the_two_switches_for_the_quiet_zones_say_the_same(qtbot, window):
    leader = window.guide_display.leader
    win = window.presenters.open()
    assert not win.zones.isChecked() and not leader.layer.isVisible()
    leader.show_zones(True)  # as the menu of the speaking box does
    assert win.zones.isChecked() and leader.layer.isVisible()
    win.zones.setChecked(False)  # and the tick in the presenter's window
    assert not leader.layer.isVisible()
    leader.show_zones(False)
    assert not win.zones.isChecked()


def test_the_speaking_box_takes_the_answers_where_no_presenters_window_is_open(
    qtbot, window, tmp_path
):
    path = tmp_path / "ask.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n'
        '[[step]]\nname = "a"\ntitle = "A"\ntext = "Look."\nquestion = "Is it clear?"\n'
        '[[step]]\nname = "b"\ntitle = "B"\ntext = "And this."\nquestion = "And this one?"\n'
        '[[step]]\nname = "c"\ntitle = "C"\ntext = "No question here."\n'
    )
    scripts, box = window.scripts, window.guide_display.speaking_box
    scripts.answers_to = tmp_path / "answers"
    assert scripts.open(path) and box.takes_notes
    scripts.run.next()
    window.guide_display.choose("Start")
    qtbot.waitUntil(lambda: box.isVisible() and box.asked == "Is it clear?")
    assert box.notes.isVisible() and not box.notes.open  # the question and its box are here
    box.notes.setFocus()
    box.notes.setPlainText("Yes, at once.")
    qtbot.keyClick(box.notes, Qt.Key.Key_Return)
    assert scripts.answer_for("a") == "Yes, at once."
    assert box.notes.toPlainText() == "" and box.notes.placeholderText() == "Saved"
    scripts.run.next()
    qtbot.waitUntil(lambda: box.asked == "And this one?")
    assert box.notes.toPlainText() == ""  # another question: its own answer, and there is none
    assert box.notes.placeholderText() == "Leave a comment"
    box.notes.setPlainText("Typed, and not kept.")
    scripts.run.next()  # going on keeps what was typed
    qtbot.waitUntil(lambda: scripts.run.cursor.at == "c")
    assert scripts.answer_for("b") == "Typed, and not kept."
    scripts.run.previous()
    qtbot.waitUntil(lambda: box.asked == "And this one?")
    assert box.notes.placeholderText() == "Saved" and not box.notes.open
    box.notes.setFocus()  # taken up for another note: empty, and it says nothing
    assert box.notes.toPlainText() == "" and box.notes.open
    assert box.notes.placeholderText() == ""
    box.notes.setPlainText("A second note.")
    box.notes.clear_button.click()  # only what is typed goes
    assert scripts.answer_for("b") == "Typed, and not kept."
    box.notes.setPlainText("A second note.")
    qtbot.keyClick(box.notes, Qt.Key.Key_Return)
    assert scripts.answer_for("b") == "A second note."  # the last one counts
    scripts.close()
    assert not box.takes_notes
    lines = (tmp_path / "answers" / "ask.jsonl").read_text().splitlines()
    assert len(lines) == 3  # every note is kept as a line


def test_an_offered_answer_is_kept_with_one_click_and_a_comment_goes_with_it(
    qtbot, window, tmp_path
):
    import json

    yes, no = (
        '{ kind = "answer", says = "Yes" }',
        '{ kind = "answer", says = "No" }',
    )
    path = tmp_path / "ask.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n'
        '[[step]]\nname = "a"\ntitle = "A"\ntext = "Look."\nquestion = "Is it clear?"\n'
        f"options = [{yes}, {no}]\n"
        '[[step]]\nname = "b"\ntitle = "B"\ntext = "And this."\nquestion = "And this one?"\n'
        f"options = [{yes}]\n"
        '[[step]]\nname = "c"\ntitle = "C"\ntext = "The end."\n'
    )
    scripts, display = window.scripts, window.guide_display
    box, bubble = display.speaking_box, display.leader.referred.options
    box.deaf_ms = 0
    scripts.answers_to = tmp_path / "answers"
    assert scripts.open(path)
    scripts.run.next()
    display.choose("Start")
    qtbot.waitUntil(lambda: bubble.isVisible() and list(bubble.answers) == ["Yes", "No"])
    bubble.pencil.click()  # the person wants to say more
    bubble.answers["No"].click()  # kept, and the answer box is in use
    assert scripts.answer_for("a") == "No" == scripts.chosen_for("a")
    assert scripts.run.cursor.at == "a" and box.notes.open
    box.notes.setPlainText("the letters are too small")
    assert box.buttons["Next"].text() == "Save"
    box.buttons["Next"].click()  # keeps the comment with the choice, and stays
    assert scripts.answer_for("a") == "No: the letters are too small"
    assert scripts.run.cursor.at == "a" and box.buttons["Next"].text() == "Next"
    box.buttons["Next"].click()
    qtbot.waitUntil(lambda: bubble.isVisible() and list(bubble.answers) == ["Yes"])
    assert not bubble.pencil.isChecked()  # another question: the pencil is off again
    bubble.answers["Yes"].click()  # kept, and on to the next step
    qtbot.waitUntil(lambda: scripts.run.cursor.at == "c")
    assert scripts.answer_for("b") == "Yes" == scripts.chosen_for("b")
    scripts.run.previous()  # back at the question: the one that was chosen is marked
    qtbot.waitUntil(lambda: bubble.isVisible() and bubble.answers["Yes"].isChecked())
    scripts.close()
    lines = (tmp_path / "answers" / "ask.jsonl").read_text().splitlines()
    assert [(x["answer"], x["chosen"], x["comment"]) for x in map(json.loads, lines)] == [
        ("No", "No", ""),
        ("No: the letters are too small", "No", "the letters are too small"),
        ("Yes", "Yes", ""),
    ]


def test_an_answer_without_enter_is_kept_when_the_script_is_left(qtbot, window, tmp_path):
    path = tmp_path / "ask.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n[[step]]\nname = "a"\ntitle = "A"\n'
        'text = "Look."\nquestion = "Is it clear?"\n'
    )
    scripts = window.scripts
    scripts.answers_to = tmp_path / "answers"
    win = window.presenters.open()
    assert scripts.open(path)
    scripts.run.cursor.at = "a"
    win.follow()
    qtbot.keyClicks(win.answer, "yes")
    scripts.close()
    assert [a.answer for a in scripts.answers.read()] == ["yes"]


def test_a_cleared_answer_no_longer_counts(qtbot, window, tmp_path):
    path = tmp_path / "ask.toml"
    path.write_text(
        'kind = "guide script"\ntitle = "T"\n[[step]]\nname = "a"\ntitle = "A"\n'
        'text = "Look."\nquestion = "Is it clear?"\n'
    )
    scripts = window.scripts
    scripts.answers_to = tmp_path / "answers"
    win = window.presenters.open()
    assert scripts.open(path)
    scripts.run.cursor.at = "a"
    win.follow()
    qtbot.keyClicks(win.answer, "yes")
    click(qtbot, win.go_on)  # it saves, and stays at the step
    assert scripts.answers.last("a") == "yes" and scripts.run.cursor.at == "a"
    click(qtbot, win.clear)
    assert scripts.answers.last("a") == "" and len(scripts.answers.read()) == 2


def test_what_was_picked_before_is_still_there_and_the_look_is_one_for_all(qtbot, changes):  # noqa: F811
    """The picks of the live reviews are kept under the names they had; those that are fixed now
    are no longer read. The look is one value for the box and for the card in both windows."""
    kept = {"pace": "0.3", "way": "glide", "end": "arrow", "depth": "behind", "small-shows": "face"}
    app_state.remember(picked={**kept, "start": "corners", "blur": "sharp", "settled": ["pace"]})
    w = make_window(qtbot, changes)
    choices = w.guide_display.options
    assert {name: choices.now(name) for name in kept} == kept
    assert choices.now("look") == "rich" and "start" not in choices.spreads
    assert choices.settled == {"pace"}
    win = w.presenters.open()
    choices.pick("look", "calmer")
    assert w.guide_display.leader.look == w.path_panel.control.look == win.path.look == "calmer"
    assert app_state.picked()["look"] == "calmer" and app_state.picked()["way"] == "glide"
    assert "blur" not in app_state.picked()
