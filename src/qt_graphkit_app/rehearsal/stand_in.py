"""The stand-in for the person in a rehearsal (unit 9): it answers the guide and presses its
targets as the person does, through the display's own door, in a play-pen only.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from graphkit_core.guide import CLOSED, EDITOR, HIDDEN

PATIENCE = 40  # looks at what moves, before the person acts all the same
CUT_OFF = 0.8  # of the height it needs: a control with less is cut off


class StandIn:
    """The person in a test: it answers the guide and presses its targets as the person does,
    through the display's own door (``choose``, ``press``; D90), in a play-pen only. It reaches
    into no widget. ``saw(what)`` is called when a step's callout, or a detour's, is there to be
    looked at; ``strict``: what is cut off fails the step. Where the speaking box offers answers
    to the step's question it takes the first one, as a person who says yes does: one click,
    which goes on (``answered``: which one, at each step). Where the question asks to select
    nodes it selects the first ones, as many as are asked for, and then goes on."""

    def __init__(self, window, saw: Callable[[str], None] | None = None, strict=False) -> None:
        if not window.settings.play_pen:
            raise ValueError("a script is tested in a play-pen only")
        self.window, self.display = window, window.guide_display
        self.saw, self.strict = saw or (lambda _what: None), strict
        self._last: dict[str, Any] = {}
        self._looks = 0
        self.answered: dict[str, str] = {}  # the offered answer it took, by the step's name

    def start(self) -> None:
        self.display.choose("Start")

    def ready(self) -> bool:
        """Whether the speaking box, the graph and the cards stand still: two looks after each other
        are the same. A person looks before they act, and a picture of a graph on its way shows
        nothing. Something that never stands still is not waited for."""
        if self.display.leader.moving:
            return False
        names = ("graph", *(f"card:{name}" for name in self.window.mwidgets.bodies))
        now = {name: self.display.look(name) for name in names}
        last, self._last = self._last, now
        still = bool(last) and not any(self.display.differ(last[n], now[n]) for n in names)
        self._looks = 0 if still else self._looks + 1
        if still or self._looks > PATIENCE:
            self._last, self._looks = {}, 0
            return True
        return False

    def _look(self, target: str) -> None:
        if self.strict and (cut := cut_off(self.window, target)):
            raise ValueError(cut)

    def stray(self, detour) -> None:
        """What a person does by mistake, by the same doors as their hand."""
        name, _, row = detour.of.partition(":")[2].partition("/")
        if detour.test_press:
            self.display.press(detour.test_press)
        elif detour.when == HIDDEN:
            self.window.mwidgets.set_hidden(name, row, True)
        elif detour.when == EDITOR:
            self.window.mwidgets.edit(name, self.window)
        elif detour.when == CLOSED:
            self.window.mwidgets.bodies[name].put_away()  # its ×
        else:
            raise ValueError(f"test_press does not say how {detour.of} comes to be {detour.when}")

    def mend(self, detour) -> None:
        """By the button the callout offers, or else as its words say: with Step back."""
        self.saw(f"detour-{detour.when}")
        self._look(detour.at)
        t = self.display.target(detour.of)
        if t is not None and t.mend:
            self.display.choose(t.mend)
        else:
            self.window.go_back()

    def act(self, step) -> None:
        self.saw("asked")
        self._look(step.target)
        if step.wait == "press":
            self.display.press(step.target)  # by the hand: it stands in for the person
            return
        if step.wait == "verdict":
            if not step.test_press:
                raise ValueError("a verdict is awaited, and test_press does not say which")
            self.display.press(step.test_press)
            return
        of, count = self.display.selectable()
        for name in of:  # the question asks to select so many: the first ones
            if len(self.display.selected()) >= count:
                break
            self.display.select_node(name)
        if first := next((e.says for e in self.display.offered()), ""):
            self.answered[step.name] = first
            self.display.answer_offered(first)  # it is kept, and the script goes on
        else:
            self.display.choose("Next")


def uncaught(script) -> list[str]:
    """The steps that wait for a press on a card's row, and do not say the way back from each way
    a person can lose that row: they take it off the card, open its editor, or close the card."""
    from qt_graphkit_app.guide_targets import CARD

    out = []
    for step in script.steps:
        kind, _, row = step.target.partition(":")
        if step.wait != "press" or kind != CARD or "/" not in row:
            continue
        has = {d.when for d in step.detour if d.of == step.target}
        if lost := [when for when in (HIDDEN, EDITOR, CLOSED) if when not in has]:
            out.append(f"{step.name}: no way back if {step.target} is lost ({', '.join(lost)})")
    return out


def cut_off(window, target: str = "") -> str:
    """What of ``target`` and of the bottom bar is drawn with less height than it needs, in words
    ("": all of it can be read)."""
    display = window.guide_display
    parts = {f"bar:{key}": w for key, w in window.bottom_bar.shown.items()}
    if target.startswith(("bar:", "card:")):
        parts[target] = display.widget_of(target)
    for name, w in parts.items():
        if w is None or not w.isVisible():
            continue
        needs, has = w.minimumSizeHint().height(), w.visibleRegion().boundingRect().height()
        if has < needs * CUT_OFF:
            return f"{name} is cut off: {has} of the {needs} px it needs can be seen"
    return ""


__all__ = ["StandIn", "cut_off", "uncaught"]
