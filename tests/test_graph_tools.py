"""The chat dock in the main window, and the graph tools it offers (demo source, no network)."""

import json

import pytest
from qt_graphkit._qt import QtWidgets

from qt_graphkit_app.main import MainWindow

TIMEOUT = 5000


@pytest.fixture
def window(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.open_source("demo")
    return w


def call(window, name, **args):
    outcome = window.chat.tools.call(name, args)  # GUI thread: runs at once
    assert not outcome.is_error, outcome.content
    return json.loads(outcome.content)


def test_window_has_a_chat_dock_with_the_graph_tools(window):
    dock = window.findChild(QtWidgets.QDockWidget, "chat-dock")
    assert dock is not None and dock.widget() is window.chat
    names = [s.name for s in window.chat.tools.specs]
    assert names == [
        *["describe_view", "show", "expand", "select", "node", "query", "open_source"],
        *["list_work_items", "read_work_item", "create_work_item", "save_iteration"],
        "revise_charter",
        *["list_materials", "read_material", "add_material", "annotate_materials"],
        *["list_parts", "read_part", "save_part"],
        *["publish_view", "read_view"],
    ]  # the job draft tools join while a work item is open in the builder
    assert window.namespace["chat"] is window.chat
    for spec in window.chat.tools.specs:  # every schema is an object the model can fill
        assert spec.schema["type"] == "object"


def test_describe_view_reports_source_queries_and_nodes(window):
    view = call(window, "describe_view")
    assert view["source"]
    assert view["shown"] == len(window.gk.graph.nodes) > 0
    pad = window.gk.node("PartDesign::Pad")
    assert {"id": pad.id, "type": pad.type, "label": pad.label} in view["nodes"]


def test_show_select_and_node(window):
    shown = call(window, "show", node_id="PartDesign::FeatureExtrude")
    assert "PartDesign::FeatureExtrude" in shown and len(shown) > 1  # with its neighbours
    assert call(window, "select", node_ids=["PartDesign::FeatureExtrude"]) == [
        "PartDesign::FeatureExtrude"
    ]
    assert window.gk.selected == ["PartDesign::FeatureExtrude"]
    node = call(window, "node", node_id="PartDesign::FeatureExtrude")
    assert node["type"] == window.gk.node("PartDesign::FeatureExtrude").type


def test_a_bad_node_id_is_an_error_for_the_model(window):
    outcome = window.chat.tools.call("node", {"node_id": "No::Such"})
    assert outcome.is_error


def test_chat_drives_the_graph_through_the_echo_backend(qtbot, window):
    window.use_chat_backend("echo")
    window.chat.prompt.setPlainText('/call select {"node_ids": ["PartDesign::Pad"]}')
    window.chat.submit()
    qtbot.waitUntil(lambda: not window.chat.session.busy, timeout=TIMEOUT)
    assert window.gk.selected == ["PartDesign::Pad"]
    assert '-> select(node_ids=["PartDesign::Pad"])' in window.chat.transcript_text()


def test_chat_menu_defaults_to_claude_and_switches(window):
    assert window.chat_backend_name == "claude"
    assert window.chat.session.backend.title == "Claude (claude-opus-5-5)"
    assert window.chat_actions["claude"].isChecked()
    window.use_chat_backend("echo")
    assert window.chat.session.backend.title == "Echo (no model)"
    assert window.chat_actions["echo"].isChecked() and not window.chat_actions["claude"].isChecked()
    assert "(now talking to Echo (no model))" in window.chat.transcript_text()
