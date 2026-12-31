"""App main window: GraphWidget + console gk + source/view menus + scripts."""

from pathlib import Path

import pytest
from qt_graphkit._qt import Qt

from qt_graphkit_app.main import MainWindow, build_window, parse_args

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def window(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    return w


def test_window_builds_with_one_binding(window):
    # QtPy (ours), Qt.py (NodeGraphQt's, loaded with the GraphWidget) and PyQtGraph agree
    assert window.bindings == {"qtpy": "PySide6", "Qt.py": "PySide6", "pyqtgraph": "PySide6"}
    assert window.centralWidget() is window.desk_view  # the desk (D69), the graph in its centre
    assert window.desk_view.panel("graph").isAncestorOf(window.graph_widget)
    assert window.namespace["gk"].widget is window.graph_widget  # console drives the view
    assert {"Node", "Edge", "Graph", "InMemorySource", "run"} <= set(window.namespace)


def test_menus(window):
    titles = [a.text() for a in window.menuBar().actions()]
    assert titles == ["&Source", "&Query"]  # the others are in the Explorer and under ⋯ (D82)
    assert not window.menuBar().actions()[1].isEnabled()  # until a source is open
    kept = {a.shortcut().toString() for a in window.actions()}  # their keys, with no menu
    assert kept >= {
        *("Ctrl+`", "Ctrl+Shift+L", "Ctrl+Shift+R", "Ctrl+Shift+C", "Ctrl+Shift+Space", "Alt+T"),
        *("Ctrl+0", "Ctrl+L", "Ctrl+E", "Del", "Ctrl+T", "Ctrl+Shift+T", "Ctrl+Alt+N"),
        *("Ctrl+Shift+W", "Ctrl+Shift+J", "Ctrl+Shift+E"),
        *("Ctrl+Shift+K", "Ctrl+Shift+N", "Ctrl+Shift+P", "Ctrl+,"),
    }
    assert not window.graph_widget.text_inside
    window.text_inside_action.trigger()
    assert window.graph_widget.text_inside


def test_a_key_works_without_a_menu(shown, qtbot):
    w = shown
    w.activateWindow()
    was = w.console_action.isChecked()
    qtbot.keyClick(w, Qt.Key.Key_QuoteLeft, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: w.console_action.isChecked() is not was)


def test_demo_source_opens_on_pad_and_its_neighbours(window):
    window.open_source("demo")
    ids = set(window.gk.graph.nodes)
    assert {"PartDesign::Pad", "PartDesign::FeatureExtrude", "PartDesign::Pad::execute"} <= ids
    assert window.graph_widget.status.text().endswith("nodes shown")


def test_show_anchors_selects_and_frames(window, monkeypatch):
    """present.select and a material's anchors: shown, selected and fitted in the view."""
    window.open_source("demo")
    framed = []
    monkeypatch.setattr(window.gk, "frame", lambda *ids: framed.append(ids))
    window.show_anchors(["PartDesign::FeatureExtrude"])
    assert window.gk.selected == ["PartDesign::FeatureExtrude"]
    assert framed == [("PartDesign::FeatureExtrude",)]


def test_expand_and_hide_selected(window):
    window.open_source("demo")
    window.gk.select("PartDesign::FeatureExtrude")
    window.expand_selected()
    assert "PartDesign::ProfileBased" in window.gk.graph
    window.gk.select("PartDesign::ProfileBased")
    window.hide_selected()
    assert "PartDesign::ProfileBased" not in window.gk.graph


def test_example_scripts_run(window, capsys):
    window.run_script(EXAMPLES / "expand_callers.py")
    out = capsys.readouterr().out
    assert "is called by 2: PartDesign::Pad::execute, PartDesign::Pocket::execute" in out
    window.run_script(EXAMPLES / "type_hierarchy.py")
    out = capsys.readouterr().out
    assert out.strip() == (
        "PartDesign::Pad -> PartDesign::FeatureExtrude -> PartDesign::ProfileBased -> "
        "PartDesign::FeatureAddSub -> PartDesign::Feature -> Part::Feature -> "
        "App::GeoFeature -> App::DocumentObject"
    )


def test_command_line_source_and_script(qtbot, capsys):
    w = build_window(
        parse_args(["--source", "demo", "--script", str(EXAMPLES / "expand_callers.py")])
    )
    qtbot.addWidget(w)
    assert w.source_name == "demo" and w.gk.selected == [
        "PartDesign::FeatureExtrude::buildExtrusion"
    ]
    assert "is called by 2" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="unknown source 'nope'"):
        build_window(parse_args(["--source", "nope"]))


@pytest.fixture
def classic(qtbot):
    """The window with the Work items and Chat panels shown at start (classic_panels), and the
    property panel docked beside the graph."""
    from graphkit_core.settings.store import Settings

    w = MainWindow(
        settings=Settings(classic_panels=True, properties_shown=True, properties_floating=False)
    )
    qtbot.addWidget(w)
    w.dock_panels()
    return w


def test_default_layout_viewer_and_console_below_no_work_items(window, qtbot):
    assert window.work_items_dock.isHidden() and window.chat_dock_widget.isHidden()
    assert window.viewer_dock.isHidden() and window.console_dock.isHidden()  # buttons (D28)
    window.dock_panels()
    window.show()
    qtbot.waitExposed(window)
    viewer, console = window.viewer_dock, window.console_dock
    assert window.bottom_docks() == [viewer, console]
    assert viewer.panel().geometry().right() < console.panel().geometry().left()  # viewer left
    assert window.graph_widget.properties_mode == "floating"  # over the graph (D27)
    assert window.graph_widget.properties_box.isHidden()
    window.show_work_items()  # still there, on demand
    qtbot.waitUntil(lambda: window.work_items_dock.isVisible())


def test_layout_work_items_left_properties_right_chat_and_console_below(classic, qtbot):
    window = classic
    split = window.graph_widget.splitter
    assert split.widget(0) is window.graph_widget.sync.node_graph.widget
    assert split.widget(1) is window.graph_widget.properties_box  # top right
    desk = window.desk
    assert desk.surface("work-items").area == "left"  # top left
    assert desk.surface("chat").area == desk.surface("console").area == "bottom"
    assert window.bottom_docks() == [
        window.viewer_dock,
        window.chat_dock_widget,
        window.console_dock,
    ]
    assert window.job_builder_dock.isHidden()  # until a work item is opened in it

    window.show()
    qtbot.waitExposed(window)
    qtbot.waitUntil(lambda: _sides(window)[0] == _sides(window)[1])  # centred after show
    items = window.desk_view.panel("work-items").geometry()
    viewer, chat, console = (h.panel().geometry() for h in window.bottom_docks())
    assert viewer.right() < chat.left() < console.left()  # the viewer, the chat, the console
    assert abs(chat.width() - console.width()) <= 4  # a third each
    assert chat.top() > items.bottom()  # the bottom row is full width
    assert viewer.left() <= items.left()
    assert window.graph_widget.properties.width() >= 200  # the property panel is readable


def _sides(window):
    scene = window.graph_widget.sync.node_graph.widget
    left = scene.mapTo(window, scene.rect().topLeft()).x()
    return left, window.width() - (left + scene.width())


def test_graph_stays_centred_when_the_window_is_resized(classic, qtbot):
    """A window manager maximises or restores the window after it is shown: the desk's areas
    keep their shares, and the property panel follows the work items panel's width (D69)."""
    window = classic
    window.show()
    qtbot.waitExposed(window)
    qtbot.waitUntil(lambda: _sides(window)[0] == _sides(window)[1])
    work = window.desk_view.panel("work-items")
    for size in ((2400, 1300), (1100, 800)):
        window.resize(*size)
        qtbot.waitUntil(lambda w=size[0]: window.width() == w)
        qtbot.waitUntil(lambda: abs(_sides(window)[0] - _sides(window)[1]) <= 2)
        assert abs(work.width() - window.desk.sizes["left"] * window.desk_view.width()) <= 8


def test_the_graph_is_centred_against_whatever_stands_docked_on_the_left(qtbot, tmp_path):
    """Changed on purpose (the owner, 2026-12-27; D90): not Work items by name. The Explorer
    stands there at the start, and the property panel takes its width."""
    from graphkit_core.settings.store import Settings

    w = MainWindow(
        settings=Settings(
            work_items_dir=str(tmp_path / ".work-items"),
            properties_shown=True,
            properties_floating=False,
            panel_text=100,
        )
    )
    qtbot.addWidget(w)
    w.resize(2100, 1000)
    w.open_source("demo")
    w.show()
    qtbot.waitExposed(w)
    assert w.desk.surface("explorer").shown and not w.desk.surface("work-items").shown
    qtbot.waitUntil(lambda: abs(_sides(w)[0] - _sides(w)[1]) <= 2)
    explorer = w.desk_view.panel("explorer")
    assert abs(w.graph_widget.properties_box.width() - explorer.width()) <= 16
    w.desk_view.op({"op": "area", "area": "left", "size": 0.3})
    qtbot.waitUntil(lambda: abs(explorer.width() - 0.3 * w.desk_view.width()) <= 10)
    qtbot.waitUntil(lambda: abs(_sides(w)[0] - _sides(w)[1]) <= 2)
    w.show_panel("explorer", False)  # nothing on the left: a fifth of the window
    qtbot.waitUntil(lambda: abs(w.graph_widget.properties_box.width() - w.width() // 5) <= 6)


def test_properties_float_or_dock_and_the_choice_is_remembered(window, qtbot):
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app import state as app_state

    widget = window.graph_widget
    assert app_state.properties_mode() is None
    widget.float_button  # noqa: B018 - the docked panel's button exists
    widget.properties_card.dock_button.click()
    assert widget.properties_mode == "docked" and app_state.properties_mode() == "docked"
    again = MainWindow()  # the next start keeps the person's choice over the settings
    qtbot.addWidget(again)
    assert again.graph_widget.properties_mode == "docked"
    widget.float_button.click()
    assert app_state.properties_mode() == "floating"
    window.apply_settings(
        Settings(
            message_size="large",
            properties_shown=True,
            properties_floating=False,
            properties_opacity=0.6,
        )
    )
    assert widget.properties_mode == "docked"  # a changed setting is applied now
    effect = widget.properties_card.graphicsEffect()
    assert effect is not None and abs(effect.opacity() - 0.6) < 0.01
    assert widget.status.size_name == "large"


def test_the_property_panel_stays_away_until_the_settings_show_it(window, qtbot):
    """Off by default (qt-graphkit D119): selecting a node shows no properties, in either form."""
    from dataclasses import replace

    graph = window.graph_widget
    window.show()
    qtbot.waitExposed(window)
    window.open_source("demo")
    window.gk.select("PartDesign::FeatureExtrude")
    assert not window.settings.properties_shown
    assert not graph.properties_card.isVisible() and not graph.properties_box.isVisible()
    graph.set_properties_mode("docked")
    assert not graph.properties_box.isVisible()
    graph.set_properties_mode("floating")
    window.apply_settings(replace(window.settings, properties_shown=True))
    assert graph.properties_card.isVisible()  # the node that is selected, at once
    window.apply_settings(replace(window.settings, properties_shown=False))
    assert not graph.properties_card.isVisible()


# ---- the bottom row: thirds with the job builder, console toggle, preview -------------------
def _widths(window):
    return [d.panel().width() for d in window.bottom_docks()]


@pytest.fixture
def shown(qtbot, tmp_path):
    from graphkit_core.settings.store import Settings

    w = MainWindow(
        settings=Settings(
            work_items_dir=str(tmp_path / ".work-items"),
            classic_panels=True,
            properties_shown=True,
            properties_floating=False,  # the centring tests need the panel beside the graph
            panel_text=100,  # larger text needs wider panels than these tests make
        )
    )
    qtbot.addWidget(w)
    w.dock_panels()
    w.resize(2100, 1000)  # wide enough for the builder's third
    w.open_source("demo")
    w.show()
    qtbot.waitExposed(w)
    return w


def test_work_items_dock_resizes_and_the_graph_stays_centred(shown, qtbot):
    """Dragging the edge beside the work items: the property panel follows it."""
    panel = shown.desk_view.panel("work-items")
    qtbot.waitUntil(lambda: _sides(shown)[0] == _sides(shown)[1])
    for share in (0.18, 0.33):
        shown.desk_view.op({"op": "area", "area": "left", "size": share})
        qtbot.waitUntil(lambda s=share: abs(panel.width() - s * shown.desk_view.width()) <= 10)
        qtbot.waitUntil(lambda: abs(_sides(shown)[0] - _sides(shown)[1]) <= 2)


def test_job_builder_takes_its_share_of_the_bottom_row(shown, qtbot, run_core):
    w = shown
    run_core(w.work_items_dir())
    v = w.work_items.new_item("Pad", "Why.")
    w.open_job_builder(v)
    viewer, chat, builder, console = (
        w.viewer_dock,
        w.chat_dock_widget,
        w.job_builder_dock,
        w.console_dock,
    )
    qtbot.waitUntil(lambda: len(w.bottom_docks()) == 4)
    assert w.bottom_docks() == [viewer, chat, builder, console]  # the builder before the console
    qtbot.waitUntil(lambda: max(_widths(w)) - min(_widths(w)) <= 8)  # shared evenly
    g = [h.panel().geometry() for h in (chat, builder, console)]
    assert g[0].right() < g[1].left() < g[2].left()
    builder.close()
    qtbot.waitUntil(lambda: w.bottom_docks() == [viewer, chat, console])
    qtbot.waitUntil(lambda: max(_widths(w)) - min(_widths(w)) <= 8)  # thirds again


def test_console_can_be_closed_and_opened(shown, qtbot, run_core):
    w = shown
    run_core(w.work_items_dir())
    assert w.console_action.isChecked()
    assert w.panel_strip.shown["console"].isChecked()  # its button over the graph
    w.console_action.trigger()
    qtbot.waitUntil(lambda: w.bottom_docks() == [w.viewer_dock, w.chat_dock_widget])
    assert not w.console_action.isChecked()
    v = w.work_items.new_item("Pad", "Why.")
    w.open_job_builder(v)
    qtbot.waitUntil(lambda: len(w.bottom_docks()) == 3)
    assert w.bottom_docks()[-1] is w.job_builder_dock
    qtbot.waitUntil(lambda: max(_widths(w)) - min(_widths(w)) <= 8)  # thirds
    w.console_action.trigger()
    qtbot.waitUntil(lambda: len(w.bottom_docks()) == 4)
    w.console_dock.close()  # its own close button keeps the toggle in step
    qtbot.waitUntil(lambda: not w.console_action.isChecked())


def test_console_flips_to_a_preview(shown, qtbot, run_core):
    from graphkit_core.work_items import Materials

    w = shown
    core = run_core(w.work_items_dir())
    v = w.work_items.new_item("Pad crash", "Explain **why** Pad fails.")
    assert w.console_stack.currentWidget() is w.console_panel and not w.preview_source.isVisible()
    w.preview_button.click()
    assert w.console_stack.currentWidget() is w.preview and w.preview_source.isVisible()
    assert w.console_dock.windowTitle() == "Preview"
    assert w.preview.fmt == "md" and "Explain why Pad fails." in w.preview.text()  # rendered

    Materials(w.work_items.store.root).add(v.item_id, "log", "#0 execute()\n", "log", "log")
    w.work_items.refresh_materials()
    w.show_in_preview("material")
    assert w.preview.fmt == "log" and w.preview.text().strip() == "#0 execute()"

    w.open_job_builder(v)
    w.show_in_preview("draft")
    core.builder.fill("save", {"name": "pad-crash"})  # in VS Code, say
    qtbot.waitUntil(lambda: "name: pad-crash" in w.preview.text())  # follows the job
    assert w.preview.fmt == "yaml"

    w.console_button.click()
    assert (
        w.console_stack.currentWidget() is w.console_panel
        and w.console_dock.windowTitle() == "Console"
    )


def test_materials_preview_as_text_unless_rendering_is_asked(shown, qtbot):
    from graphkit_core.work_items import Materials

    w = shown
    v = w.work_items.new_item("Pad", "Why.")
    Materials(w.work_items.store.root).add(v.item_id, "Post", "# Title\n[x](http://evil)\n")
    w.work_items.refresh_materials()
    w.show_in_preview("material")
    assert w.render_materials.isVisible() and not w.render_materials.isChecked()
    assert "# Title" in w.preview.text() and "md, as text" in w.preview.title.text()
    w.render_materials.setChecked(True)
    assert "# Title" not in w.preview.text() and "Title" in w.preview.text()  # rendered
    w.show_in_preview("version")
    assert not w.render_materials.isVisible()


def test_console_output_while_hidden_marks_the_console_button(shown, qtbot):
    w = shown
    assert w.console_button.text() == "Console"
    w.console.repl.write(">>> run('script.py')\n", style="command")  # output follows a command
    w.set_console_mode("preview")
    w.console.repl.write("hello from a script\n")
    assert w.console_button.text().endswith("•") and w.console_unseen
    assert w.console_action.text().endswith("•")
    w.set_console_mode("console")
    assert w.console_button.text() == "Console" and w.console_action.text() == "&Console"
    w.console.repl.write("seen at once\n")
    assert not w.console_unseen


def test_last_source_is_reopened_and_the_empty_hint(qtbot, tmp_path):
    from qt_graphkit_app import state
    from qt_graphkit_app.main import build_window, parse_args

    w = build_window(parse_args([]))
    qtbot.addWidget(w)
    assert w.source_name is None and not w.empty_hint.isHidden()
    w.open_source("demo")
    assert w.empty_hint.isHidden() and state.last_source() == "demo"
    again = build_window(parse_args([]))  # the next start
    qtbot.addWidget(again)
    assert again.source_name == "demo" and again.empty_hint.isHidden()
    state.remember(last_source="gone")  # a source no longer configured: nothing opened
    third = build_window(parse_args([]))
    qtbot.addWidget(third)
    assert third.source_name is None


def test_open_source_tool_asks_first(window):
    tools = window.chat.tools
    tools.approver = lambda spec, args: False
    out = tools.call("open_source", {"name": "demo"})
    assert out.is_error and window.source_name is None
    tools.approver = lambda spec, args: True
    out = tools.call("open_source", {"name": "demo"})
    assert not out.is_error, out.content
    assert window.source_name == "demo" and '"opened": "demo"' in out.content
    assert tools.call("open_source", {"name": "nowhere"}).is_error  # the schema's enum


def test_example_perspectives_parse():
    from graphkit_core.perspective import load

    for path in sorted((EXAMPLES / "perspectives").glob("*.toml")):
        p = load(path).bind()
        assert p.arrangement is not None and p.camera is not None, path.name


def kept_window(qtbot, tmp_path):
    from graphkit_core.perspective import PerspectiveStore

    from qt_graphkit_app.main import MainWindow

    w = MainWindow()
    qtbot.addWidget(w)
    w.open_source("demo")
    w.gk.widget.sync.animate_ms = 0
    w.gk.perspectives = PerspectiveStore(tmp_path)
    w.perspectives.refresh()
    return w


def pick(box, text):
    box.setCurrentIndex(box.findText(text))
    box.activated.emit(box.currentIndex())


def looks(w):
    """The Explorer's Perspectives as they are now: the names, and the one in use."""
    w.explorer_foot.sections.unfolded.add("perspectives")
    rows = w.explorer_foot.sections.views()[0].rows
    return [r.left[0].text for r in rows], next(
        r.left[0].text for r in rows if r.icon == "branch:on"
    )


def show(w, name):
    rows = w.explorer_foot.sections.views()[0].rows
    act = next(r.click for r in rows if r.left[0].text == name)
    w.explorer.act(act.what, act.args)


def test_perspectives_from_the_explorer_and_turns_from_the_view_card(qtbot, tmp_path):
    from graphkit_core.perspective import parse

    w = kept_window(qtbot, tmp_path)
    band, acts = w.perspectives, w.view_actions
    planes = parse({"name": "Planes", "arrangement": {"x": {"rank": "INHERITS"}}})
    w.gk.perspectives.save(planes)
    (tmp_path / "broken.toml").write_text("name = 3")
    assert looks(w) == (["Plain look", "broken", "Planes"], "Plain look")
    acts["turn-right"].trigger()  # nothing arranged: says so
    assert "nothing to turn" in w.statusBar().currentMessage()
    assert band.viewpoint.currentText() == "(nothing to turn)"
    show(w, "Planes")
    assert w.gk.perspective.name == "Planes" and looks(w)[1] == "Planes"
    pick(band.viewpoint, "face-zy")
    assert w.gk.camera.viewpoint == "face-zy"
    yaw = w.gk.camera.yaw
    acts["turn-right"].trigger()
    assert w.gk.camera.yaw != yaw and band.viewpoint.currentIndex() == -1
    acts["step-back"].trigger()
    assert w.gk.camera.yaw == yaw and band.viewpoint.currentText() == "face-zy"
    show(w, "Plain look")
    assert w.gk.perspective is None
    w.gk.use({"name": "By a model"})
    assert looks(w)[1] == "By a model"
    head = w.explorer_foot.sections.views()[0].head
    assert [a.text for a in head.acts] == ["Save this view..."]


def test_the_view_is_saved_with_its_nodes_and_opens_again(qtbot, tmp_path):
    w = kept_window(qtbot, tmp_path)
    band = w.perspectives
    shown = list(w.gk.graph.nodes)[:2]
    w.gk.show(*shown)
    w.explorer.act("save-view")  # with no perspective in use
    d = band.dialog
    assert "the 2 nodes shown" in d.kept.text() and not d.save.isEnabled()
    d.name.setText("Two of them")
    d.tags.setText("test, , demo")
    assert d.save.isEnabled() and d.save.text() == "Save it"
    d.accept()
    assert looks(w)[1] == "Two of them"
    kept = w.gk.perspectives.load("two-of-them")
    assert kept.selection.source == "demo" and kept.tags == ("test", "demo")
    show(w, "Plain look")
    w.open_source("demo")
    w.gk.perspectives = type(w.gk.perspectives)(tmp_path)  # the source has its own folder
    band.refresh()
    assert set(w.gk.graph.nodes) != set(shown)
    show(w, "Two of them")
    assert set(w.gk.graph.nodes) == set(shown)
    d = band.ask_save()
    assert d.name.text() == "Two of them" and d.save.text() == "Replace it"
    d.name.setText("Another")
    assert d.save.text() == "Save it"
    d.reject()
    w.gk.use(None)
    w.gk.hide(*shown)
    assert band.ask_save() is None and "nothing is shown" in w.graph_widget.status.said()


def test_a_guide_at_start_waits_for_the_window_and_the_first_picture(qtbot, tmp_path):
    """Changed on purpose (the owner, 2026-12-27; D90): it waits for the events, with a longest
    wait, not a fixed 2.5 s."""
    from graphkit_core.components.waiting import HAPPENED, TIME_UP
    from graphkit_core.settings.store import Settings

    from qt_graphkit_app.main import THE_PICTURE, THE_WINDOW

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    led = []
    w.scripts.lead_to = led.append
    w.source_name = "slow"  # a source is open, and its picture has not come yet
    w.lead_when_ready("tour")
    assert led == [] and w._lead.left == {THE_WINDOW, THE_PICTURE}
    w.show()
    qtbot.waitUntil(lambda: THE_WINDOW in w._ready)
    assert led == []  # the window alone is not enough
    w.open_source("demo")
    qtbot.waitUntil(lambda: led == ["tour"])
    assert w._lead.went == HAPPENED
    w._lead.time_is_up()  # the longest wait, later: it went on already
    assert led == ["tour"]

    w.source_name = "slow"
    w._ready.discard(THE_PICTURE)
    w.lead_when_ready("again", longest_ms=20)  # a picture that never comes
    qtbot.waitUntil(lambda: led == ["tour", "again"])
    assert w._lead.went == TIME_UP
    w.source_name = None
    w.lead_when_ready("no source")  # nothing to wait for: at once
    assert led[-1] == "no source"
