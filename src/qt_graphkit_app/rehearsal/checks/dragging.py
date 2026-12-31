"""Dragging the box (unit 6; carried over as built, not yet reviewed): all that is open goes
along, and it stays where it was put (D107)."""

from __future__ import annotations


def drag_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """The box is dragged across the window with all that is open at it (D107): all goes along,
    stays in the window and apart from each other, and the box stays where it was put."""
    from qt_graphkit._qt import QtCore

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display.spoken_of) or not box.isVisible() or not leader.grab():
        return wrong
    home, room = box.pos(), window.rect()
    left = box.geometry().center().x() > room.center().x()
    to = QtCore.QPoint(room.width() // (5 if left else 2), room.height() // 3)
    parts = [box, *(p for p in leader.referred.parts if p.isVisible())]
    for share in (0.25, 0.5, 0.75, 1.0):
        was, stood = [p.pos() for p in parts], box.pos()
        leader.drag(home + (to - home) * share)
        if any(p.pos() - q != box.pos() - stood for p, q in zip(parts, was, strict=True)):
            wrong.append(f"{step.name}: not all that is open goes along with the box")
    leader.drop()
    leader.settle()
    there = box.pos()
    display.room_changed()
    leader.settle()
    if box.pos() != there:
        wrong.append(f"{step.name}: the box does not stay where it was put")
    seen = [p for p in (box, *leader.referred.parts) if p.isVisible()]
    if len(seen) != len(parts):
        wrong.append(f"{step.name}: something at the box is gone after it was dragged")
    for i, p in enumerate(seen):
        others = [q.geometry() for q in seen[:i]]
        if not room.contains(p.geometry()) or any(p.geometry().intersects(r) for r in others):
            wrong.append(f"{step.name}: {p.objectName()} has no place of its own after the drag")
    picture("dragged")
    leader.put.release()  # back to where it stands by itself
    display.place_box()
    leader.settle()
    return wrong


__all__ = ["drag_that_fails"]
