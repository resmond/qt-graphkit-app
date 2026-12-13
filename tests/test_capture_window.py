"""The capture window in the app (D51): where Go sends the line, the keys, what is remembered. The
words are put into the line by the test; nothing records and no server is asked."""

import json

import pytest
from graphkit_core.heard import NOBODY
from graphkit_core.settings.store import Settings
from graphkit_core.talk import HearingConfig
from qt_graphkit._qt import Qt, QtWidgets

from qt_graphkit_app import state


@pytest.fixture
def copied(monkeypatch):
    out = []
    monkeypatch.setattr("qt_graphkit_app.main.copy_text", out.append)
    return out


@pytest.fixture
def w(qtbot, tmp_path, copied):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(llms={}, settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    w.activateWindow()
    return w


def say(w, text, whole=True):
    w.capture._words(text, whole)


def listen(w):
    act = next(a for a in w.findChildren(type(w.talk_action)) if a.text() == "L&isten")
    act.trigger()


def test_it_shows_itself_low_in_the_middle_and_says_why_it_cannot_hear(w, qtbot):
    bar = w.capture_bar
    assert not bar.isVisible()
    listen(w)
    qtbot.wait(20)
    assert bar.isVisible() and bar.width() == 700
    assert abs(bar.geometry().center().x() - 700) <= 1
    gap = w.statusBar().y() - bar.geometry().bottom()
    assert 8 <= gap <= 16
    told = "Cannot hear you: no speech server in the settings"
    assert bar.field.hint == told
    say(w, "Go on.")
    assert bar.said.text() == told and bar.said.isVisible()
    for wide, want in ((2560, 900), (1568, 784)):
        w.resize(wide, 900)
        qtbot.wait(20)
        assert bar.width() == want


def test_go_copies_the_line_and_logs_what_was_heard(w, qtbot, copied):
    bar = w.capture_bar
    say(w, "Show me the second won.")
    qtbot.keyClick(bar.field, Qt.Key.Key_End)
    for _ in "won.":
        qtbot.keyClick(bar.field, Qt.Key.Key_Backspace)
    qtbot.keyClicks(bar.field, "one")
    say(w, "Please")
    assert bar.field.toPlainText() == "Show me the second one Please" and not copied
    qtbot.keyClick(bar.field, Qt.Key.Key_Return)
    assert copied == ["Show me the second one Please"]
    assert bar.field.toPlainText() == "" and bar.field.hint == NOBODY
    entry = json.loads(state.heard_log().read_text())
    assert entry["heard"] == "Show me the second won. Please" and entry["to"] == "clipboard"
    qtbot.waitUntil(lambda: not bar.isVisible(), timeout=9000)


def test_go_answers_a_question_that_expects_words(w, qtbot, copied):
    guide = w.guide_display.guide
    guide.start("A look")
    guide.display.callout_box.answer("choice", "Start")
    guide.ask("Which one?", reply=True)
    say(w, "The second one.")
    qtbot.mouseClick(w.capture_bar.go, Qt.MouseButton.LeftButton)
    assert guide.last_answer == {"reply": "The second one."} and not copied
    guide.ask("Go on?", choices=["Yes", "No"])  # expects a button
    say(w, "Yes.")
    w.capture_bar.go.click()
    assert copied == ["Yes."] and guide.last_answer is None


def test_neither_the_callout_nor_the_talk_panel_covers_it(w, qtbot):
    display, bar = w.guide_display, w.capture_bar
    display.guide.start("A look")
    display.callout_box.answer("choice", "Start")
    w.open_talk_panel()
    display.guide.ask("Which one?", target="talk", reply=True)
    qtbot.waitUntil(display.callout_box.isVisible)
    listen(w)
    qtbot.wait(150)
    for part in (display.callout_box, display.talk_panel):
        assert part.isVisible() and not part.geometry().intersects(bar.geometry())
    high = bar.y()
    display.guide.stop()
    w.talk_action.trigger()
    listen(w)
    qtbot.wait(50)
    assert bar.isVisible() and bar.y() > high  # back at its place


def test_it_stands_above_the_row_of_choices(w, qtbot):
    bar, row = w.capture_bar, w.graph_widget.choices
    listen(w)
    qtbot.wait(50)
    low = bar.y()
    w.graph_widget.set_choices([("a", "Overview", ""), ("b", "Qt in its parts", "")])
    qtbot.wait(50)
    top = row.mapTo(w, row.rect().topLeft()).y()
    assert row.isVisible() and bar.geometry().bottom() < top and bar.y() < low
    w.graph_widget.set_choices([])
    qtbot.wait(50)
    assert bar.y() == low


def test_the_trigger_word_is_the_persons_and_is_remembered(w, qtbot, copied):
    panel, display = w.guide_display.talk_panel, w.guide_display
    w.open_talk_panel()
    assert not panel.trigger.isChecked() and panel.word.text() == "go"
    qtbot.mouseClick(panel.trigger, Qt.MouseButton.LeftButton)
    panel.word.selectAll()
    qtbot.keyClicks(panel.word, "send it")
    qtbot.keyClick(panel.word, Qt.Key.Key_Return)
    assert state.talk()["triggers"]["send"] == {"on": True, "phrase": "send it"}
    panel.word.clear()
    qtbot.keyClick(panel.word, Qt.Key.Key_Return)
    assert panel.word.text() == "send it"  # an empty one will not do
    for name in ("talk.trigger", "talk.trigger.word"):
        assert not display.target(name).safe
    say(w, "Tell me about Part.")
    say(w, "Send it.")
    assert copied == ["Tell me about Part."]
    say(w, "The second won")
    qtbot.keyClicks(w.capture_bar.field, "!")
    say(w, "Send it.")
    assert len(copied) == 1 and w.capture_bar.said.isVisible()
    assert w.capture_bar.said.text() == "You changed the line: press Go"


class Microphone:
    """A recogniser whose words the test says."""

    name = "microphone"

    def available(self):
        return ""

    def start(self, ears):
        self.ears = ears

    def stop(self):
        return False

    def says(self, text):
        self.ears.hearing()
        self.ears.working()
        self.ears.heard(text)


def test_an_offer_is_answered_by_voice_and_a_verdict_is_not(w, qtbot, copied):
    display = w.guide_display
    guide, panel, box = display.guide, display.talk_panel, display.callout_box
    guide.talk.recogniser = mic = Microphone()
    w.open_talk_panel()
    assert not panel.answers.isChecked() and not display.target("talk.answers").safe
    listen(w)
    guide.start("The overview")
    mic.says("Yes.")
    assert guide.state == "offered" and w.capture.line.shown == "Yes."  # off at first
    w.capture.discard()
    tall = box.height()
    qtbot.mouseClick(panel.answers, Qt.MouseButton.LeftButton)
    assert state.talk()["triggers"]["answer"] == {"on": True}
    assert box.aloud.isVisible() and "yes" in box.aloud.text() and box.height() > tall
    assert not box.geometry().intersects(w.capture_bar.geometry())
    mic.says("Yes.")
    assert guide.state == "driving" and w.capture_bar.field.hint == "Yes: Start"
    assert not box.aloud.isVisible() and "Start" in box.said.text()
    got = []
    guide.ask("What do you say?", until_verdict=True, choices=["Approve", "Skip"]).then(
        lambda r, e: got.append(r)
    )
    for said in ("Approve.", "Skip."):
        mic.says(said)
        assert w.capture.line.shown == said
        w.capture.discard()
    assert guide.asking and not got and not copied
    guide.take_back()
    guide.ask("Ready?").then(lambda r, e: got.append(r))
    mic.says("Next.")
    assert got[-1] == {"answer": "Next"} and w.capture_bar.field.hint == "Next"


def test_words_that_may_change_are_fainter_and_the_cursor_stays(w, qtbot):
    field = w.capture_bar.field
    say(w, "the pump stops now", False)
    assert field._tail == 14
    (faint,) = field.extraSelections()
    solid, back = field.palette().text().color(), w.capture_bar.palette().window().color()
    shade = faint.format.foreground().color().lightness()
    assert min(abs(shade - solid.lightness()), abs(shade - back.lightness())) > 60
    say(w, "the pump stops when it", False)
    assert w.capture.line.text == "the pump stops"
    qtbot.keyClicks(field, "!")  # at the end of the settled words
    assert field.toPlainText() == "the pump stops! when"
    cursor = field.textCursor()
    cursor.setPosition(3)
    field.setTextCursor(cursor)
    say(w, "the pump stops when it is empty")
    assert field.toPlainText() == "the pump stops! when it is empty"
    assert field.textCursor().position() == 3 and not field.extraSelections()


def test_a_long_line_shows_its_end(w, qtbot):
    field = w.capture_bar.field
    say(w, "a long remark " * 20, False)
    bar = field.horizontalScrollBar()
    assert bar.maximum() > 0 and bar.value() == bar.maximum()
    assert field.height() < 60


def test_escape_discards_without_asking(w, qtbot, copied):
    listen(w)
    say(w, "Nonsense.")
    qtbot.keyClick(w.capture_bar.field, Qt.Key.Key_Escape)
    assert w.capture_bar.isVisible() and w.capture_bar.field.toPlainText() == ""
    qtbot.keyClick(w.capture_bar.field, Qt.Key.Key_Escape)
    assert not w.capture_bar.isVisible() and not copied and not state.heard_log().exists()


def test_the_server_is_the_settings_and_an_agent_may_not_press_go(w):
    from dataclasses import replace

    talk = w.guide_display.guide.talk
    assert talk.recogniser.available() == "no speech server in the settings"
    w.apply_settings(replace(w.settings, hearing=HearingConfig("speech-box", "cat")))
    assert talk.recogniser.available() == "" and not talk.listens
    for name in ("go", "microphone", "discard"):
        assert not w.guide_display.target(f"capture.{name}").safe
    assert isinstance(w.capture_bar.parentWidget(), QtWidgets.QMainWindow)
