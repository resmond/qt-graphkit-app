"""Journeys (experimental, D29): a journey's guesses as buttons along the bottom of the graph."""

from graphkit_core.journey import load_journey
from graphkit_core.perspective import load

from qt_graphkit_app import state as app_state
from qt_graphkit_app.journeys import EXAMPLES, journey_files
from qt_graphkit_app.main import MainWindow


def test_the_example_journeys_and_their_perspectives_load():
    files = journey_files()
    assert EXAMPLES / "from-top-to-x.toml" in files
    for f in files:
        for g in load_journey(f).guesses:
            if g.perspective and g.perspective.endswith(".toml"):
                load(g.perspective).bind(**dict(g.params))  # parameters it declares


def test_guesses_as_buttons_show_their_view_panels_and_card(qtbot, monkeypatch):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    used = []
    monkeypatch.setattr(w.gk, "use", lambda p, **params: used.append((p, params)))
    w.open_journey(EXAMPLES / "from-top-to-x.toml")
    row = w.graph_widget.choices
    assert list(row.buttons)[:2] == ["overview", "qt-parts"] and row.isVisible()
    assert app_state.load()["last_journey"].endswith("from-top-to-x.toml")
    w.panel_switches["console"].set_shown(True)
    row.buttons["qt-parts"].click()
    assert used[-1][0].endswith("perspectives/components.toml")
    assert used[-1][1] == {"split_qt": True}
    assert not w.panel_switches["console"].shown()  # the guess hides it
    card = w.journeys.card
    assert card.isVisible() and "Qt in its parts" in card.title.text()
    assert "Best guess." in card.findChild(type(w.journeys.text)).toPlainText()
    assert row.buttons["qt-parts"].isChecked()
    w.close_journey()
    assert not row.isVisible() and not card.isVisible()
    assert app_state.load()["last_journey"] is None
