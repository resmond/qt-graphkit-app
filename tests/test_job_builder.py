"""The job builder window: the parts catalog, and the job graphkit-core holds, shown read-only
(B5); the chat fills it through the core's tools."""

import json

from graphkit_core.settings.store import Settings


def _window(qtbot, tmp_path, **settings):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items"), **settings))
    qtbot.addWidget(w)
    w.open_source("demo")
    return w


def test_window_catalog_follows_settings(qtbot, tmp_path):
    w = _window(qtbot, tmp_path, shared_parts_dir=str(tmp_path / "s"))
    c = w.parts_catalog("2026-12-02-pad-7f3a")
    assert c.places == {
        "work item": tmp_path / ".work-items" / "2026-12-02-pad-7f3a" / "jobs",
        "project": tmp_path / "jobs",
        "shared": tmp_path / "s",
    }
    out = w.chat.tools.call("list_parts", {})
    assert not out.is_error and json.loads(out.content)["parts"] == []


def _labels(item):
    return [item.text(0)] + [t for i in range(item.childCount()) for t in _labels(item.child(i))]


def test_open_in_builder_shows_the_cores_job(qtbot, tmp_path, run_core):
    w = _window(qtbot, tmp_path)
    core = run_core(w.work_items_dir())
    v = w.work_items.new_item("Pad sweep", "Find what calls Pad.")
    w.work_items.builder_button.click()
    assert core.builder.draft.work_item == v.item_id  # the core holds the job
    b = w.job_builder
    assert not w.job_builder_dock.isHidden()
    top = b.nodes.topLevelItem(0)
    labels = _labels(top)
    assert labels[0] == "○ Job: (no name yet)" and "✓ Intent" in labels and "○ Selection" in labels
    assert "Pad sweep" in top.text(1)
    assert w._builder_catalog().places["work item"] == tmp_path / ".work-items" / v.item_id / "jobs"

    # a change made elsewhere (VS Code, Claude Code) shows here
    core.builder.fill("save", {"name": "pad-sweep"})
    qtbot.waitUntil(lambda: b.nodes.topLevelItem(0).text(0) == "✓ Job: pad-sweep", timeout=3000)
    # selecting a node tells the core (the editor focus; the graph shows its part)
    assert b.select_node("selection")
    qtbot.waitUntil(lambda: core.focus.focus.get("node") == "selection", timeout=3000)
    assert "no targets chosen" in b.details.toPlainText()
    b.ask_button.click()
    assert "read_job_draft" in w.chat.prompt.toPlainText()
    assert "Selection" in w.chat.prompt.toPlainText()


def test_the_chat_fills_the_cores_job(qtbot, tmp_path, run_core):
    w = _window(qtbot, tmp_path)
    core = run_core(w.work_items_dir())
    out = w.chat.tools.call("read_job_draft", {})
    assert out.is_error and "not offered" in out.content  # no job open
    w.work_items.new_item("Pad sweep", "Find what calls Pad.")
    w.work_items.builder_button.click()
    w._builder_catalog().save("prompt", "explain", {}, "Explains.")  # (save_part asks first)
    out = w.chat.tools.call(
        "fill_job_step",
        {"step": "task", "prompt": "explain", "thinking": True, "notes": "First go."},
    )
    assert not out.is_error, out.content
    d = core.builder.draft
    assert d.prompt.startswith("explain@v1-") and d.thinking and d.notes == "First go."
    out = w.chat.tools.call("read_job_draft", {})
    assert json.loads(out.content)["spec"]["prompt"] == d.prompt

    # the preview shows the job as it would be saved
    w.show_in_preview("draft")
    qtbot.waitUntil(lambda: "thinking: true" in w.preview.text(), timeout=3000)
    assert w.preview.fmt == "yaml"


def test_without_a_core_the_window_says_so(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.core_client import CoreError

    w = _window(qtbot, tmp_path)

    def cannot(*_a, **_k):
        raise CoreError("graphkit-core did not start: test")

    monkeypatch.setattr("graphkit_core.sidecar.ensure_running", cannot)
    v = w.work_items.new_item("Pad sweep", "Why.")
    assert not w.open_job_builder(v)
    assert "did not start" in w.statusBar().currentMessage()
    assert "not running" in w.job_builder.heading.text()
