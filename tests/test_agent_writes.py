"""Claude Code's writes in the app (milestone Approved writes): shown, listed, not asked again."""

from __future__ import annotations

import threading

from graphkit_core.agent_writes import AgentWrites
from graphkit_core.settings.store import Settings
from graphkit_core.work_items import WorkItemStore


def _window(qtbot, root):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(sources={}, llms={}, settings=Settings(author="Ada", work_items_dir=str(root)))
    qtbot.addWidget(w)
    return w


def test_present_write_shows_the_core_line(qtbot, tmp_path):
    w = _window(qtbot, tmp_path / ".work-items")
    entry = {
        "at": "2026-12-22T10:00:00Z",
        "tool": "create_work_item",
        "who": "Claude Code (MCP bridge)",
        "args": {"title": "Pad"},
    }
    assert w.presenter.methods()["present.write"](entry) == {"shown": True}
    assert w.statusBar().currentMessage() == 'Claude Code (MCP bridge) wrote create_work_item "Pad"'
    w.presenter.write({**entry, "error": "no room"})
    assert w.statusBar().currentMessage().endswith("(failed: no room)")


def test_the_list_reads_the_core_log_and_opens_the_work_item(qtbot, tmp_path):
    root = tmp_path / ".work-items"
    item = WorkItemStore(root).create("Pad callers", author="Ada").item_id
    writes = AgentWrites(root)  # the core's log, as the core keeps it (user's state directory)
    writes.record(writes.entry("list_tags", {}, "Claude Code (MCP bridge)"))
    writes.record(writes.entry("save_iteration", {"id": item}, "Claude Code (MCP bridge)"))
    w = _window(qtbot, root)
    w.work_items.clear_selection()
    w.agent_writes.open()
    table = w.agent_writes.table
    assert table.topLevelItemCount() == 2
    newest = table.topLevelItem(0)
    assert newest.text(1) == f"Claude Code (MCP bridge) wrote save_iteration in {item}"
    assert newest.text(2) == item
    table.setCurrentItem(newest)
    assert w.work_items.current_item_id() == item
    w.agent_writes.close()


def test_host_agent_writes_over_the_link_are_kept_and_others_not(qtbot, tmp_path, monkeypatch):
    from graphkit_core.rpc.client import Client

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    root = tmp_path / ".work-items"
    w = _window(qtbot, root)
    w.set_editor_link(True)
    out: dict = {}

    def client():
        try:
            with Client(w.link.socket_name, w.link.dispatcher.token, client="test") as c:
                out["user"] = c.tool("create_work_item", {"title": "Mine", "intent": "x"}, "user")
                out["read"] = c.tool("list_work_items", {}, "host-agent")
                out["agent"] = c.tool(
                    "create_work_item", {"title": "Pad", "intent": "y"}, "host-agent"
                )
        except Exception as exc:  # noqa: BLE001 - reported by the assertions below
            out["error"] = repr(exc)

    t = threading.Thread(target=client)
    t.start()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=10000)
    assert "error" not in out, out.get("error")
    assert not out["agent"]["is_error"], out["agent"]
    kept = AgentWrites(root).recent()
    assert [(e["tool"], e["who"], e["args"]["title"]) for e in kept] == [
        ("create_work_item", "Claude Code (MCP bridge)", "Pad")
    ]
    assert w.statusBar().currentMessage() == 'Claude Code (MCP bridge) wrote create_work_item "Pad"'
    w.set_editor_link(False)


def test_the_core_sends_its_own_writes_to_the_window(qtbot, tmp_path, monkeypatch):
    """End to end: the core's agent_wrote reaches the window as present.write."""
    from graphkit_core import sidecar
    from graphkit_core.rpc.server import SocketServer
    from graphkit_core.tools import ToolOutcome

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    root = tmp_path / ".work-items"
    w = _window(qtbot, root)
    w.set_editor_link(True)
    core = sidecar.Core(root, Settings(author="Ada"))
    core.server = SocketServer(core.dispatcher, str(root))
    core.server.start()
    core.presenter.poll = 0.05
    core.presenter.start()
    try:
        qtbot.waitUntil(lambda: core.presenter.connected, timeout=5000)
        core.agent_wrote("create_work_item", {"title": "Pad", "intent": "y"}, ToolOutcome("{}"))
        qtbot.waitUntil(
            lambda: (
                w.statusBar().currentMessage()
                == 'Claude Code (MCP bridge) wrote create_work_item "Pad"'
            ),
            timeout=3000,
        )
        assert len(AgentWrites(root).recent()) == 1  # one log, read by both
    finally:
        core.presenter.stop()
        core.server.stop()
        w.set_editor_link(False)
