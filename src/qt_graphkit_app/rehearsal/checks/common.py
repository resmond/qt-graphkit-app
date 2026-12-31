"""What the checks of a rehearsal share."""

from __future__ import annotations

WHOLE = ("", "graph", "graph.nodes")  # targets the box may stand on, if there is no other room


def short_of_room(part) -> str:
    """The first text in this part that has less room than it needs, if any."""
    from qt_graphkit._qt import QtWidgets

    for w in part.findChildren(QtWidgets.QWidget):
        if w.width() < w.sizeHint().width() or not part.rect().contains(w.geometry()):
            return w.text()
    return ""


__all__ = ["WHOLE", "short_of_room"]
