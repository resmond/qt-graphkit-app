"""What an agent may point at in this window, by name (app glue for guided display).

``safe`` marks what only changes the view: a script or an agent may press it. Everything else is
the person's to press, above all what saves (the verdicts, New lens...) and what opens a dialog.
**What a panel offers is declared in its spec** (``mwidgets/panels``: its ``items``, each with the
effect of pressing it, in the tools' words; D90): this file gives each its widget. What is listed
here by hand is what cannot be declared: targets made from what is shown (a review's orders,
steps and verdicts, rows, nodes, lines of code) and the panels themselves. Lines
and words in the code window are targets by their place (``code:lines=12``: ``evidence.py``),
those of a proposed change by file and side (``change:src/a.h;new=12``: ``changes.py``). The talk
panel's buttons (Speaking, Listening, Selecting: D40) are targets too, named by
``GuideDisplay`` itself, and the person's alone to press.
The rules are ``graphkit_core.guide``, the drawing ``qt_graphkit.widgets.guide``.
"""

from __future__ import annotations

from contextlib import contextmanager

from graphkit_core.perspective.trail import step_by
from qt_graphkit.widgets import GuideDisplay
from qt_graphkit.widgets.guide import Found

ROW_ACTS = ("unfold", "show-perspective")  # of the Explorer's rows: they change only the view


def _declared(display: GuideDisplay, spec, widgets: dict, lists: tuple[str, ...] = ()) -> None:
    """A panel's targets as its spec declares them (``mwidgets/panels``; D90): an item's label is
    the target's title, and its effect says whether a script or an agent may press it.
    ``widgets``: the widget of each item named here, in the order they are listed to an agent;
    ``lists``: the items that are lists, whose rows are targets too."""
    for key, widget in widgets.items():
        item = spec.item(key)
        add = display.add_list if key in lists else display.add
        add(f"{spec.id}.{key}", item.label, widget, safe=item.others_may_press)


def _steps(display: GuideDisplay, spec, judging, verdicts) -> None:
    """The steps of a review (D45, D50), the same for a proposed change and a finding: an agent may
    walk through them, never judge. What is the same in every review is declared in the panel's
    spec; the orders, the steps and the verdicts come from the review's kind."""
    j, prefix = judging, spec.id
    _declared(display, spec, {"intro": j.intro})
    for name, title, widget, safe in [
        *(
            (
                f"{prefix}.order.{order.partition(' ')[0]}",
                f"{order.capitalize()}: {j.kind.about[order]}",
                button,
                True,
            )
            for order, button in j.orders.items()
        ),
        *(
            (f"{prefix}.step:{step}", f"The step {step}", button, True)
            for step, button in j.steps.items()
        ),
    ]:
        display.add(name, title, widget, safe=safe)
    _declared(
        display,
        spec,
        {
            "first": j.first,
            "previous": j.previous,
            "next": j.next,
            "final": j.final,
            "page": j.page,
            "note": j.note,
        },
    )
    for name, b in zip(verdicts, j.buttons.values(), strict=True):
        display.add(f"{prefix}.{name}", f"{b.text()}: saves the person's verdict", b, safe=False)
    for page in (j.page, j.intro):
        display.add_text(page)


def _review_targets(display: GuideDisplay, spec, pane) -> None:
    """A proposed change's review (D45)."""
    widgets = {"list": pane.list, "title": pane.folds.line("change"), "message": pane.message}
    _declared(display, spec, widgets, lists=("list",))
    _steps(display, spec, pane.judging, ("approve", "request", "comment"))


def guide_display(window) -> GuideDisplay:
    """The guide over the main window, with its targets named."""
    display = GuideDisplay(window)

    @contextmanager
    def acting(by: str):  # the steps a press makes are whoever pressed's in the trail (D35, D90)
        before, window.gk.driver = window.gk.driver, step_by(by)
        try:
            yield
        finally:
            window.gk.driver = before

    display.pressing = acting

    for name, switch in window.panel_switches.items():
        title = f"{switch.dock.windowTitle()}: show or hide its panel"
        display.add(f"panel.{name}", title, switch.button, safe=True)

    pane = window.lenses
    lens_line, member_line = pane.folds.line("lens"), pane.folds.line("member")
    display.add_folds(pane.folds)
    display.add_folds(window.review.folds)
    _declared(
        display,
        window.panel_specs["lenses"],
        {
            "list": pane.lenses,
            "members": pane.members,
            "title": lens_line,
            "member_title": member_line,
            "member_previous": pane.previous_button,
            "member_next": pane.next_button,
            "combine": pane.combine,
            "state": pane.state,
            "highlight": pane.highlight,
            "detail": pane.detail,
            "summary": pane.summary,
            "show": pane.show_button,
            "refresh": pane.refresh_button,
            "new": pane.new_button,
            "sort": pane.order,
            "code": pane.code_button,
            "opinions": pane.opinions_button,
            "claim": pane.claim,
        },
        lists=("list", "members"),
    )
    # the panels themselves, and what stands in none: these have no item to declare them
    for name, title, widget, safe in [
        ("work-items", "Work items", window.work_items, False),
        ("chat", "The app's chat", window.chat, False),
        ("chat.message", "Where a message to the chat is written", window.chat.prompt, False),
        ("console", "The Python console", window.console_dock.panel(), False),
        ("properties", "The selected node's properties", window.graph_widget.properties, False),
        ("graph", "The graph", window.graph_widget.sync.node_graph.viewer(), False),
        ("message", "The graph's last message", window.graph_widget.status, False),
    ]:
        display.add(name, title, widget, safe=safe)
    _review_targets(display, window.panel_specs["review"], window.review)
    display.stand_clear(pane, pane.judging.box)
    _steps(display, window.panel_specs["lenses"], pane.judging, ("accept", "reject", "correct"))
    display.add_text(pane.detail)
    display.add_nodes(window.graph_widget)
    # every panel of the desk (D69) and its options: what a guide points at while it focuses,
    # zooms and fits panels with the layout tools (last: the panes' own targets list first)
    dv = window.desk_view
    for s in window.desk.surfaces:
        p = dv.panel(s.id)
        display.add(f"desk.{s.id}", f"The {s.title} panel", p, safe=False)
        display.add(f"desk.{s.id}.options", f"{s.title}: its options (⋯)", p.more_b, safe=False)
        _placement_targets(display, dv, s.id, s.title, p)
    _area_targets(display, dv, window)
    display.revealer = lambda name, widget: _reveal(dv, name, widget)
    return display


def explorer_rows(display: GuideDisplay, panel) -> None:
    """The Explorer's rows by their keys: ``explorer:perspectives|head`` is a section's own line.
    An agent may fold and unfold, and show a saved perspective; the rest is the person's."""

    def find(key: str) -> Found | None:
        w = panel.row(key)
        if w is None:
            return None
        act = getattr(w.row, "click", None)
        safe = act is not None and act.on and act.what in ROW_ACTS
        title = " ".join(t.text for t in w.row.left if t.text.strip()) or key
        return Found(
            title,
            w,
            (lambda: panel.acted.emit(act.what, act.args)) if safe else None,
            w.row.arrow,
            lambda: panel.bring(w),
        )

    display.add_found("explorer", find, panel.keys)


def view_facts(display: GuideDisplay, window) -> None:
    """``view:saved``: there while the perspective in use is among the saved ones, for a script's
    step that needs it."""

    def find(key: str) -> Found | None:
        now, store = window.gk.perspective, window.gk.perspectives
        if key != "saved" or now is None or store is None or not store.path(now.name).is_file():
            return None
        graph = window.graph_widget.sync.node_graph.viewer()
        return Found(f"The view {now.name}, saved", graph)

    display.add_found("view", find, lambda: ["saved"] if find("saved") is not None else [])


def bar_items(display: GuideDisplay, bar) -> None:
    """What stands in the bottom bar, by its key (``bar:note``): the person's to press."""
    titles = {i.key: i.label for i in bar.mw.specs[bar.id].items}

    def find(key: str) -> Found | None:
        w = bar.shown.get(key)
        return None if w is None else Found(titles.get(key, key), w)

    display.add_found("bar", find, lambda: list(bar.shown))


def question_targets(display: GuideDisplay, card) -> None:
    """The question that waits for the person: to point at, and theirs alone to answer."""
    display.add("question", "The question that waits for your answer", card, kind="question")
    for name, title, button in (
        ("yes", "Yes, in the question's own words", card.yes),
        ("no", "No, in the question's own words", card.no),
        ("rest", "Set the question aside: it waits in the bar", card.rest_button),
    ):
        display.add(f"question.{name}", title, button)


SIZE_STEP = 0.7  # a "smaller" press: 70% of the panel's drawn size or of its area's share


def _area_targets(display: GuideDisplay, dv, window) -> None:
    """Each docked area's share of the desk as two safe presses, for scriptlets that look for
    the size a panel stops being useful at (``desk.area.<area>.smaller`` / ``.larger``)."""
    from graphkit_core.mwidget.desk import AREA_LEAST, AREA_MOST

    for area in dv.desk.sizes:

        def step(k: float, a: str = area) -> None:
            now = dv.desk.sizes[a]
            dv.op({"op": "area", "area": a, "size": min(AREA_MOST, max(AREA_LEAST, now * k))})

        for name, k in (("smaller", SIZE_STEP), ("larger", 1 / SIZE_STEP)):
            display.add(
                f"desk.area.{area}.{name}",
                f"The {area} area {name}",
                window.desk_view,
                safe=True,
                press=lambda k=k, step=step: step(k),
            )


def _reveal(dv, name: str, widget) -> bool:
    """Show the hidden panel that holds a target, so a guide can go on (2026-12-19): the panel
    named by ``desk.<id>...``, or the one the target's widget is in. True: it is coming."""
    desk = dv.desk
    ids = {s.id for s in desk.surfaces}
    sid = ""
    if name.startswith("desk.") and (head := name.split(".")[1]) in ids:
        sid = head
    elif widget is not None:
        for s in desk.surfaces:
            panel = dv.panels.get(s.id)
            if panel is not None and (panel is widget or panel.isAncestorOf(widget)):
                sid = s.id
                break
    if not sid or desk.surface(sid).shown:
        return False
    dv.op({"op": "show", "surface": sid})
    return True


def _placement_targets(display: GuideDisplay, dv, sid: str, title: str, panel) -> None:
    """A panel's shrink and float buttons as switches a guide script may press: they change
    only the layout, so they are safe (``desk.<id>.shrunk``, ``desk.<id>.floating``, and with
    " off" behind them to undo)."""

    def placement() -> str:
        return dv.desk.surface(sid).placement

    def op(name: str) -> None:
        dv.op({"op": name, "surface": sid})

    display.add(
        f"desk.{sid}.shrunk",
        f"{title}: shrunk",
        panel.size_b,
        safe=True,
        press=lambda: op("grow" if placement() == "shrunk" else "shrink"),
        checked=lambda: placement() == "shrunk",
    )

    def resize(k: float) -> None:
        r = dv.desk.rect(sid)
        dv.op({"op": "size", "surface": sid, "w": max(0.05, r.w * k), "h": max(0.05, r.h * k)})

    for name, k in (("smaller", SIZE_STEP), ("larger", 1 / SIZE_STEP)):
        display.add(
            f"desk.{sid}.{name}",
            f"{title}: {name} (floats it)",
            panel,
            safe=True,
            press=lambda k=k: resize(k),
        )
    display.add(
        f"desk.{sid}.floating",
        f"{title}: floating",
        panel.dock_b,
        safe=True,
        press=lambda: op("dock" if placement() != "docked" else "float"),
        checked=lambda: placement() != "docked",
    )
