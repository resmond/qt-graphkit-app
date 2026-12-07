"""Materials: a work item's collected text, with provenance, private by default."""

from graphkit_core.work_items import WorkItemStore
from graphkit_core.work_items.materials import Materials

LOG = "Segmentation fault\n#0 Part::Feature::execute()\n#1 PartDesign::Pad::execute()\n"


def test_materials_tab(qtbot, tmp_path, monkeypatch):
    from qt_graphkit._qt import QtWidgets

    from qt_graphkit_app.work_items.widget import WorkItemsWidget

    store = WorkItemStore(tmp_path / ".work-items")
    w = WorkItemsWidget(store, lambda: "Ada")
    qtbot.addWidget(w)
    v = w.new_item("Pad crash", "Explain it.")
    pane = w.materials_pane
    assert pane.item_id == v.item_id and pane.list.count() == 0

    good, bad = tmp_path / "crash.log", tmp_path / "shot.png"
    good.write_text(LOG)
    bad.write_bytes(b"\x89PNG")
    warnings = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a: warnings.append(a[2]))
    added = pane.add_files([good, bad])
    assert len(added) == 1 and "not kept as a material" in warnings[0]
    assert w.tabs.tabText(1) == "Materials (1)"
    assert pane.view.toPlainText().endswith(LOG) and "[log; private]" in pane.view.toPlainText()
    assert pane.share_button.isEnabled() and not pane.show_button.isEnabled()

    monkeypatch.setattr(
        QtWidgets.QMessageBox, "question", lambda *a: QtWidgets.QMessageBox.StandardButton.Yes
    )
    assert pane.share_current() and pane.current().shared and not pane.share_button.isEnabled()

    with qtbot.waitSignal(pane.open_in_chat) as sig:
        pane.chat_button.click()
    assert sig.args[0] == v.item_id and sig.args[1].id == added[0].id


def test_window_opens_a_material_in_chat(qtbot, tmp_path):
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import MainWindow

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    v = w.work_items.new_item("Pad crash", "Explain it.")
    m = Materials(w.work_items.store.root).add(
        v.item_id, "Note", "about Pad", anchors=[{"node": "PartDesign::Pad"}]
    )
    w.work_items.refresh_materials()
    w.work_items.materials_pane.chat_button.click()
    assert m.id in w.chat.prompt.toPlainText() and "read_material" in w.chat.prompt.toPlainText()
    w.work_items.materials_pane.show_button.click()
    assert w.gk.selected == ["PartDesign::Pad"]


def test_keep_view_keeps_what_the_graph_shows(qtbot, tmp_path, monkeypatch):
    from graphkit_core.settings.store import Settings
    from qt_graphkit._qt import QtWidgets

    from qt_graphkit_app.main import MainWindow

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    v = w.work_items.new_item("Pad crash", "Explain it.")
    w.gk.show("PartDesign::Pad", depth=1)
    w.gk.select("PartDesign::Pad")
    monkeypatch.setattr(
        QtWidgets.QInputDialog, "getText", lambda *a, **k: ("What Pad touches.", True)
    )
    w.work_items.materials_pane.keep_button.click()
    (m,) = Materials(w.work_items.store.root).list(v.item_id)
    assert m.meta["summary"] == "What Pad touches." and not m.shared
    name = w.gk.describe_source().name
    assert m.meta["anchors"] == [{"node": "PartDesign::Pad", "source": name}]
    assert m.meta["origin"]["command"].startswith("show(seeds=['PartDesign::Pad']")
    assert "PartDesign::Pad" in m.text() and "## Nodes" in m.text()
    assert w.work_items.materials_pane.current().id == m.id
    assert "keep_view" in [s.name for s in w.chat.tools.specs]  # Claude: with approval
