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


def test_layout_properties_left_chat_right(window):
    split = window.graph_widget.splitter
    assert split.widget(0) is window.graph_widget.properties
    assert split.widget(1) is window.graph_widget.sync.node_graph.widget
    from qt_graphkit._qt import Qt, QtWidgets

    chat = window.findChild(QtWidgets.QDockWidget, "chat-dock")
    assert window.dockWidgetArea(chat) == Qt.DockWidgetArea.RightDockWidgetArea


def test_bottom_docks_side_by_side_work_items_left(window, qtbot):
    window.show()
    qtbot.waitExposed(window)
    items, console = window.work_items_dock, window.console_dock
    assert window.dockWidgetArea(items) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert window.dockWidgetArea(console) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert console not in window.tabifiedDockWidgets(items)  # both visible, not tabs
    assert window.tabifiedDockWidgets(items) == [window.job_builder_dock]  # a tab beside
    assert items.geometry().right() < console.geometry().left()  # work items on the left
    assert window.graph_widget.splitter.sizes()[0] >= 200  # the property panel is readable
    scene = window.graph_widget.sync.node_graph.widget
    left = scene.mapTo(window, scene.rect().topLeft()).x()
    right = window.width() - (left + scene.width())
    assert abs(left - right) <= 2  # the graph is centred: properties as wide as the chat


def test_graph_stays_centred_when_the_window_is_resized(window, qtbot):
    """A window manager maximises or restores the window after it is shown: the property panel
    keeps the chat dock's width instead of growing with the window."""

    def sides():
        scene = window.graph_widget.sync.node_graph.widget
        left = scene.mapTo(window, scene.rect().topLeft()).x()
        return left, window.width() - (left + scene.width())

    window.show()
    qtbot.waitExposed(window)
    before = window.graph_widget.splitter.sizes()[0]
    for size in ((2400, 1300), (1100, 800)):
        window.resize(*size)
        qtbot.waitUntil(lambda w=size[0]: window.width() == w)
        QtWidgets.QApplication.processEvents()
        left, right = sides()
        assert abs(left - right) <= 2, (size, left, right)
        assert window.graph_widget.splitter.sizes()[0] == before
