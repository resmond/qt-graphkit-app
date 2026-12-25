"""The sections under the Explorer's repositories (qt-graphkit D81, D82): Perspectives, Work items,
Journey and Frontiers.

App glue only: the rows are the core's (``graphkit_core.projection.sections``, over the projections
VS Code draws too), the drawing is qt-graphkit's (``ExplorerPanel.foot``). Here: when they are read
again, which are open at the next start, and what a click leads to in this window. The first
two follow the open source; Journey and Frontiers are the app's own.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.messages import PROBLEM
from graphkit_core.projection.app_sections import Choice, JourneyNow
from graphkit_core.projection.perspectives import PerspectivesPanel
from graphkit_core.projection.sections import JOURNEY, SECTIONS, WORK_ITEMS, Sections
from graphkit_core.projection.session import SessionState
from graphkit_core.projection.work_items import WorkItemsPanel
from graphkit_core.work_items.materials import MaterialError, Materials
from graphkit_core.work_items.store import WorkItemError
from qt_graphkit._qt import QtCore, QtWidgets

from qt_graphkit_app import state as app_state
from qt_graphkit_app.frontiers import choose_frontier, frontiers, open_frontier
from qt_graphkit_app.journeys import journey_files

READ_MS = 5000  # an agent or another window may have written: read again while it is seen
KEPT = "explorer_sections"


def owner_of(root: Path) -> str:
    """Whose work items a directory holds: the repository's name."""
    root = Path(root).absolute()
    return root.parent.name if root.name.startswith(".") else root.name


class ExplorerFoot(QtCore.QObject):
    def __init__(self, window: QtWidgets.QMainWindow, explorer) -> None:
        super().__init__(window)
        self.window, self.explorer, self.panel = window, explorer, explorer.panel
        self.items = WorkItemsPanel(
            lambda: window.work_items.store,
            lambda: Materials(window.work_items.store.root),
            SessionState(window.work_items.store.root),
        )
        kept = app_state.load().get(KEPT)
        self.sections = Sections(
            PerspectivesPanel(
                lambda: window.gk.perspectives, lambda: None, lambda: False, lambda *a, **k: None
            ),
            self.items,
            lambda: p.name if (p := window.gk.perspective) is not None else None,
            lambda: owner_of(window.work_items.store.root),
            [s for s in kept if s in SECTIONS] if isinstance(kept, list) else (),
            self._journey_now,
            lambda: frontiers(window),
        )
        explorer.sections = self
        window.perspectives.changed.connect(self.draw)
        window.work_items.changed.connect(self.draw)
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(READ_MS)
        self.timer.timeout.connect(lambda: self.draw() if explorer.watching else None)
        self.timer.start()
        self.draw()

    def draw(self) -> None:
        """All as they are now; when the Explorer is not seen, once it is."""
        if self.panel.isVisible():
            self.items.session = SessionState(self.window.work_items.store.root)
            self.panel.foot.show_sections(self.sections.views())

    def unfold(self, name: str) -> None:
        self.sections.unfolded.add(name)
        self.draw()

    def _journey_now(self) -> JourneyNow:
        host = self.window.journeys
        journey = host.journey
        path = str(journey.path) if journey is not None else ""
        files = [str(p.resolve()) for p in journey_files()]
        if path and path not in files:
            files.append(path)  # one kept elsewhere
        return JourneyNow(
            tuple(Choice(f, Path(f).stem, f == path) for f in files),
            tuple(
                Choice(g.name, g.label, g.name == host.current, g.question)
                for g in (journey.guesses if journey is not None else ())
            ),
            *self.window.scripts.now(JOURNEY in self.sections.unfolded),
        )

    def approach(self, path: Path, from_afar: bool) -> tuple[str, ...]:
        """Brings a guide script's line into view, and gives the way to it as the guide's targets:
        Journey, Guide scripts and the line; only the line when the person is there already."""
        desk = self.window.desk_view
        if not desk.desk.surface("explorer").shown:
            desk.op({"op": "show", "surface": "explorer"}, animate=False)
        self.sections.unfolded.add(JOURNEY)
        self.draw()
        for w in (self.panel.foot.top, self.panel.foot):  # the rows have their places only now
            w.layout().activate()
        line = f"{JOURNEY}|script:{path}"
        way = (f"{JOURNEY}|head", f"{JOURNEY}|scripts", line) if from_afar else (line,)
        if (row := self.panel.row(line)) is not None:
            self.panel.bring(row)
        return tuple(f"explorer:{key}" for key in way)

    def show_guesses(self) -> None:
        """A journey was opened: its guesses are what one goes on with."""
        path = self.window.journeys.journey.path
        self.sections.unfolded |= {JOURNEY, f"journey:{path}"}
        self.draw()

    # ---- what the person does
    def act(self, what: str, args: tuple) -> bool:
        """Whether it was for these sections."""
        if self.sections.do(what, args):
            if args[0] in SECTIONS:
                app_state.remember(**{KEPT: self.sections.open_sections()})
            self.draw()
            return True
        do = getattr(self, "_" + what.replace("-", "_"), None) if what in ACTS else None
        if do is None:
            return False
        try:
            do(*args)
        except (WorkItemError, MaterialError, OSError) as exc:
            self.window.say(PROBLEM, f"Work items: {exc}", "work-items")
        self.draw()
        return True

    def _show_perspective(self, file: str) -> None:
        self.window.use_perspective(file or None)

    def _save_view(self) -> None:
        self.window.perspectives.ask_save()

    def _open_perspective_file(self) -> None:
        self.window.perspectives.open_file()

    def _edit_file(self, path: str) -> None:
        self.explorer._open_file(path)

    def _new_item(self) -> None:
        self.sections.unfolded.add(WORK_ITEMS)
        self.window.work_items.ask_new_item()

    def _open_item(self, item: str) -> None:
        self.window.open_work_item(item)

    def _open_version(self, item: str, ref: str) -> None:
        store = self.window.work_items.store
        v = store.version(item, ref) if ref else store.item(item).charter
        self.window.open_work_item(item, version=v.name)

    def _open_material(self, item: str, material: str) -> None:
        self.window.open_work_item(item, material=material)

    def _open_job(self, item: str) -> None:
        found = self.window.work_items.store.item(item)
        self.window.open_job_builder(found.iteration or found.charter)

    # ---- Journey
    def _open_journey(self, path: str) -> None:
        self.window.open_journey(path)

    def _open_journey_file(self) -> None:
        self.window.open_journey_file()

    def _close_journey(self) -> None:
        self.window.close_journey()

    def _show_guess(self, name: str) -> None:
        self.window.journeys.show_guess(name)

    def _start_script(self, path: str) -> None:
        self.window.scripts.start(Path(path))

    def _open_script_file(self) -> None:
        if (path := self.window.scripts.ask_file(self.window)) is not None:
            self.window.scripts.start(path)

    def _leave_script(self) -> None:
        self.window.scripts.run.leave()

    def _resume_script(self) -> None:
        self.window.scripts.run.resume()

    def _prepare_voice(self) -> None:
        self.window.scripts.prepare(self.window.scripts.run.script)

    def _close_script(self) -> None:
        self.window.scripts.close()

    def _script_advance(self, name: str) -> None:
        self.window.scripts.set_advance(name)

    # ---- Frontiers
    def _open_frontier(self, key: str) -> None:
        open_frontier(self.window, key)

    def _choose_frontier(self, key: str, choice: str) -> None:
        choose_frontier(self.window, key, choice)


ACTS = (
    "show-perspective", "save-view", "open-perspective-file", "edit-file",
    "new-item", "open-item", "open-version", "open-material", "open-job",
    "open-journey", "open-journey-file", "close-journey", "show-guess",
    "start-script", "open-script-file", "leave-script", "resume-script", "prepare-voice",
    "close-script", "script-advance",
    "open-frontier", "choose-frontier",
)  # fmt: skip
