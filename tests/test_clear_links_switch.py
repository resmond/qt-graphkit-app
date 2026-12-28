"""Clear links on the View card (qt-graphkit D92): the tick, and that it always tells the truth."""

import pytest
from graphkit_core.model import Edge, Graph, Node
from graphkit_core.sources import InMemorySource
from qt_graphkit._qt import QtWidgets

from qt_graphkit_app.main import MainWindow

LINKS = [("a", "b"), ("b", "c"), ("a", "c")]
POSE = {"name": "around b", "rules": [], "pose": {"focus": "b", "face": "top", "gap": 200}}


@pytest.fixture
def w(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    g = Graph()
    for n in "abc":
        g.add_node(Node(n, "Module", n))
    for a, b in LINKS:
        g.add_edge(Edge(a + b, "USES", a, b))
    w.graph_widget.sync.animate_ms = 0
    w.gk.open(InMemorySource(g))
    w.gk.show(*"abc")
    return w


def box(w) -> QtWidgets.QCheckBox:
    return (
        w.mwidgets.bodies["view-card"].shown["view-card/clear-links"].findChild(QtWidgets.QCheckBox)
    )


def lines(w):
    pipes = w.graph_widget.sync.node_graph.viewer().all_pipes()
    return [p.path() for p in pipes], [p.on_route for p in pipes]


def test_a_click_clears_the_links_and_another_brings_the_old_lines_back(w):
    places, (paths, ways) = w.gk.widget.centres(), lines(w)
    assert not box(w).isChecked() and not any(ways)  # off at the start
    box(w).click()
    assert w.gk.clear_links() and all(lines(w)[1])
    box(w).click()
    assert not w.gk.clear_links()
    assert w.gk.widget.centres() == places and lines(w) == (paths, ways)


def test_the_tick_follows_and_lays_out_once(w, monkeypatch):
    sync, laid = w.graph_widget.sync, []
    layout = sync.layout
    monkeypatch.setattr(sync, "layout", lambda *a, **k: (laid.append(1), layout(*a, **k)))
    w.gk.tune("view.layout.clear_links", True)
    assert box(w).isChecked() and len(laid) == 1
    w.gk.tune("view.layout.clear_links", False)
    assert not box(w).isChecked() and len(laid) == 2


def test_step_back_does_not_stop_at_the_tick(w):
    steps = len(w.gk.trail)
    w.gk.use(POSE, fetch=False)
    w.gk.use(None)
    w.gk.tunings.clear()
    before = len(w.gk.trail)
    box(w).click()
    assert len(w.gk.trail) == before > steps and not w.gk.tunings
    w.gk.back()  # the step before the tick: the pose is back
    assert w.gk.perspective is not None and w.gk.clear_links()


def test_it_is_greyed_where_the_view_places_the_nodes(w, qtbot):
    box(w).click()
    w.gk.use(POSE, fetch=False)
    tick = box(w)
    assert not tick.isEnabled() and tick.isChecked()  # the setting keeps its value
    assert tick.toolTip() == "This view places the nodes itself"
    w.gk.use(None)
    assert box(w).isEnabled() and "not behind them" in box(w).toolTip()
    assert all(lines(w)[1])
    w.gk.widget.place_centres({n: (i * 300.0, 0.0) for i, n in enumerate("abc")})
    assert not box(w).isEnabled()
    w.gk.widget.place_centres(None)
    assert box(w).isEnabled()
