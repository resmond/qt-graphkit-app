"""The code window in the app (D41): Show code from the Lenses panel and from a node, the steps of
a guided review, the agent's exhibit tools over the editor link, and who wrote a comment."""

import json
import shutil
import subprocess
from dataclasses import replace

import pytest
from graphkit_core.guide import DRIVING
from graphkit_core.model import Graph, Node
from graphkit_core.node_text import SourceText
from graphkit_core.settings.store import Settings
from graphkit_core.source_config import SourceEntry, Start
from graphkit_core.sources import InMemorySource
from PySide6.QtTest import QTest
from qt_graphkit._qt import Qt, QtCore, QtWidgets
from qt_graphkit.widgets.evidence import code_column

from qt_graphkit_app import state

FILE = "src/count.cpp"


def lines():
    out = [f"// line {n}" for n in range(1, 81)]
    for at, name in ((20, "add"), (50, "link")):
        out[at - 1] = f"void Demo::{name}()"
        out[at] = "{"
        out[at + 1] = f"    {name}edObjects += 1;"
        out[at + 2] = "}"
    return out


def record(uid, line, model="m1", **answer):
    full = {"mutates": ["objects"], "directness": "direct", "summary": f"{uid} counts"}
    full |= {"evidence": [f"{FILE}:{line + 2}"], "confidence": "high"} | answer
    made = {"job": "j", "project": "demo", "revision": "", "model": model, "prompt_sha": "p1"}
    where = {"file": FILE, "line": line, "end": line + 3}
    return {"uid": uid, "qname": f"Demo::{uid}", **where, "answer": full, "provenance": made}


@pytest.fixture
def root(tmp_path):
    """A checkout with one file, and two collections of one job."""
    repo = tmp_path / "checkout"
    (repo / "src").mkdir(parents=True)
    (repo / FILE).write_text("\n".join(lines()) + "\n")

    def git(*args):
        who = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        done = subprocess.run(
            ["git", "-C", str(repo), *who, *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "x")
    rev = git("rev-parse", "--short=10", "HEAD")
    for name, records in {
        "r1": [record("add", 20), record("link", 50)],
        "r2": [record("add", 20, "m2"), record("link", 50, "m2", directness="none")],
    }.items():
        folder = tmp_path / "runs" / name
        folder.mkdir(parents=True)
        for r in records:
            r["provenance"]["revision"] = rev
        (folder / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    store = tmp_path / ".work-items" / "lenses"
    store.mkdir(parents=True)
    (store / "one.toml").write_text('name = "One"\n[results]\nrun = "r1"\nreview = "any"\n')
    return tmp_path


@pytest.fixture
def window(qtbot, root, monkeypatch):
    from qt_graphkit_app.main import MainWindow

    where = {"demo": root / "checkout"}

    def source():
        g = Graph()
        for uid, line in (("add", 20), ("link", 50)):
            props = {"uid": uid, "file": FILE, "line": line, "end": line + 3, "project": "demo"}
            g.add_node(Node(f"Function:{uid}", "Function", uid, props))
        g.add_node(Node("bare", "Thing", "bare"))
        return InMemorySource(g)

    entry = SourceEntry(
        source,
        Start(seeds=("Function:add", "Function:link", "bare")),
        root,
        results=(root / "runs",),
        reviews=root / "reviews",
        checkouts=where,
        text=lambda s: SourceText(where),
    )
    settings = Settings(work_items_dir=str(root / ".work-items"), author="Ada")
    w = MainWindow(sources={"real": entry}, llms={}, settings=settings)
    qtbot.addWidget(w)
    w.resize(1500, 950)
    w.show()
    w.open_source("real")
    w.guide_display.glide_ms = 0
    w.panel_switches["lenses"].set_shown(True)
    w.lenses.lenses.setCurrentRow(0)
    yield w
    for code in w.code.windows.windows:
        code.cancel_comment()


def rows(window):
    pane = window.lenses.members
    return [pane.item(i).text().split("  ")[0] for i in range(pane.count())]


def test_a_review_goes_claim_evidence_doubt(window, root):
    pane = window.lenses
    assert pane.walk is None and not pane.judging.isVisible()  # no member yet: nothing to review
    pane.choose("link")
    assert pane.judging.isVisible() and window.code.windows.current() is None
    pane.judging.next.click()
    assert pane.walk.at == "Claim" and "m2 answers" not in pane.page.toPlainText()
    pane.judging.next.click()
    code = window.code.windows.current()
    assert code.isVisible() and code.title.text() == "1  Demo::link"
    assert [str(s.place) for s in code.exhibit.shades] == ["lines=52"]
    assert not code.geometry().intersects(window.code._lenses_rect())  # the claim stays in view
    assert window.guide_display.guide.review()["step"] == "Evidence"
    assert not pane.opinions_button.isVisible()
    pane.judging.next.click()
    text = pane.page.toPlainText()
    assert "m2 answers differently" in text and "Directness" in text
    assert pane.opinions_button.isVisible() and code.isVisible()
    assert not (root / "reviews").exists()  # looking writes no verdict
    pane.refresh()
    assert pane.current_uid() == "link" and pane.walk.at == "Doubt"


def test_another_member_starts_at_its_introduction(window):
    pane, code = window.lenses, window.code
    pane.choose("link")
    pane.go("Evidence")
    pane.choose("add")
    assert pane.walk.at == "" and code.windows.current() is None
    pane.go("Evidence")
    code.windows.current().pin.setChecked(True)
    pane.choose("link")
    assert code.windows.current().title.text() == "2  Demo::add"  # pinned: it stays
    assert pane.walk.at == "Evidence"


def test_the_code_comes_back_when_its_step_is_pressed_again(window):
    window.lenses.choose("link")
    window.lenses.go("Evidence")
    window.code.desk.close()
    window.lenses.steps["Evidence"].click()
    assert window.code.windows.current().isVisible()
    window.code.desk.close()
    window.lenses.page.anchorClicked.emit(QtCore.QUrl("ev:code:show"))
    assert window.code.windows.current().isVisible()


def test_a_comment_being_written_keeps_its_window(window):
    window.lenses.choose("link")
    window.lenses.go("Evidence")
    code = window.code.windows.current()
    from graphkit_core.exhibit import Lines

    code.write_comment(Lines(52, 52))
    code.words.setPlainText("half a thought")
    window.lenses.choose("add")
    assert code.isVisible() and code.words.toPlainText() == "half a thought"


def test_opinions_can_be_unticked_and_the_order_changed(window, root):
    pane = window.lenses
    assert rows(window) == ["Demo::add", "Demo::link"]
    pane.order.setCurrentIndex(1)
    assert rows(window) == ["Demo::link", "Demo::add"]
    ticks = [a for a in pane.opinions_menu.actions() if a.isCheckable()]
    assert [a.text() for a in ticks] == ["m2 (r2)"] and pane.opinions_button.text().endswith("1")
    ticks[0].trigger()
    assert rows(window) == ["Demo::add", "Demo::link"]
    assert pane.opinions_button.text() == "Other opinions: 0 of 1"
    pane.choose("link")
    pane.go("Doubt")
    assert "all are unticked" in pane.page.toPlainText()
    pane.order.setCurrentIndex(1)
    shutil.rmtree(root / "runs" / "r2")
    pane.refresh()  # the collections beside it are read again, in this order too
    assert pane.opinions_button.text() == "Other opinions: none"
    assert not pane.opinions_button.isEnabled() and len(rows(window)) == 2
    assert "no other collection" in pane.page.toPlainText()
    assert pane.accept_button.isEnabled()


def test_an_evidence_line_on_the_page_opens_the_code_there(window):

    window.lenses.choose("add")
    window.lenses.page.anchorClicked.emit(QtCore.QUrl("ev:lines:22"))
    assert 22 in window.code.windows.current().page.in_view()
    window.code.desk.close()
    window.lenses.page.anchorClicked.emit(QtCore.QUrl("https://example.org/"))
    assert window.code.windows.current() is None


def test_without_a_checkout_the_review_still_works(window):
    from graphkit_core.exhibit import Checkouts

    window.code._checkouts = ("real", Checkouts({}))
    pane = window.lenses
    pane.choose("add")
    pane.go("Evidence")
    assert "no checkout" in pane.page.toPlainText() and window.code.windows.current() is None
    pane.go("Doubt")
    assert "Says the same: m2" in pane.page.toPlainText()


def test_a_nodes_menu_shows_its_code(window):
    window.lenses.lenses.clearSelection()  # no lens: the graph's own text
    menu = QtWidgets.QMenu()
    window.code.fill_node_menu(menu, "bare")
    assert menu.actions() == []  # no source text
    window.code.fill_node_menu(menu, "Function:add")
    menu.actions()[0].trigger()
    code = window.code.windows.current()
    assert code.exhibit.title == "add" and code.exhibit.shades == ()
    assert "working copy" in code.origin.text()


def test_the_windows_place_is_remembered(window):
    window.code.show("add")
    window.code.windows.current().set_zoom(1.5)
    window.code.windows.current().placed.emit()
    kept = state.code_window()
    assert kept["zoom"] == 1.5 and len(kept["share"]) == 4
    state.remember(code_window={"share": [9, 0, 0, 0], "zoom": "big"})
    assert state.code_window() == {}


# ---- the agent ---------------------------------------------------------------------------------
def call(window, name, initiator="host-agent", **args):
    """One tool, as the editor link calls it."""
    tool = next(t for t in window.code.tools() if t.name == name)
    window._link_calling(name, initiator)
    try:
        return tool.handler(**args)
    finally:
        window._link_caller = None


def test_an_agent_shows_points_and_comments_as_itself(window):
    out = call(window, "exhibit_show", node="link")
    assert out["title"] == "Demo::link" and out["shaded"][0]["place"] == "lines=52"
    guide = window.guide_display.guide
    guide.state = DRIVING
    guide.point("code:lines=52;text=linkedObjects", "this word")
    assert window.guide_display.pointer.isVisible()
    made = call(window, "exhibit_comment", text="Is it?", place="lines=52", purpose="question")
    call(window, "exhibit_comment", "user", text="Yes", answer_to=made["id"])
    (c,) = [p.comment for p in window.code.desk.placed()]
    assert (c.author.name, c.author.kind) == ("Claude Code (MCP bridge)", "agent")
    assert (c.replies[0].author.name, c.replies[0].author.kind) == ("Ada", "person")
    files = list((state.data_dir() / "comments").rglob("*.jsonl"))
    assert len(files) == 1 and files[0].stat().st_mode & 0o077 == 0  # the person's only
    guide.finish()


def test_what_the_person_sees_is_asked_for_not_kept(window):
    window.code.show("link")
    seen = call(window, "exhibit_look")["person_sees"]
    assert "in_view" in seen and seen["mouse_rests_on"].startswith("not shared")


def test_the_link_offers_the_exhibit_tools_and_the_chat_does_not(window):
    names = [t.name for t in window.code.tools()]
    assert names[0] == "exhibit_show" and len(names) == 7
    assert not any(t.name.startswith("exhibit_") for t in window.toolbox.all_specs)


def test_an_agent_may_walk_through_a_finding_but_not_judge_it(window):
    window.lenses.choose("link")
    targets = {t.name: t for t in window.guide_display.targets()}
    walk = ("step:Evidence", "step:Doubt", "next", "final", "order.claim", "order.evidence")
    assert all(targets[f"lenses.{name}"].safe for name in walk)
    assert not any(targets[f"lenses.{n}"].safe for n in ("accept", "reject", "correct", "note"))
    assert window.guide_display.target("lenses.members:Demo::link").safe  # without its state


def settle():
    for _ in range(5):
        QtWidgets.QApplication.processEvents()


def click(widget):
    QTest.mouseClick(widget, Qt.MouseButton.LeftButton)
    settle()


def open_code(window):
    window.lenses.choose("link")
    settle()
    click(window.lenses.judging.final)
    click(window.lenses.steps["Evidence"])
    return window.code.windows.current()


def test_the_code_window_is_useful_at_once_also_without_the_setting(window):
    window.resize(2600, 1300)
    settle()
    code = open_code(window)
    row = code.page.line_rect(50).height()
    assert code.page.columns() - code_column(code.exhibit) >= 100
    assert code.page.viewport().height() >= 30 * row
    assert not code.geometry().intersects(window.code._lenses_rect())
    assert not window.room.make.on and window.guide_display.target("strip.lenses") is None


@pytest.mark.parametrize("size", [(3440, 1380), (1920, 1000), (1280, 700)])
def test_make_room_for_the_code(window, size):
    """Make room for what is in focus (D43), at the sizes of qt-graphkit's docs/space.md."""
    window.resize(*size)
    window.apply_settings(replace(window.settings, make_room=True, make_room_movement=False))
    settle()
    lenses, button = window.panel_switches["lenses"], window.panel_switches["lenses"].button
    code = open_code(window)  # the click that opened it was in Lenses: the code has the focus
    make = window.room.make
    assert make.attention.focus == "code"
    if size[0] > 1280:  # (the panels' text is larger than the window's)
        assert code.page.columns() - code_column(code.exhibit) >= 100
        assert code.page.viewport().height() >= 25 * code.page.line_rect(50).height()
    assert lenses.shown() and button.isChecked()  # also as a strip
    if make.forms["lenses"] == "strip":
        click(make._panels["lenses"].strip)
        assert lenses.card.isVisible() and make.attention.focus == "lenses"
    graph = window.graph_widget
    assert graph.aside and graph.ground.isVisible()  # the code has the stage (D47)
    if code.isHidden():
        place = window.guide_display.target("code:lines=52")
        assert not place.visible and "press strip.code" in place.note
        window.code.show_member("link")  # shown again: it unfolds, where there is room
        settle()
        if size[1] >= 800:
            assert code.isVisible() and make.forms["code"] != "strip"
        else:  # 1280x700: the taller status bar (2026-12-22) leaves too little; a strip, in reach
            assert code.isVisible() or make.forms["code"] == "strip"
    code.close_button.click()
    settle()
    window.apply_settings(replace(window.settings, make_room=False))
    settle()
    assert lenses.card.isVisible() and lenses.card.granted is None and not graph.aside


@pytest.mark.parametrize("route", ["switch", "handle", "op", "window", "agent"])
def test_a_folded_panel_gets_its_room_back_by_every_route(window, route):
    """A fold is known on every route (D90): asked for, the strip opens, whoever asks."""
    window.resize(1920, 1000)
    window.apply_settings(replace(window.settings, make_room=True, make_room_movement=False))
    settle()
    lenses, make = window.panel_switches["lenses"], window.room.make
    open_code(window)
    assert make.forms["lenses"] == "strip" and lenses.folded and not lenses.card.isVisible()
    assert lenses.shown()  # in the desk's model it shows: only kept out of sight
    {
        "switch": lambda: lenses.set_shown(True),
        "handle": window.lenses_dock.show,
        "op": lambda: window.desk_view.op({"op": "show", "surface": "lenses"}),
        "window": lambda: window.show_panel("lenses"),
        "agent": lambda: window.show_panel("lenses", by="agent"),
    }[route]()
    settle()
    # (the code had the room by a rule, so an agent may take it too: only what the person set holds)
    assert make.attention.focus == "lenses" and lenses.card.isVisible() and not lenses.folded
    lenses.set_shown(False)  # hidden: nothing keeps it out of sight any more
    settle()
    assert not lenses.shown() and not lenses.folded


def test_a_pinned_code_window_and_a_docked_panel_are_left_alone(window):
    window.resize(1920, 1000)
    window.apply_settings(replace(window.settings, make_room=True, make_room_movement=False))
    code = open_code(window)
    code.pin.setChecked(True)
    settle()
    at = code.geometry()
    click(window.lenses.members)
    assert code.geometry() == at and code.isVisible()
    window.panel_switches["lenses"].set_placement("docked")
    settle()
    assert window.room.make.card("lenses") is None and window.lenses.isVisible()
    window.panel_switches["lenses"].set_placement("floating")
    settle()
    assert window.room.make.card("lenses") is window.panel_switches["lenses"].card
    window.panel_switches["lenses"].button.click()
    settle()
    assert not window.panel_switches["lenses"].shown()
    assert not window.room.make._panels["lenses"].strip.isVisible()


def test_a_members_code_takes_the_stage_and_show_in_view_gives_it_back(window):
    graph, path = window.graph_widget, window.stages.path
    window.panel_switches["lenses"].set_shown(True)
    assert not graph.aside and window.stages.bar.isHidden()  # browsing: the graph stays
    code = open_code(window)
    assert graph.aside and path.now.kind == "code" and window.stages.bar.isVisible()
    assert window.lenses.isVisible() and code.isVisible()
    window.lenses.show_button.click()
    settle()
    assert not graph.aside and not code.isVisible() and window.lenses.isVisible()
    assert [c.where for c in path.crumbs()[0]] == ["here", "later"]
    window.stages.step(1)
    settle()
    assert graph.aside and code.isVisible() and code.number
    code.close_button.click()
    settle()
    assert not graph.aside and path.at == 0
    window.stages.step(1)  # it was closed: opened again
    settle()
    assert graph.aside and path.now.kind == "code"


def test_code_opened_from_the_graph_belongs_to_the_graph(window):
    window.code.show("link")
    settle()
    code = window.code.windows.current()
    assert code.isVisible() and not window.graph_widget.aside
    window.panel_switches["review"].set_shown(True)
    settle()
    assert not code.isVisible() and window.graph_widget.aside
    window.go_back()
    settle()
    assert code.isVisible() and not window.graph_widget.aside
