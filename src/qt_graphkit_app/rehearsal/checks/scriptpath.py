"""The scriptpath in the main window, and its fold (unit 4): it stands clear, shows what it
covers, comes back under a resting mouse, and folds to a whole bar (D105, D107)."""

from __future__ import annotations

import time

from qt_graphkit_app.rehearsal.checks.common import short_of_room
from qt_graphkit_app.rehearsal.checks.moves import moves_that_fail


def path_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """The scriptpath in the main window (D105), where it is shown: it stands clear, shows what it
    covers, and comes back under a mouse that rests on it."""
    from graphkit_core.see_through import RESTS
    from qt_graphkit._qt import QtCore

    panel, wrong = window.path_panel, []
    if not panel.isVisible():
        return wrong
    mouse, panel.mouse = panel.mouse, lambda: QtCore.QPoint(-9999, -9999)
    panel.watch(False)  # only the looks below count
    kept, display = panel.floats.to_json(), window.guide_display
    try:
        wrong += fold_that_fails(window, step, picture)
        panel.pin(True)
        panel.settle()
        display.leader.settle()
        at = panel.geometry()
        if not window.rect().contains(at) or at.intersects(window.bottom_bar.geometry()):
            wrong.append(f"{step.name}: the scriptpath has no place of its own")
        if panel.inside.sizeHint().height() > panel.height() + 1:
            wrong.append(f"{step.name}: the scriptpath is cut off")
        for part in (display.speaking_box, *display.leader.referred.parts):
            if part.isVisible() and part.geometry().intersects(at):
                wrong.append(f"{step.name}: {part.objectName()} stands on the scriptpath")
        if step.target == "scriptpath" and panel.through:
            wrong.append(f"{step.name}: the scriptpath is spoken of, and cannot be read")
        if panel.through:
            picture("see-through")
            panel.mouse = lambda: panel.mapToGlobal(panel.rect().center())
            panel.settle()
            if not panel.through:
                wrong.append(f"{step.name}: a mouse that passes by brings the scriptpath back")
            clock, panel.clock = panel.clock, lambda: time.monotonic() + RESTS + 0.1
            panel.settle()
            panel.clock = clock
            if panel.through:
                wrong.append(f"{step.name}: the mouse does not bring the scriptpath back")
            picture("brought-back")
            wrong += moves_that_fail(window, step, picture)
    finally:
        panel.restore(kept)
        panel.settle()
        display.room_changed()
        display.leader.settle()
        panel.mouse = mouse
        panel.watch(True)
    return wrong


def fold_that_fails(window, step, picture) -> list[str]:
    """The scriptpath folded to a bar (D107): it is whole and says the step, a mouse that rests on
    it opens it around the mouse, and it folds when that has left."""
    from graphkit_core.see_through import LEAVES, RESTS
    from qt_graphkit._qt import QtCore

    panel, wrong = window.path_panel, []
    away, mouse, clock = QtCore.QPoint(-9999, -9999), panel.mouse, panel.clock
    now = time.monotonic()

    def look(spot, later: float) -> None:
        nonlocal now
        now += later
        panel.mouse, panel.clock = lambda: spot, lambda: now
        panel.settle()

    try:
        panel.pin(False)
        look(away, 0)
        bar, folded = panel.geometry(), panel.folded
        if panel.unfolded or not window.rect().contains(bar):
            return [f"{step.name}: the scriptpath does not fold to a bar in the window"]
        if text := short_of_room(folded):
            wrong.append(f"{step.name}: {text} in the folded scriptpath is cut off")
        strip = panel.control.strip.track.strip()
        if folded.step.text() != f"step {strip.number} [{len(strip.marks)}]":
            wrong.append(f"{step.name}: the folded scriptpath says {folded.step.text()}")
        for part in (
            window.guide_display.speaking_box,
            *window.guide_display.leader.referred.parts,
        ):
            if part.isVisible() and part.geometry().intersects(bar):
                wrong.append(f"{step.name}: {part.objectName()} stands on the folded scriptpath")
        picture("bar")
        spot = folded.step.mapToGlobal(folded.step.rect().center())
        look(spot, 0.1)
        if panel.unfolded:
            wrong.append(f"{step.name}: a mouse that passes by opens the scriptpath")
        look(spot, RESTS + 0.1)
        if not panel.unfolded:
            wrong.append(f"{step.name}: the resting mouse does not open the scriptpath")
        look(away, 0.1)
        look(away, LEAVES + 0.1)
        if panel.unfolded or panel.geometry() != bar:
            wrong.append(f"{step.name}: the scriptpath does not fold again as it was")
    finally:
        panel.mouse, panel.clock = mouse, clock
    return wrong


__all__ = ["path_that_fails", "fold_that_fails"]
