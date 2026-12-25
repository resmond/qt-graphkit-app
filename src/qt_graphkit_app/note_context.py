"""What a quick note takes with it from this window besides its words (qt-graphkit D85): what was
open and in use (``around``), and the last things done, which this listens for.

App glue only: the names are ``graphkit_core.notes.AROUND``, the note and its queue the core's.
"""

from __future__ import annotations

from pathlib import Path

from graphkit_core.approvals import WAITING
from graphkit_core.perspective.trail import AGENT, CHAT
from qt_graphkit._qt import QtCore, QtGui, QtWidgets
from qt_graphkit.widgets.explorer_row import LineRow

SAID = 60  # characters of a message to the chat
BY = {CHAT: "the chat: ", AGENT: "an agent: "}


def cut(text: str, most: int = SAID) -> str:
    text = " ".join(text.split())
    return text if len(text) <= most else text[: most - 1].rstrip() + "…"


class NoteContext(QtCore.QObject):
    def __init__(self, window: QtWidgets.QMainWindow) -> None:
        super().__init__(window)
        self.window = window
        self.did = window.quick_notes.did
        self._panel = ""  # the last panel that had the keyboard
        self._step = ""
        window.gk.trail.subscribe(self._stepped)
        window.approvals.subscribe(self._asked)
        window.chat.sent.connect(lambda text: self.did(f'asked the chat: "{cut(text)}"'))
        window.desk_view.shown_changed.connect(self._panel_shown)
        window.explorer.panel.acted.connect(self._in_explorer)
        QtWidgets.QApplication.instance().focusChanged.connect(self._focus)
        for action in window.findChildren(QtGui.QAction):
            if action.text() and not action.menu() and action is not window.note_action:
                action.triggered.connect(lambda _=False, a=action: self._command(a))

    # ---- what was open
    def around(self) -> dict[str, str]:
        w = self.window
        p = w.gk.perspective
        found = {
            "mood": w.quick_notes.folder.mood(),
            "guide": self.guide(),
            "work item": w.work_items.current_item_id() or "",
            "perspective": p.name if p is not None else "",
            "panel": self.panel(),
        }
        return {k: v for k, v in found.items() if v}

    def guide(self) -> str:
        """The guide script that is open, and the step it is on."""
        run = self.window.scripts.run
        if run is None:
            return ""
        at = next((s.title for s in run.script.steps if s.name == run.cursor.at), "not begun")
        return f"{run.script.title} › {at}"

    def panel(self) -> str:
        """The panel in use: the one under the pointer, else the last that had the keyboard."""
        dv = self.window.desk_view
        sid = dv.hovered or self._panel
        return dv.desk.surface(sid).title if sid else ""

    def name_of(self, w: QtWidgets.QWidget) -> str:
        """What a click on ``w`` points a note at, in words: a row of the Explorer, an item of the
        bottom bar, a button, else the panel it is in."""
        dv, bar = self.window.desk_view, self.window.bottom_bar
        sid = dv.panel_of(w)
        panel = dv.desk.surface(sid).title if sid else ""
        what = ""
        while w is not None and not what:
            if isinstance(w, LineRow):
                what = " ".join(t.text for t in w.row.left if t.text.strip())
            elif w in bar.shown.values():
                key = next(k for k, v in bar.shown.items() if v is w)
                panel, what = "Bottom bar", self.window.quick_notes.titles().get(key, key)
            elif isinstance(w, QtWidgets.QAbstractButton):
                what = w.text().replace("&", "").strip()
                if len(what) < 2:  # a sign: its tip says what it is
                    what = w.toolTip().partition("\n")[0] or what
            elif isinstance(w, QtWidgets.QMenuBar):
                what = "Menu bar"
            w = w.parentWidget()
        return " › ".join(x for x in (panel, cut(what)) if x) or "The window"

    # ---- what was done
    def _in_explorer(self, what: str, args: tuple) -> None:
        about = str(args[0]) if args and isinstance(args[0], str) else ""
        if "/" in about:  # a file: its name says enough
            about = Path(about).stem
        self.did(cut(f"Explorer: {what.replace('-', ' ')} {about}".strip()))

    def _focus(self, _old, now) -> None:
        if sid := self.window.desk_view.panel_of(now):
            self._panel = sid

    def _command(self, action: QtGui.QAction) -> None:
        state = (" on" if action.isChecked() else " off") if action.isCheckable() else ""
        self.did(action.text().replace("&", "").rstrip(".…") + state)

    def _panel_shown(self, sid: str, on: bool) -> None:
        title = self.window.desk_view.desk.surface(sid).title
        self.did(f"{'opened' if on else 'closed'} the {title} panel")

    def _stepped(self, step) -> None:
        if step is None:
            return
        about = ", ".join(str(v) for v in step.args.values() if isinstance(v, str | int | float))
        if step.op == "use":
            about = about or "the plain look"
        self.did(BY.get(step.by, "") + cut(f"{step.op} {about}".strip()))

    def _asked(self, q) -> None:
        if q.state == WAITING:
            self.did(f"was asked: {cut(q.words.question)}")
        else:
            self.did(cut(q.outcome()))

    def guide_step(self) -> None:
        """The open guide script is at another step."""
        now = self.guide()
        if now and now != self._step:
            self.did(f"guide: {now.partition(' › ')[2]}")
        self._step = now
