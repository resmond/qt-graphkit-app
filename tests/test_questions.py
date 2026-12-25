"""A question from the assistant waits for the person (D80): the case of 2026-12-23, when a save
waited three minutes for an answer nobody knew was wanted."""

import json
import re
import threading
from pathlib import Path

import pytest
from graphkit_core.messages import SIGN
from graphkit_core.rpc import discovery
from graphkit_core.rpc.client import Client
from graphkit_core.tools import ToolSpec, Words
from qt_graphkit._qt import Qt, QtWidgets

import qt_graphkit_app
from qt_graphkit_app.main import MainWindow

TIMEOUT = 10_000
RAN: list = []


@pytest.fixture
def w(qtbot, tmp_path, monkeypatch):
    RAN.clear()
    monkeypatch.setenv("QT_GRAPHKIT_WORK_ITEMS_DIR", str(tmp_path / "items"))
    window = MainWindow()
    window.toolbox.add(
        ToolSpec(
            "keep_it",
            "Keeps it.",
            lambda name: RAN.append(name) or f"kept {name}",
            {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
            needs_approval=True,
            words=lambda a: Words(f"Keep {a['name']}?", "Keep it"),
        )
    )
    window.toolbox.available = None
    window._link_offered = lambda spec, who: True
    window.use_chat_backend("echo")
    qtbot.addWidget(window)
    window.resize(1300, 700)
    window.show()
    window.now = 0.0
    window.approvals.clock = window.question_card.clock = lambda: window.now
    yield window
    window.close()


def say(w, name="it"):
    w.chat.prompt.setPlainText(f'/call keep_it {{"name": "{name}"}}')
    assert w.chat.submit()


def asked(w, qtbot):
    qtbot.waitUntil(lambda: bool(w.approvals.waiting), timeout=TIMEOUT)
    return w.approvals.first


def done(w, qtbot):
    qtbot.waitUntil(lambda: not w.chat.session.busy, timeout=TIMEOUT)


def test_the_question_is_in_sight_waits_and_a_yes_runs_it_once(w, qtbot):
    w.panel_switches["chat"].set_shown(False)
    say(w)
    q = asked(w, qtbot)
    chat, card = w.panel_switches["chat"].button, w.question_card
    assert card.isVisible() and card.asks.text() == "Keep it?" and card.yes.text() == "Keep it"
    [item] = w.bottom_bar.findChildren(QtWidgets.QToolButton, "question-item")
    assert item.isVisible() and item.text() == "1 question waiting"
    assert chat.level == "waiting" and chat.toolTip().endswith("1 question waiting")
    assert "Waiting for your answer: Keep it?" in w.chat.transcript_text()
    w.now = 3600.0
    w.approvals.expire()
    assert q.state == "waiting" and w.chat.session.busy and not RAN
    qtbot.mouseClick(card.yes, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(card.yes, Qt.MouseButton.LeftButton)
    done(w, qtbot)
    assert RAN == ["it"] and card.isHidden() and item.isHidden()
    assert "You said yes: Keep it?" in w.chat.transcript_text()
    assert chat.level == "news"  # the reply ended while the chat was hidden
    w.panel_switches["chat"].set_shown(True)
    assert chat.level == ""


def test_the_window_goes_on_meanwhile_and_enter_answers_nothing(w, qtbot):
    w.panel_switches["chat"].set_shown(True)
    say(w)
    q = asked(w, qtbot)
    w.now = 10.0
    w.panel_switches["cypher"].set_shown(True)
    w.chat.prompt.setFocus()
    qtbot.keyClicks(w.chat.prompt, "more")
    qtbot.keyClick(w.chat.prompt, Qt.Key.Key_Return)
    assert q.state == "waiting" and "more" in w.chat.prompt.toPlainText()
    assert w.panel_switches["cypher"].shown() and QtWidgets.QApplication.activeModalWidget() is None


@pytest.mark.parametrize("how", ["stop", "clear", "model"])
def test_whoever_waited_is_gone_and_so_is_the_question(w, qtbot, how):
    say(w)
    q = asked(w, qtbot)
    w.now = 10.0
    if how == "stop":
        w.chat.stop_button.click()
    elif how == "clear":
        w.chat.clear_button.click()
    else:
        w.use_chat_backend("echo")
    assert q.state == "withdrawn" and w.question_card.isHidden()
    assert not w.approvals.reply(q, True)  # a click at that very moment
    done(w, qtbot)
    qtbot.wait(20)
    assert not RAN and not w.toolbox._pending
    say(w, "again")  # and the chat goes on
    w.approvals.reply(asked(w, qtbot), True)
    done(w, qtbot)
    assert RAN == ["again"]


def test_closing_the_window_lets_the_chats_worker_go(w, qtbot):
    say(w)
    q = asked(w, qtbot)
    w.close()
    assert q.state == "withdrawn" and not RAN
    qtbot.waitUntil(lambda: not w.toolbox._pending, timeout=TIMEOUT)


# ---- over the editor link --------------------------------------------------------------------
class Caller(threading.Thread):
    def __init__(self, w, name="it", timeout=30.0) -> None:
        super().__init__(daemon=True)
        [self.link] = [i for i in discovery.instances() if i.socket == w.link.socket_name]
        self.item, self.timeout, self.out, self.client = name, timeout, None, None
        self.start()

    def run(self) -> None:
        with Client(self.link.socket, self.link.token, timeout=self.timeout) as self.client:
            try:
                self.out = self.client.tool("keep_it", {"name": self.item}, "agent")
            except TimeoutError:
                self.out = "gave up"


def test_three_at_once_are_answered_one_by_one(w, qtbot):
    w.set_editor_link(True)
    callers = []
    for i in range(3):
        callers.append(Caller(w, f"n{i}"))
        qtbot.waitUntil(lambda n=i + 1: len(w.approvals.waiting) == n, timeout=TIMEOUT)
    assert "editor link" in w.question_card.who.text()
    for i, button in enumerate((w.question_card.yes, w.question_card.no, w.question_card.yes)):
        assert w.question_card.asks.text() == f"Keep n{i}?"
        w.now += 1
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda c=callers[i]: c.out is not None, timeout=TIMEOUT)
    assert RAN == ["n0", "n2"]
    assert [c.out["is_error"] for c in callers] == [False, True, False]


def test_a_client_that_gives_up_or_leaves_or_says_nothing(w, qtbot):
    w.set_editor_link(True)
    caller = Caller(w, timeout=0.3)
    q = asked(w, qtbot)
    qtbot.waitUntil(lambda: q.state == "withdrawn", timeout=TIMEOUT)
    assert "Withdrawn" in w.graph_widget.status.said()
    caller.join(5)
    caller = Caller(w)
    q = asked(w, qtbot)
    caller.client._sock.shutdown(2)  # it is killed
    qtbot.waitUntil(lambda: q.state == "withdrawn", timeout=TIMEOUT)
    Caller(w)
    q = asked(w, qtbot)
    w.now += 601
    w.approvals.expire()
    assert q.state == "withdrawn" and not RAN


# ---- words and messages ------------------------------------------------------------------------
def test_every_tool_that_asks_has_words(w):
    without = [s.name for s in w.toolbox.all_specs if s.needs_approval and s.words is None]
    assert not without


def test_no_question_has_a_button_that_says_yes_no_or_ok():
    src = Path(qt_graphkit_app.__file__).parent
    for path in src.rglob("*.py"):
        text = path.read_text()
        assert "QMessageBox.question(" not in text, path
        assert not re.search(r"StandardButton\.(Yes|No|Ok)\b", text), path


def test_a_failure_is_still_there_after_a_report_passed(w, qtbot):
    status = w.graph_widget.status
    status.messages.clock = lambda: w.now
    w.say("problem", "Journey: no such file", "journey")
    w.say("report", "Saved it", ms=20)
    assert status.said() == "Saved it"
    qtbot.waitUntil(lambda: status.said() != "Saved it", timeout=TIMEOUT)
    w.now = 60
    assert status.said() == f"{SIGN} Journey: no such file"
    w.say("report", "Journey one: 2 guesses", "journey", ms=20)
    qtbot.waitUntil(lambda: status.said() == "", timeout=TIMEOUT)


def test_the_card_stands_aside_for_what_is_open_at_the_right(w, qtbot):
    w.resize(1000, 800)
    w.view_card.click()
    say(w)
    asked(w, qtbot)
    qtbot.wait(50)
    card, view = w.question_card.geometry(), w.view_card.panel.geometry()
    assert not card.intersects(view) and w.rect().contains(card)
    assert card.bottom() < w.statusBar().y()
    assert json.dumps(w.question_card.question.args) == '{"name": "it"}'
