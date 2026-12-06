"""The window as ui-srv (B5): graphkit-core connects to its editor link and presents."""

from __future__ import annotations

import json

from graphkit_core import sidecar
from graphkit_core.rpc.client import Client
from graphkit_core.rpc.server import SocketServer
from graphkit_core.settings.store import Settings
from graphkit_core.source_config import BUILTIN
from graphkit_core.work_items import WorkItemStore


def test_core_presents_to_the_window(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    root = tmp_path / ".work-items"
    item = WorkItemStore(root).create("Pad callers", author="Ada").item_id
    w = MainWindow(
        sources=dict(BUILTIN), llms={}, settings=Settings(author="Ada", work_items_dir=str(root))
    )
    qtbot.addWidget(w)
    w.open_source("demo")
    w.set_editor_link(True)

    core = sidecar.Core(root, Settings(author="Ada"), tmp_path / "state")
    core.server = SocketServer(core.dispatcher, str(root))
    core.server.start()
    core.presenter.poll = 0.05
    core.presenter.start()
    try:
        qtbot.waitUntil(lambda: core.presenter.connected, timeout=5000)
        core.builder.open(item)
        core.builder.fill("pilot", {"pilot_targets": ["PartDesign::Pad", "PartDesign::Pocket"]})
        with Client(core.server.socket_name, core.dispatcher.token, timeout=5) as c:
            c.call("events.select", panel="builder", node="pilot")
        # shown and selected in the graph, with no events.selection echoed to the core
        qtbot.waitUntil(lambda: set(w.gk.selected) == {"PartDesign::Pad", "PartDesign::Pocket"})
        assert w.editor_focus.focus.get("node") == "pilot"  # the app's chat hears the focus
        qtbot.wait(400)
        assert core.focus.graph == {}

        # Pick in Graph: the prompt shows in the status bar; Done sends the selection
        core.panels["builder"].action("selection", "pick-in-graph")
        qtbot.waitUntil(lambda: w.presenter.asking is not None, timeout=3000)
        assert not w.presenter.bar.isHidden()
        w.gk.select("PartDesign::Pad")
        w.presenter.done()
        qtbot.waitUntil(lambda: core.builder.draft.sample == ("PartDesign::Pad",), timeout=3000)
        assert w.presenter.bar.isHidden()

        # the person's own selection reaches the core once, after a quiet moment
        w.gk.select("PartDesign::Pocket")
        w.gk.select("PartDesign::Pad", "PartDesign::Pocket")
        qtbot.waitUntil(lambda: core.focus.graph.get("count") == 2, timeout=3000)
        with Client(core.server.socket_name, core.dispatcher.token, timeout=5) as c:
            got = json.loads(c.tool("editor_focus", {}, initiator="host-agent")["content"])
        assert got["graph_selection"]["source"] == "demo"

        # a query of a source the app does not have is refused, and the outcome reported
        core.presenter.send("present.query", source="nope", query="callers", params={})
        qtbot.waitUntil(lambda: any("graph query" == e["kind"] for e in core.focus.recent))
        assert "failed" in core.focus.recent[-1]["what"]

        # perspectives (D25 step 5): the core presents one; the window reports each step
        w.gk.widget.sync.animate_ms = 0
        shown = {
            "name": "planes",
            "arrangement": {"x": {"rank": "INHERITS"}, "z": {"rank": "CONTAINS"}},
            "camera": {"viewpoint": "face-xy"},
        }
        core.presenter.send("present.perspective", perspective=shown)
        qtbot.waitUntil(lambda: core.state({})["perspective"] == "planes", timeout=3000)
        assert w.gk.looks.arranged
        core.presenter.send("present.camera", viewpoint="face-zy")
        qtbot.waitUntil(
            lambda: (
                (core.shown or {}).get("perspective", {}).get("camera") == {"viewpoint": "face-zy"}
            ),
            timeout=3000,
        )
        with Client(core.server.socket_name, core.dispatcher.token, timeout=5) as c:
            saved = c.tool("save_perspective", {"name": "Side"}, initiator="user")
            assert json.loads(saved["content"])["saved"] == "side.toml"
            row = c.call("describe.tree", panel="perspectives")["nodes"][0]
            assert row["label"] == "Shown: planes" and row["description"] == "face-zy"
        assert (root / "perspectives" / "side.toml").is_file()  # the core wrote it
        w.gk.back()  # the window goes back a step: the core hears it
        qtbot.waitUntil(
            lambda: core.shown["perspective"]["camera"] == {"viewpoint": "face-xy"}, timeout=3000
        )

        # the window closes its link: the core notices
        w.set_editor_link(False)
        qtbot.waitUntil(lambda: not core.presenter.connected, timeout=3000)
    finally:
        core.presenter.stop()
        core.server.stop()
