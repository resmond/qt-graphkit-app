"""One stage at a time, and the way back (D47), with a proposed change."""

from qt_graphkit._qt import QtCore, QtWidgets
from test_review import changes, click, make_window, pick, window  # noqa: F401 - fixtures


def settle():
    for _ in range(4):
        QtWidgets.QApplication.processEvents()


def shown(graph):
    view = graph.sync.node_graph.viewer()
    middle = view.mapToScene(view.viewport().rect()).boundingRect().center()
    return view.transform().m11(), middle, graph.selected_ids(), len(graph.graph)


def same(one, other):
    assert abs(one[0] / other[0] - 1) < 0.01 and one[2:] == other[2:]
    assert (one[1] - other[1]).manhattanLength() * one[0] < 4


def test_the_review_takes_the_stage_and_the_start_gives_it_back(qtbot, window):  # noqa: F811
    graph, stages = window.graph_widget, window.stages
    window.gk.select(next(iter(window.gk.graph.nodes)))
    qtbot.wait(1600)  # the first nodes glide to their places
    before = shown(graph)
    assert stages.bar.isHidden()
    pane = pick(window)
    settle()
    assert graph.ground.isVisible() and not graph.panel_buttons.isVisible()
    assert not graph.properties_card.isVisible() and not graph.status.isVisible()
    assert stages.crumbs.buttons[1].text() == "Review: Say more"
    click(qtbot, pane.next)
    settle()
    diff = window.changes.windows.current()
    assert diff.isVisible() and diff.geometry().right() > window.width() - 60  # all that is free
    click(qtbot, stages.crumbs.buttons[0])
    settle()
    assert not graph.aside and not diff.isVisible() and not pane.isVisible()
    same(shown(graph), before)
    assert stages.crumbs.buttons[1].property("where") == "later"
    window.go_forward()
    settle()
    assert graph.aside and diff.isVisible() and pane.session.walk.at == "Change"
    window.go_back()
    settle()
    same(shown(graph), before)


def test_what_needs_the_graph_brings_it_back(qtbot, window):  # noqa: F811
    for act in (
        lambda: window.gk.fit_all(),
        lambda: window.gk.show(next(iter(window.gk.graph.nodes))),
        lambda: window.open_source("demo"),
    ):
        pick(window)
        settle()
        assert window.graph_widget.aside
        act()
        settle()
        assert not window.graph_widget.aside and not window.review.isVisible()
    assert len(window.stages.path.stages) == 1 and window.stages.bar.isHidden()  # a new start


def test_delete_hides_nothing_behind_the_review(window):  # noqa: F811
    window.gk.select(next(iter(window.gk.graph.nodes)))
    n = len(window.gk.graph)
    pick(window)
    window.hide_selected()
    assert len(window.gk.graph) == n and window.graph_widget.aside


def test_the_guide_knows_what_is_off_stage_and_brings_it_back(qtbot, window):  # noqa: F811
    display = window.guide_display
    node = f"node:{next(iter(window.gk.graph.nodes))}"
    pick(window)
    settle()
    t = display.target(node)
    assert t.visible and "off stage (path.0)" in t.note
    assert "off stage" in display.target("graph").note
    assert display.target("panel.review").visible and display.target("panel.review").checked
    assert display.target("path.0").safe and "Go back to" in display.target("path.0").title
    arrived = []
    display.move_to(node, lambda: arrived.append(1))
    qtbot.waitUntil(lambda: bool(arrived))
    assert not window.graph_widget.aside and display._rect(node) is not None
    t = display.target("review.page")
    assert "off stage (path.1)" in t.note
    display.move_to("review.page", lambda: arrived.append(2))
    qtbot.waitUntil(lambda: len(arrived) == 2)
    assert window.review.isVisible() and window.graph_widget.aside
    display.press("path.0")
    settle()
    assert not window.graph_widget.aside
    display.clear()


def test_nothing_covers_the_line_or_the_sign(qtbot, changes):  # noqa: F811
    for room in (False, True):
        w = make_window(qtbot, changes, play_pen=True, make_room=room, make_room_movement=False)
        pane = pick(w)
        click(qtbot, pane.next)
        settle()
        w.guide_display.marker("driving", "Something to see")
        settle()
        line = QtCore.QRect(w.stages.bar.mapTo(w, QtCore.QPoint(0, 0)), w.stages.bar.size())
        sign = w.play_pen_sign
        corner = QtCore.QRect(sign.mapTo(w, QtCore.QPoint(0, 0)), sign.size())
        diff = w.changes.windows.current()
        w.open_talk_panel()
        settle()
        for part in (diff, w.guide_display.talk_panel):
            assert not part.geometry().intersects(line.united(corner))
        assert not w.guide_display.marker_bar.geometry().intersects(corner)
        card = w.panel_switches["review"].card
        assert card.mapTo(w, QtCore.QPoint(0, 0)).y() > line.bottom()
        w.guide_display.clear()


def test_a_question_about_next_ends_when_the_person_takes_another_step(qtbot, window):  # noqa: F811
    pane = pick(window)
    guide = window.guide_display.guide
    window.guide_display.glide_ms = 0
    guide.start("Judging")
    window.guide_display.callout_box.buttons["Start"].click()
    at = guide.describe("review")["review"]
    assert at == {"change": "Say more", "order": "change first", "step": "Introduction"} | {
        "next": "Change"
    }
    guide.ask("Press Next.", "review.next", until_pressed=True)
    click(qtbot, pane.next)
    settle()
    assert guide.answer()["pressed"] == "review.next"
    assert guide.answer()["review"]["step"] == "Change"
    guide.ask("Press Next.", "review.next", until_pressed=True)
    click(qtbot, pane.orders["reasons first"])
    qtbot.waitUntil(lambda: not guide.describe().get("question_open"))
    assert guide.answer()["moved"]["order"] == "reasons first"
    assert not window.guide_display.callout_box.isVisible()
    guide.finish()
