"""Every popup reads (the owner, 2026-12-22: the chat box's paste menu was white on white).

A desk panel's style sheet (graphkit-core ``design.chrome_qss`` / ``content_qss``, set by
qt-graphkit's panel) gives every widget under it the panel's text colour, popups opened from
inside it included, while their ground stays the application's. Each popup here is drawn and
measured: enough of its pixels must stand at least WCAG 4.5:1 from its commonest colour (its
ground), so text is there to read, not only a border.
"""

from __future__ import annotations

from collections import Counter

import pytest
from graphkit_core.settings.store import Settings
from qt_graphkit._qt import QtCore, QtGui, QtWidgets

TEXT = 4.5  # WCAG AA for text
INK = 20  # pixels (on a 2-pixel grid) that must reach it: glyphs, not a frame line

# Popups opened from inside a desk panel inherit its text colour; it shows where the app's palette
# and the panel's scheme differ (the light theme, the panels dark by default). To be fixed in
# graphkit-core's design and qt-graphkit's panel (briefs of 2026-12-22); strict, so the fix shows
# here as a pass, and the mark goes.
IN_PANEL = pytest.mark.xfail(
    strict=True,
    reason="a desk panel's sheet colours popups opened inside it (graphkit-core design popup "
    "rules + qt-graphkit panel, briefs 2026-12-22)",
)


def _lum(c: QtGui.QColor) -> float:
    def ch(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


def _contrast(a: QtGui.QColor, b: QtGui.QColor) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def ink(widget: QtWidgets.QWidget, part: QtWidgets.QWidget | None = None) -> int:
    """How many sampled pixels of ``widget`` (or of ``part`` of it, as drawn in it: a label
    drawn on its dialog's ground) stand ``TEXT`` from their commonest colour."""
    img = widget.grab().toImage()
    if part is not None:
        img = img.copy(QtCore.QRect(part.mapTo(widget, QtCore.QPoint(0, 0)), part.size()))
    seen = Counter(
        img.pixel(x, y) for x in range(0, img.width(), 2) for y in range(0, img.height(), 2)
    )
    ground = QtGui.QColor(seen.most_common(1)[0][0])
    return sum(n for p, n in seen.items() if _contrast(ground, QtGui.QColor(p)) >= TEXT)


@pytest.fixture(params=["light", "dark"])
def window(request, qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(
        sources={},
        llms={},
        settings=Settings(work_items_dir=str(tmp_path / ".work-items"), theme=request.param),
    )
    qtbot.addWidget(w)
    w.resize(1400, 900)
    w.show()
    qtbot.waitExposed(w)
    w.panel_switches["chat"].set_shown(True)
    w.show_work_items()
    qtbot.wait(50)
    return w


def _known(request, window) -> None:
    if window.settings.theme == "light":
        request.applymarker(IN_PANEL)


def _shown(qtbot, popup: QtWidgets.QWidget) -> QtWidgets.QWidget:
    popup.show()
    qtbot.wait(30)
    return popup


def test_a_text_boxs_menu_in_a_panel(request, window, qtbot):
    _known(request, window)
    box = window.chat.prompt
    menu = box.createStandardContextMenu()
    menu.setParent(box, menu.windowFlags())  # as Qt opens it: the text box's child
    assert ink(_shown(qtbot, menu)) >= INK
    menu.close()


def test_a_message_box_from_a_panel(request, window, qtbot):
    _known(request, window)
    box = QtWidgets.QMessageBox(window.chat)  # as the chat asks for approval
    box.setText("The assistant wants to run create_work_item(title='Pad').")
    _shown(qtbot, box)
    assert ink(box, box.findChild(QtWidgets.QLabel, "qt_msgbox_label")) >= INK  # the message
    box.close()


def test_an_input_dialog_from_a_panel(request, window, qtbot):
    _known(request, window)
    ask = QtWidgets.QInputDialog(window.work_items)  # as New work item... asks
    ask.setLabelText("Title:")
    ask.setTextValue("Pad callers")
    _shown(qtbot, ask)
    label = next(lb for lb in ask.findChildren(QtWidgets.QLabel) if lb.text() == "Title:")
    assert ink(ask, label) >= INK  # the question, not only its (panel-styled) buttons
    ask.close()


def test_a_drop_down_list_in_a_panel(window, qtbot):
    combo = window.work_items.status_filter
    combo.showPopup()
    qtbot.wait(30)
    assert ink(combo.view()) >= INK
    combo.hidePopup()


def test_windows_of_the_window_itself(window, qtbot):
    """Opened from the main window, not a panel: these read today and must go on reading."""
    box = QtWidgets.QMessageBox(window)
    box.setText("Editor link open")
    _shown(qtbot, box)
    assert ink(box, box.findChild(QtWidgets.QLabel, "qt_msgbox_label")) >= INK
    box.close()
    window.agent_writes.open()
    qtbot.wait(30)
    assert ink(window.agent_writes) >= INK
    window.agent_writes.close()
    menu = window.menuBar().actions()[1].menu()  # Windows, as the menu bar opens it
    assert ink(_shown(qtbot, menu)) >= INK
    menu.close()
