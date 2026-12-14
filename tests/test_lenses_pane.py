"""The Lenses pane: saved lenses over a results collection, combined, a member's record, and a
verdict recorded beside the run (D26)."""

import json

import pytest
from graphkit_core.lens import LensStore, Results
from graphkit_core.review.kinds import FINDING
from qt_graphkit._qt import Qt, QtCore

REV = "weekly-2026.12.02-17-gcbe00e709f"

VERDICT_WORDS = ["Right", "Wrong", "Partly right..."]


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
    assert "App::link" in pane.intro.toPlainText() and "Is this true?" in pane.intro.toPlainText()
    with qtbot.waitSignal(pane.show_members) as sig:
        pane.show_button.click()
    assert sig.args == [["add", "link"]]


def test_a_verdict_is_written_beside_the_run_and_moves_on(pane, qtbot):
    pick(pane, "Direct")
    pane.members.setCurrentRow(0)
    pane.note.setPlainText("checked by hand")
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
    assert labels == ["dag-mutation: unreviewed", *(v.alone for v in FINDING.verdicts.values())]
    next(a for a in menu.actions() if a.text() == "The claim is wrong").trigger()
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


def fill(pane, records, lens='name = "Direct"\n[results]\nrun = "run"\nreview = "any"\n'):
    """Another collection in the pane's only lens."""
    folder = pane.reviews_dir.parent / "runs" / "run"
    folder.mkdir()
    (folder / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    store = pane.store()
    store.save(lens.replace('"Direct"', '"New"'))
    pane.refresh(keep=[])
    pick(pane, "New")
    return folder


def test_the_verdict_buttons_say_what_they_accept(pane):
    buttons = [pane.accept_button, pane.reject_button, pane.correct_button]
    assert [b.text() for b in buttons] == VERDICT_WORDS
    for b, stored in zip(buttons, ("accepted", "rejected", "corrected"), strict=True):
        assert b.toolTip().endswith(stored)
    pick(pane, "Direct")
    pane.members.setCurrentRow(1)
    pane.go("Verdict")
    assert pane.claim.text() == "Claim: changes links, directly"
    pane.resize(700, 900)
    pane.show()
    below = pane.claim.mapTo(pane, pane.claim.rect().bottomLeft()).y()
    assert 0 < pane.accept_button.mapTo(pane, pane.rect().topLeft()).y() - below < 40


def test_a_member_is_judged_again_and_the_later_verdict_counts(pane, monkeypatch):
    from qt_graphkit_app.lenses_widget import CorrectDialog

    pick(pane, "Direct")
    pane.choose("link")
    pane.accept_button.click()
    assert pane.choose("add") and pane.choose("link")
    assert pane.walk.at == "" and pane.reject_button.isEnabled()
    pane.go("Verdict")
    said = pane.page.toPlainText()
    assert "Judged already" in said and "Right by Ada" in said and "later verdict counts" in said
    seen = []

    def partly(field, value):
        def edit(dialog):
            seen.append({k: e.text() for k, e in dialog.edits.items()})
            dialog.edits[field].setText(value)
            return dialog.changed() != {}

        monkeypatch.setattr(CorrectDialog, "exec", edit)
        pane.choose("link")
        pane.correct_button.click()

    partly("directness", '"indirect"')
    partly("mutates", '["objects"]')  # corrected once more: the first correction is kept
    assert seen[1]["directness"] == '"indirect"'
    fields = pane.results.fields("link")
    assert (fields["directness"], fields["mutates"]) == ("indirect", ["objects"])
    pane.choose("link")
    assert pane.claim.text() == "Claim: changes links, directly"  # what the model said
    pane.reject_button.click()
    assert pane.results.state("link") == "rejected"
    (file,) = (pane.reviews_dir / "dag-mutation").glob("*.jsonl")
    assert len(file.read_text().splitlines()) == 4


def test_the_rule_folds_open_on_the_page(pane, tmp_path):
    import hashlib

    from qt_graphkit._qt import QtCore

    text = "`mutates`: what it changes.\n\n<img src='http://x.invalid/a.png'>\n"
    sha = hashlib.sha256(text.encode()).hexdigest()[:16]
    r = record("add", ["objects"])
    r["provenance"] |= {"prompt": "p.md", "prompt_sha": sha}
    folder = fill(pane, [r])
    pane.choose("add")
    pane.go("Claim")
    assert "is not with these results (p.md)" in pane.page.toPlainText()
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "p.md").write_text(text)
    pane.rule_folders = lambda: [tmp_path / "prompts"]
    pane.refresh()
    assert pane.current_uid() == "add" and "Show the rule" in pane.page.toPlainText()
    pane.page.anchorClicked.emit(QtCore.QUrl("ev:rule:toggle"))
    shown = pane.page.toPlainText()
    assert "Hide the rule" in shown and "<img src='http://x.invalid/a.png'>" in shown
    assert "<img" not in pane.page.toHtml()
    assert not (folder / "p.md").exists()


def test_similar_verdicts_come_before_the_decision_and_lead_there_and_back(pane):
    uid = "c:@S@B@F@B#&1$@S@X#"
    ours, theirs = record("A::A", ["links"]), record("B::B", ["links"])
    theirs["uid"] = uid
    lens = 'name = "Direct"\n[results]\nrun = "run"\nreview = "not-rejected"\n'
    folder = fill(pane, [ours, theirs], lens)
    Results(folder, pane.reviews_dir).review(uid, "rejected", note="a declaration only")
    pane.refresh()
    assert pane.uids == ["A::A"]  # the other one is not in this lens
    pane.choose("A::A")
    pane.go("Evidence")
    assert "B::B" not in pane.page.toPlainText()  # not before its step
    pane.go("Doubt")
    text = pane.page.toPlainText()
    assert "1 rejected." in text and "a declaration only" in text and "not mean the same" in text

    def follow(words):
        from qt_graphkit._qt import QtCore

        block = pane.page.document().begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                piece = it.fragment()
                if piece.charFormat().isAnchor() and words in piece.text():
                    pane.page.anchorClicked.emit(QtCore.QUrl(piece.charFormat().anchorHref()))
                    return
                it += 1
            block = block.next()
        raise AssertionError(words)

    follow("B::B")
    assert pane.current_uid() == uid and pane.walk.at == "Claim"
    assert pane.members.currentItem().text().endswith("(not in this lens)")
    assert pane.member_for(uid) == uid  # its code can be shown
    pane.reject_button.click()
    assert pane.current_uid() == uid  # judged again there: it does not move on
    follow("Back to")
    assert pane.current_uid() == "A::A" and pane.walk.at == "Doubt"
    assert pane.members.count() == 1 and "Back to" not in pane.page.toPlainText()


def test_the_lists_fold_to_titles_that_keep_what_matters(pane, qtbot):
    pane.resize(600, 900)
    pane.show()
    lens, member = pane.folds.line("lens"), pane.folds.line("member")
    assert pane.lenses.isVisible() and not pane.members.isVisible()
    pick(pane, "Direct")
    assert not pane.lenses.isVisible() and pane.members.isVisible()
    assert lens.text() == "Lens  Direct  2" and "2 listed" in member.text()
    pane.members.setCurrentRow(0)
    assert not pane.members.isVisible() and pane.intro.height() > 500
    assert member.text() == "Member  App::add  accepted  1 of 2"
    assert not pane.previous_button.isEnabled()
    pane.next_button.click()
    assert pane.current_uid() == "link" and not pane.members.isVisible()
    assert not pane.next_button.isEnabled()
    pane.state.setCurrentIndex(pane.state.findData("unreviewed"))
    assert "only unreviewed" in member.text() and "1 of 1" in member.text()
    qtbot.mouseClick(lens, Qt.MouseButton.LeftButton)
    assert pane.lenses.isVisible() and pane.show_button.isVisible()


def test_several_lenses_on_one_line(pane):
    pick(pane, "Direct", "Links")
    pane.combine.setCurrentIndex(1)
    assert pane.folds.line("lens").text() == "Lens  2 lenses, any of them  2"
    assert pane.lenses.isHidden() or not pane.lenses.isVisibleTo(pane)


def test_the_steps_the_orders_and_what_is_saved_of_them(pane, qtbot):
    pane.first_order = lambda: "evidence first"
    pick(pane, "Direct")
    pane.choose("link")
    assert "You judge a finding" in pane.intro.toPlainText() and pane.walk.at == ""
    assert pane.where() == {
        "finding": "App::link",
        "order": "evidence first",
        "step": "Introduction",
        "next": "Evidence",
    }
    pane.judging.next.click()
    assert pane.walk.at == "Evidence" and "no code" in pane.page.toPlainText()
    with qtbot.waitSignal(pane.order_picked) as sig:
        pane.orders["claim first"].click()
    assert sig.args == ["claim first"] and pane.walk.at == "Evidence"
    pane.judging.final.click()
    assert "You have not seen: Claim, Doubt" in pane.page.toPlainText()
    pane.page.anchorClicked.emit(QtCore.QUrl("ev:step:Claim"))
    assert pane.walk.at == "Claim" and "Changes links, directly" in pane.page.toPlainText()
    pane.choose("add")
    pane.choose("link")
    assert pane.walk.at == "Claim"  # where the person was
    with qtbot.waitSignal(pane.reviewed) as sig:
        pane.reject_button.click()
    record = sig.args[0]
    assert (record["order"], record["seen"]) == ("claim first", ["Evidence", "Verdict", "Claim"])
    assert record["not_seen"] == ["Doubt"] and "Saved: wrong, App::link" in pane.summary.text()
