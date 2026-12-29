"""The window's MWidgets (qt-graphkit D63): the bottom bar, the panel buttons, the menu
bar and the talk panel's lines."""

import os
from pathlib import Path

import pytest
from graphkit_core.mwidget import Defaults, Store
from qt_graphkit._qt import QtCore, QtWidgets
from qt_graphkit.widgets.mwidget import GROUP

from qt_graphkit_app import bars
from qt_graphkit_app.main import MainWindow


@pytest.fixture
def w(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1400, 900)
    win.show()
    qtbot.waitExposed(win)
    return win


def test_the_bottom_bar_shows_its_items_from_the_spec(w):
    assert list(w.bottom_bar.shown) == [
        "talk",
        "note",
        "question",
        "message",
        "zoom",
        "view",
        "layout-card",
    ]  # the others are hidden until shown
    assert w.bottom_bar.parent() is not None and w.bottom_bar.isVisible()
    box = w.bottom_bar.shown["view"].parentWidget()
    assert box.objectName() == GROUP  # one box around these three, and only these
    grouped = {k for k, p in w.bottom_bar.shown.items() if p.parentWidget() is box}
    assert grouped == {"view", "layout-card", "zoom"}
    w.mwidgets.set_hidden("bottom-bar", "console", False)  # the person may have it back
    w.bottom_bar.shown["console"].click()
    assert w.console_action.isChecked()
    assert w.zoom_controls.isVisible() and len(w.bottom_bar.findChildren(QtWidgets.QFrame, GROUP))


def test_the_persons_changes_are_kept_with_the_apps_state(w):
    w.mwidgets.set_hidden("bottom-bar", "fit", False)
    w.mwidgets.move("bottom-bar", "fit", -8)
    rest = ["talk", "note", "question", "message", "zoom", "view", "layout-card"]
    assert list(w.bottom_bar.shown) == ["fit", *rest]
    again = Store(bars.store_path()).state("bottom-bar").layout
    assert again.order[0] == "fit" and "fit" not in again.hidden
    assert str(bars.store_path()).startswith(os.environ["QT_GRAPHKIT_APP_STATE"].rsplit("/", 1)[0])


def test_publishing_needs_publisher_in_the_roles_file(w):
    w.mwidgets.rename("bottom-bar", "console", "Python")
    with pytest.raises(PermissionError, match="does not hold publisher"):
        w.mwidgets.publish("bottom-bar")
    roles = Path(os.environ["XDG_CONFIG_HOME"]) / "qt-graphkit-app" / "roles.toml"
    roles.parent.mkdir(parents=True)
    roles.write_text('authorities = ["publisher"]\n')
    w.mwidgets.publish("bottom-bar")  # read now: no restart needed
    assert Defaults(bars.rules_path()).layout("bottom-bar").labels == {"console": "Python"}
    assert bars.rules_path() != bars.HERE / "rules.json"  # tests never write beside the code


def test_the_panel_buttons_stand_in_their_mwidget_column(w):
    strip = w.panel_strip
    assert list(strip.shown) == ["explorer", "cypher", "console", "lenses", "review", "chat"]
    assert all(b is w.panel_switches[k].button for k, b in strip.shown.items())
    assert w.graph_widget.panel_buttons.isAncestorOf(strip)
    w.mwidgets.set_hidden("panel-strip", "review", True)
    assert not w.panel_switches["review"].button.isVisible()
    w.mwidgets.move("panel-strip", "lenses", -2)
    assert list(strip.shown) == ["explorer", "lenses", "cypher", "console", "chat"]
    w.panel_switches["lenses"].button.click()  # the button still shows its panel
    assert w.panel_switches["lenses"].shown()


def test_the_menu_bar_is_an_mwidget(w):
    titles = lambda: [a.text() for a in w.menuBar().actions()]  # noqa: E731
    assert titles() == ["&Source", "&Query"]
    w.mwidgets.move("menu-bar", "query", -1)
    assert titles() == ["&Query", "&Source"]
    assert w.menu_bar.shown["query"].menu() is w.query_menu
    w.mwidgets.set_hidden("menu-bar", "source", True)
    assert titles() == ["&Query"]


def test_the_settings_card_opens_under_its_sign_at_the_top_right(w, qtbot, monkeypatch):
    card = w.settings_card
    chip = card.chip
    assert chip.text() == "⋯" and w.menuBar().isAncestorOf(chip) and not card.panel.isVisible()
    qtbot.mouseClick(chip, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(20)
    assert card.panel.isVisible()
    at, bar = card.panel.geometry(), w.menuBar().geometry()
    assert at.top() > bar.bottom() and at.center().x() > w.width() / 2
    assert at.right() <= w.width()
    opened = []
    monkeypatch.setattr(w.agent_writes, "open", lambda: opened.append("writes"))
    w.mwidgets.actions["settings-card/agent-writes"].trigger()
    assert opened == ["writes"]
    qtbot.mouseClick(chip, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(20)
    assert not card.panel.isVisible() and chip.isVisible()


def test_the_talk_panels_lines_follow_its_mwidget(w):
    panel = w.guide_display.talk_panel
    assert panel.order == ["speaking", "listening", "trigger", "selecting"]
    w.mwidgets.move("talk-panel", "selecting", -4)
    w.mwidgets.set_hidden("talk-panel", "trigger", True)
    assert panel.order[0] == "selecting" and "trigger" in panel.left_out
    assert Store(bars.store_path()).state("talk-panel").layout.hidden == ["trigger"]


def test_the_talk_panel_is_a_card_its_pin_kept_in_the_store(w):
    card = w.guide_display.receding
    assert w.mwidgets.cards["talk-panel"] is card
    assert card.state in ("label", "open", "peek")
    w.guide_display.talk_panel.pin.setChecked(True)
    assert card.state == "open"
    assert Store(bars.store_path()).state("talk-panel").state == "open"
    w.guide_display.talk_panel.pin.setChecked(False)
    assert Store(bars.store_path()).state("talk-panel").state == "label"


def test_the_view_card_is_built_from_its_spec(w):
    card, body = w.view_card, w.mwidgets.bodies["view-card"]
    assert card.state == "label" and card.chip.text() == "View"
    assert card.about == "View · text inside nodes off"
    keys = ["show", "inside", "follow", "clear-links", "fit", "layout", "hide-text", "step-back"]
    keys += ["expand", "hide", "text", "open-in-editor"]
    assert list(body.shown) == [f"view-card/{k}" for k in keys]
    body.shown["view-card/inside"].findChild(QtWidgets.QCheckBox).click()
    assert w.text_inside_action.isChecked()
    assert card.about == "View · text inside nodes on"


def test_view_and_layout_are_cards_and_the_chat_has_a_button(w):
    """View and Layout are cards in the bottom bar (D75, D76). The
    chat's button is in the column, docked the first time; Ctrl+Shift+C shows and hides it."""
    titles = [a.text().replace("&", "") for a in w.menuBar().actions()]
    assert titles == ["Source", "Query"]
    by_key = next(a for a in w.actions() if a.shortcut().toString() == "Ctrl+Shift+C")
    chat = w.panel_switches["chat"]
    assert chat.button in w.mwidgets.bars["panel-strip"].shown.values()
    assert chat.placement == "docked"
    was = chat.shown()
    by_key.trigger()
    assert chat.shown() != was
    chat.button.click()
    assert chat.shown() == was


def test_the_status_bar_is_tall_and_holds_the_switches_first(w, qtbot):
    """The owner, 2026-12-22: larger, higher contrast, space below; and 2026-12-24 (D74): the
    talk panel's switches at its far left, Quick note beside them, no count of nodes."""
    from qt_graphkit_app.appearance import STATUS_MARGINS, status_line_height

    w.resize(1600, 900)
    w.statusBar().clearMessage()
    qtbot.wait(50)
    bar = w.statusBar()
    assert bar.height() >= status_line_height(w.desk_view.base_px) + STATUS_MARGINS[3]
    assert bar.contentsMargins().bottom() == STATUS_MARGINS[3]
    assert "font-size" in bar.styleSheet() and "QStatusBar > QWidget" in bar.styleSheet()
    message = w.graph_widget.status
    message.setText("0 nodes shown")
    assert message.isVisible() and message.said() == ""
    message.setText("a: name written")
    assert message.said() == "a: name written"
    row = [p for k, p in w.bottom_bar.shown.items() if k != "question"]  # there while one waits
    assert row[0] is w.guide_display.receding.chip and row[2] is message
    boxes = [QtCore.QRect(p.mapTo(w, QtCore.QPoint(0, 0)), p.size()) for p in row]
    assert all(bar.geometry().contains(b) for b in boxes) and boxes[0].left() < 40
    assert all(a.right() < b.left() for a, b in zip(boxes, boxes[1:], strict=False))
    assert max(b.center().y() for b in boxes) - min(b.center().y() for b in boxes) <= 1


def test_a_narrow_window_shortens_the_switches_and_drops_nothing(w, qtbot):
    w.statusBar().clearMessage()
    talk = w.guide_display.receding
    for width, short in ((1700, False), (1000, True), (1700, False)):
        w.resize(width, 800)
        qtbot.wait(60)
        assert talk.chip.short is short, width
        assert w.width() == width
        for key, p in w.bottom_bar.shown.items():
            if key == "question":
                continue  # there while one waits
            at = QtCore.QRect(p.mapTo(w, QtCore.QPoint(0, 0)), p.size())
            assert p.isVisible() and w.rect().contains(at)
        words = [b for b in talk.chip.words.values() if not b.isHidden()] + [talk.chip.opener]
        ends = [(b.x(), b.x() + b.width()) for b in words]
        assert all(a[1] <= b[0] for a, b in zip(ends, ends[1:], strict=False)), width


def test_what_opens_from_the_bar_covers_neither_the_bar_nor_each_other(w, qtbot):
    order = w.bottom.order
    names = {*order.left, *order.centre, *order.right}
    assert names <= {*w.mwidgets.cards, "quick-note", "question"}
    w.resize(1900, 1000)
    w.view_card.click()
    w.guide_display.receding.click()
    w.note_action.trigger()
    w.note_action.trigger()  # about nothing in particular
    qtbot.wait(60)
    parts = [w.view_card.panel, w.guide_display.receding.panel, w.quick_notes.card]
    boxes = [QtCore.QRect(p.mapTo(w, QtCore.QPoint(0, 0)), p.size()) for p in parts]
    assert all(p.isVisible() for p in parts)
    for i, a in enumerate(boxes):
        assert a.bottom() < w.statusBar().y()
        assert not any(a.intersects(b) for b in boxes[i + 1 :])


def test_the_bars_words_stand_out_on_a_dark_desktop(qtbot, qapp):
    """The desktop may be dark (or turn dark in the evening) while the app is set to light."""
    from graphkit_core.mwidget import design
    from qt_graphkit._qt import QtGui
    from qt_graphkit.widgets.look import qt_palette

    from qt_graphkit_app.main import Settings

    def light(c):
        parts = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

    def contrast(a, b):
        a, b = (light(QtGui.QColor(x).getRgbF()[:3]) + 0.05 for x in (a, b))
        return max(a, b) / min(a, b)

    def check(w, scheme):
        ground = design.COLOURS[scheme]["window"]
        words = w.statusBar().findChildren(QtWidgets.QAbstractButton)
        words += [w.view_card.chip, w.layout_card.chip]
        assert {"Quick note", "View", "Layout", "100%"} <= {b.text() for b in words}
        for b in words:
            if b.objectName() == "question-item":
                continue  # on a ground of its own, in the table's own test
            text = b.palette().windowText().color()  # raised buttons: graphkit-core's own test
            assert contrast(text, ground) >= 4.5, (scheme, b.text())

    before = qapp.palette()
    qapp.setProperty("worn", None)
    qapp.setPalette(qt_palette("dark"))  # a dark desktop
    try:
        w = MainWindow(settings=Settings(theme="light"))
        qtbot.addWidget(w)
        w.show()
        qtbot.waitExposed(w)
        check(w, w.desk.theme["scheme"])
        w.mwidgets.move("bottom-bar", "note", 1)  # drawn again
        check(w, w.desk.theme["scheme"])
        for scheme in ("dark", "medium", "light"):  # light last: the desk's look is kept
            w.desk_view.op({"op": "scheme", "value": scheme})
            qtbot.wait(20)
            check(w, scheme)
    finally:
        qapp.setPalette(before)
        qapp.setProperty("worn", None)


def test_view_and_layout_stand_last_and_their_cards_open_at_the_right_edge(w, qtbot):
    """D95: they cover as little of the graph as can be, and not the panels' buttons."""
    qtbot.wait(50)

    def box(x):
        return QtCore.QRect(x.mapTo(w, QtCore.QPoint(0, 0)), x.size())

    view, layout = (box(w.bottom_bar.shown[k]) for k in ("view", "layout-card"))
    assert box(w.zoom_controls).right() < view.x() < layout.x()
    assert w.width() - layout.right() < 50  # the corner that sizes the window is beside it
    buttons = w.graph_widget.panel_buttons
    for size in ((1900, 1400), (1400, 900)):
        w.resize(*size)
        for card in (w.view_card, w.layout_card):
            card.click()
            qtbot.wait(400)
            at = box(card.panel)
            assert not at.intersects(box(buttons))
            free = w.width() if at.top() > box(buttons).bottom() else box(buttons).x()
            assert 0 < free - at.right() < 30, (size, at)
            card.click()
            qtbot.wait(50)
