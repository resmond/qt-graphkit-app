"""The chat dock in the main window, and the graph tools it offers (demo source, no network)."""

import base64
import json

import pytest
from graphkit_core.tool_profiles import LOCAL, profile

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


def test_window_has_a_chat_panel_with_the_graph_tools(window):
    dock = window.desk_view.handle("chat")  # a panel of the desk (D69)
    assert dock.widget() is window.chat
    names = [s.name for s in window.chat.tools.specs]
    assert names == [
        *["describe_view", "show", "expand", "select", "node", "query"],
        *["read_text", "show_text", "hide_text", "look_at_view"],
        *["perspective_vocabulary", "describe_perspective", "use_perspective"],
        *["change_perspective", "turn_view", "frame", "trail_back"],
        *["describe_schema", "describe_walk", "set_walk", "change_walk", "walk_templates"],
        *["use_walk_template", "save_walk_template", "trace_node", "describe_open_card"],
        *["describe_arrangement", "set_arrangement", "choose_element"],
        *["list_perspectives", "read_perspective", "save_perspective", "open_source"],
        *["list_work_items", "read_work_item", "claim_work_item", "release_work_item"],
        *["create_work_item", "save_iteration"],
        "revise_charter",
        *["list_materials", "read_material", "add_material", "annotate_materials"],
        "keep_view",
        *["list_variant_matrices", "plan_variants", "save_variant_matrix", "run_variants"],
        *["variant_runs", "stop_variant_run", "compare_variants", "keep_variant_comparison"],
        *["list_lenses", "read_lens", "read_result", "save_lens", "review_result"],
        *["list_parts", "read_part", "save_part"],
        *["publish_view", "read_view"],
        *["near_misses", "review_near_miss"],
        "reveal",
        "findings_for",
        *["explorer_repos", "repo_status", "repo_files", "repo_file", "repo_diff"],
        *["repo_commits", "repo_branches"],
        *["repo_stage", "repo_unstage", "repo_commit", "repo_switch"],
    ]  # the job draft tools join while a work item is open in the builder
    assert window.namespace["chat"] is window.chat
    for spec in window.chat.tools.specs:  # every schema is an object the model can fill
        assert spec.schema["type"] == "object"


def test_look_at_view_gives_the_model_a_picture(window):
    outcome = window.chat.tools.call("look_at_view", {"max_side": 400})
    assert not outcome.is_error and "nodes shown" in outcome.content
    [(media_type, data)] = outcome.images
    assert media_type == "image/png" and base64.b64decode(data)[:4] == b"\x89PNG"
    assert "look_at_view" not in profile(window.chat.tools.specs, LOCAL)  # cannot see it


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


def test_findings_for_answers_without_failing_where_the_source_has_none(window):
    """The findings probe (open-source analysis base): the demo source has no node-text tables,
    so the answer says so; a node not in the view is said, not raised."""
    call(window, "show", node_id="PartDesign::FeatureExtrude")
    report = call(window, "findings_for", node_id="PartDesign::FeatureExtrude")
    assert report["node"] == "PartDesign::FeatureExtrude" and "none" in report
    assert "tables" in report["none"] or "no findings" in report["none"]
    missing = call(window, "findings_for", node_id="No::Such")
    assert missing == {"node": "No::Such", "none": "not shown in the view"}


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


def test_perspective_tools_drive_the_view_and_its_trail(window):
    window.gk.widget.sync.animate_ms = 0
    call(window, "show", node_id="PartDesign::FeatureExtrude")
    call(window, "select", node_ids=["PartDesign::FeatureExtrude"])
    got = call(
        window,
        "use_perspective",
        perspective={
            "name": "extrude",
            "interest": {"context": 1},
            "arrangement": {"x": {"rank": "INHERITS"}, "z": {"rank": "CONTAINS"}},
            "rules": [{"match": {"tier": "focus"}, "form": "card"}],
        },
    )
    assert got["tiers"]["focus"] == 1 and window.gk.looks.arranged
    call(window, "change_perspective", add_rules=[{"match": {"tier": "background"}, "form": "dot"}])
    assert call(window, "turn_view", viewpoint="face-zy") == {"camera": {"viewpoint": "face-zy"}}
    trail = call(window, "describe_perspective")["trail"]
    # the window's start view is the first show
    assert [s["op"] for s in trail][-5:] == ["show", "select", "use", "use", "viewpoint"]
    back = call(window, "trail_back", steps=2)
    assert len(back["perspective"]["rules"]) == 1 and window.gk.camera.viewpoint == "face-xy"
    assert window.gk.perspectives.root.name == "perspectives"


def test_bundled_walk_templates_load_and_bind(tmp_path):
    from graphkit_core.backstage import bind

    from qt_graphkit_app.main import walk_templates

    store = walk_templates(tmp_path)
    names = [t.name for t in store.templates()]
    assert names == sorted(names) and len(names) == 4
    for template in store.templates():
        assert template.builtin and "name" in template.params
        walk = bind(template, {"name": "execute"})
        assert walk["focus"]["where"] == {"name": "execute"} and walk["steps"]


def test_walk_tools_reach_the_chat(window):
    names = [s.name for s in window.chat.tools.specs]
    assert {"describe_schema", "set_walk", "change_walk", "use_walk_template"} <= set(names)
    templates = call(window, "walk_templates")
    assert templates  # the bundled ones, whatever the demo's schema
