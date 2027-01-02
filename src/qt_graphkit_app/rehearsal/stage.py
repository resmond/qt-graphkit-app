"""What a walkthrough needs on its stage and no window offers: somebody else who asks.

A guide script's own press counts as the person's (qt-graphkit D90), so a script cannot show what
happens when an agent asks for something. These targets stand in for an agent, and for output that
arrives by itself. They exist in a play-pen only: the app has no way to them.

- ``stage.agent-shows.<panel>``: an agent asks for that panel, as a published page does.
- ``stage.console-output``: a line arrives in the console.
- ``stage.motion.reduced`` and ``stage.motion.on``: the Layout card's Motion, set in one press.
- ``stage.properties.docked`` and ``stage.properties.floating``: where the property panel stands.
  These two are the person's own settings; the script sets them so that a step need not lead
  through a card and a choice to get there.
- ``draft:<row> <under|before|after> <row>``: an assistant moves that row of the open draft.
- ``refused`` and ``refused.allow``: the quiet line that says a change was not made, and its button
  (the person's to press). Where a step points at it after it has gone, the agent asks once more.
"""

from __future__ import annotations

from graphkit_core.components import words as W
from qt_graphkit._qt import Qt
from qt_graphkit.widgets.guide import Found
from qt_graphkit.widgets.refused import NAME, RefusedLine

ARRIVES = "\nA line that arrived by itself, for the walkthrough.\n"


def set_stage(window) -> None:
    """Add the stage's targets to a play-pen's guide. Refuses any other window."""
    if not window.settings.play_pen:
        raise ValueError("the stage is for a play-pen only")
    display = window.guide_display
    find = Qt.FindChildOption.FindDirectChildrenOnly
    line = window.findChild(RefusedLine, NAME, find) or RefusedLine(window)
    asked: list[str] = []  # the panel an agent asked for last

    def agent_shows(name: str) -> None:
        asked[:] = [name]
        window.show_panel(name, by=W.AGENT)

    for name, switch in window.panel_switches.items():
        title = f"An agent asks for the {switch.dock.windowTitle()} panel"
        press = lambda name=name: agent_shows(name)  # noqa: E731
        display.add(f"stage.agent-shows.{name}", title, switch.button, safe=True, press=press)
    display.add(
        "stage.console-output",
        "A line arrives in the console",
        window.panel_switches["console"].button,
        safe=True,
        press=lambda: window.console.repl.write(ARRIVES, style="output_first_line"),
    )
    dv, graph = window.desk_view, window.graph_widget
    for value in ("reduced", "on"):
        display.add(
            f"stage.motion.{value}",
            f"Motion: {value}",
            dv,
            safe=True,
            press=lambda value=value: dv.op({"op": "motion", "value": value}),
        )
    started_shown = graph.properties_shown

    def stand(mode: str) -> None:
        """Docked for the walkthrough: shown, whatever the settings say (off by default, D119);
        floating again: shown as it started."""
        graph.set_properties_shown(mode == "docked" or started_shown)
        graph.set_properties_mode(mode)

    for mode in ("docked", "floating"):
        display.add(
            f"stage.properties.{mode}",
            f"The property panel: {mode}",
            dv,
            safe=True,
            press=lambda mode=mode: stand(mode),
        )
    display.add("refused", "The line that says a change was not made", line)
    display.add("refused.allow", "Allow: make this one change after all", line.allow)

    display.add_found("draft", lambda said: _move(window, said), lambda: [])

    before = display.revealer

    def reveal(name: str, widget) -> bool:
        if name.startswith("refused") and line.isHidden() and asked:
            agent_shows(asked[0])  # it went by itself: the agent asks once more
            return not line.isHidden()
        return before(name, widget)

    display.revealer = reveal


def _move(window, said: str) -> Found | None:
    """An assistant moves a row of the draft in the outline panel: "Rows after Sorting"."""
    panel = window.outline.panel
    where = next((w for w in ("under", "before", "after") if f" {w} " in said), "")
    if not where:
        return None
    row, _, other = said.partition(f" {where} ")
    key, place = panel.named(row)[0], {where: panel.named(other)[0]}
    if not key or not place[where]:
        return None

    def move() -> None:
        change = lambda axis: axis.move(key, **place)  # noqa: E731
        panel.outline.file.do(W.AGENT, "move", change, handles=[key], **place)

    return Found(f"An assistant moves {row} {where} {other}", panel, move)


__all__ = ["set_stage"]
