"""Guided display in the window: an agent drives it through the MCP bridge, over the editor
link, while the person clicks; and what Show in view does for a lens."""

import io
import json
import threading

import pytest
from graphkit_core.guide import DRIVING, IDLE, PAUSED, STOPPED
from graphkit_core.rpc.mcp import Bridge
from graphkit_core.settings.store import Settings
from qt_graphkit._qt import Qt


@pytest.fixture
def window(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    w = MainWindow(llms={}, settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    w.open_source("demo")
    w.guide_display.glide_ms = 20
    w.set_editor_link(True)
    yield w
    w.set_editor_link(False)


class Agent:
    """Claude Code's side: the bridge, called from a thread while the window's events run."""

    def __init__(self, qtbot, directory):
        self.qtbot = qtbot
        self.bridge = Bridge(directory, io.StringIO(), start=None, read_only=True)

    def begin(self, name, **args):
        out = {}

        def call():
            msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call"}
            msg["params"] = {"name": name, "arguments": args}
            try:
                result = self.bridge.handle(msg)["result"]
                out["text"] = result["content"][0]["text"]
                out["error"] = result["isError"]
                out["blocks"] = result["content"]
            except Exception as exc:  # noqa: BLE001 - shown by the assertion that reads it
                out["text"], out["error"] = repr(exc), True

        threading.Thread(target=call, daemon=True).start()
        return out

    def end(self, out):
        self.qtbot.waitUntil(lambda: "error" in out, timeout=10000)
        return out["text"] if out["error"] else json.loads(out["text"])

    def call(self, name, **args):
        return self.end(self.begin(name, **args))


@pytest.fixture
def agent(qtbot, window, tmp_path):
    a = Agent(qtbot, tmp_path)
    yield a
    a.bridge.app.drop()


def press(qtbot, window, choice):
    box = window.guide_display.speaking_box
    qtbot.waitUntil(lambda: choice in box.buttons, timeout=5000)
    qtbot.mouseClick(box.buttons[choice], Qt.MouseButton.LeftButton)


def start(qtbot, window, agent):
    out = agent.begin("guide_start", title="Lenses", why="to try it", wait=8)
    press(qtbot, window, "Start")
    assert agent.end(out) == {"started": True}


def test_an_agent_shows_the_lenses_panel_and_the_person_answers(qtbot, window, agent):
    start(qtbot, window, agent)
    assert agent.call("guide_press", target="panel.lenses", want="on")["checked"] is True
    assert window.panel_switches["lenses"].shown()
    assert agent.call("guide_press", target="panel.lenses", want="on")["already"] == "on"
    out = agent.begin("guide_ask", text="Do you see it?", target="lenses.list", choices=["Yes"])
    press(qtbot, window, "Yes")
    assert agent.end(out) == {"answer": "Yes"}
    assert agent.call("guide_stop")["state"] == IDLE


def test_what_saves_is_the_persons(qtbot, window, agent):
    display = window.guide_display
    for name in ("lenses.accept", "lenses.reject", "lenses.correct", "lenses.new", "lenses.note"):
        assert not display.target(name).safe, name
    start(qtbot, window, agent)
    window.panel_switches["lenses"].set_shown(True)
    assert "only the person" in agent.call("guide_press", target="lenses.new")
    assert "only the person" in agent.call("guide_press", target="lenses.new")


def test_paused_or_stopped_an_agent_keeps_its_hands_off_the_view(qtbot, window, agent):
    guide = window.guide_display.guide
    start(qtbot, window, agent)
    qtbot.keyClick(window.work_items, Qt.Key.Key_A)
    assert guide.state == PAUSED
    assert "Paused" in agent.call("show", node_id="PartDesign::Pad")
    assert "Paused" in agent.call("guide_point", text="hello")
    out = agent.begin("guide_answer", wait=8)
    qtbot.wait(100)
    qtbot.mouseClick(window.guide_display.marker_bar.carry_on, Qt.MouseButton.LeftButton)
    assert agent.end(out) == {"carry_on": True} and guide.state == DRIVING
    qtbot.mouseClick(window.guide_display.marker_bar.stop, Qt.MouseButton.LeftButton)
    assert guide.state == STOPPED
    assert "stopped" in agent.call("show", node_id="PartDesign::Pad")
    assert "error" not in agent.call("describe_view")  # it may still read


def test_a_press_is_the_agents_step_in_the_trail(qtbot, window, agent):
    start(qtbot, window, agent)
    before = len(window.gk.trail)
    node = next(iter(window.gk.graph.nodes))
    made = []
    window.gk.on_selection(lambda _ids: made.append(window.gk.driver))
    agent.call("guide_press", target=f"node:{node}")
    assert window.gk.selected == [node] and "agent" in made
    assert window.gk.driver == "" and len(window.gk.trail) >= before


def test_the_whole_window_as_a_picture(window, agent):
    out = agent.begin("guide_look", max_side=600)
    agent.qtbot.waitUntil(lambda: "error" in out, timeout=10000)
    assert not out["error"] and out["blocks"][1]["type"] == "image"


def test_an_agent_hears_what_the_person_sends(qtbot, window, agent):
    from graphkit_core.heard import NOBODY

    capture, guide = window.capture, window.guide_display.guide

    def go(text):
        capture.edited(text)
        capture.go()

    go("Hello?")
    assert capture.hint == NOBODY
    hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
    agent.bridge.handle(hello | {"params": {"clientInfo": {"name": "claude-code"}}})
    out = agent.begin("guide_heard", wait=8)
    qtbot.waitUntil(lambda: guide.heard.listening, timeout=5000)
    capture.note = ""
    assert capture.hint == "Speak, or type. Claude is listening."
    guide.marks.add("panel.lenses", "Lenses")
    go("Tell me about part number one.")
    assert (
        capture.hint == "Sent to Claude, waiting for an answer" and window.capture_bar.isVisible()
    )
    got = agent.end(out)
    assert got["said"] == "Tell me about part number one." and got["time"]
    assert got["marks"] == [{"number": 1, "target": "panel.lenses", "title": "Lenses"}]
    assert got["view"]["shows"] == "graph"
    assert "guide_start" in agent.call("guide_point", text="Here.")  # hearing allows no more
    out = agent.begin("guide_start", title="Part one", wait=8)
    press(qtbot, window, "Start")
    agent.end(out)
    assert not capture.outlet.status
    go("And the second?")  # it does not wait at this moment: kept
    assert capture.outlet.status and agent.call("guide_heard", wait=1)["said"] == "And the second?"
    agent.bridge.app.drop()
    qtbot.waitUntil(lambda: not guide.heard.listening, timeout=5000)


def test_closing_the_link_ends_the_guide(qtbot, window, agent):
    start(qtbot, window, agent)
    window.set_editor_link(False)
    assert window.guide_display.guide.state == IDLE
    assert not window.guide_display.marker_bar.isVisible()


def test_the_apps_own_chat_is_not_offered_the_guide_yet(window):
    assert not [s.name for s in window.toolbox.all_specs if s.name.startswith("guide_")]


def test_show_in_view_shows_the_members_alone(window):
    assert len(window.gk.graph.nodes) > 2
    window.show_lens_members(["PartDesign::Pad", "no::such"])
    assert list(window.gk.graph.nodes) == ["PartDesign::Pad"] and not window.gk.selected
    text = window.graph_widget.status.text()
    assert text.startswith("1 member of") and text.endswith("not in this source: 1")


def test_an_agent_reads_and_shows_code_over_the_link(qtbot, window, agent, tmp_path):
    from graphkit_core.exhibit import Origin, code_exhibit

    out = agent.call("exhibit_look")
    assert out["open"] == []
    said = agent.call("exhibit_show", node="PartDesign::Pad")  # the demo has no files
    assert "no source text" in str(said)
    code = [f"line {n}" for n in range(1, 61)]
    window.code.desk.show(code_exhibit(code, Origin("a.py", 20, 30, "f", "demo", "abc1234")))
    out = agent.call("exhibit_show", place="lines=25")
    assert out["exhibit"] == 1 and out["lines"] == "lines=20-30"
    assert "line 25" in agent.call("exhibit_read", place="lines=25")["text"]
    start(qtbot, window, agent)
    assert agent.call("guide_point", target="code:lines=25", text="here")["at"] == "code:lines=25"
    qtbot.keyClick(window.work_items, Qt.Key.Key_A)  # the person does something: hands off the view
    assert window.guide_display.guide.state == PAUSED
    assert "Paused" in str(agent.call("exhibit_show", place="lines=40"))
    assert agent.call("exhibit_look")["person_sees"]["in_view"]  # looking goes on
