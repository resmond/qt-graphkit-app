"""Perspectives in the View card (qt-graphkit D77): which one is in use, keeping the view as one,
going back a step, and the viewpoints and turns of an arranged view.

App glue only: the format and its files are graphkit-core's (``perspective``), and what a kept
view holds (its look and its nodes) is worked out by the session's ``save(nodes=True)``
(qt-graphkit). Here: a drop-down with Plain look, the saved perspectives (read when it opens) and
Open file...; a dialog that asks for the name and the tags together, its button saying Replace
when the name is taken; and the commands, whose keys work with no menu to hold them.
"""

from __future__ import annotations

from graphkit_core.messages import PROBLEM, REPORT
from graphkit_core.perspective import VIEWPOINTS, PerspectiveError
from qt_graphkit._qt import Qt, QtCore, QtWidgets, Signal

PLAIN, SAVED, NOW, OPEN = "plain", "saved", "now", "open"
TURNS = (
    ("turn-left", "Turn left", "Ctrl+Shift+Left", -30.0, 0.0),
    ("turn-right", "Turn right", "Ctrl+Shift+Right", 30.0, 0.0),
    ("tilt-up", "Tilt up", "Ctrl+Shift+Up", 0.0, 15.0),
    ("tilt-down", "Tilt down", "Ctrl+Shift+Down", 0.0, -15.0),
)


class Choice(QtWidgets.QComboBox):
    """A drop-down that is filled again as it opens."""

    about_to_open = Signal()

    def showPopup(self) -> None:  # noqa: N802 - Qt override
        self.about_to_open.emit()
        super().showPopup()


class SaveDialog(QtWidgets.QDialog):
    """The name and the tags of the view being kept, and what is kept."""

    def __init__(self, parent: QtWidgets.QWidget, name: str, tags: str, kept: str, taken) -> None:
        super().__init__(parent)
        self.setWindowTitle("Save perspective")
        self.taken = taken  # name -> whether a perspective is saved under it; raises for none
        form = QtWidgets.QFormLayout(self)
        self.name, self.tags = QtWidgets.QLineEdit(name), QtWidgets.QLineEdit(tags)
        self.name.setPlaceholderText("What this view shows")
        self.tags.setPlaceholderText("Optional, with commas")
        form.addRow("Name:", self.name)
        form.addRow("Tags:", self.tags)
        self.kept = QtWidgets.QLabel(kept)
        self.kept.setWordWrap(True)
        form.addRow(self.kept)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Cancel)
        buttons.buttons()[0].setText("Don't")
        self.save = buttons.addButton("Save it", QtWidgets.QDialogButtonBox.ButtonRole.AcceptRole)
        self.save.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.name.textChanged.connect(self._named)
        self._named()

    def _named(self) -> None:
        try:
            taken, ok = self.taken(self.name.text().strip()), True
        except PerspectiveError:  # no letters or digits yet
            taken, ok = False, False
        self.save.setEnabled(ok)
        self.save.setText("Replace it" if taken else "Save it")

    def answers(self) -> tuple[str, list[str]]:
        tags = [t.strip() for t in self.tags.text().split(",")]
        return self.name.text().strip(), [t for t in tags if t]


class Perspectives(QtCore.QObject):
    """The View card's Perspective band, for one window."""

    def __init__(self, window: QtWidgets.QMainWindow) -> None:
        super().__init__(window)
        self.window, self.gk = window, window.gk
        self.dialog: SaveDialog | None = None
        self.choice = Choice()
        self.choice.setObjectName("perspective-choice")
        self.choice.setToolTip("How the graph is shown: a saved perspective, or the plain look")
        self.choice.about_to_open.connect(self.refresh)
        self.choice.activated.connect(self._chosen)
        self.viewpoint = QtWidgets.QComboBox()
        self.viewpoint.setObjectName("viewpoint-choice")
        self.viewpoint.setPlaceholderText("(turned)")
        self.viewpoint.activated.connect(self._seen_from)
        self._drawn: tuple | None = None
        self.gk.trail.subscribe(self._heard)
        self.refresh()

    # ---- what is in use -------------------------------------------------------------------
    def _now(self) -> tuple:
        p, camera = self.gk.perspective, self.gk.camera
        seen = (camera.viewpoint, camera.yaw, camera.pitch) if camera is not None else None
        return (p.name if p is not None else None, seen)

    def _heard(self, _step) -> None:
        self._stepped()
        QtCore.QTimer.singleShot(0, self, self._stepped)  # going back tells before it is drawn

    def _stepped(self) -> None:
        if self._drawn != self._now():  # most steps change neither: no files are read for them
            self.refresh()

    def refresh(self) -> None:
        """Plain look, the saved perspectives and Open file..., the one in use current."""
        self._drawn = name, _ = self._now()
        store, box = self.gk.perspectives, self.choice
        hint = Qt.ItemDataRole.ToolTipRole
        with QtCore.QSignalBlocker(box):
            box.clear()
            box.addItem("Plain look", (PLAIN, None))
            for e in store.entries() if store is not None else []:
                if "error" in e:
                    box.addItem(f"{e['file']} (cannot be read)", (NOW, None))
                    box.model().item(box.count() - 1).setEnabled(False)
                    box.setItemData(box.count() - 1, e["error"], hint)
                    continue
                box.addItem(e["name"], (SAVED, e["file"]))
                tip = e.get("description") or ", ".join(e.get("tags", []))
                box.setItemData(box.count() - 1, tip, hint)
                if e["name"] == name:
                    box.setCurrentIndex(box.count() - 1)
            if name is not None and box.currentIndex() == 0:  # from a file, a start or a model
                box.addItem(f"{name} (not saved)", (NOW, None))
                box.setCurrentIndex(box.count() - 1)
            box.insertSeparator(box.count())
            box.addItem("Open file...", (OPEN, None))
        self._refresh_viewpoint()

    def _refresh_viewpoint(self) -> None:
        camera, box = self.gk.camera, self.viewpoint
        with QtCore.QSignalBlocker(box):
            box.clear()
            box.addItems(list(VIEWPOINTS) if camera is not None else ["(nothing to turn)"])
            at = camera.viewpoint if camera is not None else None
            names = list(VIEWPOINTS)
            box.setCurrentIndex(names.index(at) if at in names else 0 if camera is None else -1)

    def _chosen(self, index: int) -> None:
        what, file = self.choice.itemData(index) or (NOW, None)
        if what == OPEN:
            self.open_file()
        elif what != NOW:
            self.window.use_perspective(file if what == SAVED else None)
        self.refresh()  # as it is now, whether or not that worked

    def _seen_from(self, index: int) -> None:
        if self.gk.camera is not None:
            self.gk.viewpoint(self.viewpoint.itemText(index))

    def open_file(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self.window,
            "Open perspective",
            str(self.window.work_items_dir()),
            "Perspectives (*.toml)",
        )
        if path:
            self.window.use_perspective(path)

    # ---- keeping the view -----------------------------------------------------------------
    def kept(self) -> str:
        """What saving keeps now, in words; raises RuntimeError when there is nothing."""
        p = self.gk.keeping()
        sel = p.selection
        if sel is not None and sel.nodes:
            what = f"Keeps the look and the {len(sel.nodes)} nodes shown."
        elif sel is not None:
            what = "Keeps the look and what the perspective itself selects."
        else:
            what = "Keeps the look only."
        lost = self.gk.findable()[1] if sel is None or sel.nodes else 0
        if lost:
            what += f" {lost} nodes were computed by a query, and are not kept."
        return f"{what} Not kept: places moved by hand, and opened texts."

    def ask_save(self) -> SaveDialog | None:
        """Ask for a name and tags; the dialog, or None when there is nothing to keep."""
        store, p = self.gk.perspectives, self.gk.perspective
        try:
            kept = self.kept()
        except RuntimeError as exc:
            self._say(str(exc), PROBLEM)
            return None
        self.dialog = d = SaveDialog(
            self.window,
            p.name if p is not None else "",
            ", ".join(p.tags) if p is not None else "",
            kept,
            lambda name: store.path(name).exists(),
        )
        d.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        d.accepted.connect(lambda: self.save(*d.answers()))
        d.open()
        return d

    def save(self, name: str, tags: list[str]) -> None:
        """Keep the view under ``name``; the dialog said so if that replaces one."""
        source = self.window.source_name or ""
        try:
            path = self.gk.save(name, tags=tags, overwrite=True, nodes=True, source=source)
        except (PerspectiveError, RuntimeError, OSError) as exc:
            self._say(str(exc), PROBLEM)
            return
        self.refresh()
        self._say(f"Saved {path.name}")

    # ---- going back, turning --------------------------------------------------------------
    def back(self) -> None:
        """The view as it was a step ago."""
        if len(self.gk.trail):
            self.gk.back()
            self._stepped()
        else:
            self._say("Nothing to go back to")

    def turn(self, yaw: float, pitch: float) -> None:
        if not self.gk.pivot(yaw, pitch):
            self._say("The perspective arranges nothing to turn")

    def _say(self, text: str, kind: str = REPORT) -> None:
        self.window.say(kind, f"Perspective: {text}", "perspective")
