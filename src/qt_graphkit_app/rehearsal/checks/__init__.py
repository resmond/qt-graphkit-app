"""The checks of a rehearsal, one module for each unit (unit 9): what only shows in the window at
the size of the person's screen. Each gives what fails, in words for a person; none of them
changes what the script does.

| Module | Checks |
|---|---|
| ``box`` | the speaking box: over nothing in scope, near, with a line; shrunk; "Explain again"; |
|  | its button that reads Save while an answer is typed |
| ``lines`` | its lines and those of the labels: where each leaves, what it runs over, its bracket |
| ``labels`` | the labels: a place of its own for each, a tick, and the rest dimmed |
| ``options`` | the options: their place, each pick, "Show me", settled and asked again; the |
|  | answers a step offers: folded out by themselves, clicked, kept, and the pencil |
| ``selecting`` | a question that asks to select nodes: on the screen, lettered, kept |
| ``scriptpath`` | the scriptpath in the main window, and its fold to a bar |
| ``dragging`` | the box dragged with all that is open at it |
| ``moves`` | the mouse moves of what floats |
| ``voice`` | the voice's words in the box, and that the voice said every line |

``at_a_step`` runs them where the stand-in has seen a step's question.
"""

from __future__ import annotations

from collections.abc import Callable

from qt_graphkit_app.rehearsal.checks.box import (
    again_that_fails,
    box_that_strays,
    save_that_fails,
)
from qt_graphkit_app.rehearsal.checks.dragging import drag_that_fails
from qt_graphkit_app.rehearsal.checks.labels import labels_that_fail
from qt_graphkit_app.rehearsal.checks.lines import lines_that_fail
from qt_graphkit_app.rehearsal.checks.options import answers_that_fail, options_that_fail
from qt_graphkit_app.rehearsal.checks.scriptpath import path_that_fails
from qt_graphkit_app.rehearsal.checks.selecting import selection_that_fails
from qt_graphkit_app.rehearsal.checks.voice import words_in_the_box


def at_a_step(window, step, voices: bool, picture: Callable[[str], None]) -> list[str]:
    """Every check at this step, in their order; ``picture(what)`` keeps the window as it is
    then. ``voices``: a voice reads the script, so the box is looked at with its words too."""
    wrong: list[str] = []
    if voices:
        wrong += words_in_the_box(window, step, picture)
        wrong += box_that_strays(window, step, picture)
    wrong += again_that_fails(window, step)
    wrong += save_that_fails(window, step, picture)
    wrong += lines_that_fail(window, step)
    wrong += drag_that_fails(window, step, picture)
    wrong += options_that_fail(window, step, picture)
    wrong += path_that_fails(window, step, picture)
    wrong += labels_that_fail(window, step)
    wrong += selection_that_fails(window, step, picture)  # last: it leaves them selected
    return wrong


__all__ = [
    "again_that_fails",
    "answers_that_fail",
    "at_a_step",
    "box_that_strays",
    "drag_that_fails",
    "labels_that_fail",
    "lines_that_fail",
    "options_that_fail",
    "path_that_fails",
    "save_that_fails",
    "selection_that_fails",
    "words_in_the_box",
]
