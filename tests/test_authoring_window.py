"""The authoring window (D67, D68): the view over the schema with three MWidget cards drawn the
unfolding way; the owner's defaults a-d; a person's preferences and card states kept in their
MWidget store; each card can be turned off; Back and Try a move on the Tuning card."""

import json
import runpy
from pathlib import Path

import pytest
from graphkit_core.authoring.preferences import OPTIONS, OVERVIEW, TUNING
from graphkit_core.mwidget import Defaults, Store
from graphkit_core.schema import Schema
from qt_graphkit.widgets import CursorBody, UnfoldingBody

from qt_graphkit_app.authoring import AuthoringWindow, start_label

FIXTURE = Path(__file__).parent / "fixtures" / "authoring-schema.json"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "authoring" / "authoring.py"


@pytest.fixture
def schema():
    return Schema.from_dict(json.loads(FIXTURE.read_text()))


@pytest.fixture
def paths(tmp_path):
    return tmp_path / "mwidgets.json", tmp_path / "rules.json"


def make(qtbot, schema, paths, moves=()):
    store, rules = paths
    w = AuthoringWindow(schema, None, moves, Store(store), Defaults(rules))
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    return w


def test_it_opens_from_a_class_with_three_cards_and_the_owners_defaults(qtbot, schema, paths):
    w = make(qtbot, schema, paths, [("step", "CONTAINS", "out", "Function")])
    assert w.view.query.vars[0].label == "Class" and w.view.query.cursor == "f"
    assert not w.view.query.history  # the recipe is not undone
    assert set(w.cards) == {OPTIONS, TUNING, OVERVIEW}
    assert isinstance(w.mwidgets.bodies[TUNING], CursorBody)  # D68: the row cursor
    assert isinstance(w.mwidgets.bodies[OPTIONS], UnfoldingBody)
    p = w.view.prefs
    assert (p.way, p.glide) == ("move and change look", "glides along")  # a
    assert p.pointing.startswith("callout")  # b
    assert w.view.rich() == ["f"]  # c
    for card in w.cards.values():  # d: each shown, as its label until opened
        assert card.presence.shown
    assert "MATCH (c)-[:CONTAINS]->(f:Function)" in w.cypher()


def test_a_preference_changes_the_view_and_is_kept(qtbot, schema, paths):
    w = make(qtbot, schema, paths)
    w.mwidgets.set_value(TUNING, "pointing", 1)
    assert w.view.prefs.pointing == "lens over it"
    w.mwidgets.set_value(TUNING, "pace", 1000)  # D68: one pace, each step a share of it
    assert w.view.prefs.tuned("glide") == 1000
    assert w.steps.times["glide"].text() == "1000 ms"
    again = make(qtbot, schema, paths)
    assert again.view.prefs.pointing == "lens over it" and again.view.prefs.tuned("glide") == 1000


def test_a_card_can_be_turned_off_entirely_and_stays_off(qtbot, schema, paths):
    w = make(qtbot, schema, paths)
    w.mwidgets.set_value(OPTIONS, "overview", False)
    assert not w.cards[OVERVIEW].presence.shown
    assert not w.cards[OVERVIEW].chip.isVisible() and not w.overview.isVisible()
    w.mwidgets.set_value(OPTIONS, "tuning", False)
    again = make(qtbot, schema, paths)
    assert not again.cards[OVERVIEW].presence.shown and not again.cards[TUNING].presence.shown
    assert again.cards[OPTIONS].presence.shown
    again.mwidgets.set_value(OPTIONS, "overview", True)
    assert again.cards[OVERVIEW].presence.shown


def test_a_cards_last_state_is_kept(qtbot, schema, paths):
    w = make(qtbot, schema, paths)
    body = w.mwidgets.bodies[OVERVIEW]
    body.pin.setChecked(True)  # left open
    assert w.mwidgets.kept_open(OVERVIEW)
    again = make(qtbot, schema, paths)
    assert again.mwidgets.kept_open(OVERVIEW) and again.cards[OVERVIEW].presence.open
    assert not again.mwidgets.kept_open(TUNING)  # shrunk stays shrunk


def test_undo_and_start_again_are_offered(qtbot, schema, paths):
    w = make(qtbot, schema, paths, [("step", "CONTAINS", "out", "Function")])
    w.view.choose(w.view.phantoms[0][1])
    qtbot.waitUntil(lambda: not w.view.busy, timeout=5000)
    w.mwidgets.actions[f"{OPTIONS}/undo"].trigger()
    qtbot.waitUntil(lambda: not w.view.busy, timeout=5000)
    assert w.view.query.cursor == "f"
    w.mwidgets.actions[f"{OPTIONS}/again"].trigger()
    qtbot.waitUntil(lambda: not w.view.busy, timeout=5000)
    assert len(w.view.query.vars) == 1


def test_back_and_try_a_move_are_on_the_tuning_card(qtbot, schema, paths):
    w = make(qtbot, schema, paths, [("step", "CONTAINS", "out", "Function")])
    assert "f (Function)" in w.here.text()
    w.mwidgets.actions[f"{TUNING}/try"].trigger()
    qtbot.waitUntil(lambda: not w.view.busy, timeout=5000)
    moved = w.view.query.cursor
    assert moved != "f" and moved in w.here.text()
    w.mwidgets.actions[f"{TUNING}/back"].trigger()
    qtbot.waitUntil(lambda: not w.view.busy, timeout=5000)
    assert w.view.query.cursor == "f"


def test_start_label():
    from graphkit_core.authoring import Terrain

    assert start_label(Terrain(Schema.from_dict(json.loads(FIXTURE.read_text())))) == "Class"


def test_the_example_opens_the_eight_variable_query(qtbot, schema, monkeypatch):
    opened = {}

    class Window:
        source_name = None

        def open_authoring(self, schema, label, moves):
            opened.update(schema=schema, label=label, moves=moves)

    monkeypatch.setattr(
        "graphkit_core.schema.SchemaStore.load",
        lambda self, source, project="", revision="": schema,
    )
    runpy.run_path(str(EXAMPLE), {"app_window": Window(), "gk": None})
    assert opened["label"] == "Class" and len(opened["moves"]) == 14
    from graphkit_core.authoring import Query, Terrain, build

    q = build(Query.start(Terrain(schema), "Class"), opened["moves"])
    assert len(q.vars) == 8
