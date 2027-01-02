"""The options that fold out of the box (unit 8): the menu of the box that asks for them, their
place, each pick, "Show me", settled and asked again (D105, D106; the menu: 2026-12-31); and the
answers that a step offers to its question, which fold out by themselves (2026-12-31)."""

from __future__ import annotations

import time

from qt_graphkit_app.rehearsal.checks.common import WHOLE, hears, short_of_room

COMMENT = "A comment from the rehearsal."  # what the stand-in types to an answer that takes one


def answers_that_fail(window, step, picture=lambda what: None) -> list[str]:
    """The answers that a step offers to its question, where the speaking box takes the answer
    itself: they fold out by themselves, not above the box, each has a place and can be clicked.
    With the pencil on, the first one is kept, puts the answer box in use, and is kept again
    with what is typed; the pencil goes off again. An answer that does not go on (the step waits
    for something else) is kept as it says and marked. One that goes on is the stand-in's own
    answer to the step, and is looked at after the run."""
    from graphkit_core.sequence.answers import together
    from graphkit_core.speaking_box import offers as O

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    bubble, log = leader.referred.options, window.scripts.answers
    if not leader.leads(display.spoken_of) or not box.isVisible() or log is None:
        return wrong
    offered = O.offered(step.answers, box.takes_notes, box.elsewhere())
    if not offered:
        return wrong
    leader.settle()
    if leader.referred.offered != offered or not bubble.isVisible():
        return [f"{step.name}: the answers it offers do not fold out of the box"]
    at = bubble.geometry()
    others = [box.geometry(), *(x.geometry() for x in leader.referred.labels)]
    if step.target not in WHOLE and (rect := display.where(step.target)) is not None:
        others.append(rect)
    if not window.rect().contains(at) or any(at.intersects(r) for r in others):
        wrong.append(f"{step.name}: the offered answers have no place of their own")
    if at.bottom() < box.geometry().top():
        wrong.append(f"{step.name}: the offered answers stand above the box")
    if text := short_of_room(bubble.inside):
        wrong.append(f"{step.name}: {text} among the offered answers is cut off")
    picture("answers")

    def kept(entry, comment: str = "") -> None:
        says = together(entry.says, comment)
        if (log.last(step.name), log.last_chosen(step.name)) != (says, entry.says):
            wrong.append(f"{step.name}: the answer {entry.says!r} is not kept as {says!r}")
        if not bubble.answers[entry.says].isChecked():
            wrong.append(f"{step.name}: the answer {entry.says!r} is not marked as chosen")

    hears(box)
    for entry in offered:
        button = bubble.answers.get(entry.says)
        if button is None or not button.isVisible() or not button.isEnabled():
            return [*wrong, f"{step.name}: the answer {entry.says!r} cannot be clicked"]
    first, pencil = offered[0], bubble.pencil
    if pencil is None or not pencil.isVisible():
        wrong.append(f"{step.name}: no pencil stands beside the offered answers")
    elif box.refines:
        wrong.append(f"{step.name}: the pencil is on, and nobody turned it on at this question")
    else:
        pencil.click()  # a comment goes with the answer that is clicked next
        bubble.answers[first.says].click()
        kept(first)
        if not box.refines or not box.notes.open or box.notes.toPlainText():
            wrong.append(f"{step.name}: with the pencil on, the answer box is not put in use")
        leader.settle()  # the box is another size now, and what stands at it has its place
        picture("answer-chosen")
        box.notes.setPlainText(COMMENT)
        box.keep_typed()  # kept as the host keeps it: Enter would go on to the next step too
        box.notes.clearFocus()
        box.notes.show_text(COMMENT)  # and put away, as after Enter
        kept(first, COMMENT)
        pencil.click()
        if box.refines or pencil.isChecked():
            wrong.append(f"{step.name}: the pencil cannot be turned off again")
    if not O.goes_on(False, box.offers):  # the step waits for something else: a click only keeps
        for entry in offered:
            bubble.answers[entry.says].click()
            kept(entry)
        leader.settle()
        picture("answer-kept")
    if window.scripts.run.cursor.at != step.name:
        wrong.append(f"{step.name}: an answer that should only be kept went on")
    return wrong


def options_that_fail(window, step, picture=lambda what: None) -> list[str]:
    """The options that fold out of the box (D105): the bubble has a place of its own, each option
    can be picked, and the box comes back to where it was when it shows how it goes. What was
    picked before is picked again."""
    from graphkit_core.speaking_box.settings import TOURS
    from qt_graphkit._qt import QtWidgets

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    bubble, choices = leader.referred.options, display.options
    if not leader.leads(display.spoken_of) or not box.isVisible():
        return wrong
    wrong += answers_that_fail(window, step, picture)
    offered = bool(leader.referred.offered)  # they fold out by themselves, and stay
    if bubble.isVisible() and not offered:
        return [*wrong, f"{step.name}: the options are folded out, and nobody asked for them"]
    if not step.options:
        return wrong
    if not box.has_menu or not any(b.isVisible() for b in box.dots):
        return [f"{step.name}: the box has no menu to choose what is adjusted"]
    said = [a.text() for a in leader.referred.menu().actions()]
    wrong += [
        f"{step.name}: the menu of the box does not offer {name}"
        for name in step.options
        if not any(a.startswith(choices.spreads[name].title) for a in said)
    ]
    leader.referred.adjust(*step.options)  # as a person chooses them in the menu of the box
    leader.settle()
    if not bubble.isVisible():
        return [*wrong, f"{step.name}: the options do not fold out"]
    at = bubble.geometry()
    others = [box.geometry(), *(x.geometry() for x in leader.referred.labels)]
    if step.target not in WHOLE and (rect := display.where(step.target)) is not None:
        others.append(rect)
    if not window.rect().contains(at) or any(at.intersects(r) for r in others):
        wrong.append(f"{step.name}: the options have no place of their own")
    if text := short_of_room(bubble.inside):
        wrong.append(f"{step.name}: {text} in the options is cut off")
    if at.width() < bubble.inside.width() or at.height() < bubble.inside.height():
        wrong.append(f"{step.name}: the options are cut off")
    picture("options")

    def goes(button) -> None:  # it goes away and comes back, once or twice
        home = box.geometry()
        button.click()
        end = time.monotonic() + 5
        while leader.moving and time.monotonic() < end:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.005)
        leader.settle()
        if leader.moving or box.geometry() != home or not bubble.isVisible():
            wrong.append(f"{step.name}: the box does not come back when it shows how it goes")

    for name, row in list(bubble.buttons.items()):
        before = choices.now(name)
        for key in [*row, before]:
            row[key].click()
            if choices.now(name) != key or not row[key].isChecked():
                wrong.append(f"{step.name}: {name}, the option {key} cannot be picked")
        if not bubble.compare[name].isEnabled():
            wrong.append(f"{step.name}: {name}, the last two cannot be compared")
    if bubble.show_me is not None:
        goes(bubble.compare[next(n for n in bubble.buttons if n in TOURS)])
        goes(bubble.show_me)
        picture("next-round")
    asked = list(bubble.buttons)
    bubble.settled[asked[0]].click()
    leader.settle()
    if asked[0] in bubble.buttons or asked[1:] != list(bubble.buttons)[: len(asked) - 1]:
        wrong.append(f"{step.name}: {asked[0]} is still asked once it is settled")
    picture("settled")
    leader.referred.adjust()  # none; and then the same in the menu once more
    leader.referred.adjust(*step.options)
    leader.settle()
    if list(bubble.buttons) != asked or not bubble.isVisible():
        wrong.append(f"{step.name}: the settled options are not asked again")
    leader.referred.adjust()  # folded away again: the next step begins without them
    leader.settle()
    if bubble.isVisible() and not offered:
        wrong.append(f"{step.name}: the options do not fold away")
    if offered and (bubble.buttons or not bubble.answers):
        wrong.append(f"{step.name}: the offered answers do not stay when the picks fold away")
    return wrong


__all__ = ["answers_that_fail", "options_that_fail"]
