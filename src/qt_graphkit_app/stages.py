"""One stage at a time in this window, and the way back (D47; app glue). The rule and the path are
``graphkit_core.stage``; the graph leaves and comes back by ``GraphWidget.set_aside``, a code window
by ``EvidenceWindows.rest``, and the line of stages is qt-graphkit's ``Crumbs``.

``look`` reads what is open now and says whose stage it is, after each thing that opens or closes.
``go`` is the other way round: it opens what a stage had open, and then looks.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from graphkit_core.stage import CODE, GRAPH, REVIEW, Path, Stage, on_stage, start_title
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets
from qt_graphkit.widgets import Crumbs


class Stages(QtCore.QObject):
    def __init__(self, window) -> None:
        super().__init__(window)
        self.window = window
        self.path = Path()
        self._busy = False
        self._seeds: list[str] = []
        self._about = ""
        self._of_graph: set[int] = set()  # the code windows that left with the graph
        self._member = 0  # the exhibit that has the stage, or had it last
        self.crumbs = Crumbs()
        self.crumbs.chosen.connect(self.go)
        self.crumbs.drawn.connect(self._targets)
        self._named: list[str] = []
        self.bar = bar = QtWidgets.QToolBar("The way back", window)
        bar.setObjectName("stage-bar")
        bar.setMovable(False)
        bar.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        bar.toggleViewAction().setVisible(False)
        bar.addWidget(self.crumbs)
        window.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        bar.hide()
        self.review, self.lenses = (window.panel_switches[n] for n in ("review", "lenses"))
        self._tools = {n: self.crumbs.add_tool(s.button) for n, s in window.panel_switches.items()}
        graph, code = window.graph_widget, window.code.windows
        for switch in (self.review, self.lenses):
            switch.shown_changed.connect(lambda _on: self.look())
        window.review.changed.connect(self.look)
        window.lenses.member_changed.connect(lambda _uid: self.look())
        for signal in (code.shown, code.gone, code.rested):
            signal.connect(lambda _what: self.look())
        for windows in (code, window.changes.windows):
            windows.fill = lambda: graph.aside
        graph.needed.connect(lambda: self.go(0))
        graph.loaded.connect(self._loaded)
        window.guide_display.off_stage = self.off_stage

    # ---- what is open --------------------------------------------------------------------------
    def _review(self) -> Stage | None:
        if not self.review.shown():
            return None
        session = self.window.review.session
        if session is None:
            return Stage(REVIEW, "", "pick a proposed change")
        return Stage(REVIEW, session.subject.name, session.subject.title)

    def _code(self) -> Stage | None:
        """The code of the member that is being reviewed, when that is open."""
        code, pane = self.window.code, self.window.lenses
        uid = pane.current_uid()
        if not self.lenses.shown() or uid is None:
            return None
        for w in code.windows.windows:
            ex = code.desk.exhibits.get(w.number)
            if ex is not None and ex.origin.uid == uid and not w.resting:
                self._member = w.number
                known = pane.results is not None and uid in pane.results.records
                return Stage(CODE, uid, pane.results.records[uid].symbol if known else uid)
        return None

    def look(self) -> None:
        """Whose stage it is now; the others leave the view."""
        if self._busy:
            return
        self._busy = True
        try:
            stage = on_stage(self._review(), self._code()) or Stage(GRAPH)
            self.path.open(stage)
            self._set(stage)
        finally:
            self._busy = False
        self.show()

    def _set(self, stage: Stage) -> None:
        graph, code = self.window.graph_widget, self.window.code.windows
        changed = graph.aside != (stage.kind != GRAPH)
        if stage.kind == GRAPH:
            code.rest(False, self._of_graph)
            self._of_graph = set()
        else:
            out = {w.number for w in code.windows if w.number and not w.resting}
            if stage.kind == CODE:
                out.discard(self._member)
            self._of_graph |= out - {self._member}
            code.rest(True, out)
        graph.set_aside(stage.kind != GRAPH)
        self.crumbs.tool_box.setVisible(graph.aside)  # else the graph has its own buttons
        if changed:
            display = self.window.guide_display
            for name, switch in self.window.panel_switches.items():
                title = f"{switch.dock.windowTitle()}: show or hide its panel"
                button = self._tools[name] if graph.aside else switch.button
                display.add(f"panel.{name}", title, button, safe=True)

    def show(self) -> None:
        """The line, as soon as there is more than one stage."""
        self.crumbs.show_path(self.path)
        on = len(self.path.stages) > 1
        if on == self.bar.isHidden():
            self.bar.setVisible(on)
            self.window.layout().activate()
        self.fit()

    def _targets(self) -> None:
        """Each piece of the line can be pointed at and pressed: ``path.<n>``."""
        display = self.window.guide_display
        for name in self._named:
            display.remove(name)
        self._named = [f"path.{n}" for n in self.crumbs.buttons]
        for n, button in self.crumbs.buttons.items():
            tip = button.toolTip()
            display.add(f"path.{n}", tip, button, safe=True, press=lambda n=n: self.go(n))

    def fit(self) -> None:
        """The room has another size, or another tenant."""
        w = self.window
        for windows in (w.code.windows, w.changes.windows):
            windows.stand_again()
        w.room.make.refresh(glide=False)
        w.guide_display.room_changed()

    # ---- back and forward ----------------------------------------------------------------------
    def go(self, number: int) -> None:
        """Back (or forward) to a stage of the path, as it was left."""
        if self._busy or not 0 <= number < len(self.path.stages):
            return
        self._busy = True
        try:
            stage = self.path.go(number)
            {GRAPH: self._to_graph, REVIEW: self._to_review, CODE: self._to_code}[stage.kind](stage)
        finally:
            self._busy = False
        self.look()

    def step(self, by: int) -> bool:
        if not self.path.has(by):
            return False
        self.go(self.path.at + by)
        return True

    def _to_graph(self, _stage: Stage) -> None:
        if self.review.shown():
            self.review.set_shown(False)
        self.window.code.windows.rest(True, {self._member})

    def _to_review(self, stage: Stage) -> None:
        self.window.review.choose(stage.key)
        if not self.review.shown():
            self.review.set_shown(True)

    def _to_code(self, stage: Stage) -> None:
        code, pane = self.window.code, self.window.lenses
        if not self.lenses.shown():
            self.lenses.set_shown(True)
        if pane.current_uid() != stage.key:
            pane.choose(stage.key)
        ex = code.desk.exhibits.get(self._member)
        if ex is not None and ex.origin.uid == stage.key:
            code.windows.rest(False, {self._member})
        else:
            pane.show_code()

    def restart(self) -> None:
        """Another source is open."""
        if self.path.at:
            self.go(0)
        self._of_graph, self._member = set(), 0
        self.path.restart()
        self.show()

    def starts_at(self, seeds: Sequence[str], params: Mapping[str, object]) -> None:
        """What the source is opened at: its one node, or the one thing its query is about."""
        words = [v for v in params.values() if isinstance(v, str)]
        self._seeds = list(seeds)
        self._about = words[0] if len(words) == 1 else ""

    def _loaded(self, _what) -> None:
        nodes = self.window.graph_widget.graph.nodes
        seeds = [nodes[n].label for n in self._seeds if n in nodes]
        about, self._seeds, self._about = self._about, [], ""  # for the first load only
        one = seeds if len(seeds) == 1 else [n.label for n in nodes.values()]
        self.path.call_start(about or start_title(one))
        self.show()

    # ---- for the guide ---------------------------------------------------------------------------
    def off_stage(self, widget: QtWidgets.QWidget) -> tuple[str, Callable[[], None]] | None:
        """The stage ``widget`` belongs to and the way there, when another one is on."""
        w = self.window
        if w.graph_widget.off_stage(widget):
            return "path.0", lambda: self.go(0)
        for n, stage in enumerate(self.path.stages):
            if n == self.path.at:
                continue
            if stage.kind == REVIEW:
                review = w.review.session
                some = [w.review] if review and review.subject.name == stage.key else []
                some += [c for c in w.changes.windows.windows if c.resting] if some else []
            elif stage.kind == CODE:
                some = [c for c in w.code.windows.windows if c.resting and c.number == self._member]
            else:
                some = []
            if any(s is widget or s.isAncestorOf(widget) for s in some):
                return f"path.{n}", lambda n=n: self.go(n)
        return None

    def set_font(self, font: QtGui.QFont) -> None:
        self.crumbs.set_font(font)
