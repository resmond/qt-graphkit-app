"""The voice (units 3 and 9): its words in the box as the person will see them, and whether the
first voice said every line (D94, D101)."""

from __future__ import annotations

import re
from pathlib import Path

from qt_graphkit_app.rehearsal.checks.common import WHOLE


def words_in_the_box(window, step, picture=lambda what: None) -> list[str]:
    """The step as it is with a voice: its words in the callout, some of them lit. The stand-in
    hears no voice, so they are only put there for a picture."""
    from graphkit_core.talk.emphasis import FULL, NEXT, TRAIL

    display, wrong = window.guide_display, []
    box = display.speaking_box
    if not step.spoken or not box.isVisible():
        return wrong
    box.speak(step.spoken, True, display.guide.talk.speaker.who() or "Guide")
    display.place_box()
    display.leader.settle()
    found = [m.span() for m in re.finditer(r"\S+", step.spoken)][2:7]
    levels = (*reversed(TRAIL), FULL, NEXT)
    box.words.spoken.light([(*at, much) for at, much in zip(found, levels, strict=False)])
    box.mark.follow(0.8)
    picture("voice")
    target = display.where(step.target) if step.target not in WHOLE else None
    if target is not None and box.geometry().intersects(target):
        wrong.append(f"{step.name}: with the voice's words the callout covers {step.target}")
    if not window.rect().contains(box.geometry()):
        wrong.append(f"{step.name}: with the voice's words the callout is cut off")
    if not box.voice.rect().contains(box.mark.geometry()):
        wrong.append(f"{step.name}: the voice's mark is cut off")
    if box.words.document().size().height() > box.words.height() + 1:
        wrong.append(f"{step.name}: the voice's words are more than the callout can show")
    box.mark.follow(0.0)
    box.speak("", False)
    display.place_box()
    return wrong


def said_by_the_voice(window, script, folder: Path, hearing: str = "") -> tuple[bool, list[str]]:
    """Whether the first voice of the window's settings said every line of ``script``, and the
    report. The recordings are kept in ``folder``. Nothing sounds."""
    from graphkit_core.talk import Recordings, Speaker
    from graphkit_core.talk.proof import NoSound, prove, report, server

    speaker = Speaker()
    speaker.connect(None, Recordings(folder.expanduser()), NoSound())
    settings = window.settings
    speaker.set_voices(settings.voices, settings.voices_in_order())
    lines = window.scripts.lines_of(script).lines
    proofs = prove(speaker, lines, server(hearing) if hearing else None)
    good = bool(proofs) and not any(p.why for p in proofs)
    return good, report(proofs, speaker.title(speaker.first), bool(hearing))


__all__ = ["words_in_the_box", "said_by_the_voice"]
