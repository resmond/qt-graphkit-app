"""The mouse moves of what floats, on the scriptpath (unit 4): it is scaled, its options open,
and each depth is shown (D106)."""

from __future__ import annotations

from qt_graphkit_app.rehearsal.checks.common import short_of_room


def moves_that_fail(window, step, picture) -> list[str]:
    """What the mouse does with the scriptpath (D106): it is scaled, its options open, each depth
    is shown; then it is as before."""
    from qt_graphkit._qt import QtCore, QtWidgets

    panel, wrong = window.path_panel, []
    kept, choices = panel.floats.to_json(), window.guide_display.options
    depth, away = choices.now("depth"), lambda: QtCore.QPoint(-9999, -9999)
    for steps, what in ((4, "larger"), (-8, "smaller")):
        panel.scale(steps)
        for _ in range(4):  # its parts get their places one after the other
            QtWidgets.QApplication.processEvents()
        panel.settle()
        at, strip = panel.geometry(), panel.control.strip
        moves = sorted((b.geometry() for b in strip.buttons.values()), key=lambda r: r.x())
        inside = QtCore.QRect(QtCore.QPoint(0, 0), strip.moves.size())
        crossed = any(a.intersects(b) for a, b in zip(moves, moves[1:], strict=False))
        if crossed or not all(inside.contains(r) for r in moves):
            wrong.append(f"{step.name}: the scriptpath's buttons have no room when it is {what}")
        if not window.rect().contains(at) or panel.inside.sizeHint().height() > at.height() + 1:
            wrong.append(f"{step.name}: the scriptpath is cut off when it is {what}")
        picture(what)
    panel.restore(kept)
    panel.turn_options()
    panel.settle()
    options = panel.options
    at = options.geometry()
    if not window.rect().contains(at) or at.intersects(panel.geometry()):
        wrong.append(f"{step.name}: the options of the scriptpath have no place of their own")
    if text := short_of_room(options.inside):
        wrong.append(f"{step.name}: {text} in the options of the scriptpath is cut off")
    picture("its-options")
    for key in ("front", "behind", depth):
        options.buttons["depth"][key].click()
        panel.mouse = away
        panel.settle()
        if choices.now("depth") != key:
            wrong.append(f"{step.name}: the scriptpath cannot be {key}")
        picture(f"depth-{key}")
    options.release()
    return wrong


__all__ = ["moves_that_fail"]
