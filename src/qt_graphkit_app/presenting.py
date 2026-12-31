"""The presenter's window beside this one (units 2, 4 and 8 of the live reviews; D49; app glue):
what it shows now, where it opens. The window is qt-graphkit's ``PresenterWindow``; a review as a
sequence is ``graphkit_core.review.track``, a guide that follows a script is
``graphkit_core.sequence.run`` (``scripts.py`` has the open one).

Nothing is made or listened to until the window is opened, and it stops when the window is
closed. A script goes on without it.

``path_panel`` makes the scriptpath in the main window and gives the speaking box its options
(qt-graphkit D105): both from their spec files (``mwidgets/scriptpath.yaml``, ``options.yaml``),
with the picks and the scriptpath's place kept in the state file under the names they had.
"""

from __future__ import annotations

from graphkit_core.components import words as W
from graphkit_core.options import Choices
from graphkit_core.review.track import ReviewTrack
from graphkit_core.sequence import Track, screen_for
from graphkit_core.sequence.run import ScriptRun
from graphkit_core.speaking_box import settings as S
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets
from qt_graphkit.widgets import PathPanel, PresenterWindow
from qt_graphkit.widgets.channel import channel

from qt_graphkit_app import state as app_state
from qt_graphkit_app.bars import spec_of

SCRIPTPATH = "scriptpath"  # its spec file, its target and the key its place is kept under
OPTIONS = "options"  # the spec file of the options, of the box and of the scriptpath
# what the scriptpath tells of that changes what is kept of it: its place, its zoom, how much
# shows through, and its pin
KEPT = (W.MOVED, W.RESIZED, W.CHANGED)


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
        display = w.guide_display
        win.words_in_main = not display.speaking_box.shrunk  # there the words glide too
        self.wear()
        display.shrinks.append(self._shrunk)
        if self._font is not None:
            win.set_font(self._font)
        self.presses = Presses(w, win.note_press)
        w.guide_display.lead_from(win)
        win.asks, win.answer_for = w.scripts.asks, w.scripts.answer_for
        win.answered.connect(w.scripts.answer)
        win.closed.connect(self._closed)
        win.zoned.connect(display.leader.show_zones)
        display.leader.zone_watchers.append(win.zones.setChecked)  # the box's menu has one too
        win.menu.aboutToShow.connect(self._fill_menu)
        w.review.changed.connect(self.follow)
        w.review.given.connect(lambda _record: self.follow())
        w.panel_switches["review"].shown_changed.connect(lambda _on: self.follow())
        talk.watch(self.follow)

    def wear(self) -> None:
        """The card of this window has the look the person set (``settings.LOOK``): one value
        for the card in both windows and for the speaking box."""
        choices = self.window.guide_display.options
        if self.shown is None or choices is None or S.LOOK.name not in choices.spreads:
            return
        if (look := choices.now(S.LOOK.name)) != self.shown.path.look:
            self.shown.path.set_look(look)

    def _shrunk(self, on: bool) -> None:
        """The person shrank the box in the main window: the words are large here now."""
        self.shown.words_in_main = not on
        self.follow()

    def _place(self, win: PresenterWindow) -> None:
        """On another screen than the main window's, when there is one, as an ordinary window the
        person can move, snap and resize (F11 fills the screen, Escape ends that; it opens filling
        the screen only if it did when it was last closed). A Wayland desktop places windows itself:
        there the screen is only asked for, and a desktop script may place it (2026-12-19: filling
        the screen by itself left it stuck there)."""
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
        if wayland and name != main:
            win.winId()  # its window exists now, so that it can be given a screen
            win.windowHandle().setScreen(screen)
        if kept["full"]:
            win.showFullScreen()
        else:
            win.showNormal()

    def _closed(self) -> None:
        win = self.shown
        QtWidgets.QApplication.instance().removeEventFilter(self.presses)
        app_state.remember_presenter_window(
            geometry=bytes(win.saveGeometry().toBase64()).decode("ascii"),
            screen=win.screen().name(),
            full=win.isFullScreen(),
        )

    def keep(self) -> None:
        """An answer that was typed and not kept yet."""
        if self.shown is not None:
            self.shown.keep()

    def close(self) -> None:
        """The main window closes."""
        if self.shown is not None:
            self.shown.close()

    # ---- scripts ---------------------------------------------------------------------------------
    @property
    def run(self) -> ScriptRun | None:
        return self.window.scripts.run

    def _fill_menu(self) -> None:
        self.shown.menu.clear()
        self.window.scripts.fill(self.shown.menu, self.window.scripts.open, self.shown)

    def tell(self, what: str) -> None:
        if self.shown is not None:
            self.shown.tell(what)


def path_panel(window) -> PathPanel:
    """The scriptpath in the main window (qt-graphkit D105), and what the speaking box offers to
    choose. It shows while the open script runs, once the person or the script turned it on."""
    display = window.guide_display
    # what is still asked at a step, and a person's settings of the box and of the scriptpath;
    # kept under the names they had as picks, so what was picked before is still there
    choices = Choices(S.ALL, app_state.picked())
    choices.watch(lambda _name: app_state.remember(picked=choices.kept()))
    choices.watch(lambda name: window.presenters.wear() if name == S.LOOK.name else None)
    display.offer(choices)
    spec = spec_of(SCRIPTPATH)  # mwidgets/scriptpath.yaml: what it declares about itself
    options = spec_of(OPTIONS).description  # mwidgets/options.yaml: the same for both owners
    display.box_options.describes = options
    panel = PathPanel(display, spec.description, spec.register, options=options)
    panel.find = lambda: window.scripts.run
    panel.restore(app_state.load().get(SCRIPTPATH))

    def told(event, widget) -> None:
        """What the scriptpath tells on the channel: what the person set by hand is kept, under
        the same key as before; "stopped": they are done with the script, which is left."""
        if widget is not panel:
            return
        if event.what == W.STOPPED and window.scripts.run is not None:
            window.scripts.run.leave()
        elif event.what in KEPT and event.by in (W.HAND, W.SCRIPT):
            app_state.remember(scriptpath=panel.floats.to_json())

    channel().told.connect(told)
    display.add(SCRIPTPATH, "The scriptpath in this window", panel)
    return panel


def show_path(window, by: str = "") -> bool:
    """The scriptpath's switch: show it in this window, or take it away again. An ask through
    its door, by whoever presses: a script's counts as the person's."""
    panel, display = window.path_panel, window.guide_display
    to = W.HIDDEN if panel.on else W.STRIP
    return panel.op({"op": W.SHOW, "to": to, "by": by or display.presser})


def offer_path(window) -> None:
    """What a script presses to show it, at the bar above which it opens."""
    panel = window.path_panel
    window.guide_display.add(
        "scriptpath.show",
        "Show or hide the scriptpath in this window",
        window.bottom_bar,
        safe=True,
        press=lambda: show_path(window),
        kind="switch",
        checked=lambda: panel.on,
    )


__all__ = ["PresentersWindow", "offer_path", "path_panel", "show_path"]
