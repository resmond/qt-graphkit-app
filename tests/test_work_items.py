"""work_items: charter and iteration files in a repository directory, the chat tools, and the
window."""

import pytest
from graphkit_core.work_items import (
    WorkItemStore,
)


@pytest.fixture
def store(tmp_path):
    return WorkItemStore(tmp_path / ".work-items")


@pytest.fixture
def widget(qtbot, store):
    from qt_graphkit_app.work_items.widget import WorkItemsWidget

    w = WorkItemsWidget(store, author=lambda: "Ada")
    qtbot.addWidget(w)
    return w


def test_widget_lists_items_charters_and_iterations(widget, store):
    assert widget.items_box.count() == 1 and "made when the first one is saved" in (
        widget.where.text()
    )
    c1 = widget.new_item("Pad callers", "Who calls Pad?")
    assert widget.current_item_id() == c1.item_id
    shown = widget.view.toPlainText()
    assert shown.startswith("## Intent\nWho calls Pad?")  # the body first
    assert f"id: {c1.item_id}" in shown and "Charter v1 (" in shown and "kind:" not in shown
    assert c1.meta["author"] == "Ada"
    i1 = widget.new_iteration("plan\n", "in progress")
    assert i1.meta["charter"] == c1.ref and widget.current_version() == i1
    assert "against charter-v1-" in widget.view.toPlainText()
    c2 = widget.revise_charter("narrower\n", "Pad callers sweep")
    assert [widget.versions_box.itemData(i) for i in range(3)] == [i1.name, c2.name, c1.name]
    assert widget.current_version() == c2
    assert widget.items_box.currentText() == "Pad callers sweep  [in progress]"
    widget.versions_box.setCurrentIndex(2)  # the first charter
    assert "Who calls Pad?" in widget.view.toPlainText()
    widget.status_filter.setCurrentText("done")
    assert widget.items_box.count() == 1 and not widget.chat_button.isEnabled()  # the prompt only
    widget.status_filter.setCurrentText("in progress")
    assert widget.current_item_id() is None  # hidden by the filter: nothing is selected
    widget.refresh(select=c1.item_id)
    assert widget.current_item_id() == c1.item_id


def test_widget_open_in_chat_and_import(widget, store, tmp_path, qtbot):
    v = widget.new_item("Pad", "x")
    with qtbot.waitSignal(widget.open_in_chat) as signal:
        widget.chat_button.click()
    assert signal.args[0].name == v.name
    other = WorkItemStore(tmp_path / "other")
    o = other.create("From Bo", "hello\n", author="Bo")
    exported = tmp_path / "from-bo.work-item.md"
    exported.write_text(other.export(o.item_id))
    assert widget.import_file(exported) == [o.name]  # the charter
    assert widget.current_item_id() == o.item_id
    assert widget.items_box.count() == 3  # --- Select Item --- and two


def test_window_wires_work_items_to_the_chat(qtbot, tmp_path):
    from qt_graphkit._qt import QtWidgets

    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    root = tmp_path / "items"
    w = MainWindow(sources={}, llms={}, settings=Settings(author="Ada", work_items_dir=str(root)))
    qtbot.addWidget(w)
    assert w.work_items.store.root == root
    dock = w.findChild(QtWidgets.QDockWidget, "work-items-dock")
    assert dock is not None and dock.widget() is w.work_items
    assert "&Show work items" in [a.text() for a in w.menuBar().actions()[4].menu().actions()]

    w.chat.tools.approver = lambda spec, args: True  # the user approves
    out = w.chat.tools.call(
        "create_work_item", {"title": "Pad callers", "intent": "Who calls Pad?"}
    )
    assert not out.is_error, out.content
    assert w.work_items.items_box.count() == 2  # the window shows what the tool wrote
    v = w.work_items.current_version()
    assert v.meta["author"] == "Ada"
    assert v.meta["made_with"] == {"backend": w.chat.session.backend.title}

    w.work_items.chat_button.click()
    text = w.chat.prompt.toPlainText()
    assert v.item_id in text and "read_work_item" in text
    assert "Who calls Pad?" not in text  # the file's text goes to the model as tool data

    w.chat.tools.approver = lambda spec, args: False
    out = w.chat.tools.call("save_iteration", {"id": v.item_id, "body": "x\n"})
    assert out.is_error and w.work_items.store.item(v.item_id).iterations == []


def test_work_items_follow_the_open_source_and_settings(qtbot, tmp_path, monkeypatch):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings
    from qt_graphkit_app.sources import BUILTIN, SourceEntry

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "configs").mkdir()
    loose = tmp_path / "loose"
    loose.mkdir()
    monkeypatch.chdir(loose)
    sources = {
        "demo": SourceEntry(BUILTIN["demo"].factory, BUILTIN["demo"].start, repo / "configs")
    }
    w = MainWindow(sources=sources, llms={}, settings=Settings())
    qtbot.addWidget(w)
    assert w.work_items.store.root == loose / ".work-items"  # the start directory
    w.open_source("demo")
    assert w.work_items.store.root == repo / ".work-items"  # the source's repository
    w.apply_settings(Settings(work_items_dir=str(tmp_path / "mine")))
    assert w.work_items.store.root == tmp_path / "mine"  # Settings wins


def test_select_item_entry_clears_the_window(qtbot, tmp_path):
    from graphkit_core.work_items.materials import Materials

    from qt_graphkit_app.work_items.widget import NO_ITEM, WorkItemsWidget

    store = WorkItemStore(tmp_path / ".work-items")
    v = store.create("Pad", "first\n")
    Materials(store.root).add(v.item_id, "note", "text")
    w = WorkItemsWidget(store)
    qtbot.addWidget(w)
    assert w.items_box.itemText(0) == NO_ITEM and w.current_item_id() is None  # starts cleared
    assert w.view.toPlainText() == "" and w.versions_box.count() == 0
    w.items_box.setCurrentIndex(1)
    assert w.current_version() == store.item(v.item_id).charter and "first" in w.view.toPlainText()
    assert w.materials_pane.list.count() == 1
    w.clear_selection()
    assert w.current_item_id() is None and w.view.toPlainText() == ""
    assert w.versions_box.count() == 0 and w.materials_pane.list.count() == 0
    assert not w.chat_button.isEnabled() and not w.materials_pane.paste_button.isEnabled()
    w.refresh()  # stays cleared
    assert w.current_item_id() is None
