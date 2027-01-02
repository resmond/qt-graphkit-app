"""The speaking box (unit 6): it stands as its rules say, as it is and shrunk by the person
(D103); and where it takes the answer itself, its button reads Save while one is typed
(2026-12-31)."""

from __future__ import annotations

from qt_graphkit_app.rehearsal.checks.common import (
    WHOLE,  # noqa: F401 - the box may stand on these
)

NEAR = (0.7, 6.0)  # inches: how long the line from the speaking box to its target may be
TYPED = "A note from the rehearsal."  # what the stand-in types into the answer box


def box_that_strays(window, step, picture=lambda what: None) -> list[str]:
    """Whether the box stands as its rules say (D103): over nothing in scope, near enough, and with
    a line to its target; as it is, and shrunk by the person. ``picture`` also of the zones."""
    from graphkit_core.screen_map import apart, area, shared
    from qt_graphkit.widgets.pointing import drawn

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display.spoken_of) or not box.isVisible():
        return wrong

    def look(form: str) -> None:
        now = leader.measure(display.spoken_of)
        at, focus = leader.at, now.focus
        for r in (*now.scope, *([] if focus is None or now.large else [focus])):
            if shared(at, r) > 0:
                wrong.append(
                    f"{step.name}: {form}, the box covers {shared(at, r)} px of what is meant"
                )
        # looked at apart from the map: a card that is not on it would else go unnoticed
        name = (display.spoken_of or "").partition("/")[0]
        card = display.widget_of(name) if name.startswith("card:") else None
        if card is not None:
            if box.geometry().intersects(display.where(name)):
                wrong.append(f"{step.name}: {form}, the box covers the card of its target")
            order = window.children()
            if card in order and order.index(card) > order.index(leader.tether):
                wrong.append(f"{step.name}: {form}, the card lies over the line")
        if focus is None or now.large:
            return
        if not leader.tether.isVisible():
            wrong.append(f"{step.name}: {form}, no line leads to {step.target}")
        (x, y), (x2, y2) = leader.line(drawn(at), drawn(focus))
        long = ((x - x2) ** 2 + (y - y2) ** 2) ** 0.5 / now.inch
        if not NEAR[0] <= long <= NEAR[1]:
            wrong.append(f"{step.name}: {form}, its line is {long:.1f} inches long")
        if apart(at, focus) == 0 or area(at) == 0:
            wrong.append(f"{step.name}: {form}, the box touches {step.target}")

    look("full")
    if step.spoken:
        box.speak(step.spoken, True, display.guide.talk.speaker.who() or "Guide")
        display.place_box()
        leader.settle()
        look("with the voice's words")
        box.shrink.click()
        leader.settle()
        if not box.small:
            wrong.append(f"{step.name}: the box does not shrink")
        for loud in (0.2, 0.7, 1.0, 0.5, 0.8, 0.3):  # a moment of a voice, for the picture
            box.bars.bars.levels.append(loud)
        look("shrunk")
        picture("small")
        box.grow.click()
        box.speak("", False)
        display.place_box()
        leader.settle()
    leader.show_zones(True)
    picture("zones")
    leader.show_zones(False)
    return wrong


def save_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """Where the speaking box takes the answer itself and offers Next: the button reads Save once
    something is typed (``graphkit_core.speaking_box.notes``). A click on it keeps the note and
    goes on, as Enter does, so it is not pressed here, where the step is still looked at: the
    note is kept as the host keeps it, and the button reads Next again."""
    from graphkit_core.speaking_box import notes as N
    from graphkit_core.speaking_box.forms import NEXT

    display, wrong = window.guide_display, []
    box, log = display.speaking_box, window.scripts.answers
    go_on = box.buttons.get(NEXT)
    if go_on is None or log is None or not box.isVisible() or not box.notes_on:
        return wrong
    box.notes.take_up()
    box.notes.setPlainText(TYPED)
    if go_on.text() != N.SAVE:
        wrong.append(f"{step.name}: the button does not read {N.SAVE} while an answer is typed")
    picture("typed")
    box.keep_typed()
    box.notes.clearFocus()
    box.notes.show_text(TYPED)  # put away, as after Enter
    if log.last(step.name) != TYPED:
        wrong.append(f"{step.name}: what was typed is not kept")
    if go_on.text() != NEXT or box.notes.placeholderText() != N.SAVED:
        wrong.append(f"{step.name}: once it is kept the button does not read {NEXT} again")
    picture("saved")
    return wrong


def again_that_fails(window, step) -> list[str]:
    """On a repeat pass the box offers "Explain again" at a step that left out what only a first
    pass says, and nowhere else (``graphkit_core.sequence.telling``)."""
    display = window.guide_display
    box = display.speaking_box
    if not box.isVisible() or box.small:
        return []
    left_out = display.guide.left_out()
    if left_out and not box.again.isVisible():
        return [
            f"{step.name}: something is left out here, and the box does not offer to explain it"
        ]
    if box.again.isVisible() and not left_out:
        return [f"{step.name}: the box offers to explain again, and nothing is left out here"]
    return []


__all__ = ["again_that_fails", "box_that_strays", "save_that_fails"]
