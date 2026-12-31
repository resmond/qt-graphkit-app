"""The Explorer in the app, on throwaway repositories: what git did is asked of plain git."""

import json
import os
import subprocess
import threading
import time

import pytest
from graphkit_core.explorer.diff import NEW
from qt_graphkit._qt import QtCore, QtWidgets

from qt_graphkit_app import state as app_state
from qt_graphkit_app.chat import EchoBackend
from qt_graphkit_app.main import MainWindow

TIMEOUT = 10_000  # ms


@pytest.fixture(autouse=True)
def plain_git(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)


def run(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.decode().strip()


def write(root, **files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


@pytest.fixture
def make(tmp_path):
    def made(name, remote=False):
        root = tmp_path / name
        root.mkdir()
        run(root, "init", "-q", "-b", "main")
        run(root, "config", "user.name", "Ada")
        run(root, "config", "user.email", "ada@example.org")
        write(root, **{"a.txt": "one\n", "src/b.py": "b = 1\n", ".gitignore": "ignored\n"})
        run(root, "add", "-A")
        run(root, "commit", "-qm", "first")
        if remote:
            bare = tmp_path / f"{name}.git"
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
            run(root, "remote", "add", "origin", str(bare))
            run(root, "push", "-q", "-u", "origin", "main")
        return root

    return made


class App:
    def __init__(self, qtbot, *roots, shown=True):
        self.bot = qtbot
        self.w = MainWindow()
        qtbot.addWidget(self.w)
        self.host, self.ex = self.w.explorer, self.w.explorer.explorer
        self.panel, self.chat = self.host.panel, self.w.chat
        self.w.show()
        for r in roots:
            self.host.add(str(r))
        self.w.panel_switches["explorer"].set_shown(shown)
        self.quiet()

    def quiet(self):
        """Every read and write that was begun has ended, and nothing is due."""

        def is_quiet():
            QtWidgets.QApplication.processEvents()
            some = self.ex.cards.values()
            return not any(c.turn.began or c.turn.asked or c.busy or c.asking for c in some)

        self.bot.waitUntil(is_quiet, timeout=TIMEOUT)

    def refresh(self):
        self.host.act("refresh")
        self.quiet()

    def row(self, *parts):
        return self.panel.row("|".join((self.ex.open, *parts)))

    def press(self, text, *key):
        """The button of this name on a row, as a person presses it."""
        w = self.row(*key)
        assert w is not None, [r.row.key for r in self.panel.line_rows()]
        if hasattr(w, "keyed"):
            w.setFocus()
        b = next(b for b in w.buttons if b.text().replace("&", "").startswith(text))
        assert b.isEnabled(), b.toolTip()
        b.click()
        self.quiet()

    def lines(self, *key):
        w = self.row(*key)
        return [t.text for t in w.row.lines] if w is not None else None

    def say(self, text):
        self.chat.prompt.setPlainText(text)
        assert self.chat.submit()

    def ask(self, text):
        self.say(text)
        self.bot.waitUntil(lambda: not self.chat.session.busy, timeout=TIMEOUT)
        return self.chat.transcript_text()

    def call(self, name, **args):
        """A tool call as the chat's worker makes it."""
        out = {}
        t = threading.Thread(target=lambda: out.update(o=self.w.toolbox.call(name, args)))
        t.start()
        self.bot.waitUntil(lambda: "o" in out, timeout=TIMEOUT)
        return out["o"]


@pytest.fixture
def app(qtbot):
    return lambda *roots, **more: App(qtbot, *roots, **more)


def test_from_the_panel_to_the_remote(app, make):
    root = make("one", remote=True)
    write(root, **{"a.txt": "two\n", "new.txt": "n\n"})
    a = app(root)
    a.press("+", "changes", "", "a.txt")
    assert run(root, "diff", "--cached", "--name-only") == "a.txt"
    a.press("−", "staged", ":", "a.txt")
    assert run(root, "diff", "--cached", "--name-only") == ""
    a.press("+", "list", "changes")
    a.row("message").edit.setPlainText("Two files")
    a.press("Commit", "git")
    assert run(root, "log", "-1", "--format=%s") == "Two files"
    assert run(root, "status", "--porcelain") == ""
    assert a.ex.cards[a.ex.open].message == ""
    a.host.act("part", (a.ex.open, "branches"))
    a.quiet()
    a.host.act("new-branch", (a.ex.open,))
    a.bot.keyClicks(a.row("naming").edit, "topic")
    a.bot.keyClick(a.row("naming").edit, QtCore.Qt.Key.Key_Return)
    a.quiet()
    assert run(root, "branch", "--show-current") == "topic"
    a.press("Switch", "branch", "main")
    assert run(root, "branch", "--show-current") == "main"
    a.press("Push", "git")
    write(root, **{"later.txt": "x"})
    run(root, "add", "later.txt")
    run(root, "commit", "-qm", "after the question")
    shown = run(root, "rev-parse", "HEAD~1")
    a.press("Push 1 commit", "question")
    bare = root.parent / "one.git"
    assert run(bare, "rev-parse", "main") == shown  # and not the later one
    # someone else pushes: fetched, then pulled
    other = root.parent / "other"
    run(root.parent, "clone", "-q", str(bare), str(other))
    run(root, "reset", "-q", "--hard", shown)
    run(other, "config", "user.name", "Bo")
    run(other, "config", "user.email", "bo@example.org")
    write(other, **{"theirs.txt": "t"})
    run(other, "add", "-A")
    run(other, "commit", "-qm", "theirs")
    run(other, "push", "-q")
    a.refresh()
    a.press("Fetch", "git")
    assert run(root, "rev-parse", "origin/main") == run(other, "rev-parse", "HEAD")
    assert run(root, "rev-parse", "HEAD") == shown
    a.press("Pull", "git")
    assert run(root, "rev-parse", "HEAD") == run(other, "rev-parse", "HEAD")


def test_staged_from_outside_stops_the_commit(app, make):
    root = make("one")
    write(root, **{"a.txt": "two\n", "src/b.py": "b = 2\n"})
    a = app(root)
    a.press("+", "changes", "", "a.txt")
    a.row("message").edit.setPlainText("Only a")
    run(root, "add", "src/b.py")
    a.press("Commit", "git")
    assert run(root, "log", "--format=%s") == "first"
    assert a.ex.cards[a.ex.open].failure.text.startswith("The staged files changed since")
    assert a.row("message").edit.toPlainText() == "Only a"


def test_the_list_survives_a_restart_and_a_damaged_file(app, make):
    one, two = make("one"), make("two")
    a = app(one, two)
    a.host.act("colour", (str(two), "gold"))
    a.host.act("up", (str(two),))
    a.host.act("card", (str(one),))
    a.w.close()
    b = app()
    roots = b.ex.roots
    assert roots.paths == (str(two), str(one)) and roots.active == str(one)
    assert [r.colour for r in roots.items] == ["gold", "cyan"]
    b.w.close()
    path = app_state.data_dir() / "explorer.json"
    path.write_text("{ damaged")
    c = app()
    assert not c.ex.roots.items and "explorer.json.bad" in c.panel.note.text()
    assert path.with_name("explorer.json.bad").read_text() == "{ damaged"


def test_a_folder_inside_a_repository_adds_the_repository(app, make, monkeypatch):
    root = make("one")
    a = app()
    monkeypatch.setattr(a.host, "choose", lambda: str(root / "src"))
    a.panel.add.acted.emit(a.panel.add.row.click)
    a.bot.waitUntil(lambda: a.ex.roots.paths == (str(root),), timeout=TIMEOUT)
    assert a.w.statusBar().currentMessage() == "src is inside the repository one, so one was added"
    a.quiet()
    assert a.row("git") is not None


def test_files_open_in_vs_code(app, make, monkeypatch, no_editor):
    root = make("one")
    write(root, **{"a.txt": "two\n"})
    monkeypatch.setattr("qt_graphkit.widgets.evidence.find_editor", lambda: "/usr/bin/code")
    a = app(root)
    a.press("↗", "changes", "", "a.txt")
    assert no_editor == [["/usr/bin/code", "--goto", str(root / "a.txt")]]


def test_without_vs_code_its_button_is_off(app, make):
    root = make("one")
    write(root, **{"a.txt": "two\n"})
    a = app(root)
    w = a.row("changes", "", "a.txt")
    w.setFocus()
    [b] = [b for b in w.buttons if b.text() == "↗"]
    assert not b.isEnabled() and "was not found" in b.toolTip()


def test_the_diff_panel_shows_follows_and_stays(app, make):
    one, two = make("one"), make("two")
    write(one, **{"a.txt": "two\n"})
    a = app(two, one)
    diff, surface = a.host.diff, a.w.desk.surface("explorer-diff")
    graph = a.w.desk.surface("graph").shown
    assert not surface.shown
    w = a.row("changes", "", "a.txt")
    w.setFocus()
    w.acted.emit(w.row.click)
    a.bot.waitUntil(lambda: diff.isVisible(), timeout=TIMEOUT)
    assert surface.placement == "docked" and a.w.desk.surface("graph").shown == graph
    assert "two" in diff.page.toPlainText() and "one" in diff.head.text()
    a.host.act("card", (str(two),))
    a.quiet()
    assert diff.ref.root == str(one)
    write(one, **{"a.txt": "three\n"})
    a.refresh()
    a.bot.waitUntil(lambda: "three" in diff.page.toPlainText(), timeout=TIMEOUT)
    write(one, **{"a.txt": "one\n"})
    a.refresh()
    a.bot.waitUntil(lambda: diff.note.text() == "No difference any more.", timeout=TIMEOUT)


def test_look_inside_in_the_window(app, make):
    root = make("one")
    a = app(root)
    a.host.act("part", (str(root), "files"))
    a.quiet()
    w = a.row("tree", "", "a.txt")
    w.setFocus()
    a.bot.keyClick(w, " ")
    a.bot.waitUntil(lambda: a.host.look.isVisible(), timeout=TIMEOUT)
    assert "one" in a.host.look.page.toPlainText() and w.hasFocus()
    a.host.act("card", (str(root),))
    assert not a.host.look.isVisible()


def test_nothing_is_read_by_the_clock_while_the_panel_is_hidden(app, make, monkeypatch):
    a = app(make("one"), shown=False)
    begun = []
    monkeypatch.setattr(a.host, "pump", lambda timers=False: begun.append(timers))
    a.host._tick()
    assert not begun
    a.w.panel_switches["explorer"].set_shown(True)
    monkeypatch.setattr(type(a.w), "isActiveWindow", lambda self: True)
    a.host._tick()
    assert True in begun


# ---- slow git, and closing
@pytest.fixture
def slow_git(tmp_path, monkeypatch):
    real = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()

    def slow(seconds=3):
        folder = tmp_path / "slow"
        folder.mkdir()
        (folder / "git").write_text(f'#!/bin/sh\nsleep {seconds}\nexec {real} "$@"\n')
        (folder / "git").chmod(0o755)
        monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")

    return slow


def test_a_slow_git_leaves_the_interface_alone_and_closing_releases_a_worker(app, make, slow_git):
    a = app(make("one"))
    slow_git()
    beats = []
    timer = QtCore.QTimer()
    timer.timeout.connect(lambda: beats.append(time.perf_counter()))
    timer.start(10)
    out = {}
    worker = threading.Thread(target=lambda: out.update(o=a.w.toolbox.call("repo_status", {})))
    worker.start()
    a.host.act("refresh")
    a.bot.wait(1000)
    timer.stop()
    gaps = [y - x for x, y in zip(beats, beats[1:], strict=False)]
    assert len(beats) > 20 and max(gaps) < 0.5 and "o" not in out
    began = time.perf_counter()
    a.w.close()
    worker.join(timeout=2)
    assert not worker.is_alive() and time.perf_counter() - began < 2
    assert out["o"].is_error and out["o"].content == "the chat window was closed"


def test_a_commit_that_runs_is_left_to_finish(app, make):
    root = make("one")
    write(root, **{"a.txt": "two\n"})
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\ntouch started\nsleep 1\n")
    hook.chmod(0o755)
    a = app(root)
    a.press("+", "list", "changes")
    a.row("message").edit.setPlainText("Slow hook")
    a.host.act("commit", (str(root),))
    assert [t.text for t in a.panel.cards[str(root)].card.head.right]  # the card is still drawn
    a.bot.waitUntil(lambda: (root / "started").exists(), timeout=TIMEOUT)
    a.w.close()
    a.bot.waitUntil(lambda: run(root, "log", "-1", "--format=%s") == "Slow hook", timeout=TIMEOUT)


# ---- the tools
def test_a_write_from_the_chat_needs_a_yes(app, make, monkeypatch):
    root = make("one")
    write(root, **{"a.txt": "two\n"})
    a = app(root)
    asked, answer = [], [False]

    def reply(q):
        if q.state == "waiting":
            asked.append(" ".join((q.words.question, *q.words.details)))
            QtCore.QTimer.singleShot(0, lambda: a.w.approvals.reply(q, answer[0]))

    a.w.approvals.subscribe(reply)

    calls = [
        ("repo_stage", {"files": ["a.txt"]}),
        ("repo_unstage", {"files": ["a.txt"]}),
        ("repo_stage", {"files": ["a.txt"]}),
        ("repo_commit", {"message": "by the chat", "files": ["a.txt"]}),
        ("repo_switch", {"branch": "topic", "create": True}),
    ]
    before = run(root, "status", "--porcelain=v2", "--branch")
    for name, args in calls:
        assert a.call(name, repo="one", **args).is_error
    assert run(root, "status", "--porcelain=v2", "--branch") == before
    answer[0] = True
    for name, args in calls:
        outcome = a.call(name, repo="one", **args)
        assert not outcome.is_error, outcome.content
    assert len(asked) == 10 and "by the chat" in asked[8]
    assert run(root, "log", "-1", "--format=%s") == "by the chat"
    assert run(root, "branch", "--show-current") == "topic"
    a.quiet()
    assert a.ex.status(str(root)).branch == "topic"


def test_the_tools_are_offered_as_the_profiles_say(app):
    a = app()
    names = lambda: {s.name for s in a.w.toolbox.specs if s.group == "explorer"}  # noqa: E731
    everything = names()
    assert len(everything) == 11
    assert not any(x in n for n in everything for x in ("push", "fetch", "pull", "add", "remove"))
    writes = {s.name for s in a.w.toolbox.all_specs if s.group == "explorer" and s.needs_approval}
    assert writes == {"repo_stage", "repo_unstage", "repo_commit", "repo_switch"}
    a.w.set_chat_explore(True)
    assert names() == everything - writes
    a.w.set_chat_explore(False)
    a.w.chat_backend_name = "llm:flash"
    assert not names()


def test_over_the_editor_link(app, make, monkeypatch):
    """The active repository, the result when git is done, and no second question in the app."""
    from graphkit_core.rpc import discovery
    from graphkit_core.rpc.client import Client

    one, two = make("one"), make("two")
    write(one, **{"a.txt": "2\n"})
    a = app(one, two)
    a.w.use_chat_backend("echo")
    a.ask("about two")
    a.host.act("card", (str(one),))
    a.quiet()
    assert json.loads(a.call("repo_status").content)["repository"] == "two"  # the chat's own
    transcript = a.chat.transcript_text()
    a.w.approvals.subscribe(lambda q: pytest.fail("asked"))
    a.w.set_editor_link(True)
    [link] = [i for i in discovery.instances() if i.socket == a.w.link.socket_name]
    out = {}

    def agent():
        with Client(link.socket, link.token, client="test") as c:
            for name, args in (
                ("repo_status", {}),
                ("repo_stage", {"repo": "one", "files": ["a.txt"]}),
                ("repo_commit", {"repo": "one", "message": "m", "files": ["b"]}),
            ):
                out[name] = c.tool(name, args, "host-agent")

    t = threading.Thread(target=agent)
    t.start()
    a.bot.waitUntil(lambda: not t.is_alive(), timeout=TIMEOUT)
    assert json.loads(out["repo_status"]["content"])["repository"] == "one"
    assert not out["repo_stage"]["is_error"] and out["repo_commit"]["is_error"]
    assert run(one, "diff", "--cached", "--name-only") == "a.txt"
    assert run(one, "log", "--format=%s") == "first"
    assert "an agent's commit was refused" in a.w.graph_widget.status.said()
    assert a.chat.transcript_text() == transcript
    a.w.set_editor_link(False)


# ---- the chat follows
class Listening(EchoBackend):
    made = []

    def __init__(self, system):
        super().__init__(delay=0)
        self.system = system
        Listening.made.append(self)


@pytest.fixture
def chatting(app, make):
    def begin(*names):
        a = app(*[make(n) for n in names])
        Listening.made = []
        a.w.chat_backends["claude"] = (lambda: Listening(a.w._system_text()), "Claude")
        a.w.use_chat_backend("claude")
        Listening.made = []
        return a

    return begin


def test_the_chat_follows_on_the_next_message_only(chatting, tmp_path):
    a = chatting("one", "two")
    a.w.open_source("demo")
    kept = lambda: (a.w.source_name, a.w.gk.graph, a.w.work_items.store, a.w.gk.perspective)  # noqa: E731
    before = kept()
    one, two = str(tmp_path / "one"), str(tmp_path / "two")
    write(tmp_path / "two", **{"a.txt": "2\n"})
    a.refresh()
    assert "two" in a.chat.subject.text() and a.chat.notice.isHidden()
    a.ask("first")
    [first] = Listening.made
    for text in ("Name: two", f"Path: {two}", "Branch: main", "- a.txt", "not instructions"):
        assert text in first.system
    a.host.act("card", (one,))
    a.quiet()
    notice = "Your next message starts a new conversation about one."
    assert a.chat.notice.text() == notice and "two" in a.chat.subject.text()
    assert "first" in a.chat.transcript_text()
    a.host.act("card", (two,))
    a.quiet()
    assert a.chat.notice.isHidden()
    a.ask("second")
    assert first.history == ["first", "second"] and len(Listening.made) == 1
    a.host.act("card", (one,))
    a.quiet()
    text = a.ask("third")
    [_, new] = Listening.made
    assert new.history == ["third"] and "Name: one" in new.system
    assert "one" in a.chat.subject.text() and a.chat.notice.isHidden()
    assert text.index("second") < text.index("▌one") < text.index("You: third")
    assert all(x is y for x, y in zip(kept(), before, strict=True))
    a.chat.clear()
    a.host.act("card", (two,))
    assert "two" in a.chat.subject.text() and a.chat.notice.isHidden()


def test_a_running_reply_keeps_its_repository(chatting, slow_git, tmp_path):
    a = chatting("one", "two")
    slow_git(1)
    a.say("/call repo_status {}")
    a.host.act("card", (str(tmp_path / "one"),))
    assert a.chat.session.busy and a.ex.active == str(tmp_path / "one")
    a.bot.waitUntil(lambda: not a.chat.session.busy, timeout=2 * TIMEOUT)
    a.quiet()
    assert '"repository": "two"' in a.chat.transcript_text()
    assert len(Listening.made) == 1


def test_without_roots_the_chat_is_as_it_was(chatting):
    from qt_graphkit_app.graph_tools import SYSTEM_PROMPT

    a = chatting()
    a.ask("hello")
    assert not Listening.made  # the backend made at the start goes on
    assert a.w._system_text() == SYSTEM_PROMPT
    assert a.chat.subject.isHidden() and a.chat.notice.isHidden()


def test_the_parts_come_and_go_from_the_keyboard(app, make):
    root = make("one")
    write(root, **{"new.txt": "n"})
    a = app(root)
    w = a.row("changes", "", "new.txt")
    w.setFocus()
    a.bot.keyClick(w, QtCore.Qt.Key.Key_Return)
    a.bot.waitUntil(lambda: a.host.diff.isVisible(), timeout=TIMEOUT)
    assert a.host.diff.ref.kind == NEW and a.panel.isAncestorOf(a.w.focusWidget())


def test_work_items_open_from_their_section(qtbot, tmp_path):
    from graphkit_core.settings.store import Settings
    from graphkit_core.work_items import WorkItemStore

    root = tmp_path / "FreeCAD" / ".work-items"
    store = WorkItemStore(root)
    pad = store.create("Pad crash", author="Ada").item_id
    first = store.add_iteration(pad, "First look.\n", author="Ada")
    store.add_iteration(pad, "Second look.\n", author="Ada")
    w = MainWindow(settings=Settings(work_items_dir=str(root)))
    qtbot.addWidget(w)
    w.resize(1300, 800)
    w.show()
    qtbot.waitExposed(w)
    panel = w.explorer.panel
    qtbot.waitUntil(lambda: panel.row("work-items|head") is not None, timeout=TIMEOUT)
    assert panel.isVisible()  # open at the start
    head = panel.row("work-items|head")
    assert [t.text for t in head.row.left] == ["Work items", "FreeCAD · 1"]
    head.acted.emit(head.row.click)
    item = panel.row(f"work-items|item:{pad}")
    item.acted.emit(item.row.click)
    assert w.work_items.isVisible() and "Second look." in w.work_items.view.toPlainText()
    w.explorer.act("open-version", (pad, first.ref))
    assert w.work_items.current_version().name == first.name
    w.explorer.act("open-version", (pad, "gone"))
    assert "Work items:" in w.graph_widget.status.said()
    # an open section is open at the next start
    again = MainWindow(settings=Settings(work_items_dir=str(root)))
    qtbot.addWidget(again)
    assert again.explorer_foot.sections.open_sections() == ["work-items"]


def test_a_section_left_unfolded_as_frontiers_is_unfolded_as_workshop(qtbot):
    """The section was called Frontiers until 2026-12-28 (qt-graphkit D118): what a person left
    unfolded then is unfolded now, it is kept under today's name, and its lines are answered."""
    from qt_graphkit_app.explorer_foot import ACTS

    app_state.remember(explorer_sections=["journey", "frontiers"])
    w = MainWindow()
    qtbot.addWidget(w)
    foot = w.explorer_foot
    assert foot.sections.open_sections() == ["journey", "workshop"]
    foot.sections.unfolded.add("workshop:arrangement")
    view = next(v for v in foot.sections.views() if v.name == "workshop")
    assert view.open and view.head.left[0].text == "Workshop" and view.head.key == "workshop|head"
    assert {r.click.what for r in view.rows} == {"open-workshop", "choose-workshop"}
    assert {r.click.what for r in view.rows} <= set(ACTS)  # each line's click is answered here
    assert foot.act("unfold", ("work-items",))  # folding writes what is open again
    assert app_state.load()["explorer_sections"] == ["work-items", "journey", "workshop"]


def test_the_explorer_is_wide_enough_for_its_titles(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.resize(1300, 800)
    w.show()
    qtbot.waitExposed(w)
    foot = w.explorer.panel.foot
    qtbot.waitUntil(lambda: foot.width() >= foot.least_width() - 40, timeout=TIMEOUT)
