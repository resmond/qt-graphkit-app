"""The editor link (D18): the Qt-free dispatcher, discovery, and the socket end to end."""

from __future__ import annotations

import threading

import pytest
from graphkit_core.rpc import discovery

TOKEN = "secret-token"


def test_link_end_to_end(qtbot, tmp_path, monkeypatch):
    """A real socket: the window's tools, a host method and a notification."""
    from graphkit_core.rpc.client import Client

    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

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
    from qt_graphkit_app.settings.store import Settings, SettingsError

    s = Settings.from_mapping({"editor_link": True})
    assert s.editor_link and Settings.from_mapping(s.to_mapping()).editor_link
    with pytest.raises(SettingsError):
        Settings.from_mapping({"editor_link": "yes"})
