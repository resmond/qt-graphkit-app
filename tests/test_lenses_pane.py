"""The Lenses pane: saved lenses over a results collection, combined, a member's record, and a
verdict recorded beside the run (D26)."""

import json

import pytest
from graphkit_core.lens import LensStore, Results

REV = "weekly-2026.12.02-17-gcbe00e709f"


def record(uid, mutates, directness="direct"):
    return {
        "uid": uid,
        "qname": f"App::{uid}",
        "file": "src/App/Document.cpp",
        "line": 2,
        "end": 3,
        "answer": {"mutates": mutates, "directness": directness, "summary": f"{uid} does things"},
        "problems": [],
        "provenance": {"job": "dag-mutation", "revision": REV},
    }


@pytest.fixture
def pane(qtbot, tmp_path):
    from qt_graphkit_app.lenses_widget import LensesPane

    run = tmp_path / "runs" / "2026-12-06-dag-mutation"
    run.mkdir(parents=True)
    recs = [
        record("add", ["objects"]),
        record("link", ["links"]),
        record("touch", ["recompute-state"], directness="indirect"),
    ]
    (run / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    (run / "review.jsonl").write_text(
        json.dumps({"uid": "add", "verdict": "accepted", "at": "2026-12-07T23:00:00+00:00"}) + "\n"
    )
    store = LensStore(tmp_path / ".work-items" / "lenses")
    store.save(
        'name = "Direct"\n[results]\nrun = "2026-12-06-dag-mutation"\n'
        'where = { directness = "direct" }\nreview = "any"\n'
    )
    store.save(
        'name = "Links"\n[results]\nrun = "2026-12-06-dag-mutation"\n'
        'where = { mutates = "links" }\nreview = "any"\n'
    )
    reviews = tmp_path / "reviews"
    w = LensesPane(
        lambda: store,
        lambda name: Results(run.parent / name, reviews),
        runs=lambda: [run.name],
        author=lambda: "Ada",
    )
    qtbot.addWidget(w)
    w.reviews_dir = reviews
    return w


def pick(pane, *names):
    for i in range(pane.lenses.count()):
        item = pane.lenses.item(i)
        item.setSelected(item.text().startswith(names))


def test_lenses_are_listed_and_picked(pane):
    assert [pane.lenses.item(i).text() for i in range(pane.lenses.count())] == [
        "Direct  (results)",
        "Links  (results)",
    ]
    pick(pane, "Direct")
    assert pane.uids == ["add", "link"]
    assert pane.results is not None and "2 members" in pane.detail.toPlainText()
    text = pane.detail.toPlainText()
    assert "Direct" in text and "Accepted" in text and pane.summary.isHidden()
    assert pane.combine.isHidden()  # only for several lenses


def test_lenses_combine_all_or_any(pane):
    pick(pane, "Direct", "Links")
    assert pane.uids == ["link"]
    pane.combine.setCurrentIndex(1)  # any
    assert pane.uids == ["add", "link"]


def test_a_member_shows_its_record_and_is_framed(pane, qtbot):
    pick(pane, "Direct")
    with qtbot.waitSignal(pane.show_member) as sig:
        pane.members.setCurrentRow(1)
    assert sig.args == ["link"]
    assert "App::link" in pane.detail.toPlainText()
    assert "Your review: not reviewed yet" in pane.detail.toPlainText()
    with qtbot.waitSignal(pane.show_members) as sig:
        pane.show_button.click()
    assert sig.args == [["add", "link"]]


def test_a_verdict_is_written_beside_the_run_and_moves_on(pane, qtbot):
    pick(pane, "Direct")
    pane.members.setCurrentRow(0)
    pane.note.setText("checked by hand")
    with qtbot.waitSignal(pane.reviewed) as sig:
        pane.accept_button.click()
    assert sig.args[0]["uid"] == "add" and sig.args[0]["reviewer"] == "Ada"
    assert pane.current_uid() == "link"  # the next member, to walk a sample
    out = pane.review("corrected", {"directness": "indirect"})
    assert out["corrected"] == {"directness": "indirect"}
    files = list((pane.reviews_dir / "dag-mutation").glob("*.jsonl"))
    assert len(files) == 1
    written = [json.loads(line) for line in files[0].read_text().splitlines()]
    assert [r["verdict"] for r in written] == ["accepted", "corrected"]
    assert written[0]["note"] == "checked by hand"
    assert pane.results.state("link") == "corrected"
    pane.state.setCurrentIndex(pane.state.findData("corrected"))
    assert pane.members.count() == 1


def test_picking_tells_the_view_unless_the_highlight_is_off(pane, qtbot):
    with qtbot.waitSignal(pane.picked_changed) as sig:
        pick(pane, "Direct")
    uids, collections = sig.args
    assert uids == ["add", "link"] and [c.job for c in collections] == ["dag-mutation"]
    with qtbot.waitSignal(pane.picked_changed) as sig:
        pane.highlight.setChecked(False)
    assert sig.args == [[], []]


def test_the_window_highlights_and_overlays_a_picked_lens(qtbot, tmp_path, monkeypatch):
    """In the window: picking a lens marks its members and puts its answers on the nodes."""
    from qt_graphkit_app.main import MainWindow

    w = MainWindow()
    qtbot.addWidget(w)
    w.open_source("demo")
    node = next(iter(w.gk.graph.nodes))
    run = tmp_path / "runs" / "r1"
    run.mkdir(parents=True)
    (run / "records.jsonl").write_text(json.dumps(record(node, ["objects"])) + "\n")
    store = LensStore(tmp_path / "lenses")
    store.save('name = "One"\n[results]\nrun = "r1"\n')
    monkeypatch.setattr(w, "lens_store", lambda: store)
    monkeypatch.setattr(w, "results_for", lambda name: Results(run.parent / name))
    w.lenses.store = w.lens_store
    w.lenses.results_for = w.results_for
    w.lenses.refresh()
    pick(w.lenses, "One")
    assert w.gk.looks.nodes[node].border_color == "#ffb000"
    assert w.gk.overlay_of(node)["dag-mutation.directness"] == "direct"
    assert "dag-mutation.stale" not in w.gk.overlay_of(node)  # the demo knows no revision
    w.gk.use({"name": "l", "rules": [{"match": {"lens": "one"}, "color": "#123"}]})
    assert w.gk.looks.nodes[node].color == "#123"
    w.lenses.highlight.setChecked(False)
    assert w.gk.overlay_of(node) == {} and w.gk.looks.nodes[node].border_color is None


def test_review_from_a_node_menu(pane):
    from qt_graphkit._qt import QtWidgets

    pick(pane, "Direct")
    pane.state.setCurrentIndex(pane.state.findData("accepted"))  # hides "link"
    menu = QtWidgets.QMenu()
    pane.fill_node_menu(menu, "Function:link", "Function")  # a Neo4j id: <type>:<uid>
    labels = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert labels == ["dag-mutation: unreviewed", "Accept", "Reject", "Correct..."]
    next(a for a in menu.actions() if a.text() == "Reject").trigger()
    assert pane.results.state("link") == "rejected"
    empty = QtWidgets.QMenu()
    pane.fill_node_menu(empty, "touch")  # not a member of the picked lens
    assert empty.actions() == []


def test_panels_share_one_text_size_and_keep_the_persons_size(qtbot, tmp_path):
    from dataclasses import replace

    from graphkit_core.settings.store import Settings
    from qt_graphkit._qt import QtWidgets

    from qt_graphkit_app import state
    from qt_graphkit_app.main import MainWindow

    state.remember_panel_share("lenses", 0.5, 0.6)
    w = MainWindow(llms={}, settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    base = QtWidgets.QApplication.font().pointSizeF()
    for widget in (w.lenses.members, w.lenses.detail, w.graph_widget.properties, w.work_items):
        assert widget.font().pointSizeF() == pytest.approx(base * 1.4, abs=0.1)
    w.apply_settings(replace(w.settings, panel_text=200))
    assert w.lenses.members.font().pointSizeF() == pytest.approx(base * 2, abs=0.1)
    assert w.panel_switches["lenses"].card.size_share == (0.5, 0.6)
    w.panel_switches["lenses"].set_placement("docked")
    assert w.lenses.members.font().pointSizeF() == pytest.approx(base * 2, abs=0.1)
