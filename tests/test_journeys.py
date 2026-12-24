"""Journeys (experimental, D29): a journey's guesses, offered in the Journey menu."""

import dataclasses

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


def test_guesses_show_their_view_panels_and_card_without_a_row(qtbot, monkeypatch):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    used = []
    monkeypatch.setattr(w.gk, "use", lambda p, **params: used.append((p, params)))
    w.open_journey(EXAMPLES / "from-top-to-x.toml")
    row = w.graph_widget.choices
    assert not row.isVisible()  # no row of buttons along the bottom (dropped 2026-12-16)
    w._build_journey_menu()
    labels = [a.text() for a in w.journey_menu.actions()]
    assert "Overview" in labels and "Qt in its parts" in labels
    assert app_state.load()["last_journey"].endswith("from-top-to-x.toml")
    w.panel_switches["console"].set_shown(True)
    w.journeys.show_guess("qt-parts")
    assert used[-1][0].endswith("perspectives/components.toml")
    assert used[-1][1] == {"split_qt": True}
    assert not w.panel_switches["console"].shown()  # the guess hides it
    card = w.journeys.card
    assert card.isVisible() and "Qt in its parts" in card.title.text()
    assert "Best guess." in card.findChild(type(w.journeys.text)).toPlainText()
    w._build_journey_menu()
    assert next(a for a in w.journey_menu.actions() if a.text() == "Qt in its parts").isChecked()
    w.close_journey()
    assert not card.isVisible()
    assert app_state.load()["last_journey"] is None


def test_the_example_mutations_load_with_their_perspectives():
    from graphkit_core.journey import bind, load_mutations
    from graphkit_core.model import Node

    from qt_graphkit_app.journeys import MUTATIONS

    ms = load_mutations(MUTATIONS)
    gui = Node("Component:Gui", "Component", "Gui", {"kind": "module", "uses": 5})
    coin = Node("Component:bundled:coin", "Component", "Coin3D", {"kind": "bundled"})
    assert [o.mutation.name for o in ms.offered(gui)] == ["dependencies", "inside", "back"]
    assert "render" in [o.mutation.name for o in ms.offered(coin)]
    for node in (gui, coin):
        for o in ms.offered(node):
            load(o.mutation.perspective).bind(**bind(o.mutation, node))


def test_buttons_around_a_node_offer_its_mutations_while_a_journey_is_open(qtbot, monkeypatch):
    from graphkit_core.model import Node

    w = MainWindow()
    qtbot.addWidget(w)
    w.show()
    used = []
    monkeypatch.setattr(w.gk, "use", lambda p, **params: used.append((p, params)))
    w.open_journey(EXAMPLES / "from-top-to-x.toml")
    w.gk.graph.add_node(Node("Component:Gui", "Component", "Gui", {"kind": "module", "uses": 5}))
    w.gk.select("Component:Gui")
    ring = w.graph_widget.actions
    assert [b.text() for b in ring.buttons] == ["Dependencies", "Inside", "Back to the layers"]
    with qtbot.waitSignal(w.graph_widget.action_chosen):
        ring.buttons[0].click()
    assert used[-1][0].endswith("perspectives/uses-by-kind.toml")
    assert used[-1][1]["path"] == "src/Gui/" and used[-1][1]["focus"] == "Component:Gui"
    assert w.gk.selected == ["Component:Gui"]  # the node stays selected
    w.close_journey()
    assert ring.buttons == [] and w.graph_widget.action_provider is None


def test_fit_all_from_the_view_menu_and_when_a_source_opens(qtbot, monkeypatch):
    w = MainWindow()
    qtbot.addWidget(w)
    fits = []
    monkeypatch.setattr(w.graph_widget, "fit_all", lambda: fits.append(1) or True)
    w.open_source("demo")
    assert w.graph_widget.sync.auto_fit  # every load, the first included, ends fitted
    view = next(a for a in w.menuBar().actions() if a.text() == "&View").menu()
    act = next(a for a in view.actions() if a.text() == "&Fit graph")
    assert act.shortcut().toString() == "Ctrl+0"
    act.trigger()
    assert fits == [1]


def test_the_backstage_window_opens_from_the_view_menu_and_keeps_its_place(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.open_source("demo")
    view = next(a for a in w.menuBar().actions() if a.text() == "&View").menu()
    act = next(a for a in view.actions() if a.text() == "&Backstage window")
    assert act.shortcut().toString() == "Ctrl+Shift+K"
    act.trigger()
    win = w.backstage_window
    assert win.isVisible() and "stage:steps" in win.view.graph
    assert w.gk.tuning_sets.root.name == "tuning-sets"
    win.move(140, 90)
    win.close()  # its place is kept for the next time
    from qt_graphkit_app import state as app_state

    assert app_state.load().get("backstage_geometry")
    again = w.show_backstage()
    assert again is not win and again.isVisible()
    again.close()


def test_a_palette_in_the_work_items_folder_names_the_colours(qtbot, tmp_path):
    from graphkit_core.perspective.palette import palette, use_palette

    w = MainWindow()
    qtbot.addWidget(w)
    w.settings = dataclasses.replace(w.settings, work_items_dir=str(tmp_path / "items"))
    root = w.work_items_dir()
    root.mkdir(parents=True)
    try:
        (root / "palette.toml").write_text(
            '[[colors]]\nname = "teal"\nhex = "#2a8c8c"\naliases = ["1st level - key"]\n'
        )
        w._update_work_items_dir()
        assert palette().hex_of("1st level - key") == "#2a8c8c"
        (root / "palette.toml").write_text("[[colors]]\nhex = 3\n")
        w._update_work_items_dir()  # a bad file: said why, and the default is used
        assert "palette.toml not used" in w.palette_problem
        assert palette().hex_of("orange")
    finally:
        use_palette(None)


def test_a_walk_from_the_backstage_window_over_the_demo_source(qtbot):
    from qt_graphkit_app import state as app_state

    w = MainWindow()
    qtbot.addWidget(w)
    w.open_source("demo")
    qtbot.waitUntil(lambda: w.gk.schema is not None, timeout=3000)  # probed off-thread
    assert list((app_state.cache_dir() / "schemas").glob("*.schema.json"))
    win = w.show_backstage()
    posts = {label: key for key, label, _t, _on in win._guideposts("stage:query")}
    start = next(label for label in posts if label.startswith("Walk: "))
    win._on_guidepost("stage:query", posts[start])
    qtbot.waitUntil(lambda: bool(w.gk.rings), timeout=3000)
    assert "walk:focus" in win.view.graph and w.gk.perspective is None  # the plain view
    win.close()


def test_a_source_can_start_with_a_perspective(qtbot, monkeypatch):
    from graphkit_core.source_config import BUILTIN, Start

    w = MainWindow()
    qtbot.addWidget(w)
    asked = []
    monkeypatch.setattr(w.graph_widget, "load_async", lambda **kw: asked.append(kw) or True)
    top = EXAMPLES / "perspectives/components.toml"
    start = Start((), None, {"split_qt": True}, top)
    w.sources["top"] = dataclasses.replace(BUILTIN["demo"], start=start)
    w.open_source("top")
    assert w.gk.perspective.name == "components"
    assert asked[-1]["named"] == "components" and asked[-1]["params"]["split_qt"] is True
    start = Start((), None, {}, EXAMPLES / "absent.toml")
    w.sources["top"] = dataclasses.replace(BUILTIN["demo"], start=start)
    w.open_source("top")  # says so; the window stays
    assert "cannot start with" in w.graph_widget.status.text()
