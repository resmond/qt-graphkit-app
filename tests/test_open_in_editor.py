"""Open in editor on a graph node: the app sends events.open {id} to graphkit-core."""

from __future__ import annotations

import threading

from graphkit_core.settings.store import Settings
from graphkit_core.source_config import BUILTIN
from qt_graphkit._qt import QtWidgets


def _actions(w, node_id, menu=None):
    """The node menu's items the window adds (pass ``menu`` to keep it while triggering)."""
    menu = menu if menu is not None else QtWidgets.QMenu()
    w._open_in_editor_menu(menu, node_id)
    return {a.text(): a for a in menu.actions()}


def test_offered_only_while_the_core_is_on_the_link(qtbot, tmp_path, monkeypatch):
    from graphkit_core.rpc.client import Client

    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    w = MainWindow(
        sources=dict(BUILTIN),
        llms={},
        settings=Settings(author="Ada", work_items_dir=str(tmp_path / ".work-items")),
    )
    qtbot.addWidget(w)
    w.open_source("demo")
    assert _actions(w, "PartDesign::Pad") == {}  # no link: not offered
    w.set_editor_link(True)
    assert _actions(w, "PartDesign::Pad") == {}  # a link, but no core on it

    connected, go, out = threading.Event(), threading.Event(), {}

    def core():  # graphkit-core's presenter link, faked: it says hello as graphkit-core
        try:
            with Client(w.link.socket_name, w.link.dispatcher.token, client="graphkit-core") as c:
                connected.set()
                go.wait(10)
                c.call("tools.list", initiator="user")  # lets the notification arrive first
                out["notes"] = list(c.notifications)
        except Exception as exc:  # noqa: BLE001 - reported by the assertions below
            out["error"] = repr(exc)
            connected.set()

    t = threading.Thread(target=core)
    t.start()
    qtbot.waitUntil(connected.is_set, timeout=10000)  # the window answers its hello
    assert "error" not in out, out.get("error")
    qtbot.waitUntil(lambda: w.core_presenting(), timeout=5000)
    menu = QtWidgets.QMenu()
    actions = _actions(w, "PartDesign::Pad", menu)
    assert list(actions) == ["Open in editor"]
    actions["Open in editor"].trigger()
    go.set()
    qtbot.waitUntil(lambda: not t.is_alive(), timeout=10000)
    assert "error" not in out, out.get("error")
    opened = [n["params"] for n in out["notes"] if n["method"] == "events.open"]
    assert opened == [{"id": "PartDesign::Pad", "source": "demo"}]
    qtbot.waitUntil(lambda: not w.core_presenting(), timeout=5000)
    assert _actions(w, "PartDesign::Pad") == {}  # the core gone: not offered
    w.set_editor_link(False)
