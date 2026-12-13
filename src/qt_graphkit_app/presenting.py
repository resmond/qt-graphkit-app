"""The presenter's window beside this one (D49, proposed; app glue): what it shows now, where it
opens, and the guide scripts it can present. The window is qt-graphkit's ``PresenterWindow``; a
review as a sequence is ``graphkit_core.review.track``, a guide that follows a script is
``graphkit_core.sequence.run``.

Nothing is made or listened to until the window is opened, and it stops when the window is closed.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.review.track import ReviewTrack
from graphkit_core.sequence import Track, screen_for
from graphkit_core.sequence.run import ScriptRun
from graphkit_core.sequence.script import ScriptError, load_script
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets
from qt_graphkit.widgets import PresenterWindow

from qt_graphkit_app import state as app_state

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "scripts"


def script_files(folder: Path = EXAMPLES) -> list[Path]:
    return sorted(folder.glob("*.toml")) if folder.is_dir() else []


class Presses(QtCore.QObject):
    """What the person presses in ``window``, by its words. Only real mouse and key events count, so
    an agent's press is not one."""

    def __init__(self, window: QtWidgets.QWidget, say) -> None:
        super().__init__(window)
        self.window, self.say = window, say

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        types = QtCore.QEvent.Type
        if event.type() == types.MouseButtonRelease and event.spontaneous():
            if event.button() == Qt.MouseButton.LeftButton and isinstance(obj, QtWidgets.QWidget):
                self._released(obj, event.position().toPoint())
        elif event.type() == types.KeyRelease and event.spontaneous():
            if event.key() == Qt.Key.Key_Space and isinstance(obj, QtWidgets.QAbstractButton):
                self._released(obj, obj.rect().center())
        return False

    def _released(self, w: QtWidgets.QWidget, pos: QtCore.QPoint) -> None:
        if w.window() is not self.window or not w.rect().contains(pos):
            return
        if isinstance(w, QtWidgets.QAbstractButton):
            if w.isEnabled():
                self.say(w.text().replace("&", "") or w.toolTip())
        elif isinstance(above := w.parentWidget(), QtWidgets.QListWidget):
            if (item := above.itemAt(pos)) is not None:
                self.say(item.text())


class PresentersWindow:
    def __init__(self, window) -> None:
        self.window = window
        self.shown: PresenterWindow | None = None
        self.run: ScriptRun | None = None
        self._review: ReviewTrack | None = None
        self._font: QtGui.QFont | None = None

    # ---- what it shows -------------------------------------------------------------------------
    def find(self) -> Track | None:
        """The script that is open; else the review that is in view."""
        if self.run is not None:
            return self.run
        session = self.window.review.session
        if session is None or not self.window.panel_switches["review"].shown():
            return None
        if self._review is None or self._review.session is not session:
            guide = self.window.guide_display.guide
            self._review = ReviewTrack(session, guide.person_acted)
        return self._review

    def follow(self) -> None:
        if self.shown is not None and self.shown.isVisible():
            self.shown.follow()

    def set_font(self, font: QtGui.QFont) -> None:
        self._font = font
        if self.shown is not None:
            self.shown.set_font(font)

    # ---- opening and closing -------------------------------------------------------------------
    def open(self) -> PresenterWindow:
        if self.shown is None:
            self._make()
        win = self.shown
        if not win.isVisible():
            QtWidgets.QApplication.instance().installEventFilter(self.presses)
            self._place(win)
        win.follow()
        win.raise_()
        win.activateWindow()
        return win

    def _make(self) -> None:
        w = self.window
        talk = w.guide_display.guide.talk
        win = self.shown = PresenterWindow(self.find, talk.aloud)
        if self._font is not None:
            win.set_font(self._font)
        self.presses = Presses(w, win.note_press)
        w.guide_display.lead_from(win)
        win.closed.connect(self._closed)
        win.menu.aboutToShow.connect(self._fill_menu)
        w.review.changed.connect(self.follow)
        w.review.given.connect(lambda _record: self.follow())
        w.panel_switches["review"].shown_changed.connect(lambda _on: self.follow())
        talk.watch(self.follow)

    def _place(self, win: PresenterWindow) -> None:
        """On another screen than the main window's, when there is one. A Wayland desktop places
        windows itself and only lets a program name the screen of one that fills it: there it fills
        the screen (F11 or Escape ends that)."""
        kept = app_state.presenter_window()
        screens = {s.name(): s for s in QtGui.QGuiApplication.screens()}
        main = self.window.screen().name()
        name = screen_for(main, list(screens), kept.get("screen", ""))
        if geometry := kept.get("geometry"):
            win.restoreGeometry(QtCore.QByteArray.fromBase64(geometry.encode("ascii")))
        screen = screens.get(name, self.window.screen())
        wayland = QtGui.QGuiApplication.platformName().startswith("wayland")
        if win.screen() is not screen or not geometry:
            room = screen.availableGeometry()
            size = win.size().boundedTo(room.size() * 0.9)
            win.setGeometry(
                QtWidgets.QStyle.alignedRect(
                    Qt.LayoutDirection.LeftToRight, Qt.AlignmentFlag.AlignCenter, size, room
                )
            )
        if kept["full"] or (wayland and name != main):
            win.winId()  # its window exists now, so that it can be given a screen
            win.windowHandle().setScreen(screen)
            win.showFullScreen()
        else:
            win.showNormal()

    def _closed(self) -> None:
        win = self.shown
        QtWidgets.QApplication.instance().removeEventFilter(self.presses)
        self.close_script()
        app_state.remember_presenter_window(
            geometry=bytes(win.saveGeometry().toBase64()).decode("ascii"),
            screen=win.screen().name(),
            full=win.isFullScreen(),
        )

    def close(self) -> None:
        """The main window closes."""
        if self.shown is not None:
            self.shown.close()
        self.close_script()

    # ---- scripts ---------------------------------------------------------------------------------
    def _fill_menu(self) -> None:
        menu = self.shown.menu
        menu.clear()
        for path in script_files():
            menu.addAction(path.stem).triggered.connect(lambda _=False, p=path: self.open_script(p))
        menu.addAction("Open a file...").triggered.connect(lambda _=False: self._ask_file())
        menu.addSeparator()
        close = menu.addAction("Close the script")
        close.setEnabled(self.run is not None)
        close.triggered.connect(lambda _=False: self.close_script())

    def _ask_file(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self.shown, "Open a guide script", str(EXAMPLES), "Guide scripts (*.toml)"
        )
        if path:
            self.open_script(Path(path))

    def open_script(self, path: Path) -> bool:
        """Ready to be presented: the person begins it here and accepts it in the main window."""
        try:
            script = load_script(Path(path))
        except ScriptError as exc:
            self.shown.tell(str(exc))
            return False
        self.shown.tell("")
        self.close_script()
        self.run = ScriptRun(script, self.window.guide_display.guide)
        self.follow()
        return True

    def close_script(self) -> None:
        run, self.run = self.run, None
        if run is not None:
            run.close()
            self.follow()


__all__ = ["EXAMPLES", "PresentersWindow", "script_files"]
