"""The window's panels are registered from their spec files (qt-graphkit D90): where each stands,
how, whether it shows at the start and what it needs come from ``mwidgets/panels``."""

from graphkit_core.components import Engine
from graphkit_core.components import words as W

from qt_graphkit_app.bars import panel_specs
from qt_graphkit_app.main import MainWindow

NOT_ON_THE_DESK = {"code", "properties"}  # their sizes only: they stand in qt-graphkit's widgets


def test_every_panel_of_the_window_is_as_its_spec_file_says(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    specs = panel_specs()
    assert {s.id for s in w.desk.surfaces} == set(specs) - NOT_ON_THE_DESK
    for s in w.desk.surfaces:
        spec, d = specs[s.id], specs[s.id].description
        assert w.desk.specs[s.id] == spec and s.title == spec.title
        assert d.goes_back_after is None  # a panel stays: it is no card
        assert s.home_area == d.at and s.family == spec.register["family"]
        assert s.standard_placement == ("floating" if d.stands[0] == W.FLOATING else "docked")
        assert s.placement == s.standard_placement  # nothing kept yet: as registered
        if s.id not in ("chat", "work-items"):  # those two: the setting classic_panels says
            assert s.standard_shown == W.above(d.starts, W.AWAY)
    floats_first = {s.id for s in w.desk.surfaces if s.standard_placement == "floating"}
    assert floats_first == {"cypher", "console", "lenses", "review"}
    assert w.desk.surface("lenses").float_at == ("top-left", 0.4, 0.88)
    assert "graph" in w.desk_view.fixed and "graph" in w.desk_view.plain
    Engine(w.desk.components())  # every component a description names is there


def test_the_sizes_that_were_constants_are_the_specs(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    assert w.room.code_sizes == {"part": (60, 12), "full": (100, 25), "wish": (120, 60)}
    assert w.room.lenses_least == (46, 22)
    assert w._properties_px() == (200, 320)
    assert w.panel_specs["explorer"].register["most_share"] == 0.4


def test_what_a_script_or_an_agent_may_press_in_a_panel_is_what_its_spec_declares(qtbot):
    """Safe to press is declared by the component (the owner, 2026-12-27; D90): each control says
    its effect in the tools' words, and only "view" may be pressed by others."""
    w = MainWindow()
    qtbot.addWidget(w)
    display = w.guide_display
    for id in ("lenses", "review"):
        spec = w.panel_specs[id]
        assert len(spec.items) >= 10
        for item in spec.items:
            target = display.target(f"{id}.{item.key}")
            assert target is not None, f"{id}.{item.key} is declared and has no widget"
            assert target.title == item.label
            assert item.others_may_press == (item.effect == "view")
            if target.kind != "list":  # of a list the rows are pressed, not the list
                assert target.safe == item.others_may_press
    new, show = (w.panel_specs["lenses"].item(k) for k in ("new", "show"))
    assert (new.effect, show.effect) == ("write", "view")
    assert not display.target("lenses.new").safe and display.target("lenses.show").safe
    assert not display.target("lenses.combine").safe  # not said what it does: the person's
