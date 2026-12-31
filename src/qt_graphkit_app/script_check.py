"""Try a guide script in a play-pen, or run it as a test (D49).

    python -m qt_graphkit_app.script_check                     a hidden test of the example
    python -m qt_graphkit_app.script_check --open              the same, presented in two windows
    python -m qt_graphkit_app.script_check my.toml --graph FILE      over a small graph from a file
    python -m qt_graphkit_app.script_check my.toml --changes DIR --checkout NAME=PATH
    python -m qt_graphkit_app.script_check my.toml --open --voices SETTINGS --voice-order NAME
    python -m qt_graphkit_app.script_check my.toml --screen 2560x1440 --pictures DIR     rehearsed
    python -m qt_graphkit_app.script_check my.toml --open --pass repeat --level shipwright

Both use a play-pen of their own: a new folder with copies of the proposed changes and with the
app's settings, state and data, which is deleted at the end. Nothing of the person's is written.

**Presented** (``--open``), the presenter's window takes the answer to each step's question; the
answers are kept outside the play-pen, in ``--answers`` (a folder; by default ``answers`` beside the
script). ``--voices`` reads the voices of a settings file (only read: ``voices``, ``voice_order``,
``speech_rate``, ``speech_delay``), ``--voice-order`` keeps only the voices named (this computer's
own voice is always the last), and the lines are recorded ahead, so the voice does not wait.

``--pass repeat`` says that this is not the first trip through the script: what it marks as said on
the first pass only (``<first>...</first>``) is left out, and the speaking box offers "Explain
again" at a step that left something out. ``--level`` says who is there (``pleb``,
``able-seaman``, ``journeyman``, ``shipwright``); nothing follows from it yet
(``graphkit_core.sequence.telling``).

**The test** is hidden, makes no sound, and has a stand-in for the person (``StandIn``), which
accepts the start, presses Next and what a step waits for, and gives the verdict the script names.
It refuses a window that is not a play-pen, and the app itself has no way to it. It ends with 1 if a
step failed.

**Rehearsed** (``--screen``), the same test runs in an invisible desktop of that size, on the
platform a person sees and not on the one for tests: what is squeezed or cut off there shows only
there. It needs KWin (``kwin_wayland``); without it, it ends with an error and tests nothing. It
also fails where something is pressed and the script does not say what should be seen to change
(``Script.silent``), where a person can lose the row they are to press and the script has no way
back (``uncaught``), and where what a step points at, or an item of the bottom bar, is cut off.
With ``--voices`` it also fails where the speaking box covers what is in scope, or stands too near
or too far, in its full form or shrunk (``box_that_strays``, D103).
``--pictures`` keeps both windows at each step, at each detour, and after the step.

With ``--voices`` a rehearsal also has the first voice record every line, without a sound, and fails
if it did not say one: presented, another voice would speak in its place and nobody would know why.
``--hearing HOST`` has a speech server write down each recording, and compares the words
(``graphkit_core.talk.proof``). ``--recordings`` keeps them in a folder; given again with
``--open``, the person hears the very recordings that were checked.
"""

from __future__ import annotations

from qt_graphkit_app.rehearsal import tool
from qt_graphkit_app.rehearsal.tool import main

tool.USAGE = __doc__  # what ``--help`` says

__all__ = ["main"]

if __name__ == "__main__":
    raise SystemExit(main())
