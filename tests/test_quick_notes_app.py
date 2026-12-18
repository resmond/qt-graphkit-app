"""Quick notes in the app (D68): one entry point (the bottom bar, the Quick notes card, the View
menu); a note goes to the person's notes queue with what was being done; Pick attaches a card's
field; a choice set back at once offers a note; a super-notes statement is queued once."""

import pytest
from graphkit_core.notes import SUPER, Folder, default_folder
from qt_graphkit._qt import Qt, QtCore, QtWidgets
from qt_graphkit.widgets import NoteCard, OfferToast, UnfoldingBody

from qt_graphkit_app.main import MainWindow


@pytest.fixture
def w(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1400, 900)
    win.show()
    qtbot.waitExposed(win)
    return win


def test_one_entry_point_opens_a_card_and_a_note_is_queued(w, qtbot):
    assert w.mwidgets.actions["bottom-bar/note"] is w.note_action
    assert w.mwidgets.actions["quick-note/note"] is w.note_action
    assert isinstance(w.mwidgets.bodies["quick-note"], UnfoldingBody)
    w.note_action.trigger()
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
    w.note_action.trigger()
    assert w.quick_notes.card.cleaner is None


def test_a_bubble_deleted_leaves_the_queue(w, qtbot):
    w.note_action.trigger()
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
    body = w.mwidgets.bodies["quick-note"]
    body.pin.setChecked(True)  # the Quick notes card open
    qtbot.wait(20)
    w.note_action.trigger()
    card = w.quick_notes.card
    row = body.shown["quick-note/offers"]
    box = row if isinstance(row, QtWidgets.QCheckBox) else row.findChild(QtWidgets.QCheckBox)
    assert row.property("field") == "offers"
    was = box.isChecked()
    qtbot.mouseClick(box, Qt.MouseButton.LeftButton)
    assert box.isChecked() == was  # picked, not changed
    assert card.targets == ["quick-note/offers"] and row.property("picked") is True
    assert "Quick notes › Offer a note" in card.nodes.text()
    qtbot.keyClick(card.text, Qt.Key.Key_Return)
    assert Folder(default_folder()).queue.all()[-1].targets == ["quick-note/offers"]
    assert row.property("picked") is False  # the outline goes with the note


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
    w.note_action.trigger()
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
