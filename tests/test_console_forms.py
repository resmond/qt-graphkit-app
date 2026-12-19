"""The console's form ladder in the app (graphkit-core mwidget.forms; the owner, 2026-12-19)."""

from pyqtgraph.console import ConsoleWidget
from qt_graphkit._qt import QtCore

from qt_graphkit_app.console_panel import ConsolePanel


def panel(qtbot, lines: float) -> ConsolePanel:
    p = ConsolePanel(ConsoleWidget(namespace={}))
    p.motion = lambda: 0  # no slide in a test
    qtbot.addWidget(p)
    p.resize(500, round(lines * p.line()))
    p.show()
    qtbot.waitExposed(p)
    p.apply_form()
    return p


def test_a_small_console_shows_only_its_input_line_before_anything_runs(qtbot):
    p = panel(qtbot, 6)
    assert p.form.name == "empty"
    assert p.input.isVisible() and not p.output.isVisible()


def test_after_a_run_one_input_line_and_the_output_and_full_is_as_before(qtbot):
    p = panel(qtbot, 15)
    assert p.form.name == "full" and p.input.isVisible() and p.output.isVisible()
    p._run("1 + 1")  # a run at full size: the input stays
    p.resize(500, round(5 * p.line()))
    qtbot.waitUntil(lambda: p.form.name == "after-run")
    assert p.input.isVisible() and p.output.isVisible()
    assert p.form.output_lines == int(p.lines()) - 1 >= 3
    assert p.input.maximumHeight() < 3 * p.line()


def test_a_run_while_constrained_hides_the_input_until_the_panel_is_clicked(qtbot):
    p = panel(qtbot, 6)
    p._run("x = 2")
    assert p.form.name == "running" and not p.input.isVisible() and p.output.isVisible()
    assert p.state.input_hidden and not p.state.running
    qtbot.mouseClick(p.output.viewport(), QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: p.input.isVisible())
    assert p.form.name == "after-run"
