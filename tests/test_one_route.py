"""One way to show a panel (qt-graphkit D90): every former route is the same op through the desk's
door, saying who it is by; and what a script presses is the script's in the trail."""

import pytest
from graphkit_core.components import words as W
from qt_graphkit.widgets.channel import channel

from qt_graphkit_app.main import MainWindow


def by_menu(w, name):
    title = w.desk.surface(name).title
    action = next(a for a in w.panels_button.menu().actions() if a.text() == title)
    action.trigger()


ROUTES = {
    "the switch": lambda w, n: w.panel_switches[n].set_shown(True),
    "its button over the graph": lambda w, n: w.panel_switches[n].button.click(),
    "the dock-like handle": lambda w, n: w.desk_view.handle(n).show(),
    "a bare op on the desk": lambda w, n: w.desk_view.op({"op": "show", "surface": n}),
    "the Panels menu": by_menu,
    "the window": lambda w, n: w.show_panel(n),
}
SWITCHES = ("its button over the graph", "the Panels menu")


@pytest.fixture
def window(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    return w


@pytest.fixture
def told(window):
    """What is told of the Lenses panel through the one channel, while a test runs."""
    seen = []

    def listen(event, _widget):
        if event.where == "lenses":
            seen.append((event.what, event.by))

    channel().told.connect(listen)
    yield seen
    channel().told.disconnect(listen)


def stands(w, name="lenses"):
    s = w.desk.surface(name)
    switch = w.panel_switches[name]
    return (
        s.shown,
        s.placement,
        w.desk.set_by(name, W.SHOWING),
        switch.button.isChecked(),
        switch.card.isVisible(),
        w.desk_view.showing(name).level,
    )


@pytest.mark.parametrize("route", ROUTES)
def test_a_panel_shown_by_each_route_stands_the_same_and_says_who_it_was_by(window, told, route):
    assert stands(window)[:2] == (False, "floating")
    ROUTES[route](window, "lenses")
    assert stands(window) == (True, "floating", W.HAND, True, True, W.OPEN)
    assert told == [(W.ASKED, W.HAND), (W.OPENED, W.HAND)]
    told.clear()
    ROUTES[route](window, "lenses")
    if route in SWITCHES:  # pressed again, it is put away: by the person, too
        assert stands(window) == (False, "floating", W.HAND, False, False, W.HIDDEN)
        assert told == [(W.CLOSED, W.HAND)]
    else:  # shown already: nothing changes (the handle, as a dock, says nothing then)
        assert stands(window) == (True, "floating", W.HAND, True, True, W.OPEN)
        assert told == ([] if route == "the dock-like handle" else [(W.ASKED, W.HAND)])


def test_a_tools_outcome_asks_as_an_agent_and_what_the_person_closed_stays_closed(window, told):
    assert window.show_panel("lenses", by=W.AGENT)
    assert stands(window)[:3] == (True, "floating", W.AGENT)
    assert told == [(W.ASKED, W.AGENT), (W.OPENED, W.AGENT)]
    window.panel_switches["lenses"].button.click()  # the person closes it
    assert stands(window)[:3] == (False, "floating", W.HAND)
    told.clear()
    assert not window.show_panel("lenses", by=W.AGENT)  # refused: a quiet line offers to allow it
    assert stands(window)[:3] == (False, "floating", W.HAND) and told == []
    assert window.show_panel("lenses")  # the person's own ask is the allowing
    assert stands(window)[:3] == (True, "floating", W.HAND)


def test_a_published_view_opens_the_viewer_by_whoever_published(window):
    from graphkit_core.tools import ToolOutcome

    done = ToolOutcome("ok")
    window.toolbox.called.emit("publish_view", {}, done)  # the chat's model
    assert window.desk.surface("cypher").shown
    assert window.desk.set_by("cypher", W.SHOWING) == W.AGENT
    window.show_panel("cypher", False)
    window._link_called("publish_view", {}, done, "user")  # the person, from their editor
    assert window.desk.surface("cypher").shown
    assert window.desk.set_by("cypher", W.SHOWING) == W.HAND
    assert window._outcome_by == W.AGENT  # only for that one outcome


def test_a_scripts_press_is_the_scripts_in_the_trail_and_an_agents_the_agents(window):
    from graphkit_core.perspective.trail import AGENT, PERSON, SCRIPT

    window.open_source("demo")
    gk, display = window.gk, window.guide_display
    for by, step_by in ((W.SCRIPT, SCRIPT), (W.AGENT, AGENT), (W.HAND, PERSON)):
        with display.pressing(by):  # what the guide's display opens round each press
            gk.fit_all()
        assert gk.trail.steps[-1].by == step_by
        assert gk.driver == PERSON  # as it was, once the press is over
