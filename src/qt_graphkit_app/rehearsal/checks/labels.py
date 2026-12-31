"""What a step refers to (unit 7): the labels of its secondary targets, a tick, and the veil
over the rest (D104)."""

from __future__ import annotations

import time

from qt_graphkit_app.rehearsal.checks.common import short_of_room


def labels_that_fail(window, step) -> list[str]:
    """The labels of a step's secondary targets, and the veil over the rest (D104). The first that
    came with this step and has a check box is ticked: it goes, and the others stay where they are.
    One that stands from step to step is left, for it is not about this one."""
    from graphkit_core.speaking_box.referred import STANDING
    from qt_graphkit._qt import QtWidgets

    display, wrong = window.guide_display, []
    referred, box = display.leader.referred, display.speaking_box
    if not display.leader.leads(display.spoken_of) or not box.isVisible():
        return wrong
    also = [a for a in referred.around.also if a.target not in referred.ticks.known]
    level = display.leader.referred.veil.level
    means = referred.names() and step.dim != 0
    if bool(level) != bool(means):
        wrong.append(f"{step.name}: the rest is dimmed by {level}")
    labels = list(referred.labels)
    if len(labels) != len(also):
        wrong.append(f"{step.name}: {len(labels)} labels for {len(also)} secondary targets")
    for i, label in enumerate(labels):
        at, name = label.geometry(), label.also.target
        others = [box.geometry(), *(x.geometry() for x in labels[:i])]
        others += [r for r in (display.where(display.spoken_of or ""), display.where(name)) if r]
        if not all(p.isVisible() for p in label.parts):
            wrong.append(f"{step.name}: the label for {name}, its line or its light is not shown")
        if not window.rect().contains(at) or any(at.intersects(r) for r in others):
            wrong.append(f"{step.name}: the label for {name} has no place of its own")
        if short_of_room(label):
            wrong.append(f"{step.name}: the label for {name} is cut off")
    own = {a.target for a in step.also}
    own = [x for x in labels if x.also.target in own and x.also.kind != STANDING and x.also.ticks]
    if first := next(iter(own), None):
        labels.remove(first)
        stood = [x.pos() for x in labels]
        first.tick.click()
        end = time.monotonic() + 2
        while first in referred.labels and time.monotonic() < end:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.01)
        if referred.labels != labels or [x.pos() for x in referred.labels] != stood:
            wrong.append(f"{step.name}: a tick does not take the first label away, and only that")
        referred.veil.settle()
    return wrong


__all__ = ["labels_that_fail"]
