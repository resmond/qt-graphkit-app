"""Guide scripts over this window's own source (unit 1 of the live reviews; D49; app glue): which
there are, the one that is open, starting, leaving and taking it up again, and its recordings made
ahead. The rules are ``graphkit_core.sequence.run``'s and the guide's.

**Perspectives** in the folder ``perspectives`` beside a script are targets while it is open:
``perspective:<file name without .toml>``. Pressing one changes what the graph shows, and nothing
else.

**Answers** (2026-12-19): with ``answers_to`` set (a folder), the answer to a step's question,
typed in the presenter's window, is kept in ``<answers_to>/<script file name>.jsonl``
(``graphkit_core.sequence.answers``). Where no presenter's window has the question the speaking
box takes it: a note typed there, or an answer that the step offers and the person clicks
(2026-12-31; ``graphkit_core.speaking_box.offers``), kept with the comment typed to it. Where a
question asks to select nodes (``speaking_box.selecting``), the answer is kept with which letter
stood for which node, also when nothing is typed to it.

Only the person comes here, through the Explorer's Journey section and the presenter's window:
no tool does.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.messages import PROBLEM, REPORT
from graphkit_core.perspective import PerspectiveError
from graphkit_core.perspective import load as load_perspective
from graphkit_core.projection.app_sections import Choice, ScriptNow
from graphkit_core.sequence.advance import ADVANCES, STEP_BY_STEP
from graphkit_core.sequence.answers import AnswerLog
from graphkit_core.sequence.run import ScriptRun
from graphkit_core.sequence.script import Script, ScriptError, load_script, script_files
from graphkit_core.sequence.telling import Telling
from graphkit_core.talk import Ahead
from qt_graphkit._qt import QtWidgets

from qt_graphkit_app import state as app_state

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "scripts"
DRAWN = 0.3  # s: the Explorer opens and lays out its rows
TOLD = 12000  # ms a message stays


class GuideScripts:
    def __init__(self, window) -> None:
        self.window = window
        self.run: ScriptRun | None = None
        self.path: Path | None = None  # the open one's file
        self.ahead: Ahead | None = None
        self._perspectives: list[str] = []  # the targets that came with the script
        self.answers_to: Path | None = None  # where answers are kept (None: no answer box)
        self.answers: AnswerLog | None = None
        # what the context above says of this trip through a script (None: a first pass)
        self.telling: Telling | None = None
        self._noting = ""  # the step whose answer the speaking box's answer box holds now

    # ---- which there are -----------------------------------------------------------------------
    def folder(self) -> Path | None:
        """``scripts`` in the source's entry."""
        entry = self.window._source_entry()
        return entry.scripts if entry else None

    def files(self) -> list[Path]:
        return script_files(self.folder())

    def read(self, path: Path) -> Script | None:
        try:
            return load_script(Path(path), self.telling)
        except ScriptError as exc:
            self.tell(str(exc))
            return None

    def ask_file(self, parent: QtWidgets.QWidget) -> Path | None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            parent, "Open a guide script", str(self.folder() or EXAMPLES), "Guide scripts (*.toml)"
        )
        return Path(path) if path else None

    # ---- the open one --------------------------------------------------------------------------
    def open(self, path: Path) -> bool:
        """Ready to begin."""
        if (script := self.read(path)) is None:
            return False
        self.tell("")
        self.close()
        advance = self.advance
        self.path = Path(path)
        self.run = ScriptRun(script, self.window.guide_display.guide)
        log = None
        if self.answers_to is not None:
            name = Path(path).name
            log = AnswerLog(self.answers_to / f"{Path(path).stem}.jsonl", script, name)
        self.keep_answers(log)
        self.run.set_advance(advance)
        self.run.watch(self._changed)
        self.add_perspectives(Path(path).parent)
        self.window.presenters.follow()
        self.window.path_panel.follow()
        return True

    def add_perspectives(self, beside: Path) -> None:
        """Those that come with a script in the folder ``beside``."""
        folder = beside / "perspectives"
        window = self.window
        graph = window.graph_widget.sync.node_graph.viewer()
        for file in sorted(folder.glob("*.toml")) if folder.is_dir() else []:
            try:
                title = load_perspective(file).name
            except (PerspectiveError, OSError) as exc:
                self.tell(f"{file.name}: {exc}")
                continue
            name = f"perspective:{file.stem}"

            def shown(title: str = title) -> bool:
                now = window.gk.perspective
                return now is not None and now.name == title

            window.guide_display.add(
                name,
                f"The perspective {title}",
                graph,
                safe=True,
                press=lambda f=file: window.use_perspective(f),
                kind="perspective",
                checked=shown,
            )
            self._perspectives.append(name)

    def start(self, path: Path, from_afar: bool = False) -> None:
        """The person picked it: the first question is whether to start, beside its own line in the
        Explorer. ``from_afar``: they are led there first (the approach, D87)."""
        if self.open(path):
            foot, run = self.window.explorer_foot, self.run
            run.approach = lambda: foot.approach(self.path, from_afar)
            if not from_afar:
                run.next()
                return
            foot.approach(self.path, from_afar)  # its rows are drawn before one is led along them
            again = lambda: run.next() if run is self.run and not run.running else None  # noqa: E731
            self.window.guide_display.after(DRAWN, again)

    def lead_to(self, name: str) -> None:
        """The approach to a script of the open source by its file's name, or to a file."""
        found = next((p for p in self.files() if name in (p.name, p.stem)), Path(name).expanduser())
        self.start(found, from_afar=True)

    @property
    def advance(self) -> str:
        """How a script goes from step to step: the person's choice, kept between runs (D59)."""
        if self.run is not None:
            return self.run.advance
        kept = app_state.advance()
        return kept if kept in ADVANCES else STEP_BY_STEP

    def set_advance(self, name: str) -> None:
        app_state.remember(advance=name)
        if self.run is not None:
            self.run.set_advance(name)
        self.window.explorer_foot.draw()

    def close(self) -> None:
        self.window.presenters.keep()  # while the script is there to take it
        self.note_follows(over=True)
        self.window.guide_display.speaking_box.takes_notes = False
        run, self.run = self.run, None
        for name in self._perspectives:
            self.window.guide_display.remove(name)
        self._perspectives = []
        if run is not None:
            run.close()
            if self.window.clear_of_cards.on:  # it was the script's
                self.window.clear_of_cards.turn()
            self.window.presenters.follow()
            self.window.path_panel.over()  # the next one begins without it
            self.window.explorer_foot.draw()

    # ---- answers to a step's question ----------------------------------------------------------
    def keep_answers(self, log: AnswerLog | None) -> None:
        """Where the answers to the open script's questions are kept (None: nowhere). The
        speaking box then takes them where it has the question."""
        self.answers = log
        box = self.window.guide_display.speaking_box
        box.takes_notes, box.noted, box.chose = log is not None, self._noted, self._chose
        self.window.guide_display.on_selected = self._selected

    def asks(self) -> tuple[str, str] | None:
        """The present step's question, (its name, the question), when answers are kept."""
        run = self.run
        if run is None or self.answers is None or not run.cursor.at:
            return None
        try:
            step = run.script.step(run.cursor.at)
        except StopIteration:
            return None
        return (step.name, step.question) if step.question else None

    def answer_for(self, step: str) -> str:
        return self.answers.last(step) if self.answers is not None else ""

    def chosen_for(self, step: str) -> str:
        """The offered answer that the answer to ``step`` chose ("": it was typed, or none)."""
        return self.answers.last_chosen(step) if self.answers is not None else ""

    def answer(self, step: str, text: str) -> None:
        """Keep the person's answer to ``step``'s question; an empty one takes back the last."""
        if self.answers is None or self.run is None:
            return
        try:
            at = self.run.script.step(step)
            if text.strip():
                self.answers.add(at, text, selected=self._selected_for(step))
            else:
                self.answers.withdraw(at)
        except (ValueError, OSError, StopIteration) as exc:
            self.tell(f"The answer was not kept: {exc}")

    def _selected_for(self, step: str) -> dict[str, str]:
        """The nodes selected for ``step``'s question, by their letters: as they are now while
        it is asked, else as its last answer had them."""
        now = self.window.guide_display.selected()
        if now and self.run is not None and self.run.cursor.at == step:
            return now
        return self.answers.last_selected(step) if self.answers is not None else {}

    def _selected(self) -> None:
        """Another node is selected for the question, or one less. Once as many are selected as
        it asks for they are kept, with the answer there is, or else said in words."""
        display, run = self.window.guide_display, self.run
        _of, count = display.selectable()
        if self.answers is None or run is None or not count or len(display.selected()) != count:
            return
        step = run.cursor.at
        self.answer(step, self.answer_for(step) or display.selected_says())

    # ---- the same in the speaking box, where no presenter's window shows the question -----------
    def _noted(self, text: str) -> None:
        """The person kept an answer in the speaking box's answer box, or took it back."""
        if self._noting and text != self.answer_for(self._noting):
            self.answer(self._noting, text)

    def _chose(self, chosen: str, comment: str) -> None:
        """The person clicked an answer that the step offers, or kept a comment to it."""
        if not self._noting or self.answers is None or self.run is None:
            return
        try:
            self.answers.choose(self.run.script.step(self._noting), chosen, comment)
        except (ValueError, OSError, StopIteration) as exc:
            self.tell(f"The answer was not kept: {exc}")

    def note_follows(self, over: bool = False) -> None:
        """The answer box holds the answer to the question that is asked now, and the offered
        answer that it chose is marked. What was typed for the one before and not kept is kept
        first, unless the presenter's window has the question: then nothing is typed here."""
        box = self.window.guide_display.speaking_box
        asked = None if over else self.asks()
        key = asked[0] if asked else ""
        if key == self._noting:
            return
        if self._noting and not box.elsewhere():
            box.keep_typed()
        self._noting = key
        box.show_note(self.answer_for(key) if key else "", self.chosen_for(key) if key else "")

    def _changed(self, what: str) -> None:
        """What the person has to know, also without a presenter's window."""
        run = self.run
        if run is None:
            return
        self.note_follows()
        self.window.explorer_foot.draw()
        self.window.note_context.guide_step()
        if what == "advance":  # also when it was changed in a pause
            app_state.remember(advance=run.advance)
        if what == "end" and run.resumable:
            at = run.script.step(run.cursor.at).title if run.cursor.at else "the start"
            again = "Its line under Journey in the Explorer takes it up again"
            self.window.say(REPORT, f"The script was left at {at}. {again}", ms=TOLD)
        elif run.problem and not run.running:
            self.window.say(PROBLEM, f"Script: {run.problem}", "script")

    def tell(self, what: str) -> None:
        self.window.presenters.tell(what)
        if what:
            self.window.say(REPORT, what, ms=TOLD)

    # ---- the voice -----------------------------------------------------------------------------
    def lines_of(self, script: Script) -> Ahead:
        display = self.window.guide_display
        talk = display.guide.talk
        words = ScriptRun.words_of(script)
        lines = [x for said in words for x in talk.lines(*said)]
        return Ahead(talk.speaker, lines, display.after, self._told)

    def _told(self, ahead: Ahead) -> None:
        self.tell(ahead.says)
        if ahead.done:  # in the presenter's window it stands where the last press is told
            after = self.window.guide_display.after
            after(TOLD / 1000, lambda: self.window.presenters.tell(""))

    def prepare(self, script: Script) -> None:
        """Make the recordings of all its lines now. Only on request."""
        if self.ahead is not None:
            self.ahead.stop()
        self.ahead = self.lines_of(script)
        self.ahead.start()

    def voice_words(self) -> str:
        """What making the open script's recordings ahead would take."""
        ahead = self.lines_of(self.run.script)
        words = f"Prepare the voice: {len(ahead.lines)} lines"
        if paid := ahead.paid():
            words += f", {paid:,} characters for a voice that costs money"
        return words

    # ---- where they are offered ----------------------------------------------------------------
    def now(
        self, voice: bool = True
    ) -> tuple[tuple[Choice, ...], ScriptNow | None, tuple[Choice, ...]]:
        """For the Explorer: the scripts, the open one (``voice``: with what its
        recordings would take), and how a script goes on."""
        run, script = self.run, None
        if run is not None:
            at = run.script.step(run.here).title if not run.running and run.resumable else ""
            words = self.voice_words() if voice else ""
            script = ScriptNow(str(self.path), run.script.title, run.running, at, words)
        return (
            tuple(Choice(str(p), p.stem) for p in self.files()),
            script,
            tuple(
                Choice(a.name, a.title, a.name == self.advance, a.does) for a in ADVANCES.values()
            ),
        )

    def fill(self, menu: QtWidgets.QMenu, pick, parent: QtWidgets.QWidget) -> None:
        """The scripts, what can be done with the open one, and its voice. ``pick(path)``: the
        person chose one."""

        def act(words: str, call, on: bool = True) -> None:
            a = menu.addAction(words.replace("&", "&&"))
            a.setEnabled(on)
            a.triggered.connect(lambda _=False: call())

        def other() -> None:
            if (path := self.ask_file(parent)) is not None:
                pick(path)

        files = self.files()
        for path in files:
            act(path.stem, lambda p=path: pick(p))
        act("Open a script...", other)
        menu.addSeparator()
        for kind in ADVANCES.values():
            a = menu.addAction(kind.title)
            a.setToolTip(kind.does)
            a.setCheckable(True)
            a.setChecked(kind.name == self.advance)
            a.triggered.connect(lambda _=False, n=kind.name: self.set_advance(n))
        menu.addSeparator()
        run = self.run
        if run is None:
            return
        title = run.script.title
        if run.running:
            act(f"Leave the script: {title}", run.leave)
        elif run.resumable:
            act(f"Go on with the script, at: {run.script.step(run.here).title}", run.resume)
        act(self.voice_words(), lambda: self.prepare(run.script))
        act(f"Close the script: {title}", self.close)


__all__ = ["EXAMPLES", "GuideScripts"]
