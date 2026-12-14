"""Guide scripts over this window's own source (D49, proposed; app glue): which there are, the one
that is open, starting, leaving and taking it up again, and its recordings made ahead. The rules are
``graphkit_core.sequence.run``'s and the guide's.

Only the person comes here, through the Journey menu and the presenter's window: no tool does.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.sequence.advance import ADVANCES, STEP_BY_STEP
from graphkit_core.sequence.run import ScriptRun
from graphkit_core.sequence.script import Script, ScriptError, load_script, script_files
from graphkit_core.talk import Ahead
from qt_graphkit._qt import QtWidgets

from qt_graphkit_app import state as app_state

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "scripts"
TOLD = 12000  # ms a message stays


class GuideScripts:
    def __init__(self, window) -> None:
        self.window = window
        self.run: ScriptRun | None = None
        self.ahead: Ahead | None = None

    # ---- which there are -----------------------------------------------------------------------
    def folder(self) -> Path | None:
        """``scripts`` in the source's entry."""
        entry = self.window._source_entry()
        return entry.scripts if entry else None

    def files(self) -> list[Path]:
        return script_files(self.folder())

    def read(self, path: Path) -> Script | None:
        try:
            return load_script(Path(path))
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
        self.run = ScriptRun(script, self.window.guide_display.guide)
        self.run.set_advance(advance)
        self.run.watch(self._changed)
        self.window.presenters.follow()
        return True

    def start(self, path: Path) -> None:
        """The person picked it in the menu: the first question is whether to start."""
        if self.open(path):
            self.run.next()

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

    def close(self) -> None:
        run, self.run = self.run, None
        if run is not None:
            run.close()
            self.window.presenters.follow()

    def _changed(self, what: str) -> None:
        """What the person has to know, also without a presenter's window."""
        run = self.run
        if run is None:
            return
        if what == "advance":  # also when it was changed in a pause
            app_state.remember(advance=run.advance)
        if what == "end" and run.resumable:
            at = run.script.step(run.cursor.at).title if run.cursor.at else "the start"
            self.window.statusBar().showMessage(
                f"The script was left at {at}. Journey > Go on with the script takes it up again",
                TOLD,
            )
        elif run.problem and not run.running:
            self.window.statusBar().showMessage(f"Script: {run.problem}", TOLD)

    def tell(self, what: str) -> None:
        self.window.presenters.tell(what)
        if what:
            self.window.statusBar().showMessage(what, TOLD)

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

    # ---- the menus -----------------------------------------------------------------------------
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
        ahead = self.lines_of(run.script)
        words = f"Prepare the voice: {len(ahead.lines)} lines"
        if paid := ahead.paid():
            words += f", {paid:,} characters for a voice that costs money"
        act(words, lambda: self.prepare(run.script))
        act(f"Close the script: {title}", self.close)


__all__ = ["EXAMPLES", "GuideScripts"]
