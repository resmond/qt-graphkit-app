"""Quick notes in the app (D68, D73): one entry point (the bottom bar, its key), its options
on the note itself; a note goes to the person's notes queue with what was being done; Pick
attaches a card's field; a choice set back at once offers a note; a super-notes statement is
queued once."""

import pytest
from graphkit_core.notes import SUPER, Folder, default_folder
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets
from qt_graphkit.widgets import NoteCard, OfferToast, UnfoldingBody

from qt_graphkit_app.main import MainWindow
from qt_graphkit_app.scripts import EXAMPLES


@pytest.fixture
def w(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1400, 900)
    win.show()
    qtbot.waitExposed(win)
    return win


def open_note(w):
    """The button twice: about nothing in particular."""
    w.note_action.trigger()
    assert w.quick_notes.choosing and w.note_action.isChecked()
    w.note_action.trigger()
    w.quick_notes.card.close_on_save.setChecked(False)  # as most tests go on with it


def test_one_entry_point_opens_a_card_and_a_note_is_queued(w, qtbot):
    assert w.mwidgets.actions["bottom-bar/note"] is w.note_action
    assert "quick-note" not in w.mwidgets.bodies  # no card of its own (D73)
    open_note(w)
    card = w.quick_notes.card
    assert isinstance(card, NoteCard) and card.isVisible()
    assert not card.speech.can  # no speech server in the test settings: typing still works
    card.text.setFocus()
    qtbot.keyClicks(card.text, "the layout jumps")
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    notes = Folder(default_folder()).queue.all()
    assert [n.text for n in notes] == ["the layout jumps"]
    assert "no source" in notes[0].where and notes[0].source.startswith("qt-graphkit-app")
    assert card.isVisible()  # ready for the next one
    assert [b.note.text for b in w.quick_notes.bubbles.bubbles()] == ["the layout jumps"]
    qtbot.keyClick(card.text, Qt.Key.Key_Escape)
    assert w.quick_notes.card is None


def test_cleaning_is_off_by_default_and_named(w):
    spec = w.mwidgets.specs["quick-note"]
    clean = spec.item("clean")
    assert clean.default is False and "S1-mini by Superwhisper" in clean.label
    open_note(w)
    assert w.quick_notes.card.cleaner is None


def test_a_bubble_deleted_leaves_the_queue(w, qtbot):
    open_note(w)
    card = w.quick_notes.card
    for words in ("one", "two"):
        card.text.setPlainText(words)
        qtbot.keyClick(card.text, Qt.Key.Key_Return)
    queue = Folder(default_folder()).queue
    first = queue.all()[0]
    w.quick_notes._bubble("delete", first)
    assert [n.text for n in queue.all()] == ["two"]
    w.quick_notes._bubble("edit", queue.all()[0])
    card.text.setPlainText("two, changed")
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    assert [n.text for n in queue.all()] == ["two, changed"]


def test_pick_attaches_a_cards_field_instead_of_changing_it(w, qtbot):
    body = w.mwidgets.bodies["view-card"]
    assert isinstance(body, UnfoldingBody)
    body.pin.setChecked(True)  # the View card open
    qtbot.wait(20)
    open_note(w)
    card = w.quick_notes.card
    row = body.shown["view-card/follow"]
    box = row if isinstance(row, QtWidgets.QCheckBox) else row.findChild(QtWidgets.QCheckBox)
    assert row.property("field") == "follow"
    was = box.isChecked()
    qtbot.mouseClick(box, Qt.MouseButton.LeftButton)
    assert box.isChecked() == was  # picked, not changed
    assert card.targets == ["view-card/follow"] and row.property("picked") is True
    assert "View › Follow changes" in card.nodes.text()
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    assert Folder(default_folder()).queue.all()[-1].targets == ["view-card/follow"]
    assert row.property("picked") is False  # the outline goes with the note


def test_each_thing_a_note_is_about_has_a_letter_in_a_circle(w, qtbot):
    """qt-graphkit D121: on the screen, on the card and in the note that is kept."""
    w.open_source("demo")
    w.gk.select("PartDesign::FeatureExtrude")
    body = w.mwidgets.bodies["view-card"]
    body.pin.setChecked(True)  # the View card open
    qtbot.wait(20)
    open_note(w)
    card, node = w.quick_notes.card, "node:PartDesign::FeatureExtrude"
    qtbot.waitUntil(lambda: card.layer.at(node) is not None)
    assert card.nodes.text() == "📎 ⓐ PartDesign::FeatureExtrude"
    assert card.layer.at(node).contains(w.guide_display.where(node).topLeft())
    row = body.shown["view-card/follow"]
    box = row if isinstance(row, QtWidgets.QCheckBox) else row.findChild(QtWidgets.QCheckBox)
    qtbot.mouseClick(box, Qt.MouseButton.LeftButton)  # picked: the next letter
    assert card.nodes.text().endswith(", ⓑ View › Follow changes")
    circle = card.layer.at("view-card/follow")
    assert circle is not None and circle.contains(row.mapTo(w, QtCore.QPoint(0, 0)))
    card.text.setPlainText("a is drawn over b")
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    note = Folder(default_folder()).queue.all()[-1]
    assert note.letters == {"a": node, "b": "view-card/follow"}
    layer = card.layer
    w.quick_notes.close()
    assert not layer.drawn  # no circle stays on the window


def test_a_choice_set_back_at_once_offers_a_note(w, qtbot):
    w.mwidgets.set_value("view-card", "follow", False)
    w.mwidgets.set_value("view-card", "follow", True)
    toast = w.quick_notes.toast
    assert isinstance(toast, OfferToast) and "back at once" in toast.offer.prompt
    toast.accepted.emit(toast.offer)
    card = w.quick_notes.card
    assert card.trigger == "rule: undone at once" and "Follow changes" in card.text.toPlainText()


def test_an_error_offers_a_note(w):
    w.quick_notes.error("ValueError: boom")
    assert "went wrong" in w.quick_notes.toast.offer.prompt


def test_a_super_notes_statement_is_queued_once(w, qtbot):
    open_note(w)
    card = w.quick_notes.card
    card.grow.setChecked(True)
    assert card.big and card.width() > 600
    card.supers.take("Cards unfold. Next point. Pace nudges", spoken=False)
    card.supers.send()
    notes = Folder(default_folder()).queue.all()
    assert len(notes) == 1 and notes[0].tags == [SUPER] and notes[0].trigger == "super-note"
    assert "Cards unfold" in notes[0].text and "Pace nudges" in notes[0].text


def test_the_quick_note_shortcut(w):
    assert w.note_action.shortcut().toString() == "Ctrl+Alt+N"
    assert QtCore.QCoreApplication.instance() is not None


def test_the_button_opens_the_note_above_it_and_closes_one_with_nothing_in_it(w, qtbot):
    button = w.bottom_bar.shown["note"]
    said = button.text()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert button.text() == "Select item" and "background" in button.styleSheet()
    assert button.isChecked() and w.quick_notes.card is None
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert button.text() == said and not button.styleSheet()
    qtbot.wait(30)
    card = w.quick_notes.card
    at = QtCore.QRect(card.mapTo(w, QtCore.QPoint(0, 0)), card.size())
    label = QtCore.QRect(button.mapTo(w, QtCore.QPoint(0, 0)), button.size())
    assert at.bottom() < label.top() and at.left() <= label.center().x() <= at.right()
    assert button.isChecked()
    card.text.setPlainText("half a thought")
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert w.quick_notes.card is card and button.isChecked()  # what was written is kept
    card.text.clear()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert w.quick_notes.card is None and not button.isChecked()
    open_note(w)
    w.quick_notes.card.cancel()  # Esc or its x
    assert not button.isChecked()


def test_the_options_are_behind_the_notes_dots_and_kept(w, qtbot):
    open_note(w)
    card = w.quick_notes.card
    offers = card.findChild(QtWidgets.QCheckBox, "option:offers")
    assert offers.isChecked() and not offers.isVisible()
    card.more.setChecked(True)
    qtbot.wait(30)
    assert offers.isVisible()
    assert card.mapTo(w, QtCore.QPoint(0, card.height())).y() <= w.statusBar().y()
    offers.click()
    assert w.mwidgets.value("quick-note", "offers") is False
    w.quick_notes.close()
    open_note(w)
    assert not w.quick_notes.card.findChild(QtWidgets.QCheckBox, "option:offers").isChecked()


def test_a_note_dragged_elsewhere_stays_there(w, qtbot):
    open_note(w)
    qtbot.wait(30)
    card = w.quick_notes.card
    card.by_hand = True  # as after a drag by its empty parts
    card.move(40, 40)
    w.view_card.click()
    card.more.setChecked(True)
    qtbot.wait(30)
    assert card.pos() == QtCore.QPoint(40, 40)


def test_in_a_low_window_the_part_behind_the_dots_scrolls(w, qtbot):
    w.resize(1400, 700)
    qtbot.wait(30)
    open_note(w)
    card = w.quick_notes.card
    card.more.setChecked(True)
    qtbot.wait(30)
    assert card.fold.verticalScrollBar().maximum() > 0
    assert card.keep.isVisible()
    assert card.mapTo(w, QtCore.QPoint(0, card.height())).y() <= w.statusBar().y()


def test_a_note_says_what_was_open_and_what_was_done_and_has_a_picture(w, qtbot):
    folder = Folder(default_folder())
    folder.set_mood("toolbuilding")
    w.desk_view.op({"op": "show", "surface": "chat"}, animate=False)
    w.chat.prompt.setFocus()
    w.view_actions["fit"].trigger()
    w.chat.prompt.setPlainText("which   class is this?")
    w.chat.submit()
    open_note(w)
    card = w.quick_notes.card
    for words in ("first", "second"):
        card.text.setPlainText(words)
        qtbot.keyClick(card.text, Qt.Key.Key_Return)
    first, second = folder.queue.all()
    assert first.state["mood"] == "toolbuilding" and first.state["panel"]
    assert "opened the Chat panel" in first.doing
    assert 'asked the chat: "which class is this?"' in first.doing
    assert not any("Quick note" in d for d in first.doing)
    size = [QtGui.QPixmap(n.picture).size() for n in (first, second)]
    assert size[0] == size[1] and not size[0].isEmpty()
    w.quick_notes._bubble("delete", first)
    assert not (folder.pictures / f"{first.id}.png").exists()
    w.mwidgets.set_value("quick-note", "picture", False)
    card.text.setPlainText("third")
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    assert folder.queue.all()[-1].picture == ""


def test_an_open_guide_and_its_step_go_with_a_note(w):
    assert w.scripts.open(EXAMPLES / "proposed-change.toml")
    title = w.scripts.run.script.title
    assert w.note_context.around()["guide"] == f"{title} › not begun"
    w.scripts.run.cursor.go(w.scripts.run.script.steps[0].name)
    w.scripts._changed("step")
    assert w.quick_notes.activity.last(1) == [f"guide: {w.scripts.run.script.steps[0].title}"]


def test_the_guide_may_fold_the_explorer_and_not_save_or_answer(w):
    display = w.guide_display
    w.desk_view.op({"op": "show", "surface": "explorer"}, animate=False)
    w.explorer_foot.draw()
    head = display.target("explorer:perspectives|head")
    assert head.safe and head.visible and head.checked is False
    display.press("explorer:perspectives|head")
    assert display.target("explorer:perspectives|head").checked is True
    names = [t.name for t in display.targets("explorer:")]
    assert "explorer:perspectives|head" in names
    assert not display.target("question").visible
    assert not any(display.target(f"question.{x}").safe for x in ("yes", "no", "rest"))
    assert display.target("bar:note").visible and not display.target("bar:note").safe


def test_first_a_click_chooses_what_the_note_is_about(w, qtbot):
    notes = w.quick_notes
    w.desk_view.op({"op": "show", "surface": "explorer"}, animate=False)
    w.explorer_foot.draw()
    head = w.explorer.panel.row("perspectives|head")
    was = head.row.arrow
    w.note_action.trigger()
    qtbot.mouseClick(head, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: notes.card is not None)
    assert w.explorer.panel.row("perspectives|head").row.arrow == was  # chosen, not pressed
    assert notes.card.targets[0].startswith("Explorer › Perspectives")
    assert not notes.choosing and QtWidgets.QApplication.overrideCursor() is None
    w.note_action.trigger()  # nothing written yet: closes
    assert notes.card is None
    zoom = w.bottom_bar.shown["zoom"]
    w.note_action.trigger()
    qtbot.mouseClick(zoom.findChildren(QtWidgets.QAbstractButton)[-1], Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: notes.card is not None)
    assert notes.card.targets == ["Fit all"]


def test_escape_ends_choosing_and_the_graph_still_selects(w, qtbot):
    notes = w.quick_notes
    w.note_action.trigger()
    qtbot.keyClick(w, Qt.Key.Key_Escape)
    assert not notes.choosing and notes.card is not None and notes.card.targets == []
    notes.close()
    w.note_action.trigger()
    qtbot.mouseClick(notes.graph(), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: notes.card is not None)
    assert notes.card.targets  # nothing was selected there: the graph's own panel


def test_a_saved_note_closes_unless_it_should_stay(w, qtbot):
    w.note_action.trigger()
    w.note_action.trigger()
    card = w.quick_notes.card
    assert card.close_on_save.isChecked() and card.width() > 1000
    assert card.findChild(QtWidgets.QCheckBox, "option:close") is None  # once, at the foot
    card.text.setPlainText("one")
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    assert w.quick_notes.card is None and not w.note_action.isChecked()
    assert [n.text for n in Folder(default_folder()).queue.all()] == ["one"]
    open_note(w)  # unticks it
    assert w.mwidgets.value("quick-note", "close") is False


def test_what_is_done_in_the_explorer_goes_with_a_note(w):
    w.desk_view.op({"op": "show", "surface": "explorer"}, animate=False)
    w.explorer.panel.acted.emit("unfold", ("journey",))
    w.explorer.panel.acted.emit("start-script", ("/nowhere/at-all/first.toml",))
    done = w.quick_notes.activity.last()
    assert "Explorer: unfold journey" in done and "Explorer: start script first" in done


def test_the_note_is_narrower_beside_another_open_card(w, qtbot):
    w.resize(1600, 1000)  # wider, both have room (D95)
    open_note(w)
    card = w.quick_notes.card
    assert card.width() > 1000
    w.view_card.click()
    w.guide_display.receding.click()
    qtbot.waitUntil(lambda: card.width() < 1000)
    a, b = w.view_card.panel, w.guide_display.receding.panel
    mine = QtCore.QRect(card.mapTo(w, QtCore.QPoint(0, 0)), card.size())
    for p in (a, b):
        assert not mine.intersects(QtCore.QRect(p.mapTo(w, QtCore.QPoint(0, 0)), p.size()))
