"""A question that asks to select nodes (qt-graphkit D122): the nodes to select from are on the
screen, one that is selected has its letter in a circle on it, one can be taken back, no more
are taken than are asked for, and what is selected is kept with the answer."""

from __future__ import annotations

SAID = "a and b, from the rehearsal."  # what the stand-in types about what it selected


def selection_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """Where a step's question asks to select nodes. It leaves as many selected as are asked
    for, as a person does before going on."""
    display, wrong = window.guide_display, []
    of, count = display.selectable()
    if step.select is None:
        return wrong
    if of != step.select.of or count != step.select.count:
        return [f"{step.name}: the question asks to select nodes, and the display does not"]
    letters, log = display.leader.referred.letters, window.scripts.answers
    display.leader.settle()
    for name in of:
        if (rect := display.where(name)) is None or not window.rect().contains(rect):
            wrong.append(f"{step.name}: {name} may be selected, and is not on the screen")
    if wrong:
        return wrong
    picture("select")
    for name in of[:count]:
        if not display.select_node(name):
            wrong.append(f"{step.name}: {name} cannot be selected")
    took = display.selected()
    if list(took.values()) != list(of[:count]):
        wrong.append(f"{step.name}: {count} nodes were selected, and {len(took)} are")
    for name in took.values():
        circle, rect = letters.at(name), display.where(name)
        if circle is None or not circle.contains(rect.topLeft()):
            wrong.append(f"{step.name}: {name} is selected, and has no letter on it")
    display.leader.settle()
    box, labels = display.speaking_box.geometry(), display.leader.referred.labels
    said = {x.also.target: x for x in labels if hasattr(x, "cross")}
    for at, name in took.items():
        label = said.get(name)
        if label is None or not label.isVisible() or not label.tick.text().startswith(f"{at}) "):
            wrong.append(f"{step.name}: {name} is selected, and has no label at the box")
        elif label.geometry().intersects(box) or not window.rect().contains(label.geometry()):
            wrong.append(f"{step.name}: the label of {name} has no place of its own")
    if display.target("selection:full") is None:
        wrong.append(
            f"{step.name}: as many are selected as are asked for, and Next would not go on"
        )
    if len(of) > count and (display.select_node(of[count]) or len(display.selected()) != count):
        wrong.append(f"{step.name}: more nodes are taken than are asked for")
    first = of[0]
    if first in said:
        said[first].cross.click()  # taken back by the cross on its label
    else:
        display.select_node(first)
    if first in display.selected().values() or letters.at(first) is not None:
        wrong.append(f"{step.name}: {first} cannot be taken back")
    display.select_node(first)  # selected again: it has its letter back
    if display.selected() != took:
        wrong.append(f"{step.name}: {first} has another letter when it is selected again")
    display.leader.settle()
    picture("selected")
    if log is not None:
        if log.last_selected(step.name) != took:
            wrong.append(f"{step.name}: what is selected is not kept in the answers")
        window.scripts.answer(step.name, SAID)  # as a note typed about them
        kept = (log.last(step.name), log.last_selected(step.name))
        if kept != (SAID, took):
            wrong.append(f"{step.name}: the answer is not kept with what was selected")
    return wrong


__all__ = ["selection_that_fails"]
