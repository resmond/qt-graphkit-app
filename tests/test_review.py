"""Judging a proposed change in the window (D45): the panel, its steps, the diff beside it, the
verdict that only a person writes, and an agent that walks through it."""

import dataclasses
import json
import subprocess

import pytest
from graphkit_core.review import CHANGE_FIRST, INTRO, REASONS_FIRST
from graphkit_core.settings.store import Settings
from graphkit_core.source_config import BUILTIN
from qt_graphkit._qt import Qt
from test_guide import Agent, start

FILE = """
title = "Say more"
project = "small"
base = "{base}"
head = "{head}"
summary = "One line."
reason = "It **matters**."
[[evidence]]
text = "It says more."
file = "a.cpp"
side = "new"
lines = "2"
[[doubt]]
text = "Too much? <script>no</script>"
file = "a.cpp"
side = "old"
lines = "2"
"""


@pytest.fixture
def changes(tmp_path):
    root, folder = tmp_path / "small", tmp_path / "changes"
    root.mkdir()
    folder.mkdir()

    def git(*args):
        who = ("-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false")
        cmd = ["git", "-C", str(root), *who, *args]
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    heads = []
    for text in ("one\ntwo\nthree\n", "one\ntwo and more\nthree\n"):
        (root / "a.cpp").write_text(text)
        git("add", "-A")
        git("commit", "-qm", "x")
        heads.append(git("rev-parse", "HEAD"))
    (folder / "more.toml").write_text(FILE.format(base=heads[0], head=heads[1]))
    (folder / "broken.toml").write_text('title = "Broken"\n')
    return folder


def make_window(qtbot, changes, **settings):
    from qt_graphkit_app.main import MainWindow

    entry = dataclasses.replace(
        BUILTIN["demo"], checkouts={"small": changes.parent / "small"}, changes=changes
    )
    kept = Settings(author="Ada", work_items_dir=str(changes.parent / ".work-items"), **settings)
    w = MainWindow({"demo": entry}, llms={}, settings=kept)
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    w.open_source("demo")
    w.guide_display.glide_ms = 20
    return w


@pytest.fixture
def window(qtbot, changes):
    return make_window(qtbot, changes)


def pick(window, title="Say more"):
    window.panel_switches["review"].set_shown(True)
    pane = window.review
    pane.list.setCurrentRow([e.title for e in pane.entries].index(title))
    return pane


def click(qtbot, button):
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


def lines(changes):
    return [
        json.loads(x) for f in changes.rglob("*.jsonl") for x in f.read_text().splitlines() if x
    ]


def test_the_way_through_one_change(qtbot, window, changes):
    pane = pick(window)
    assert pane.session.walk.at == INTRO and not window.changes._open()
    assert "Nothing is merged" in pane.intro.toPlainText()
    assert "provisional" in pane.intro.toPlainText()
    seen = []
    for _ in range(5):
        click(qtbot, pane.next)
        seen.append(pane.session.walk.at)
    assert seen == ["Change", "Reason", "Evidence", "Doubt", "Verdict"]
    assert not pane.next.isEnabled() and pane.box.isVisible() and window.changes._open()
    ex = window.changes.windows.current().exhibit
    assert [m.word for m in ex.marks] == ["Evidence 1", "Doubt 1"]
    click(qtbot, pane.buttons["changes-requested"])
    assert not lines(changes) and "note" in pane.message.text()  # it says what is missing
    pane.note.setPlainText("Say less.")
    click(qtbot, pane.buttons["changes-requested"])
    (line,) = lines(changes)
    assert line["verdict"] == "changes-requested" and line["reviewer"] == "Ada"
    assert line["note"] == "Say less." and line["order"] == CHANGE_FIRST
    assert not line["not_seen"] and "play_pen" not in line
    assert "Say less." in pane.page.toPlainText() and pane.note.toPlainText() == ""


def test_nothing_is_marked_before_its_step(qtbot, window):
    pane = pick(window)
    click(qtbot, pane.next)
    assert window.changes.windows.current().exhibit.marks == ()
    click(qtbot, pane.steps["Doubt"])
    assert [m.word for m in window.changes.windows.current().exhibit.marks] == ["Doubt 1"]
    assert "<script>" in pane.page.toPlainText()  # text of the file stays text


def test_the_order_is_remembered_and_changes_midway(qtbot, window, changes):
    pane = pick(window)
    click(qtbot, pane.steps["Evidence"])
    click(qtbot, pane.orders[REASONS_FIRST])
    assert pane.session.walk.at == "Evidence"
    again = make_window(qtbot, changes)
    assert pick(again).session.walk.order == REASONS_FIRST


def test_straight_to_the_verdict_names_what_was_not_seen(qtbot, window, changes):
    pane = pick(window)
    click(qtbot, pane.final)
    assert "You have not seen" in pane.page.toPlainText()
    click(qtbot, pane.buttons["approved"])
    assert lines(changes)[0]["not_seen"] == ["Change", "Reason", "Evidence", "Doubt"]


def test_a_broken_file_and_a_missing_folder_say_so(qtbot, window, tmp_path):
    pane = pick(window, next(e.title for e in window.review.entries if e.subject is None))
    assert pane.session is None and "base" in pane.message.text()
    window.sources["demo"] = dataclasses.replace(window.sources["demo"], changes=None)
    pane.refresh()
    assert "changes =" in pane.message.text() and not pane.judging.isVisible()


def test_properties_give_way_while_the_change_is_on_the_screen(qtbot, window):
    window.apply_settings(dataclasses.replace(window.settings, properties_shown=True))
    pane = pick(window)
    window.gk.select(next(iter(window.gk.graph.nodes)))
    graph = window.graph_widget
    part = graph.properties_card if graph.properties_mode == "floating" else graph.properties_box
    click(qtbot, pane.next)
    assert not part.isVisible()
    window.panel_switches["review"].set_shown(False)
    assert not window.changes.windows.current().isVisible() and part.isVisible()


def test_review_and_lenses_take_turns(window):
    pick(window)
    window.panel_switches["lenses"].set_shown(True)
    assert not window.panel_switches["review"].shown()
    window.panel_switches["review"].set_shown(True)
    assert not window.panel_switches["lenses"].shown()


def test_a_play_pen_says_so_everywhere(qtbot, changes):
    w = make_window(qtbot, changes, play_pen=True, change_colours="colour-blind")
    assert w.play_pen_sign.isVisible() and "PLAY-PEN" in w.windowTitle()
    assert w.changes.windows.colours == "colour-blind" == w.review.colours
    pane = pick(w)
    click(qtbot, pane.final)
    click(qtbot, pane.buttons["approved"])
    assert lines(changes)[0]["play_pen"] is True
    assert w.guide_display.guide.talk.log.extra == {"play_pen": True}
    w.apply_settings(dataclasses.replace(w.settings, play_pen=False))
    assert not w.play_pen_sign.isVisible() and w.guide_display.guide.talk.log.extra == {}


def test_an_agent_walks_through_it_and_the_person_judges(qtbot, window, changes, tmp_path):
    window.set_editor_link(True)
    agent = Agent(qtbot, tmp_path)
    try:
        start(qtbot, window, agent)
        agent.call("guide_press", target="panel.review", want="on")
        agent.call("guide_press", target="review.list:Say more")
        agent.call("guide_press", target="review.order.reasons")
        agent.call("guide_press", target="review.step:Change")
        at = agent.call("guide_point", target="change:a.cpp;new=2", text="More is said here.")
        assert at["at"] == "change:a.cpp;new=2"
        assert "error" not in agent.call("guide_point", target="change:a.cpp;old=2", text="Was.")
        agent.call("guide_press", target="review.final")
        for name in ("approve", "request", "comment"):
            assert "only the person" in agent.call("guide_press", target=f"review.{name}")
        assert not lines(changes)
        out = agent.begin(
            "guide_ask",
            target="review.approve",
            text="Judge it when you are ready.",
            until_verdict=True,
            wait=8,
        )
        qtbot.waitUntil(lambda: window.guide_display.speaking_box.isVisible())
        assert not window.guide_display.speaking_box.buttons
        qtbot.wait(100)
        click(qtbot, window.review.buttons["approved"])
        assert agent.end(out) == {"verdict": "approved", "subject": "more", "note": ""}
        assert not window.guide_display.speaking_box.isVisible()
        assert lines(changes)[0]["order"] == REASONS_FIRST
    finally:
        agent.bridge.app.drop()
        window.set_editor_link(False)


def test_the_list_folds_once_a_change_is_picked(qtbot, window):
    window.panel_switches["review"].set_shown(True)
    pane = window.review
    assert pane.list.isVisible()
    row = [e.title for e in pane.entries].index("Say more")
    at = pane.list.visualItemRect(pane.list.item(row)).center()
    qtbot.mouseClick(pane.list.viewport(), Qt.MouseButton.LeftButton, pos=at)
    qtbot.waitUntil(lambda: not pane.list.isVisible())
    assert pane.folds.line("change").text() == "Change  2 of 2"
    target = window.guide_display.target("review.list:Say more")
    assert target.visible and "folded" in target.note
    click(qtbot, pane.folds.line("change"))
    assert pane.list.isVisible()
