"""The lines of the box and of its labels (unit 6): where each leaves, what it runs over, and
its bracket (D108)."""

from __future__ import annotations


def lines_that_fail(window, step) -> list[str]:
    """The line of the box and that of each label (D108): it leaves at one of its eight places,
    runs over neither the box nor a label nor the options, and its bracket lies along the
    edge that it meets: the whole of it, or the part that ``lines.bracket`` gives a row."""
    import math

    from graphkit_core.speaking_box.lines import BRACKET, bracket, starts
    from qt_graphkit.widgets.pointing import plain

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display.spoken_of) or not box.isVisible():
        return wrong
    referred, lines = leader.referred, []
    rect = display.where(display.spoken_of) if display.spoken_of else None
    if leader.tether.isVisible() and rect is not None:
        lines.append(("the box", leader.tether, box.geometry(), rect))
    for label in referred.labels:
        rect = display.where(label.also.target)
        if label.line.isVisible() and rect is not None:
            lines.append((f"the label for {label.also.target}", label.line, label.geometry(), rect))
    solid = [box.geometry(), *(x.geometry() for x in referred.labels)]
    if referred.options.isVisible():
        solid.append(referred.options.geometry())
    for who, tether, home, rect in lines:
        start, tip = leader.line(home, rect)
        drawn_from = round(tether.start.x()), round(tether.start.y())
        if drawn_from != start or start not in starts(plain(home)):
            wrong.append(f"{step.name}: the line of {who} does not leave it where it should")
        (x, y), (x2, y2) = start, tip
        on_it = [(x + (x2 - x) * i / 40, y + (y2 - y) * i / 40) for i in range(1, 40)]
        for r in solid:
            inside = r.adjusted(1, 1, -1, -1)
            if r != home and any(inside.contains(round(px), round(py)) for px, py in on_it):
                wrong.append(f"{step.name}: the line of {who} runs over the box or what is at it")
                break
        if tether.end == BRACKET and not tether.bracket_line.isNull():
            long = math.dist(*bracket(tip, plain(rect)))
            if abs(tether.bracket_line.length() - long) > 1:
                wrong.append(f"{step.name}: the bracket of {who} does not lie along its edge")
    return wrong


__all__ = ["lines_that_fail"]
