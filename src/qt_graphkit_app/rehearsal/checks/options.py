"""The options that fold out of the box (unit 8): the menu of the box that asks for them, their
place, each pick, "Show me", settled and asked again (D105, D106; the menu: 2026-12-31)."""

from __future__ import annotations

import time

from qt_graphkit_app.rehearsal.checks.common import WHOLE, short_of_room


def options_that_fail(window, step, picture=lambda what: None) -> list[str]:
    """The options that fold out of the box (D105): the bubble has a place of its own, each option
    can be picked, and the box comes back to where it was when it shows how it goes. What was
    picked before is picked again."""
    from graphkit_core.speaking_box.settings import TOURS
    from qt_graphkit._qt import QtWidgets

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    bubble, choices = leader.referred.options, display.options
    if not step.options or not leader.leads(display.spoken_of) or not box.isVisible():
        return wrong
    if bubble.isVisible():
        return [f"{step.name}: the options are folded out, and nobody asked for them"]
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
    if bubble.isVisible():
        wrong.append(f"{step.name}: the options do not fold away")
    return wrong


__all__ = ["options_that_fail"]
