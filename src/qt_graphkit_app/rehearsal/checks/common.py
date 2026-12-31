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


def hears(box, patience: float = 2.0) -> None:
    """Wait until the speaking box takes a click as an answer: just after it appears it does not,
    since that may be the second click of a double click (a person's hand is slower too)."""
    import time

    from qt_graphkit._qt import QtWidgets

    end = time.monotonic() + patience
    while box.deaf and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.005)


__all__ = ["WHOLE", "hears", "short_of_room"]
