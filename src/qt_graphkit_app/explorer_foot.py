"""Perspectives and Work items under the Explorer's repositories (qt-graphkit D81).

App glue only: the rows are the core's (``graphkit_core.projection.sections``, over the projections
VS Code draws too), the drawing is qt-graphkit's (``ExplorerPanel.foot``). Here: when they are read
again, which are open at the next start, and what a click leads to in this window. Both follow
the open source, as saved perspectives and work items do.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.messages import PROBLEM
from graphkit_core.projection.perspectives import PerspectivesPanel
from graphkit_core.projection.sections import SECTIONS, WORK_ITEMS, Sections
from graphkit_core.projection.session import SessionState
from graphkit_core.projection.work_items import WorkItemsPanel
from graphkit_core.work_items.materials import MaterialError, Materials
from graphkit_core.work_items.store import WorkItemError
from qt_graphkit._qt import QtCore, QtWidgets

from qt_graphkit_app import state as app_state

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
        """Both as they are now; when the Explorer is not seen, once it is."""
        if self.panel.isVisible():
            self.items.session = SessionState(self.window.work_items.store.root)
            self.panel.foot.show_sections(self.sections.views())

    def unfold(self, name: str) -> None:
        self.sections.unfolded.add(name)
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


ACTS = (
    "show-perspective", "save-view", "open-perspective-file", "edit-file",
    "new-item", "open-item", "open-version", "open-material", "open-job",
)  # fmt: skip
