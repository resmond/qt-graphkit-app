"""App main window: GraphWidget + console gk + source/view menus + scripts."""

from pathlib import Path

import pytest
from qt_graphkit._qt import Qt, QtWidgets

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
    assert window.centralWidget() is window.graph_widget
    assert window.namespace["gk"].widget is window.graph_widget  # console drives the view
    assert {"Node", "Edge", "Graph", "InMemorySource", "run"} <= set(window.namespace)


def test_menus(window):
    titles = [a.text() for a in window.menuBar().actions()]
    assert titles == ["&Source", "&View", "&Query", "&Chat", "&Work items"]
    assert not window.menuBar().actions()[2].isEnabled()  # until a source is open
    view = window.menuBar().actions()[1].menu()
    assert [a.shortcut().toString() for a in view.actions()] == ["Ctrl+L", "Ctrl+E", "Del"]


def test_demo_source_opens_on_pad_and_its_neighbours(window):
    window.open_source("demo")
    ids = set(window.gk.graph.nodes)
    assert {"PartDesign::Pad", "PartDesign::FeatureExtrude", "PartDesign::Pad::execute"} <= ids
    assert window.graph_widget.status.text().endswith("nodes shown")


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


def test_layout_work_items_left_properties_right_chat_and_console_below(window, qtbot):
    split = window.graph_widget.splitter
    assert split.widget(0) is window.graph_widget.sync.node_graph.widget
    assert split.widget(1) is window.graph_widget.properties  # top right
    area = window.dockWidgetArea
    items, chat, console = window.work_items_dock, window.chat_dock_widget, window.console_dock
    assert area(items) == Qt.DockWidgetArea.LeftDockWidgetArea  # top left
    assert area(chat) == area(console) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert window.tabifiedDockWidgets(console) == [window.job_builder_dock]  # a tab beside
    assert chat not in window.tabifiedDockWidgets(console)  # both visible, not tabs

    window.show()
    qtbot.waitExposed(window)
    qtbot.waitUntil(lambda: _sides(window)[0] == _sides(window)[1])  # centred after show
    assert chat.geometry().right() < console.geometry().left()  # chat on the left
    assert abs(chat.width() - console.width()) <= 4  # half each
    assert chat.geometry().top() > items.geometry().bottom()  # the bottom row is full width
    assert chat.geometry().left() <= items.geometry().left()
    assert window.graph_widget.properties.width() >= 200  # the property panel is readable


def _sides(window):
    scene = window.graph_widget.sync.node_graph.widget
    left = scene.mapTo(window, scene.rect().topLeft()).x()
    return left, window.width() - (left + scene.width())


def test_graph_stays_centred_when_the_window_is_resized(window, qtbot):
    """A window manager maximises or restores the window after it is shown: the property panel
    keeps the work items dock's width instead of growing with the window."""
    window.show()
    qtbot.waitExposed(window)
    qtbot.waitUntil(lambda: _sides(window)[0] == _sides(window)[1])
    before = window.graph_widget.properties.width()
    for size in ((2400, 1300), (1100, 800)):
        window.resize(*size)
        qtbot.waitUntil(lambda w=size[0]: window.width() == w)
        QtWidgets.QApplication.processEvents()
        left, right = _sides(window)
        assert abs(left - right) <= 2, (size, left, right)
        assert window.graph_widget.properties.width() == before
