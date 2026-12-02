"""chat/: tools, the GUI-thread tool bridge, the session worker and the widget (no network)."""

import threading

import pytest
from qt_graphkit._qt import Qt, QtCore

from qt_graphkit_app.chat import (
    ChatSession,
    ChatWidget,
    DirectTools,
    EchoBackend,
    Failed,
    Finished,
    TextDelta,
    ToolBox,
    ToolOutcome,
    ToolSpec,
)

TIMEOUT = 5000  # ms


def add(a: int, b: int) -> int:
    return a + b


def boom() -> None:
    raise ValueError("no")


ADD = ToolSpec("add", "Add two numbers.", add, {"type": "object"})
BOOM = ToolSpec("boom", "Always fails.", boom)


# ---- tools (no Qt) ---------------------------------------------------------------------
def test_direct_tools_run_handlers_and_report_errors():
    tools = DirectTools([ADD, BOOM])
    assert [s.name for s in tools.specs] == ["add", "boom"]
    assert tools.call("add", {"a": 2, "b": 3}) == ToolOutcome("5")
    assert tools.call("boom", {}) == ToolOutcome("ValueError: no", is_error=True)
    assert tools.call("nope", {}).is_error
    assert tools.call("add", {"a": 1}).is_error  # missing argument: an error, not a crash


def test_results_are_text_for_the_model():
    listing = ToolSpec("ids", "", lambda: ["a", "b"])
    nothing = ToolSpec("none", "", lambda: None)
    tools = DirectTools([listing, nothing])
    assert tools.call("ids", {}).content == '["a", "b"]'
    assert tools.call("none", {}).content == "ok"


# ---- bridge ----------------------------------------------------------------------------
def test_toolbox_runs_handlers_on_the_gui_thread(qtbot):
    gui = threading.current_thread()
    ran_on = []
    spec = ToolSpec("where", "", lambda: ran_on.append(threading.current_thread()))
    box = ToolBox([spec])
    seen = []
    box.called.connect(lambda name, args, outcome: seen.append((name, outcome)))
    result = {}

    def worker():
        result["outcome"] = box.call("where", {})

    t = threading.Thread(target=worker)
    t.start()
    qtbot.waitUntil(lambda: "outcome" in result, timeout=TIMEOUT)
    t.join()
    assert ran_on == [gui]
    assert result["outcome"] == ToolOutcome("ok")
    assert seen == [("where", ToolOutcome("ok"))]


def test_approval_needed_and_refused_without_an_approver(qapp):
    calls = []
    risky = ToolSpec("risky", "Changes things.", lambda: calls.append(1), needs_approval=True)
    box = ToolBox([risky])
    assert box.call("risky", {}).is_error and calls == []
    box.approver = lambda spec, args: False
    assert box.call("risky", {}).is_error and calls == []
    box.approver = lambda spec, args: spec.name == "risky"
    assert box.call("risky", {}) == ToolOutcome("ok") and calls == [1]


def test_close_releases_a_waiting_worker(qapp):
    box = ToolBox([ADD])
    result = {}
    t = threading.Thread(target=lambda: result.update(o=box.call("add", {"a": 1, "b": 1})))
    t.start()  # the GUI thread does not process events here, so the call waits
    while not box._pending:
        threading.Event().wait(0.01)
    box.close()
    t.join(timeout=2)
    assert not t.is_alive()
    assert result["o"].is_error
    assert box.call("add", {"a": 1, "b": 1}) == ToolOutcome("2")  # GUI thread: still direct


# ---- session ---------------------------------------------------------------------------
@pytest.fixture
def session(qtbot):
    s = ChatSession(EchoBackend(delay=0), ToolBox([ADD, BOOM]))
    events = []
    s.event.connect(events.append)
    s.events = events
    yield s
    s.shutdown()


def reply_text(events):
    return "".join(e.text for e in events if isinstance(e, TextDelta))


def test_session_streams_a_reply(qtbot, session):
    assert session.send("hello graph world")
    assert session.busy
    assert not session.send("again")  # one reply at a time
    qtbot.waitUntil(lambda: not session.busy, timeout=TIMEOUT)
    assert reply_text(session.events) == "hello graph world"
    assert session.events[-1] == Finished("done")


def test_backend_calls_a_tool_through_the_bridge(qtbot, session):
    session.send('/call add {"a": 2, "b": 40}')
    qtbot.waitUntil(lambda: not session.busy, timeout=TIMEOUT)
    assert reply_text(session.events) == "42"


def test_stop_ends_the_reply(qtbot):
    s = ChatSession(EchoBackend(delay=0.05), ToolBox())
    events = []
    s.event.connect(events.append)
    s.send(" ".join(["word"] * 200))
    qtbot.waitUntil(lambda: any(isinstance(e, TextDelta) for e in events), timeout=TIMEOUT)
    s.stop()
    qtbot.waitUntil(lambda: not s.busy, timeout=TIMEOUT)
    assert events[-1] == Finished("stopped")
    assert reply_text(events).count("word") < 200
    s.shutdown()


def test_reset_drops_the_old_reply_and_history(qtbot):
    backend = EchoBackend(delay=0.05)
    s = ChatSession(backend, ToolBox())
    events = []
    s.event.connect(events.append)
    s.send(" ".join(["old"] * 100))
    s.reset()
    assert not s.busy
    qtbot.waitUntil(lambda: backend.history == [], timeout=TIMEOUT)
    s.send("new")
    qtbot.waitUntil(lambda: not s.busy, timeout=TIMEOUT)
    assert "old" not in reply_text(events)
    assert reply_text(events) == "new"
    s.shutdown()


class Broken:
    title = "Broken"

    def send(self, prompt, tools, cancel):
        yield TextDelta("partial")
        raise ConnectionError("server went away")

    def reset(self):
        pass


def test_a_backend_exception_becomes_failed(qtbot):
    s = ChatSession(Broken(), ToolBox())
    events = []
    s.event.connect(events.append)
    s.send("hi")
    qtbot.waitUntil(lambda: not s.busy, timeout=TIMEOUT)
    assert events == [TextDelta("partial"), Failed("ConnectionError: server went away")]
    s.shutdown()


# ---- widget ----------------------------------------------------------------------------
@pytest.fixture
def chat(qtbot):
    w = ChatWidget(EchoBackend(delay=0), ToolBox([ADD, BOOM]))
    qtbot.addWidget(w)
    return w


def test_widget_shows_prompt_reply_and_tool_calls(qtbot, chat):
    chat.prompt.setPlainText("hi there")
    assert chat.submit()
    assert chat.prompt.toPlainText() == ""
    qtbot.waitUntil(lambda: not chat.session.busy, timeout=TIMEOUT)
    chat.prompt.setPlainText("/call boom {}")
    chat.submit()
    qtbot.waitUntil(lambda: not chat.session.busy, timeout=TIMEOUT)
    lines = chat.transcript_text().splitlines()
    assert lines[:2] == ["You: hi there", "Echo (no model): hi there"]
    assert "-> boom(): ValueError: no" in lines
    assert chat.send_button.isEnabled() and not chat.stop_button.isEnabled()


def test_enter_sends_and_shift_enter_does_not(qtbot, chat):
    chat.prompt.setPlainText("line one")
    qtbot.keyClick(chat.prompt, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    assert "line one" in chat.prompt.toPlainText()  # new line, nothing sent
    qtbot.keyClick(chat.prompt, Qt.Key.Key_Return)
    assert chat.prompt.toPlainText() == ""
    qtbot.waitUntil(lambda: not chat.session.busy, timeout=TIMEOUT)
    assert "You: line one" in chat.transcript_text()


def test_widget_asks_before_an_approval_tool(qtbot, monkeypatch):
    asked = []
    risky = ToolSpec("risky", "Changes things.", lambda: "done", needs_approval=True)
    w = ChatWidget(EchoBackend(delay=0), ToolBox([risky]))
    qtbot.addWidget(w)
    monkeypatch.setattr(w, "ask_approval", lambda spec, args: asked.append(spec.name) or True)
    w.tools.approver = w.ask_approval
    w.prompt.setPlainText("/call risky {}")
    w.submit()
    qtbot.waitUntil(lambda: not w.session.busy, timeout=TIMEOUT)
    assert asked == ["risky"]
    assert "-> risky(): done" in w.transcript_text()


def test_plain_text_only(qtbot, chat):
    chat.prompt.setPlainText("<b>not bold</b>")
    chat.submit()
    qtbot.waitUntil(lambda: not chat.session.busy, timeout=TIMEOUT)
    assert "<b>not bold</b>" in chat.transcript_text()


def test_session_works_from_a_qobject_parent(qapp):
    parent = QtCore.QObject()
    s = ChatSession(EchoBackend(), DirectTools(), parent=parent)
    assert s.parent() is parent
    s.shutdown()
