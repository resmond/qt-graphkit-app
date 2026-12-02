"""The editor link (D18): the Qt-free dispatcher, discovery, and the socket end to end."""

from __future__ import annotations

import json
import os
import threading

import pytest

from qt_graphkit_app.chat.tools import ToolSpec
from qt_graphkit_app.rpc import discovery
from qt_graphkit_app.rpc.protocol import (
    METHOD_NOT_FOUND,
    NOT_AUTHENTICATED,
    PARSE_ERROR,
    PROTOCOL,
    PROTOCOL_MISMATCH,
    Dispatcher,
    Session,
)

TOKEN = "secret-token"


def _specs():
    return [
        ToolSpec(
            "echo",
            "say it back",
            lambda text: {"said": text},
            {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
            group="graph",
        ),
        ToolSpec(
            "write", "change something", lambda: "written", needs_approval=True, group="work-items"
        ),
        ToolSpec("hidden", "not for agents", lambda: "x", group="job-draft"),
    ]


def _dispatcher(approve=False, calls=None):
    return Dispatcher(
        TOKEN,
        _specs,
        offered=lambda spec, who: who == "user" or spec.group != "job-draft",
        approver=lambda spec, args: approve,
        info=lambda: {"app": "test"},
        called=(lambda *a: calls.append(a)) if calls is not None else None,
    )


def _ask(d, session, method, rid=1, **params):
    reply = d.handle(
        session, json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
    )
    return json.loads(reply)


def _hello(d):
    s = Session()
    assert _ask(d, s, "rpc.hello", token=TOKEN, client="t")["result"]["app"] == "test"
    return s


def test_hello_guards_everything():
    d = _dispatcher()
    s = Session()
    assert _ask(d, s, "tools.list")["error"]["code"] == NOT_AUTHENTICATED
    assert _ask(d, s, "rpc.hello", token="wrong")["error"]["code"] == NOT_AUTHENTICATED
    bad = _ask(d, s, "rpc.hello", token=TOKEN, protocol=PROTOCOL + 1)
    assert bad["error"]["code"] == PROTOCOL_MISMATCH and bad["error"]["data"]["protocol"] == 1
    ok = _ask(d, s, "rpc.hello", token=TOKEN, client="vscode")["result"]
    assert ok["protocol"] == PROTOCOL and s.authenticated and s.client == "vscode"


def test_tools_by_initiator_and_approval():
    calls = []
    d = _dispatcher(approve=False, calls=calls)
    s = _hello(d)
    names = lambda who: [t["name"] for t in _ask(d, s, "tools.list", initiator=who)["result"]]  # noqa: E731
    assert names("user") == ["echo", "write", "hidden"] and names("agent") == ["echo", "write"]
    out = _ask(d, s, "tools.call", name="echo", args={"text": "hi"}, initiator="user")["result"]
    assert out == {"content": '{"said": "hi"}', "is_error": False}
    # the person clicked: no approval; a model asked: approval refused here
    assert (
        _ask(d, s, "tools.call", name="write", initiator="user")["result"]["content"] == "written"
    )
    refused = _ask(d, s, "tools.call", name="write", initiator="agent")["result"]
    assert refused["is_error"] and "did not approve" in refused["content"]
    hidden = _ask(d, s, "tools.call", name="hidden", initiator="agent")["result"]
    assert hidden["is_error"] and "not offered" in hidden["content"]
    unsaid = _ask(d, s, "tools.call", name="write")["result"]  # no initiator: treated as agent
    assert unsaid["is_error"]
    bad = _ask(d, s, "tools.call", name="echo", args={}, initiator="user")["result"]
    assert bad["is_error"] and "INVALID_INPUT" in bad["content"]
    assert [c[0] for c in calls] == ["echo", "write", "write", "hidden", "write", "echo"]
    assert calls[1][3] == "user" and calls[2][3] == "agent"


def test_malformed_and_host_methods():
    d = _dispatcher()
    d.add_method("view.show", lambda p: {"shown": p.get("nodes", [])})
    with pytest.raises(ValueError):
        d.add_method("tools.call", lambda p: None)
    s = _hello(d)
    assert json.loads(d.handle(s, "not json"))["error"]["code"] == PARSE_ERROR
    assert _ask(d, s, "nope")["error"]["code"] == METHOD_NOT_FOUND
    assert _ask(d, s, "view.show", nodes=["a"])["result"] == {"shown": ["a"]}
    assert d.handle(s, json.dumps({"jsonrpc": "2.0", "method": "view.show"})) is None  # notif.


def test_discovery_files(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    repo = tmp_path / "repo"
    (repo / ".work-items").mkdir(parents=True)
    f = discovery.write(os.getpid(), "/x.sock", "t", PROTOCOL, str(repo / ".work-items"))
    assert oct(f.stat().st_mode & 0o777) == "0o600"
    assert oct(f.parent.stat().st_mode & 0o777) == "0o700"
    discovery.write(999_999_999, "/gone.sock", "t", PROTOCOL, str(repo / ".work-items"))
    assert [i.socket for i in discovery.instances()] == ["/x.sock"]  # the dead one dropped
    assert discovery.for_directory(repo).socket == "/x.sock"
    assert discovery.for_directory(tmp_path / "elsewhere") is None
    (tmp_path / "qt-graphkit-app" / "999999999.sock").write_text("")
    removed = discovery.prune()
    assert sorted(x.name for x in removed) == ["999999999.json", "999999999.sock"]
    assert [x.name for x in sorted((tmp_path / "qt-graphkit-app").iterdir())] == [f.name]


def test_link_end_to_end(qtbot, tmp_path, monkeypatch):
    """A real socket: the window's tools, a host method and a notification."""
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.rpc.client import Client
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
