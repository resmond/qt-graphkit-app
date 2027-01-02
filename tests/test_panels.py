"""Panels on the desk (D69): shown from their buttons over the graph, floating or docked, a bar
of buttons and options on each, and a console that takes typing anywhere in it."""

import pytest
from qt_graphkit._qt import QtCore, QtGui, QtWidgets

from qt_graphkit_app.main import MainWindow


@pytest.fixture
def window(qtbot):
    """The window with the viewer and the console docked: the tests below."""
    w = MainWindow()
    qtbot.addWidget(w)
    w.dock_panels()  # in the bottom row (they start hidden, D28)
    w.show()
    return w


def test_all_panels_but_the_explorer_start_hidden_and_show_from_buttons_over_the_graph(qtbot):
    from qt_graphkit_app import state as app_state

    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    column = w.graph_widget.panel_buttons
    assert list(column.buttons) == ["explorer", "cypher", "console", "lenses", "review", "chat"]
    assert all(b.isEnabled() for b in column.buttons.values())
    assert [n for n, b in column.buttons.items() if b.isChecked()] == ["explorer"]
    assert not any(d.isVisible() for d in (w.viewer_dock, w.console_dock, w.lenses_dock))
    console = w.panel_switches["console"]
    column.buttons["console"].click()  # floating, over the graph
    assert console.card.isVisible() and console.card.isAncestorOf(w.console_input)
    assert console.card.bar.isAncestorOf(w.console_controls)
    assert w.desk.surface("console").placement == "floating"
    graph = w.desk_view.panel("graph").geometry()
    assert graph.contains(console.card.geometry().center())  # over the graph
    assert column.buttons["console"].isChecked() and w.console_action.isChecked()
    column.buttons["console"].click()
    assert not console.card.isVisible() and not w.console_action.isChecked()
    w.console_action.trigger()  # the menu and Ctrl+` too
    assert console.card.isVisible()
    console.card.dock_b.click()  # into the bottom row, remembered: once, in the desk's layout
    assert w.desk.surface("console").placement == "docked" and console.placement == "docked"
    w._desk_timer.timeout.emit()  # what the timer would keep a moment later
    kept = {x["id"]: x["placement"] for x in app_state.load()["desk"]["surfaces"]}
    assert kept["console"] == "docked" and "panel_placement" not in app_state.load()
    assert w.bottom_docks() == [w.console_dock]
    console.card.dock_b.click()  # and over the graph again
    assert console.placement == "floating" and not w.bottom_docks()
    console.card.hide_b.click()
    assert not column.buttons["console"].isChecked()
    w.set_panel_available("lenses", False, "no lenses yet")
    assert not column.buttons["lenses"].isEnabled()


def test_every_panel_has_a_bar_with_its_buttons(window, qtbot):
    dv = window.desk_view
    console = dv.panel("console")
    assert console.title.text() == "Console" and not console.title.isVisible()
    for b in (console.more_b, console.size_b, console.dock_b, console.hide_b):
        assert b.isVisible()
    graph = dv.panel("graph")
    assert not graph.hide_b.isVisibleTo(graph)  # the graph is always there
    console.dock_b.click()
    assert window.console_dock.isFloating()
    console.dock_b.click()
    assert not window.console_dock.isFloating()
    console.hide_b.click()
    assert not window.console_dock.isVisible() and not window.console_action.isChecked()


def test_the_options_menu_text_size_own_options_then_attention(window, qtbot):
    dv = window.desk_view
    m = dv.build_options("cypher")
    texts = [a.text() for a in m.actions()]
    assert texts[0] == ""  # the text size row (a widget)
    size = m.findChild(QtCore.QObject, "mpanel-text-size")
    assert size is not None and size.text() == "100%"
    low = m.findChild(QtCore.QObject, "mpanel-attention-low")
    low.click()
    assert window.desk.surface("cypher").attention == "low"
    assert dv.panel("cypher").property("attention") == "low"


def test_typing_or_pasting_in_the_console_output_goes_to_its_input(window, qtbot):
    out, line = window.console.output, window.console_input
    out.setFocus()
    qtbot.keyClicks(out, "1+1")
    assert line.toPlainText() == "1+1" and line.hasFocus()
    line.clear()
    QtGui.QGuiApplication.clipboard().setText("gk")
    qtbot.keyClick(out, QtCore.Qt.Key.Key_V, QtCore.Qt.KeyboardModifier.ControlModifier)
    assert line.toPlainText() == "gk"
    out.setFocus()
    qtbot.mouseClick(out.viewport(), QtCore.Qt.MouseButton.LeftButton)
    assert line.hasFocus()


def test_one_title_row_for_the_console_and_the_viewer(window):
    bar = window.desk_view.panel("console").bar
    assert window.console_button.parent() is window.console_controls
    assert bar.isAncestorOf(window.console_controls)
    assert bar.isAncestorOf(window.console_panel.history_button)
    window.set_console_mode("preview")
    assert not window.console_panel.history_button.isVisible()
    window.set_console_mode("console")
    assert window.console_panel.history_button.isVisible()
    viewer = window.desk_view.panel("cypher")
    assert viewer.bar.isAncestorOf(window.viewer.controls)
    assert viewer.title.text() == "Cypher viewer"
    assert not window.viewer.status.isVisible()


def test_console_input_on_top_runs_blocks_and_keeps_history(window, qtbot):
    panel, line = window.console_panel, window.console_input
    assert panel.splitter.widget(0) is line and panel.splitter.widget(1) is window.console.output
    a, b = panel.splitter.sizes()[:2]
    assert a > 2 * b  # the input has most of the room at first
    line.setFocus()
    line.setPlainText("def twice(x):\n    return 2 * x\nresult = twice(21)\nresult")
    line.moveCursor(QtGui.QTextCursor.MoveOperation.End)
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Return)
    assert window.namespace["result"] == 42
    out_text = window.console.output.toPlainText()
    assert out_text.rstrip().endswith("42") and "\n>>> def twice(x):" in out_text
    assert line.toPlainText() == ""
    qtbot.keyClicks(line, "if True:")
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Return)  # an open block: a new, indented line
    assert line.toPlainText() == "if True:\n    "
    qtbot.keyClicks(line, "seen = 1")
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Return)  # still open: another line
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Return)  # an empty line ends the block: runs
    assert window.namespace["seen"] == 1
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Up)
    assert line.toPlainText().startswith("if True:")
    qtbot.keyClicks(line, "")
    line.setPlainText("1/0")
    line.moveCursor(QtGui.QTextCursor.MoveOperation.End)
    qtbot.keyClick(line, QtCore.Qt.Key.Key_Return)
    assert "ZeroDivisionError" in window.console.output.toPlainText()


def test_the_bottom_row_is_low_and_the_panels_level(window, qtbot):
    window.resize(1400, 1000)
    qtbot.waitUntil(lambda: window.desk_view.height() > 700)
    viewer, console = window.desk_view.panel("cypher"), window.desk_view.panel("console")
    assert viewer.height() < 0.35 * window.height()
    assert viewer.geometry().top() == console.geometry().top()
    assert viewer.geometry().bottom() == console.geometry().bottom()
    assert viewer.geometry().right() < console.geometry().left()


def test_the_layout_card_shows_and_changes_what_the_desk_has(window, qtbot):
    """What was the Layout menu (qt-graphkit D75), the desk's own values, whoever changes them."""
    window.layout_card.click()
    body = window.mwidgets.bodies["layout-card"]
    keys = ["standard", "panels", "make-room", "text", "density", "motion", "scheme", "tone"]
    assert body.isVisible() and list(body.shown) == [f"layout-card/{k}" for k in keys]

    def picks(key):
        return {
            b.text(): b
            for b in body.shown[f"layout-card/{key}"].findChildren(QtWidgets.QPushButton)
        }

    def chosen(key):
        return [t for t, b in picks(key).items() if b.isChecked()]

    look, theme = window.desk.look, window.desk.theme
    for key in keys[4:]:
        assert chosen(key) == [(look | theme)[key]]
    picks("density")["compact"].click()
    assert window.desk.look["density"] == "compact"
    qtbot.waitUntil(lambda: chosen("density") == ["compact"])
    window.desk_view.op({"op": "scheme", "value": "medium"})  # an agent, say
    qtbot.waitUntil(lambda: chosen("scheme") == ["medium"])
    panels = {a.text(): a for a in window.panels_button.menu().actions()}
    window.panels_button.menu().aboutToShow.emit()
    assert (
        len(panels) == 11
        and {"Explorer", "Diff", "Outline"} <= set(panels)
        and not panels["Lenses"].isChecked()
    )
    panels["Lenses"].trigger()
    assert window.desk.surface("lenses").shown
    window.panels_button.menu().aboutToShow.emit()
    assert panels["Lenses"].isChecked()
    was = window.make_room_action.isChecked()
    body.shown["layout-card/make-room"].findChild(QtWidgets.QCheckBox).click()
    assert window.make_room_action.isChecked() is not was
    assert window.desk.surface("console").placement == "docked"  # the fixture docked it
    body.shown["layout-card/standard"].click()
    assert window.desk.surface("console").placement == "floating"  # as its spec says it starts
    assert window.desk.surface("explorer").placement == "docked"


def test_the_zoom_controls_and_keys(window, qtbot):
    zoom = window.zoom_controls
    zoom.out_b.click()
    assert window.desk.view["zoom"] < 1 and zoom.level.text() != "100%"
    zoom.level.click()
    assert window.desk.at_home() and zoom.level.text() == "100%"
    keys = {sc.key().toString() for sc in window.desk_shortcuts}
    assert {"Ctrl+Shift+-", "Ctrl+Shift+0", "Ctrl+Shift+9"} <= keys


def test_the_layout_is_kept_between_runs_but_panels_start_as_they_did(window, qtbot):
    from qt_graphkit_app import state as app_state

    window.desk_view.op({"op": "area", "area": "bottom", "size": 0.4})
    window.desk_view.op({"op": "density", "value": "compact"})
    window._desk_timer.timeout.emit()  # what the timer would keep a moment later
    assert app_state.load()["desk"]["sizes"]["bottom"] == 0.4
    again = MainWindow()
    qtbot.addWidget(again)
    assert again.desk.sizes["bottom"] == 0.4 and again.desk.look["density"] == "compact"
    assert again.console_dock.isHidden()  # shown at the end of the last run, hidden at start


def test_the_theme_picks_the_desks_scheme(qtbot):
    from dataclasses import replace

    from graphkit_core.settings.store import Settings

    w = MainWindow(settings=Settings(theme="light"))
    qtbot.addWidget(w)
    assert w.desk.theme["scheme"] == "light"
    w.apply_settings(replace(w.settings, theme="dark"))
    assert w.desk.theme["scheme"] == "dark"


def test_agents_change_the_layout_over_the_link(window):
    from graphkit_core.mwidget.desk import LayoutError
    from graphkit_core.mwidget.tools import layout_tools

    tools = {t.name: t for t in layout_tools(lambda: window.desk, window.desk_view.apply_strict)}
    out = tools["layout_op"].handler(
        ops=[{"op": "guide_focus", "surfaces": ["console"]}, {"op": "fit", "surfaces": ["console"]}]
    )
    assert out["done"] == 2
    assert window.desk_view.panel("console").property("attention") == "high"
    with pytest.raises(LayoutError):
        tools["layout_op"].handler(ops=[{"op": "dock", "surface": "nowhere"}])
    window.link_action.setChecked(True)  # the editor link lists them among its tools
    assert window.link is not None
    names = {s.name for s in window.link.dispatcher.specs()}
    window.link_action.setChecked(False)
    assert {"layout_state", "layout_op"} <= names


def test_a_guide_script_may_shrink_float_zoom_and_fit_panels(window, qtbot):
    """Scriptlets press the desk's placement and zoom like any safe target (2026-12-19)."""
    d, display = window.desk, window.guide_display
    sid = next(s.id for s in d.surfaces if s.shown and s.placement == "docked")
    t = display.target(f"desk.{sid}.shrunk")
    assert t is not None and t.safe and t.checked is False
    display.press(f"desk.{sid}.shrunk")
    assert d.surface(sid).placement == "shrunk" and display.target(f"desk.{sid}.shrunk").checked
    display.press(f"desk.{sid}.shrunk")
    assert d.surface(sid).placement == "floating"  # grown, a shrunk panel floats
    display.press(f"desk.{sid}.floating")
    assert (
        d.surface(sid).placement == "docked" and not display.target(f"desk.{sid}.floating").checked
    )
    display.press(f"desk.{sid}.floating")
    assert d.surface(sid).placement == "floating"
    display.press("desk.zoom-out")
    assert d.view["zoom"] < 1.0
    display.press("desk.zoom-home")
    assert d.view["zoom"] == 1.0
    for name in ("desk.zoom-in", "desk.fit"):
        assert display.target(name).safe


def test_the_guide_brings_up_a_hidden_panel_it_needs(window, qtbot):
    """A step pointing into a hidden panel shows that panel first (2026-12-19)."""
    d, display = window.desk, window.guide_display
    hidden = next(
        s.id for s in d.surfaces if not s.shown and f"desk.{s.id}.shrunk" in display._entries
    )
    assert not display.target(f"desk.{hidden}.shrunk").visible
    assert display.reveal(f"desk.{hidden}.shrunk") is True
    assert d.surface(hidden).shown
    qtbot.waitUntil(lambda: display.target(f"desk.{hidden}.shrunk").visible)
    assert display.reveal(f"desk.{hidden}.shrunk") is False  # already up: nothing to do
    assert display.reveal("desk.zoom") is False  # not a panel


def test_answers_to_a_scripts_questions_are_kept(window, tmp_path):
    script = tmp_path / "ask.toml"
    script.write_text(
        'kind = "guide script"\ntitle = "Asking"\n\n[[step]]\nname = "one"\ntitle = "One"\n'
        'text = "Look."\nquestion = "What do you see?"\n'
    )
    scripts = window.scripts
    scripts.answers_to = tmp_path / "answers"
    assert scripts.open(script)
    assert scripts.asks() is None  # not at a step yet
    scripts.run.cursor.go("one")
    assert scripts.asks() == ("one", "What do you see?")
    scripts.answer("one", "a graph")
    assert scripts.answer_for("one") == "a graph"
    assert (tmp_path / "answers" / "ask.jsonl").read_text().count('"answer": "a graph"') == 1


def test_a_guide_script_may_make_a_panel_or_an_area_smaller_and_larger(window, qtbot):
    """Scriptlets look for the size a panel stops being useful at (2026-12-19)."""
    d, display = window.desk, window.guide_display
    before = d.sizes["bottom"]
    display.press("desk.area.bottom.smaller")
    assert d.sizes["bottom"] < before
    display.press("desk.area.bottom.larger")
    assert abs(d.sizes["bottom"] - before) < 0.01
    sid = "console"
    w0 = d.rect(sid).w
    display.press(f"desk.{sid}.smaller")
    assert d.surface(sid).placement != "docked" and d.rect(sid).w < w0
    assert display.target(f"desk.{sid}.larger").safe


def test_a_layout_from_the_earlier_look_keeps_its_scheme(qtbot):
    """The owner's settings said light and the layout dark: the new look came up light."""
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app import state as app_state

    w = MainWindow(settings=Settings(theme="light"))
    qtbot.addWidget(w)
    w.desk_view.op({"op": "scheme", "value": "dark"})
    kept = {k: v for k, v in w.desk.to_json().items() if k != "style"}
    app_state.remember(desk=kept)
    again = MainWindow(settings=Settings(theme="light"))
    qtbot.addWidget(again)
    assert again.desk.theme["scheme"] == "dark"


def test_all_text_follows_one_size_and_it_is_kept(window, qtbot):
    """− 100% + in the Layout card (qt-graphkit D84): panels, bars and cards together."""
    from graphkit_core.mwidget import design
    from qt_graphkit.widgets.look import set_text

    window.layout_card.click()
    body = window.mwidgets.bodies["layout-card"]
    before = body.sizeHint().height()
    window.desk_view.op({"op": "text", "scale": 1.5})
    try:
        qtbot.waitUntil(lambda: body.sizeHint().height() > before * 1.2)
        px = window.desk_view.base_px
        assert px == 27
        assert f"font-size: {design.px(px, 'bar')}px" in window.menuBar().styleSheet()
        assert f"font-size: {design.px(px, 'bar')}px" in window.statusBar().styleSheet()
        assert window.desk.to_json()["text"] == 1.5
    finally:
        set_text(1.0)
