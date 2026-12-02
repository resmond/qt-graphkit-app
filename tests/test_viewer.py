"""The viewer: pages a model publishes (model, tools: no Qt), the panel, and the window."""

import json

import pytest

from qt_graphkit_app.chat import DirectTools
from qt_graphkit_app.viewer.model import TEMPLATE, ViewError, Views, cypher_of
from qt_graphkit_app.viewer.tools import view_tools
from qt_graphkit_app.work_items import WorkItemStore

PAGE = """# Callers of Pad

## Query
```cypher
MATCH (c)-[:CALLS]->(m {name: $name})
RETURN c LIMIT 50
```
"""


@pytest.fixture
def views(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    root = tmp_path / ".work-items"
    root.mkdir()
    return Views(lambda: root)


def test_publish_versions_events_and_the_person_s_text(views, tmp_path):
    first = views.read()
    assert first["version"] is None and first["template"] == TEMPLATE
    out = views.publish(PAGE, title="Pad callers", author="Ada", made_with="Claude Code")
    assert out["version"].startswith("v1-") and out["events_answered"] == 0
    path = tmp_path / "cache"
    assert str(path) in out["path"]  # no work item: the cache
    text = open(out["path"]).read()
    assert text.startswith(PAGE) and "<!-- view: Pad callers · " in text
    views.record("selection", nodes=["a"], count=1)
    views.set_mode("text")
    views.set_mode("text")  # no change: no event
    views.set_user_text(cypher_of(PAGE))  # unchanged text: not an edit
    assert not views.read()["edited"]
    views.set_user_text("MATCH (n) RETURN n\n")
    read = views.read()
    assert read["edited"] and read["user_text"] == "MATCH (n) RETURN n\n"
    assert [e["kind"] for e in read["events"]] == ["selection", "mode", "edit"]
    assert read["mode"] == "text" and "template" not in read
    again = views.publish(PAGE + "\nmore\n")
    assert again["version"].startswith("v2-") and again["events_answered"] == 3
    after = views.read()
    assert after["events"] == [] and not after["edited"] and after["mode"] == "text"
    assert [p.stem[:2] for p in views.history()] == ["v1", "v2"]


def test_pages_kept_in_a_work_item_and_refusals(views):
    store = WorkItemStore(views.work_items_dir())
    item = store.create("Pad").item_id
    out = views.publish(PAGE, name="pad-callers", work_item=item)
    assert f"{item}/views/pad-callers/v1-" in out["path"]
    for call, message in [
        (lambda: views.publish(PAGE, work_item="2026-01-01-none-0000"), "no work item"),
        (lambda: views.publish(PAGE, work_item="../x"), "no work item"),
        (lambda: views.publish(PAGE, name="Bad Name"), "lower case"),
        (lambda: views.publish("  "), "empty"),
        (lambda: views.publish(PAGE, title="a --> b"), "not allowed"),
        (lambda: views.set_mode("fancy"), "formatted or text"),
    ]:
        with pytest.raises(ViewError, match=message):
            call()


def test_cypher_of():
    assert cypher_of(PAGE) == "MATCH (c)-[:CALLS]->(m {name: $name})\nRETURN c LIMIT 50\n"
    two = PAGE + "\n```Cypher\nRETURN 1\n```\n"
    assert cypher_of(two).endswith("LIMIT 50\n\nRETURN 1\n")
    assert cypher_of("no query here\n") == "no query here\n"


def test_tools(views):
    tools = DirectTools(view_tools(lambda: views, lambda: "Ada", lambda: "Claude (test)"))
    specs = {s.name: s for s in tools.specs}
    assert set(specs) == {"publish_view", "read_view"}
    assert not any(s.needs_approval for s in specs.values())  # a page to look at, nothing else
    assert all(s.group == "viewer" for s in specs.values())
    out = tools.call("publish_view", {"markdown": PAGE, "title": "Pad"})
    assert not out.is_error, out.content
    assert "Claude (test)" in open(json.loads(out.content)["path"]).read()
    read = json.loads(tools.call("read_view", {}).content)
    assert read["markdown"] == PAGE
    bad = tools.call("publish_view", {"markdown": PAGE, "name": "No Good"})
    assert bad.is_error


def test_widget_formatted_and_cypher_text(qtbot, views):
    from qt_graphkit_app.viewer.widget import EMPTY, ViewerWidget

    w = ViewerWidget(views)
    qtbot.addWidget(w)
    assert w.shown_markdown == EMPTY and w.stack.currentIndex() == 0
    views.publish(PAGE, title="Pad callers")
    w.refresh()
    assert w.title.text() == "Pad callers" and "Callers of Pad" in w.page.toPlainText()
    w.mode.setChecked(True)
    assert w.stack.currentIndex() == 1 and views.board().mode == "text"
    assert w.text.toPlainText() == cypher_of(PAGE) and not w.text.isReadOnly()
    w.text.setPlainText("MATCH (n) RETURN n\n")
    qtbot.waitUntil(lambda: views.read()["edited"], timeout=3000)
    assert "Cypher edited" in w.status.text()
    views.publish(PAGE + "\nv2\n")
    w.refresh()
    assert w.versions.count() == 2 and w.mode.isChecked()  # the mode is kept
    w.versions.setCurrentIndex(1)  # the older version: read only
    assert w.text.isReadOnly() and "an older version" in w.status.text()


def test_window_shows_what_a_tool_publishes(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    out = w.chat.tools.call("publish_view", {"markdown": PAGE, "title": "Pad"})
    assert not out.is_error, out.content
    assert w.viewer.title.text() == "Pad" and "Callers of Pad" in w.viewer.page.toPlainText()
    w.open_source("demo")
    some = list(w.gk.graph.nodes)[:2]
    w.gk.select(*some)
    events = w.views.read()["events"]
    assert events and events[-1]["kind"] == "selection"
    # a call over the editor link from Claude Code is recorded as made with it
    w._link_calling("publish_view", "host-agent")
    linked = w.chat.tools.call("publish_view", {"markdown": PAGE})
    assert "Claude Code (MCP bridge)" in open(json.loads(linked.content)["path"]).read()
    w._link_called("publish_view", {}, linked, "host-agent")
    assert w._link_caller is None
    w._link_calling("add_material", "user")  # the person, in the editor: no model
    own = w.chat.tools.call("publish_view", {"markdown": PAGE})
    assert "Claude" not in open(json.loads(own.content)["path"]).read()
