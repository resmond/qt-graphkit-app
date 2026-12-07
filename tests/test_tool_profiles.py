"""Tool profiles: what Claude, the local chat and echo are offered."""

import pytest
from graphkit_core import tool_profiles as tp

from qt_graphkit_app.main import MainWindow


@pytest.fixture
def window(qtbot, tmp_path):
    from graphkit_core.settings.store import Settings

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    return w


def names(window):
    return [s.name for s in window.chat.tools.specs]


def test_every_tool_has_a_group(window):
    assert all(s.group for s in window.chat.tools.all_specs)


def test_claude_gets_the_draft_tools_only_with_the_builder_open(window):
    assert "fill_job_step" not in names(window) and "save_part" in names(window)
    v = window.work_items.new_item("Pad", "Why.")
    window.open_job_builder(v)
    assert names(window)[-2:] == ["read_job_draft", "fill_job_step"]


def test_local_chat_gets_read_only_tools_within_the_limit(window):
    window.chat_backend_name = "llm:flash"
    v = window.work_items.new_item("Pad", "Why.")
    window.open_job_builder(v)
    offered = names(window)
    assert len(offered) <= tp.LOCAL_LIMIT
    specs = {s.name: s for s in window.chat.tools.all_specs}
    assert not any(specs[n].needs_approval for n in offered)
    assert {"describe_view", "list_work_items", "read_part"} <= set(offered)
    assert "save_part" not in offered and "fill_job_step" not in offered
    out = window.chat.tools.call("save_part", {})
    assert out.is_error and "not offered" in out.content


def test_explore_only_withholds_writes_from_the_next_request(window):
    assert "save_part" in names(window) and "describe_view" in names(window)
    window.explore_action.trigger()
    assert window.chat_explore and window.explore_action.isChecked()
    offered = set(names(window))
    assert "save_part" not in offered and "open_source" not in offered
    assert {"describe_view", "show", "query", "read_text"} <= offered
    specs = {s.name: s for s in window.chat.tools.all_specs}
    assert all(specs[n].side_effect in tp.EXPLORE_EFFECTS for n in offered)
    out = window.chat.tools.call("save_part", {})
    assert out.is_error and "not offered" in out.content
    window.set_chat_explore(False)
    assert "save_part" in names(window) and not window.explore_action.isChecked()
