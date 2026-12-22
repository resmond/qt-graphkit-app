"""The viewer: pages a model publishes (model, tools: no Qt), the panel, and the window."""

import json

import pytest
from graphkit_core.viewer.model import Views, cypher_of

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
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import MainWindow

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.chat.tools.approver = lambda spec, args: True  # publish_view asks first (Approved writes)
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
