"""Frontiers (qt-graphkit D82): unfinished work, gathered in one section of the Explorer until each
piece has its own place in the app.

To add a piece, add its line to ``frontiers`` and what opens it to ``OPENS``; take both out when it
has moved. The rows are the core's (``graphkit_core.projection.app_sections``).
"""

from __future__ import annotations

from collections.abc import Callable

from graphkit_core.projection.app_sections import Choice, Frontier

OPENS: dict[str, Callable] = {
    "author-query": lambda w: w.open_authoring(),
    "backstage": lambda w: w.show_backstage(),
    "presenter": lambda w: w.presenters.open(),
    "preview": lambda w: w.show_in_preview(w.preview_source.currentData()),
    "arrangement": lambda w: w.arrangements.show(),
}
#: Those with a key of their own: it works wherever the keyboard is in the window.
KEYS = {
    "backstage": ("Backstage window", "Ctrl+Shift+K"),
    "presenter": ("Presenter's window", "Ctrl+Shift+N"),
    "preview": ("Preview", "Ctrl+Shift+P"),
}


def frontiers(window) -> tuple[Frontier, ...]:
    """What there is now, with the arrangement that is shown marked."""
    key = {k: shortcut for k, (_text, shortcut) in KEYS.items()}
    return (
        Frontier(
            "author-query",
            "Author a query",
            "Build a query by choosing offers from a cursor on the open source's schema.",
            "part of a Chart",
        ),
        Frontier(
            "backstage",
            "Backstage",
            "See why the view looks as it does, and tune it live.",
            "a debugger for the rules",
            key["backstage"],
        ),
        Frontier(
            "presenter",
            "Presenter's window",
            "For your second screen: the steps, the words and what comes next.",
            "guide scripts, in Journey",
            key["presenter"],
        ),
        Frontier(
            "preview",
            "Preview",
            "A read-only look at text and Markdown, in the Console's panel.",
            "the one place that shows documents",
            key["preview"],
        ),
        Frontier(
            "arrangement",
            "Arrangement",
            "A layered graph shown flat, melded, or as planes in space.",
            "a choice in the View card",
            choices=tuple(Choice(k, text, on) for k, text, on in window.arrangements.offered()),
        ),
    )


def open_frontier(window, key: str) -> None:
    OPENS[key](window)


def choose_frontier(window, key: str, choice: str) -> None:
    if key == "arrangement":
        window.arrangements.pick(choice)


__all__ = ["KEYS", "OPENS", "choose_frontier", "frontiers", "open_frontier"]
