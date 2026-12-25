"""The Explorer in the app: git on threads, the clocks, and what a click leads to.

The rules are the core's (``graphkit_core.explorer``) and the drawing is qt-graphkit's
(``ExplorerPanel``, ``LookInside``, ``DiffPanel``). Here are the threads git runs on, the timer, the
panels' places in the window, and the chat's subject. Everything but the jobs themselves happens on
the interface thread, so the core's state needs no lock.
"""

from __future__ import annotations

import os
import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

from graphkit_core.explorer import diff, view
from graphkit_core.explorer import state as st
from graphkit_core.explorer.actions import Done
from graphkit_core.explorer.follow import Follow, system_text
from graphkit_core.explorer.git import Git, GitError, Stopper
from graphkit_core.explorer.look import look_inside
from graphkit_core.explorer.read import FileRow, Reading, read_push, read_root, top_of
from graphkit_core.explorer.roots import RootsFile
from graphkit_core.explorer.tools import GROUP, Refused, explorer_tools
from graphkit_core.explorer.words import ago, shown
from graphkit_core.messages import PROBLEM, REPORT
from graphkit_core.tools import Later, ToolSpec
from qt_graphkit._qt import Qt, QtCore, QtWidgets, Signal
from qt_graphkit.widgets import DiffPanel, ExplorerPanel, LookInside, evidence

from qt_graphkit_app import state as app_state

READERS = 4  # threads that read
TICK_MS = 1000  # how often it is asked whether a read is due
NOTICE_MS = 8000
PANEL, DIFF = "explorer", "explorer-diff"  # the surfaces' ids

Then = Callable[[Any, Exception | None], None]  # the result, or what went wrong


class Jobs(QtCore.QObject):
    """Work off the interface thread; each end is told on it.

    Reads share a few threads. Writes run one at a time per repository, in the order they came. The
    threads never keep the app from ending: a commit that runs then goes on by itself.
    """

    _ended = Signal(object)

    def __init__(self, parent: QtCore.QObject | None = None) -> None:
        super().__init__(parent)
        self.stopper = Stopper()
        self._reads: queue.SimpleQueue = queue.SimpleQueue()
        self._readers = 0
        self._writes: dict[str, deque] = {}  # a root is a key while its thread runs
        self._lock = threading.Lock()
        self._ended.connect(lambda told: told(), Qt.ConnectionType.QueuedConnection)

    def git(self, root: str) -> Git:
        return Git(root, self.stopper)

    def read(self, job: Callable[[], Any], then: Then) -> None:
        if self.stopper.stopped:
            return
        self._reads.put((job, then))
        if self._readers < READERS:
            self._readers += 1
            threading.Thread(target=self._read_all, name="explorer-read", daemon=True).start()

    def write(self, root: str, job: Callable[[], Any], then: Then) -> None:
        if self.stopper.stopped:
            return
        with self._lock:
            waiting = self._writes.get(root)
            if waiting is not None:
                waiting.append((job, then))
                return
            self._writes[root] = deque([(job, then)])
        threading.Thread(
            target=self._write_all, args=(root,), name="explorer-write", daemon=True
        ).start()

    def close(self) -> None:
        """Reads, fetch and push end; a commit, a switch or a fast-forward that runs is left to
        finish; what still waits is not begun."""
        self.stopper.stop()
        for _ in range(self._readers):
            self._reads.put(None)

    # ---- on their threads
    def _read_all(self) -> None:
        while (one := self._reads.get()) is not None:
            if not self.stopper.stopped:
                self._run(*one)

    def _write_all(self, root: str) -> None:
        while True:
            with self._lock:
                if not self._writes[root] or self.stopper.stopped:
                    del self._writes[root]
                    return
                one = self._writes[root].popleft()
            self._run(*one)

    def _run(self, job: Callable[[], Any], then: Then) -> None:
        try:
            result, wrong = job(), None
        except Exception as exc:  # noqa: BLE001 - told to whoever asked
            result, wrong = None, exc
        if self.stopper.stopped:
            return
        try:
            self._ended.emit(lambda: then(result, wrong))
        except RuntimeError:
            pass  # the window is gone


class ExplorerHost(QtCore.QObject):
    """``by_chat``: whether the tool call that runs now is the app's chat's; ``colours``: the set of
    colours differences are drawn in."""

    def __init__(
        self,
        window: QtWidgets.QMainWindow,
        by_chat: Callable[[], bool],
        colours: Callable[[], str],
    ) -> None:
        super().__init__(window)
        self.window, self.desk = window, window.desk_view
        self.by_chat, self.colours = by_chat, colours
        self.jobs = Jobs(self)
        self.file = RootsFile(app_state.data_dir())
        roots = self.file.load()
        self.explorer = st.Explorer(roots, self.file.problem, bool(evidence.find_editor()))
        self.follow = Follow()
        self.chat = None
        self.new_backend: Callable[[], Any] | None = None
        self._read_at: dict[str, float] = {}  # wall time of each root's last reading
        self._dirty = True
        self._look_no = self._diff_no = 0  # the last one asked for; an older answer is dropped
        self._diff_ref: diff.DiffRef | None = None
        self._diff_stamp: object = None

        self.panel = ExplorerPanel()
        self.look = LookInside(window)
        self.diff = DiffPanel()
        self.diff.editor = self.explorer.editor
        self.sections = None  # Perspectives and Work items under it (``explorer_foot``)
        self.desk.add(PANEL, "Explorer", self.panel.with_foot(), area="left", family="code")
        self.desk.set_controls(PANEL, self.panel.controls)
        self.desk.add(DIFF, "Diff", self.diff, area="bottom", family="review", shown=False)
        self.panel.acted.connect(self.act)
        self.panel.look_wanted.connect(self._look_inside)
        self.panel.opened.connect(lambda _root: self.hide_look())
        self.diff.open_wanted.connect(lambda ref: self._open_file(os.path.join(ref.root, ref.path)))
        self.desk.tone_changed.connect(lambda _surface: self.restyle())
        self.desk.look_changed.connect(self.restyle)
        self.desk.changed.connect(self.restyle)  # a panel's own text size
        self.panel.installEventFilter(self)
        window.installEventFilter(self)
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self.restyle()
        self.pump()

    def tools(self) -> list[ToolSpec]:
        return explorer_tools(self)

    @staticmethod
    def is_tool(name: str) -> bool:
        return name.startswith((f"{GROUP}_", "repo_"))

    def close(self) -> None:
        self.timer.stop()
        self.hide_look()
        self.jobs.close()

    # ---- reading ----
    @property
    def watching(self) -> bool:
        """The clocks run only while the panel is seen in the active window."""
        return self.panel.isVisible() and self.window.isActiveWindow()

    def _tick(self) -> None:
        if self.watching:
            self.pump(timers=True)

    def pump(self, timers: bool = False) -> None:
        """Begins the reads that are due."""
        for want, last in self.explorer.due(time.monotonic(), timers):
            git = self.jobs.git(want.root)
            self.jobs.read(
                lambda git=git, want=want, last=last: read_root(git, want, last),
                lambda reading, wrong, root=want.root: self._arrived(root, reading, wrong),
            )

    def _arrived(self, root: str, reading: Reading | None, wrong: Exception | None) -> None:
        if wrong is not None and not isinstance(wrong, GitError):
            self.say(f"Explorer: {shown(root)}: {type(wrong).__name__}: {wrong}", PROBLEM)
        if self.explorer.arrived(root, reading, time.monotonic()):
            self._read_at[root] = time.time()
            ref = self._diff_ref
            if ref is not None and ref.root == root:
                stamp = diff.stamp(ref, reading)
                if stamp != self._diff_stamp:
                    self._read_diff(ref)
            self.draw()
        self.pump()

    def draw(self) -> None:
        """The panel as things stand; when it is not seen, once it is."""
        if not self.panel.isVisible():
            self._dirty = True
            return
        self._dirty = False
        self.panel.show_view(view.build(self.explorer, time.time()))

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        kind = event.type()
        if obj is self.window and kind == QtCore.QEvent.Type.WindowActivate:
            if self.panel.isVisible():
                self.explorer.activated(time.monotonic())
            elif self.explorer.active:
                self.explorer.ask_again(self.explorer.active)  # the chat is about it
            self.pump()
        elif obj is self.panel and kind == QtCore.QEvent.Type.Show:
            QtCore.QTimer.singleShot(0, self, self._shown)
        elif obj is self.panel and kind == QtCore.QEvent.Type.Hide:
            self.hide_look()
        return super().eventFilter(obj, event)

    def _shown(self) -> None:
        if self._dirty:
            self.draw()
        if self.sections is not None:
            self.sections.draw()
        self.explorer.activated(time.monotonic())
        self.pump()

    # ---- what the person does ----
    def act(self, what: str, args: tuple = ()) -> None:
        if self.sections is not None and self.sections.act(what, args):
            return
        self.carry_out(self.explorer.do(what, *args))
        self.draw()
        self.pump()

    def carry_out(self, effects: list[st.Effect]) -> None:
        for e in effects:
            match e:
                case st.Write():
                    self._write(e.root, e.what, e.run)
                case st.AskPush():
                    self._ask_push(e.root)
                case st.ShowDiff():
                    self._read_diff(e.ref, show=True)
                case st.OpenFile():
                    self._open_file(e.path)
                case st.Copy():
                    QtWidgets.QApplication.clipboard().setText(e.text)
                case st.ChooseFolder():
                    self._choose_folder()
                case st.Save():
                    self._save()
                case st.Say():
                    self.say(e.text)
                case st.Switched():
                    self.hide_look()
        self.show_subject()

    def say(self, text: str, kind: str = REPORT) -> None:
        self.window.say(kind, text, "explorer")

    def _save(self) -> None:
        if not self.file.save(self.explorer.roots):
            self.explorer.problem = self.file.problem
        if self._diff_ref is not None:  # its repository may have another name or colour now
            self.diff.set_root(*self._sign(self._diff_ref.root))

    def _sign(self, root: str) -> tuple[str, str]:
        """A root's name and colour."""
        roots = self.explorer.roots
        known = roots.get(root)
        return roots.name(root), known.hex if known is not None else "#808080"

    def _open_file(self, path: str) -> None:
        editor = evidence.find_editor()
        if not editor or not evidence._start([editor, "--goto", path]):
            self.say(view.NO_EDITOR)

    def choose(self) -> str:
        """Asks for a folder; "" for none."""
        return QtWidgets.QFileDialog.getExistingDirectory(self.window, "Add a repo or folder")

    def _choose_folder(self) -> None:
        path = self.choose()
        if path:
            self.jobs.read(
                lambda: top_of(self.jobs.git(path)), lambda top, _wrong: self.add(path, top)
            )

    def add(self, path: str, top: str | None = None) -> None:
        """``top``: the repository's top folder, when ``path`` is in one."""
        note = ""
        if top and os.path.realpath(top) != os.path.realpath(path):
            inside, whole = (shown(os.path.basename(p.rstrip(os.sep))) for p in (path, top))
            note = f"{inside} is inside the repository {whole}, so {whole} was added"
        self.carry_out(self.explorer.add(top or path, note))
        self.draw()
        self.pump()

    # ---- writing ----
    def _write(self, root: str, what: str, run: Callable[[Git], Done]) -> None:
        self.explorer.writing(root, what)
        git = self.jobs.git(root)
        self.jobs.write(
            root,
            lambda: run(git),
            lambda done, wrong: self._wrote(root, what, done, wrong),
        )

    def _wrote(self, root: str, what: str, done: Any, wrong: Exception | None) -> None:
        if wrong is not None and not isinstance(wrong, GitError):
            self.say(f"Explorer: {type(wrong).__name__}: {wrong}", PROBLEM)
            done, wrong = Done(""), None
        self.carry_out(self.explorer.wrote(root, what, wrong or done, time.monotonic()))
        self.draw()
        self.pump()

    def _ask_push(self, root: str) -> None:
        git = self.jobs.git(root)

        def then(plan, wrong) -> None:
            if wrong is not None and not isinstance(wrong, GitError):
                self.say(f"Explorer: {type(wrong).__name__}: {wrong}", PROBLEM)
                self.explorer.do("dismiss", root)
            else:
                self.explorer.asked(root, wrong or plan)
            self.draw()

        self.jobs.read(lambda: read_push(git), then)

    # ---- look inside, and the difference ----
    def _scheme(self, surface: str) -> str:
        return str(self.desk.panel(surface).property("tone") or self.desk.desk.theme["scheme"])

    def _px(self, surface: str) -> int:
        """The panel's text size, as the desk gives it."""
        desk = self.desk
        return max(6, round(desk.base_px * desk.desk.font(surface) * desk.text_zoom))

    def restyle(self) -> None:
        """The panels in the desk's look as it is now."""
        self.panel.set_look(self._scheme(PANEL), self._px(PANEL))
        self.diff.set_look(self._scheme(DIFF), self._px(DIFF), self.colours())

    def hide_look(self) -> None:
        self._look_no += 1  # one that is being read is not shown any more
        self.look.hide()

    def _look_inside(self, row: FileRow, place: QtCore.QRect) -> None:
        self._look_no += 1
        no, git, look = self._look_no, self.jobs.git(row.root), self.panel.look

        def then(inside, wrong) -> None:
            if no != self._look_no or not self.panel.isVisible():
                return
            if wrong is not None:
                self.say(str(wrong), PROBLEM)
                return
            self.look.show_inside(inside, *self._sign(row.root), look, place)

        self.jobs.read(lambda: look_inside(git, row, look.scheme != "light"), then)

    def _read_diff(self, ref: diff.DiffRef, show: bool = False) -> None:
        self._diff_no += 1
        no, git = self._diff_no, self.jobs.git(ref.root)
        self._diff_ref = ref
        card = self.explorer.cards.get(ref.root)
        self._diff_stamp = diff.stamp(ref, card.reading if card is not None else None)
        dark, colours = self.diff.dark, self.colours()

        def job() -> tuple[diff.Shown, str]:
            found = diff.read_diff(git, ref)
            exhibit = diff.exhibit_of(found)
            return found, diff.page_of(exhibit, dark, colours) if exhibit is not None else ""

        def then(result, wrong) -> None:
            if no != self._diff_no:
                return
            if wrong is not None:
                self.say(str(wrong), PROBLEM)
                return
            found, page = result
            same = (dark, colours) == (self.diff.dark, self.colours())
            self.diff.show_diff(found, *self._sign(ref.root), page if same else "")
            if show:
                self.desk.op({"op": "show", "surface": DIFF})

        self.jobs.read(job, then)

    # ---- for the tools (graphkit_core.explorer.tools.Host) ----
    def tools_root(self) -> str:
        return self.follow.tools_root(self.by_chat(), self.explorer.active)

    def read(self, root: str, job: Callable[[Git], Any]) -> Later:
        out, git = Later(), self.jobs.git(root)
        self.jobs.read(lambda: job(git), lambda result, wrong: _answer(out, result, wrong))
        return out

    def write(self, root: str, what: str, job: Callable[[Git], Any]) -> Later:
        out, git = Later("The repository is being changed."), self.jobs.git(root)
        name = self.explorer.roots.name(root)
        self.explorer.writing(root, what)

        def then(result, wrong) -> None:
            ended = wrong if isinstance(wrong, GitError) else Done("")
            self.explorer.wrote(root, what, ended, time.monotonic(), ours=False)
            if wrong is not None:  # who asked over the editor link may not be waiting any more
                self.say(f"{name}: an agent's {what} was refused: {wrong}", PROBLEM)
            self.draw()
            self.pump()
            _answer(out, result, wrong)

        self.jobs.write(root, lambda: job(git), then)
        self.draw()
        return out

    # ---- the chat follows (the policy: graphkit_core.explorer.follow) ----
    def follow_with(self, chat, new_backend: Callable[[], Any]) -> None:
        """``new_backend``: the chat's model, made again with ``system``'s text as it is then."""
        self.chat, self.new_backend = chat, new_backend
        chat.before_send = self._sending
        chat.cleared.connect(self.forget)
        self.show_subject()

    def forget(self) -> None:
        """The conversation was cleared, or another model was chosen."""
        self.follow.forget()
        self.show_subject()

    def _sending(self) -> None:
        going_on = self.follow.started
        send = self.follow.sends(self.explorer.active)
        if send.new:
            name, colour = self._sign(send.root)
            self.chat.start_over(self.new_backend(), name if going_on else "", colour)
        self.show_subject()

    def show_subject(self) -> None:
        if self.chat is None:
            return
        active = self.explorer.active
        about = self.follow.subject(active)
        self.chat.set_subject(*(self._sign(about) if about else ("",)))
        self.chat.set_notice(self.follow.notice(active, self._sign(active)[0] if active else ""))

    def system(self, base: str) -> str:
        """``base``, and what the conversation is about."""
        root = self.follow.subject(self.explorer.active)
        if not root:
            return base
        status = self.explorer.status(root)
        return system_text(
            base,
            self._sign(root)[0],
            shown(root),
            st.branch_words(status),
            st.changed_names(status),
            ago(self._read_at.get(root), time.time()),
        )


def _answer(out: Later, result: Any, wrong: Exception | None) -> None:
    if wrong is None:
        out.resolve(result)
    elif isinstance(wrong, GitError):
        said = wrong.refusal
        out.resolve("\n".join(x for x in (said.text, said.details) if x), error=True)
    elif isinstance(wrong, Refused):
        out.resolve(str(wrong), error=True)
    else:
        out.resolve(f"{type(wrong).__name__}: {wrong}", error=True)


__all__ = ["DIFF", "PANEL", "ExplorerHost", "Jobs"]
