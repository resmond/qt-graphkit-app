"""The editor link (D18): the Qt-free dispatcher, discovery, and the socket end to end."""

from __future__ import annotations

import threading

import pytest
from graphkit_core.rpc import discovery

TOKEN = "secret-token"


def test_link_end_to_end(qtbot, tmp_path, monkeypatch):
    """A real socket: the window's tools, a host method and a notification."""
    from graphkit_core.rpc.client import Client
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    root = tmp_path / ".work-items"
    w = MainWindow(sources={}, llms={}, settings=Settings(author="Ada", work_items_dir=str(root)))
    qtbot.addWidget(w)
    w.set_editor_link(True)
    assert w.link.listening and w.link_action.isChecked()
    inst = discovery.for_directory(tmp_path)
    assert inst is not None and inst.socket == w.link.socket_name

    results: dict = {}

    def client():
        try:
            with Client(inst.socket, inst.token, client="test") as c:
                results["hello"] = c.hello
                results["user_tools"] = [t["name"] for t in c.call("tools.list", initiator="user")]
                results["agent_tools"] = [
                    t["name"] for t in c.call("tools.list", initiator="agent")
                ]
                results["create"] = c.tool(
                    "create_work_item", {"title": "From VS Code", "intent": "x"}, "user"
                )
                results["show"] = c.call("view.show", nodes=[])
                c.call("tools.list", initiator="user")  # lets the notification arrive first
                results["notes"] = [n["method"] for n in c.notifications]
        except Exception as exc:  # noqa: BLE001 - reported by the assertions below
            results["error"] = repr(exc)

    t = threading.Thread(target=client)
    t.start()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=10000)
    assert "error" not in results, results.get("error")
    assert results["hello"]["work_items_dir"] == str(root)
    assert "create_work_item" in results["user_tools"]
    assert "fill_job_step" not in results["agent_tools"]  # no builder open: Claude's profile
    assert not results["create"]["is_error"]  # the user's own action: no approval asked
    assert w.work_items.items_box.count() == 2  # the window shows it, selected
    assert w.work_items.current_version().meta["author"] == "Ada"
    assert results["show"] == {"shown": []}
    assert results["notes"] == ["workItems.changed"]
    w.set_editor_link(False)
    assert w.link is None and not inst.path.exists() and not w.link_action.isChecked()


def test_settings_editor_link_round_trip():
    from graphkit_core.settings.store import Settings, SettingsError

    s = Settings.from_mapping({"editor_link": True})
    assert s.editor_link and Settings.from_mapping(s.to_mapping()).editor_link
    with pytest.raises(SettingsError):
        Settings.from_mapping({"editor_link": "yes"})


def test_a_read_only_agent_steers_the_view_and_writes_nothing(qtbot, tmp_path, monkeypatch):
    """The "Read-only MCP" milestone end to end: the MCP bridge with --read-only, over the
    window's editor link, as Claude Code would use it (no graphkit-core: the app alone)."""
    import base64
    import io
    import json

    from graphkit_core.rpc.mcp import Bridge
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    root = tmp_path / ".work-items"
    w = MainWindow(llms={}, settings=Settings(author="Ada", work_items_dir=str(root)))
    qtbot.addWidget(w)
    w.open_source("demo")
    w.set_editor_link(True)
    bridge = Bridge(tmp_path, io.StringIO(), start=None, read_only=True)
    out: dict = {}

    def ask(rid, method, **params):
        return bridge.handle({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})

    def call(rid, tool, **args):
        return ask(rid, "tools/call", name=tool, arguments=args)["result"]

    def agent():
        try:
            out["tools"] = [t for t in ask(1, "tools/list")["result"]["tools"]]
            out["view"] = call(2, "describe_view", limit=5)
            out["show"] = call(3, "show", node_id="PartDesign::Pad")
            out["select"] = call(4, "select", node_ids=["PartDesign::Pad"])
            out["look"] = call(5, "look_at_view", max_side=300)
            out["save"] = call(6, "save_perspective", name="mine")
            out["create"] = call(7, "create_work_item", title="x", intent="y")
        except Exception as exc:  # noqa: BLE001 - reported by the assertions below
            out["error"] = repr(exc)

    t = threading.Thread(target=agent)
    t.start()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=15000)
    bridge.app.drop()
    w.set_editor_link(False)
    assert "error" not in out, out.get("error")
    names = {t["name"] for t in out["tools"]}
    assert {"describe_view", "show", "select", "query", "look_at_view", "list_work_items"} <= names
    assert not names & {"save_perspective", "create_work_item", "save_iteration", "publish_view"}
    hints = {t["name"]: t["annotations"]["readOnlyHint"] for t in out["tools"]}
    assert hints["describe_view"] and not hints["show"]
    for step in ("view", "show", "select", "look"):
        assert not out[step]["isError"], out[step]
    assert json.loads(out["view"]["content"][0]["text"])["source"].startswith("demo")
    assert w.gk.selected == ["PartDesign::Pad"]  # the person sees what the agent selected
    picture = out["look"]["content"][1]
    assert picture["type"] == "image" and base64.b64decode(picture["data"])[:4] == b"\x89PNG"
    for step in ("save", "create"):
        assert out[step]["isError"] and "read-only" in out[step]["content"][0]["text"]
    assert not (root / "perspectives").exists() and w.work_items.items_box.count() <= 1


def test_an_agent_builds_a_walk_through_the_bridge_and_the_trail_says_so(
    qtbot, tmp_path, monkeypatch
):
    """D35 tandem through MCP: an agent's walk edits are marked "agent", the chat's "chat",
    and the agent can read the card the person has open in the backstage window."""
    import io
    import json

    from graphkit_core.rpc.mcp import Bridge
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    w = MainWindow(llms={}, settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    qtbot.waitUntil(lambda: w.gk.schema is not None, timeout=5000)
    backstage = w.show_backstage()
    w.set_editor_link(True)
    bridge = Bridge(tmp_path, io.StringIO(), start=None, read_only=True)
    out: dict = {}

    def call(rid, tool, **args):
        msg = {"jsonrpc": "2.0", "id": rid, "method": "tools/call"}
        result = bridge.handle({**msg, "params": {"name": tool, "arguments": args}})["result"]
        assert not result["isError"], result
        return json.loads(result["content"][0]["text"])

    focus = {"label": "DocumentObjectType", "where": {"name": "PartDesign::Pad"}}

    def agent():
        try:
            out["set"] = call(1, "set_walk", walk={"focus": focus, "steps": []})
            out["change"] = call(
                2, "change_walk", path="steps", value=[{"relationship": "DERIVES_FROM"}]
            )
        except Exception as exc:  # noqa: BLE001 - reported by the assertions below
            out["error"] = repr(exc)

    t = threading.Thread(target=agent)
    t.start()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=15000)
    assert "error" not in out, out.get("error")
    assert w.gk.walk is not None and len(w.gk.walk["steps"]) == 1
    outcome = w.chat.tools.call("change_walk", {"path": "steps[0].cap", "value": 3})
    assert not outcome.is_error, outcome.content
    w.gk.tune("walk.focus.limit", 2)  # the person, in the backstage window
    assert [s.by for s in w.gk.trail.steps if s.op == "tune"] == ["agent", "agent", "chat", ""]
    assert w.gk.driver == ""  # nothing left marked once the calls are over
    backstage.view.select(["walk:step:0"])
    qtbot.waitUntil(lambda: w.gk.open_card == "walk:step:0", timeout=2000)
    qtbot.wait(500)  # the walk's last load lands; the card stays open
    t = threading.Thread(target=lambda: out.update(card=call(3, "describe_open_card")))
    t.start()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=15000)
    assert out["card"]["card"] == "walk:step:0" and "DERIVES_FROM" in out["card"]["title"]
    bridge.app.drop()
    w.set_editor_link(False)
    backstage.close()
