"""Panel chrome: visible separators, big title bar buttons, and a console that takes typing
anywhere in it."""

import pytest
from qt_graphkit._qt import QtCore, QtGui, QtWidgets

from qt_graphkit_app.main import MainWindow
from qt_graphkit_app.panels import BUTTON, DockTitleBar


@pytest.fixture
def window(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.show()
    return w


def test_every_dock_has_big_detach_and_close_buttons(window, qtbot):
    docks = window.findChildren(QtWidgets.QDockWidget)
    assert docks and all(isinstance(d.titleBarWidget(), DockTitleBar) for d in docks)
    bar = window.console_dock.titleBarWidget()
    assert bar.label.text() == "Console"
    assert bar.close_button.size() == QtCore.QSize(BUTTON, BUTTON)
    bar.float_button.click()
    assert window.console_dock.isFloating()
    bar.float_button.click()
    assert not window.console_dock.isFloating()
    bar.close_button.click()
    assert not window.console_dock.isVisible()
    app = QtWidgets.QApplication.instance()
    assert "QMainWindow::separator" in app.styleSheet()


def test_typing_or_pasting_in_the_console_output_goes_to_its_input(window, qtbot):
    out, line = window.console.output, window.console.input
    out.setFocus()
    qtbot.keyClicks(out, "1+1")
    assert line.text() == "1+1" and line.hasFocus()
    line.clear()
    QtGui.QGuiApplication.clipboard().setText("gk")
    qtbot.keyClick(out, QtCore.Qt.Key.Key_V, QtCore.Qt.KeyboardModifier.ControlModifier)
    assert line.text() == "gk"
    out.setFocus()
    qtbot.mouseClick(out.viewport(), QtCore.Qt.MouseButton.LeftButton)
    assert line.hasFocus()
