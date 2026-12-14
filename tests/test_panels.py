"""Panel chrome: visible separators, big title bar buttons, and a console that takes typing
anywhere in it."""

import pytest
from qt_graphkit._qt import QtCore, QtGui, QtWidgets

from qt_graphkit_app.main import MainWindow
from qt_graphkit_app.panels import DockTitleBar, control_height


@pytest.fixture
def window(qtbot):
    """The window with the viewer and the console docked: the chrome tests below."""
    w = MainWindow()
    qtbot.addWidget(w)
    w.dock_panels()  # in the bottom row (they start hidden, D28)
    w.show()
    return w


def test_panels_start_hidden_and_show_from_buttons_over_the_graph(qtbot):
    from qt_graphkit_app import state as app_state

    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    column = w.graph_widget.panel_buttons
    assert list(column.buttons) == ["cypher", "console", "lenses", "review"]
    assert all(b.isEnabled() and not b.isChecked() for b in column.buttons.values())
    assert not any(d.isVisible() for d in (w.viewer_dock, w.console_dock, w.lenses_dock))
    console = w.panel_switches["console"]
    column.buttons["console"].click()  # floating, over the graph
    assert console.card.isVisible() and console.card.isAncestorOf(w.console_input)
    assert console.card.title_bar.isAncestorOf(w.console_controls)
    assert column.buttons["console"].isChecked() and w.console_action.isChecked()
    column.buttons["console"].click()
    assert not console.card.isVisible() and not w.console_action.isChecked()
    w.console_action.trigger()  # the menu and Ctrl+` too
    assert console.card.isVisible()
    console.card.dock_button.click()  # into the bottom row, remembered
    assert w.console_dock.isVisible() and w.console_dock.isAncestorOf(w.console_input)
    assert app_state.panel_placement("console") == "docked"
    w.console_dock.titleBarWidget().findChild(QtWidgets.QToolButton, "dock-over-graph").click()
    assert console.card.isVisible() and not w.console_dock.isVisible()
    console.card.close_button.click()
    assert not column.buttons["console"].isChecked()
    w.set_panel_available("lenses", False, "no lenses yet")
    assert not column.buttons["lenses"].isEnabled()


def test_every_dock_has_big_detach_and_close_buttons(window, qtbot):
    docks = window.findChildren(QtWidgets.QDockWidget)
    assert docks and all(isinstance(d.titleBarWidget(), DockTitleBar) for d in docks)
    bar = window.console_dock.titleBarWidget()
    assert bar.label.text() == "Console"
    h = control_height()
    assert bar.close_button.size() == QtCore.QSize(h, h)
    heights = {d.titleBarWidget().height() for d in docks if d.isVisible()}
    assert len(heights) == 1  # every title row as tall
    bar.float_button.click()
    assert window.console_dock.isFloating()
    bar.float_button.click()
    assert not window.console_dock.isFloating()
    bar.close_button.click()
    assert not window.console_dock.isVisible()
    app = QtWidgets.QApplication.instance()
    assert "QMainWindow::separator" in app.styleSheet()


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
    bar = window.console_dock.titleBarWidget()
    assert window.console_button.parent() is window.console_controls
    assert bar.isAncestorOf(window.console_controls) and not bar.label.isVisible()
    assert bar.isAncestorOf(window.console_panel.history_button)
    window.set_console_mode("preview")
    assert not window.console_panel.history_button.isVisible()
    window.set_console_mode("console")
    assert window.console_panel.history_button.isVisible()
    vbar = window.viewer_dock.titleBarWidget()
    assert vbar.isAncestorOf(window.viewer.controls) and vbar.label.text() == "Cypher viewer"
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


def test_the_bottom_row_starts_low_and_the_panes_end_level(window, qtbot):
    window.resize(1400, 1000)
    window._size_docks()
    qtbot.wait(50)
    assert window.viewer_dock.height() < 0.3 * window.height()
    text_bottom = window.viewer.stack.mapTo(window, window.viewer.stack.rect().bottomLeft()).y()
    out = window.console.output
    out_bottom = out.mapTo(window, out.rect().bottomLeft()).y()
    assert abs(text_bottom - out_bottom) <= 1
