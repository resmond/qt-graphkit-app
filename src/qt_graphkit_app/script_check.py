"""Try a guide script in a play-pen, or run it as a test (D49, proposed).

    python -m qt_graphkit_app.script_check                     a hidden test of the example
    python -m qt_graphkit_app.script_check --open              the same, presented in two windows
    python -m qt_graphkit_app.script_check my.toml --graph FILE      over a small graph from a file
    python -m qt_graphkit_app.script_check my.toml --changes DIR --checkout NAME=PATH
    python -m qt_graphkit_app.script_check my.toml --open --voices SETTINGS --voice-order NAME
    python -m qt_graphkit_app.script_check my.toml --screen 2560x1440 --pictures DIR     rehearsed

Both use a play-pen of their own: a new folder with copies of the proposed changes and with the
app's settings, state and data, which is deleted at the end. Nothing of the person's is written.

**Presented** (``--open``), the presenter's window takes the answer to each step's question; the
answers are kept outside the play-pen, in ``--answers`` (a folder; by default ``answers`` beside the
script). ``--voices`` reads the voices of a settings file (only read: ``voices``, ``voice_order``,
``speech_rate``, ``speech_delay``), ``--voice-order`` keeps only the voices named (this computer's
own voice is always the last), and the lines are recorded ahead, so the voice does not wait.

**The test** is hidden, makes no sound, and has a stand-in for the person (``StandIn``), which
accepts the start, presses Next and what a step waits for, and gives the verdict the script names.
It refuses a window that is not a play-pen, and the app itself has no way to it. It ends with 1 if a
step failed.

**Rehearsed** (``--screen``), the same test runs in an invisible desktop of that size, on the
platform a person sees and not on the one for tests: what is squeezed or cut off there shows only
there. It needs KWin (``kwin_wayland``); without it, it ends with an error and tests nothing. It
also fails where something is pressed and the script does not say what should be seen to change
(``Script.silent``), where a person can lose the row they are to press and the script has no way
back (``uncaught``), and where what a step points at, or an item of the bottom bar, is cut off.
With ``--voices`` it also fails where the speaking box covers what is in scope, or stands too near
or too far, in its full form or shrunk (``box_that_strays``, D103).
``--pictures`` keeps both windows at each step, at each detour, and after the step.

With ``--voices`` a rehearsal also has the first voice record every line, without a sound, and fails
if it did not say one: presented, another voice would speak in its place and nobody would know why.
``--hearing HOST`` has a speech server write down each recording, and compares the words
(``graphkit_core.talk.proof``). ``--recordings`` keeps them in a folder; given again with
``--open``, the person hears the very recordings that were checked.
"""

# ruff: noqa: E402  (the environment is set before Qt and the app are loaded)
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import traceback
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from graphkit_core.guide import CLOSED, EDITOR, HIDDEN

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
SCRIPT = EXAMPLES / "scripts" / "proposed-change.toml"
CHANGE = EXAMPLES / "proposed-change"
LIMIT = 120.0  # seconds for a whole test
KWIN = "kwin_wayland"
PATIENCE = 40  # looks at what moves, before the person acts all the same
WHOLE = ("", "graph", "graph.nodes")  # targets the box may stand on, if there is no other room
NEAR = (0.7, 6.0)  # inches: how long the line from the speaking box to its target may be
CUT_OFF = 0.8  # of the height it needs: a control with less is cut off
TITLE_BAR = 60  # px, at most, that the desktop takes of the height
DONE = "done"  # the file a rehearsal leaves in its folder: how it ended, and its report


def make_example(folder: Path) -> tuple[Path, dict[str, Path]]:
    """The made-up proposed change: (the folder of changes, the checkouts). Its two commits are made
    here, as a repository inside this one cannot be kept."""
    root, changes = folder / "garden", folder / "changes"
    root.mkdir(parents=True)
    changes.mkdir()

    def git(*args: str) -> str:
        who = ("-c", "user.name=Example", "-c", "user.email=example@example.org")
        cmd = ["git", "-C", str(root), *who, "-c", "commit.gpgsign=false", *args]
        return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    commits = {}
    for name, part in (("base", "before"), ("head", "after")):
        shutil.copytree(CHANGE / part, root, dirs_exist_ok=True)
        git("add", "-A")
        git("commit", "-qm", part)
        commits[name] = git("rev-parse", "HEAD")
    text = (CHANGE / "change.toml").read_text(encoding="utf-8")
    for name, commit in commits.items():
        text = text.replace(f"{{{name}}}", commit)
    (changes / "stop-the-pump.toml").write_text(text, encoding="utf-8")
    return changes, {"garden": root}


def read_graph(path: Path):
    """A small graph from a file (``examples/modules`` has one), as a source and its nodes' ids."""
    from graphkit_core.model import Edge, EdgeType, Graph, Node, NodeType, TypeRegistry
    from graphkit_core.sources import InMemorySource

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    types = [NodeType(t, t, style={"color": c}) for t, c in data["types"].items()]
    graph = Graph()
    for node_id, (kind, name, files) in data["nodes"].items():
        graph.add_node(Node(node_id, kind, name, {"files": files}))
    for user, used in data["uses"].items():
        for node_id, n in used.items():
            graph.add_edge(Edge(f"{user}>{node_id}", "USES", user, node_id, {"n": n}))
    source = InMemorySource(graph, TypeRegistry(types, [EdgeType("USES")]), data["title"])
    return source, tuple(data["nodes"])


def isolate(folder: Path, hidden: bool) -> None:
    """The app's own files are in ``folder`` from now on. A window that is seen keeps the desktop's
    runtime folder, where the display and the sound are."""
    places = {
        "XDG_DATA_HOME": "data",
        "XDG_STATE_HOME": "state",
        "XDG_CACHE_HOME": "cache",
        "QT_GRAPHKIT_APP_CONFIG": "sources.toml",
        "QT_GRAPHKIT_APP_SETTINGS": "settings.toml",
        "QT_GRAPHKIT_APP_STATE": "state.json",
    }
    if hidden:
        places["XDG_RUNTIME_DIR"] = "run"
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        (folder / "run").mkdir(mode=0o700)
    for name, place in places.items():
        os.environ[name] = str(folder / place)


class Silence:
    """Neither a voice nor a player makes a sound in a test."""

    name, settings = "silent", {}

    def __init__(self, _after=None, _rate: int = 0) -> None:
        pass

    def available(self) -> str:
        return "silent in a test"

    def note(self, _pace: float) -> str:
        return ""

    def speak(self, _text: str, _done) -> None: ...

    def play(self, _path, _pace, _done) -> None: ...

    def stop(self) -> None: ...


class StandIn:
    """The person in a test: it answers the guide and presses its targets as the person does,
    through the display's own door (``choose``, ``press``; D90), in a play-pen only. It reaches
    into no widget. ``saw(what)`` is called when a step's callout, or a detour's, is there to be
    looked at; ``strict``: what is cut off fails the step."""

    def __init__(self, window, saw: Callable[[str], None] | None = None, strict=False) -> None:
        if not window.settings.play_pen:
            raise ValueError("a script is tested in a play-pen only")
        self.window, self.display = window, window.guide_display
        self.saw, self.strict = saw or (lambda _what: None), strict
        self._last: dict[str, Any] = {}
        self._looks = 0

    def start(self) -> None:
        self.display.choose("Start")

    def ready(self) -> bool:
        """Whether the speaking box, the graph and the cards stand still: two looks after each other
        are the same. A person looks before they act, and a picture of a graph on its way shows
        nothing. Something that never stands still is not waited for."""
        if self.display.leader.moving:
            return False
        names = ("graph", *(f"card:{name}" for name in self.window.mwidgets.bodies))
        now = {name: self.display.look(name) for name in names}
        last, self._last = self._last, now
        still = bool(last) and not any(self.display.differ(last[n], now[n]) for n in names)
        self._looks = 0 if still else self._looks + 1
        if still or self._looks > PATIENCE:
            self._last, self._looks = {}, 0
            return True
        return False

    def _look(self, target: str) -> None:
        if self.strict and (cut := cut_off(self.window, target)):
            raise ValueError(cut)

    def stray(self, detour) -> None:
        """What a person does by mistake, by the same doors as their hand."""
        name, _, row = detour.of.partition(":")[2].partition("/")
        if detour.test_press:
            self.display.press(detour.test_press)
        elif detour.when == HIDDEN:
            self.window.mwidgets.set_hidden(name, row, True)
        elif detour.when == EDITOR:
            self.window.mwidgets.edit(name, self.window)
        elif detour.when == CLOSED:
            self.window.mwidgets.bodies[name].put_away()  # its ×
        else:
            raise ValueError(f"test_press does not say how {detour.of} comes to be {detour.when}")

    def mend(self, detour) -> None:
        """By the button the callout offers, or else as its words say: with Step back."""
        self.saw(f"detour-{detour.when}")
        self._look(detour.at)
        t = self.display.target(detour.of)
        if t is not None and t.mend:
            self.display.choose(t.mend)
        else:
            self.window.go_back()

    def act(self, step) -> None:
        self.saw("asked")
        self._look(step.target)
        if step.wait == "press":
            self.display.press(step.target)  # by the hand: it stands in for the person
        elif step.wait == "verdict":
            if not step.test_press:
                raise ValueError("a verdict is awaited, and test_press does not say which")
            self.display.press(step.test_press)
        else:
            self.display.choose("Next")


def uncaught(script) -> list[str]:
    """The steps that wait for a press on a card's row, and do not say the way back from each way
    a person can lose that row: they take it off the card, open its editor, or close the card."""
    from qt_graphkit_app.guide_targets import CARD

    out = []
    for step in script.steps:
        kind, _, row = step.target.partition(":")
        if step.wait != "press" or kind != CARD or "/" not in row:
            continue
        has = {d.when for d in step.detour if d.of == step.target}
        if lost := [when for when in (HIDDEN, EDITOR, CLOSED) if when not in has]:
            out.append(f"{step.name}: no way back if {step.target} is lost ({', '.join(lost)})")
    return out


def cut_off(window, target: str = "") -> str:
    """What of ``target`` and of the bottom bar is drawn with less height than it needs, in words
    ("": all of it can be read)."""
    display = window.guide_display
    parts = {f"bar:{key}": w for key, w in window.bottom_bar.shown.items()}
    if target.startswith(("bar:", "card:")):
        parts[target] = display._widget(target)
    for name, w in parts.items():
        if w is None or not w.isVisible():
            continue
        needs, has = w.minimumSizeHint().height(), w.visibleRegion().boundingRect().height()
        if has < needs * CUT_OFF:
            return f"{name} is cut off: {has} of the {needs} px it needs can be seen"
    return ""


def play_pen(
    changes: Path,
    checkouts: Mapping[str, Path],
    graph: Path | None = None,
    voices: Mapping[str, Any] | None = None,
):
    """A main window that says PLAY-PEN, over these proposed changes and the demo graph, or the
    one in the file ``graph``. ``voices``: ``voices``, ``voice_order``, ``speech_rate`` and
    ``speech_delay`` for its settings (none: the computer's own voice)."""
    import dataclasses

    from graphkit_core.settings.store import Settings
    from graphkit_core.source_config import BUILTIN, Start

    from qt_graphkit_app.main import MainWindow

    entry = dataclasses.replace(
        BUILTIN["demo"], checkouts=dict(checkouts), changes=changes, scripts=SCRIPT.parent
    )
    if graph is not None:
        source, ids = read_graph(graph)
        entry = dataclasses.replace(
            entry,
            factory=lambda: source,
            start=Start(seeds=ids),
            describe=source.describe,
            scripts=graph.parent / "scripts",
        )
    kept = Settings(author="Play-pen", play_pen=True, work_items_dir=str(changes.parent / "items"))
    if voices:
        kept = dataclasses.replace(kept, **voices)
    window = MainWindow({"demo": entry}, llms={}, settings=kept)
    window.resize(1600, 1000)
    return window


def run_test(
    window,
    script,
    each: Callable[[str], None] = lambda step: None,
    advance: str = "",
    saw: Callable[[str], None] | None = None,
    strict: bool = False,
    folder: Path = SCRIPT.parent,
):
    """Run ``script`` in ``window``, with its presenter's window open; ``each(step)`` after each
    step was entered (for pictures). ``advance``: how it goes on (D59), without the time for
    reading. ``saw``, ``strict``: the stand-in's. ``folder``: where the script is, with the
    perspectives that come with it."""
    from graphkit_core.sequence.run import ScriptRun
    from qt_graphkit._qt import QtCore, QtWidgets

    presenters = window.presenters
    window.guide_display.glide_ms = 60
    person = StandIn(window, saw, strict)
    window.scripts.add_perspectives(folder)
    # the graph fades in, so slowly that two looks close together are the same: a second apart
    display, seen, end = window.guide_display, None, time.monotonic() + 10
    while time.monotonic() < end:
        now = display.look("graph")
        if seen is not None and not display.differ(seen, now):
            break
        seen, later = now, time.monotonic() + 1
        while time.monotonic() < later:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.01)
    run = window.scripts.run = ScriptRun(script, window.guide_display.guide, person)
    run.hurry = 0.02
    if advance:
        run.set_advance(advance)
    presenters.open()
    run.watch(lambda what: each(run.cursor.at) if what == "step" else None)
    run.next()
    end = time.monotonic() + LIMIT
    while not run.ended and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
        # what was put away goes, as in the app's own loop
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        time.sleep(0.005)
    if not run.ended:
        run.finish("The time was over")
    return run


def read_voices(path: Path, order: str = "") -> dict[str, Any]:
    """From the settings file ``path`` (only read): its voices, the order to try them in and the
    pace, keeping only the voices named in ``order`` ("a,b"; "": its own order)."""
    from graphkit_core.settings.store import load_settings

    found = load_settings(Path(path).expanduser())
    names = [n.strip() for n in order.split(",") if n.strip()] or list(found.voices_in_order())
    voices = {n: found.voices[n] for n in names if n in found.voices}
    return {
        "voices": voices,
        "voice_order": tuple(voices),
        "speech_rate": found.speech_rate,
        "speech_delay": found.speech_delay,
    }


def use_recordings(window, folder: Path) -> None:
    """The window's voices keep their recordings in ``folder``, and find there what is made."""
    from graphkit_core.talk import Recordings

    window.recordings = Recordings(folder.expanduser(), window.recordings.max_bytes)
    speaker = window.guide_display.guide.talk.speaker
    speaker.connect(speaker.after, window.recordings, speaker.player)


def said_by_the_voice(window, script, folder: Path, hearing: str = "") -> tuple[bool, list[str]]:
    """Whether the first voice of the window's settings said every line of ``script``, and the
    report. The recordings are kept in ``folder``. Nothing sounds."""
    from graphkit_core.talk import Recordings, Speaker
    from graphkit_core.talk.proof import NoSound, prove, report, server

    speaker = Speaker()
    speaker.connect(None, Recordings(folder.expanduser()), NoSound())
    settings = window.settings
    speaker.set_voices(settings.voices, settings.voices_in_order())
    lines = window.scripts.lines_of(script).lines
    proofs = prove(speaker, lines, server(hearing) if hearing else None)
    good = bool(proofs) and not any(p.why for p in proofs)
    return good, report(proofs, speaker.title(speaker.first), bool(hearing))


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="script_check",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("script", nargs="?", type=Path, default=SCRIPT, help="a guide script")
    ap.add_argument("--open", action="store_true", help="present it in windows you can see")
    ap.add_argument("--graph", type=Path, help="a small graph to show (as in examples/modules)")
    ap.add_argument("--changes", type=Path, help="a folder of proposed changes (a copy is used)")
    ap.add_argument(
        "--checkout", action="append", default=[], metavar="NAME=PATH", help="read only"
    )
    ap.add_argument(
        "--continuous", action="store_true", help="steps go on by themselves where they may"
    )
    ap.add_argument("--picture", type=Path, help="save the presenter's window at the end (PNG)")
    ap.add_argument(
        "--answers", type=Path, help="a folder for the answers (default: answers beside the script)"
    )
    ap.add_argument("--voices", type=Path, help="a settings file to read the voices from")
    ap.add_argument(
        "--voice-order", default="", help="the voices to use, first to last, by name (a,b)"
    )
    ap.add_argument("--recordings", type=Path, help="a folder that keeps what the voices record")
    ap.add_argument(
        "--hearing", metavar="HOST[:PORT]", help="a speech server to hear the voice back (--screen)"
    )
    ap.add_argument(
        "--screen", type=size, metavar="WxH", help="rehearse it in an invisible desktop this large"
    )
    ap.add_argument(
        "--pictures", type=Path, help="a folder for the window's pictures at each step (--screen)"
    )
    ap.add_argument("--inside", type=Path, help=argparse.SUPPRESS)  # the desktop is there already
    args = ap.parse_args(argv)
    if args.screen and args.open:
        ap.error("--screen rehearses it where nobody sees it, --open presents it: give one")
    if args.pictures and not args.screen:
        ap.error("--pictures goes with --screen")
    if args.hearing and not (args.screen and args.voices):
        ap.error("--hearing goes with --screen and --voices")
    if args.recordings and not args.voices:
        ap.error("--recordings goes with --voices")
    return args


def size(text: str) -> tuple[int, int]:
    """``2560x1440``."""
    if not (found := re.fullmatch(r"(\d{3,5})x(\d{3,5})", text)):
        raise argparse.ArgumentTypeError(f"a screen is given as 2560x1440, not {text!r}")
    return int(found[1]), int(found[2])


def rehearse(argv: list[str], screen: tuple[int, int]) -> int:
    """This same command in an invisible desktop of its own, which reads and writes none of the
    person's desktop settings; the app in it still has their fonts, as when it is presented."""
    if (kwin := shutil.which(KWIN)) is None:
        print(f"--screen needs {KWIN}, which is not on this computer: nothing was tested.")
        return 3
    folder = Path(tempfile.mkdtemp(prefix="rehearsal-"))
    try:
        (folder / "run").mkdir(mode=0o700)
        inside = [sys.executable, "-m", "qt_graphkit_app.script_check", *argv]
        inside += ["--inside", str(folder)]
        own = os.environ.get("XDG_CONFIG_HOME")
        back = f"export XDG_CONFIG_HOME={shlex.quote(own)}" if own else "unset XDG_CONFIG_HOME"
        start = folder / "start.sh"
        start.write_text(f"#!/bin/sh\n{back}\nexec {shlex.join(inside)}\n", encoding="utf-8")
        start.chmod(0o700)
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env |= {
            "XDG_RUNTIME_DIR": str(folder / "run"),
            "XDG_CONFIG_HOME": str(folder / "config"),
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path={folder / 'run' / 'none'}",
            "QT_QPA_PLATFORM": "wayland",
        }
        wide, high = map(str, screen)
        cmd = [kwin, "--virtual", "--no-lockscreen", "--width", wide, "--height", high]
        cmd += ["--socket", "rehearsal", "--exit-with-session", str(start)]
        with open(folder / "kwin.log", "w+", encoding="utf-8") as log:
            try:
                subprocess.run(cmd, env=env, stdout=log, stderr=log, timeout=2 * LIMIT, check=False)
            except subprocess.TimeoutExpired:
                pass  # said below: it left no result
            if (folder / DONE).is_file():
                code, _, said = (folder / DONE).read_text(encoding="utf-8").partition("\n")
                print(said)
                return int(code)
            log.seek(0)
            print("\n".join(log.read().splitlines()[-30:]))
        print("The rehearsal did not get to its end: nothing is known about the script.")
        return 3
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    if args.screen and args.inside is None:
        return rehearse(list(sys.argv[1:] if argv is None else argv), args.screen)
    folder = Path(tempfile.mkdtemp(prefix="play-pen-"))
    try:
        isolate(folder, hidden=not args.open and not args.screen)
        return _run(args, folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _run(args: argparse.Namespace, folder: Path) -> int:
    from graphkit_core.sequence.advance import CONTINUOUS
    from graphkit_core.sequence.script import ScriptError, load_script

    try:
        script = load_script(args.script)
    except ScriptError as exc:
        print(exc, file=sys.stderr)
        return 2
    changes, checkouts = make_example(folder / "example")
    if args.changes is not None:
        changes = folder / "changes"
        ignore = shutil.ignore_patterns("reviews")
        shutil.copytree(args.changes.expanduser(), changes, ignore=ignore)
    for one in args.checkout:
        name, _, path = one.partition("=")
        checkouts[name] = Path(path).expanduser()

    import qt_graphkit._qt  # noqa: F401  (before anything else that loads Qt)
    from qt_graphkit._qt import QtWidgets

    import qt_graphkit_app.main as app_main

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    if not args.open:
        app_main.system_voice = app_main.system_player = Silence
    voices = read_voices(args.voices, args.voice_order) if args.voices else None
    window = play_pen(changes, checkouts, args.graph, voices)
    if args.open or args.screen:
        window.showMaximized()
    else:
        window.show()
    window.open_source("demo")
    if args.open:
        window.scripts.answers_to = (args.answers or args.script.parent / "answers").expanduser()
        window.presenters.open()
        window.scripts.open(args.script)
        if args.recordings is not None:
            use_recordings(window, args.recordings)
        if voices:
            window.scripts.prepare(script)  # every line recorded ahead, in the background
        if args.continuous:
            window.scripts.set_advance(CONTINUOUS)
        code = app.exec()  # the choices go with the folder of this run: said here
        for name, key in window.guide_display.options.all().items():
            print(f"Picked at the end: {name} = {key}")
        return code
    if args.screen:
        return _rehearsed(args, window, script, folder)
    advance = CONTINUOUS if args.continuous else ""
    run = run_test(window, script, advance=advance, folder=args.script.parent)
    print("\n".join(run.report()))
    print(run.strip().says)
    if args.picture is not None:
        window.presenters.shown.grab().save(str(args.picture))
    failed = any(r.state == "failed" for r in run.results.values())
    window.close()
    return 1 if failed or run.ended != "Finished" else 0


def words_in_the_box(window, step, picture=lambda what: None) -> list[str]:
    """The step as it is with a voice: its words in the callout, some of them lit. The stand-in
    hears no voice, so they are only put there for a picture."""
    from graphkit_core.talk.emphasis import FULL, NEXT, TRAIL

    display, wrong = window.guide_display, []
    box = display.speaking_box
    if not step.spoken or not box.isVisible():
        return wrong
    box.speak(step.spoken, True, display.guide.talk.speaker.who() or "Guide")
    display._place_callout()
    display.leader.settle()
    found = [m.span() for m in re.finditer(r"\S+", step.spoken)][2:7]
    levels = (*reversed(TRAIL), FULL, NEXT)
    box.words.spoken.light([(*at, much) for at, much in zip(found, levels, strict=False)])
    box.mark.follow(0.8)
    picture("voice")
    target = display._rect(step.target) if step.target not in WHOLE else None
    if target is not None and box.geometry().intersects(target):
        wrong.append(f"{step.name}: with the voice's words the callout covers {step.target}")
    if not window.rect().contains(box.geometry()):
        wrong.append(f"{step.name}: with the voice's words the callout is cut off")
    if not box.voice.rect().contains(box.mark.geometry()):
        wrong.append(f"{step.name}: the voice's mark is cut off")
    if box.words.document().size().height() > box.words.height() + 1:
        wrong.append(f"{step.name}: the voice's words are more than the callout can show")
    box.mark.follow(0.0)
    box.speak("", False)
    display._place_callout()
    return wrong


def box_that_strays(window, step, picture=lambda what: None) -> list[str]:
    """Whether the box stands as its rules say (D103): over nothing in scope, near enough, and with
    a line to its target; as it is, and shrunk by the person. ``picture`` also of the zones."""
    from graphkit_core.screen_map import apart, area, shared
    from qt_graphkit.widgets.pointing import drawn

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display._at) or not box.isVisible():
        return wrong

    def look(form: str) -> None:
        now = leader.measure(display._at)
        at, focus = leader.at, now.focus
        for r in (*now.scope, *([] if focus is None or now.large else [focus])):
            if shared(at, r) > 0:
                wrong.append(
                    f"{step.name}: {form}, the box covers {shared(at, r)} px of what is meant"
                )
        # looked at apart from the map: a card that is not on it would else go unnoticed
        name = (display._at or "").partition("/")[0]
        card = display._widget(name) if name.startswith("card:") else None
        if card is not None:
            if box.geometry().intersects(display._rect(name)):
                wrong.append(f"{step.name}: {form}, the box covers the card of its target")
            order = window.children()
            if card in order and order.index(card) > order.index(leader.tether):
                wrong.append(f"{step.name}: {form}, the card lies over the line")
        if focus is None or now.large:
            return
        if not leader.tether.isVisible():
            wrong.append(f"{step.name}: {form}, no line leads to {step.target}")
        (x, y), (x2, y2) = leader.line(drawn(at), drawn(focus))
        long = ((x - x2) ** 2 + (y - y2) ** 2) ** 0.5 / now.inch
        if not NEAR[0] <= long <= NEAR[1]:
            wrong.append(f"{step.name}: {form}, its line is {long:.1f} inches long")
        if apart(at, focus) == 0 or area(at) == 0:
            wrong.append(f"{step.name}: {form}, the box touches {step.target}")

    look("full")
    if step.spoken:
        box.speak(step.spoken, True, display.guide.talk.speaker.who() or "Guide")
        display._place_callout()
        leader.settle()
        look("with the voice's words")
        box.shrink.click()
        leader.settle()
        if not box.small:
            wrong.append(f"{step.name}: the box does not shrink")
        for loud in (0.2, 0.7, 1.0, 0.5, 0.8, 0.3):  # a moment of a voice, for the picture
            box.bars.bars.levels.append(loud)
        look("shrunk")
        picture("small")
        box.grow.click()
        box.speak("", False)
        display._place_callout()
        leader.settle()
    leader.show_zones(True)
    picture("zones")
    leader.show_zones(False)
    return wrong


def labels_that_fail(window, step) -> list[str]:
    """The labels of a step's secondary targets, and the veil over the rest (D104). The first that
    came with this step and has a check box is ticked: it goes, and the others stay where they are.
    One that stands from step to step is left, for it is not about this one."""
    from graphkit_core.speaking_box.referred import STANDING
    from qt_graphkit._qt import QtWidgets

    display, wrong = window.guide_display, []
    referred, box = display.leader.referred, display.speaking_box
    if not display.leader.leads(display._at) or not box.isVisible():
        return wrong
    also = [a for a in referred.around.also if a.target not in referred.known]
    level = display.leader.referred.veil.level
    means = referred.names() and step.dim != 0
    if bool(level) != bool(means):
        wrong.append(f"{step.name}: the rest is dimmed by {level}")
    labels = list(referred.labels)
    if len(labels) != len(also):
        wrong.append(f"{step.name}: {len(labels)} labels for {len(also)} secondary targets")
    for i, label in enumerate(labels):
        at, name = label.geometry(), label.also.target
        others = [box.geometry(), *(x.geometry() for x in labels[:i])]
        others += [r for r in (display._rect(display._at or ""), display._rect(name)) if r]
        if not all(p.isVisible() for p in label.parts):
            wrong.append(f"{step.name}: the label for {name}, its line or its light is not shown")
        if not window.rect().contains(at) or any(at.intersects(r) for r in others):
            wrong.append(f"{step.name}: the label for {name} has no place of its own")
        if short_of_room(label):
            wrong.append(f"{step.name}: the label for {name} is cut off")
    own = {a.target for a in step.also}
    own = [x for x in labels if x.also.target in own and x.also.kind != STANDING and x.also.ticks]
    if first := next(iter(own), None):
        labels.remove(first)
        stood = [x.pos() for x in labels]
        first.tick.click()
        end = time.monotonic() + 2
        while first in referred.labels and time.monotonic() < end:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.01)
        if referred.labels != labels or [x.pos() for x in referred.labels] != stood:
            wrong.append(f"{step.name}: a tick does not take the first label away, and only that")
        referred.veil.settle()
    return wrong


def lines_that_fail(window, step) -> list[str]:
    """The line of the box and that of each label (D108): it leaves at one of the places the person
    picked, runs over neither the box nor a label nor the options, and its bracket lies along the
    edge that it meets: the whole of it, or the part that ``lines.bracket`` gives a row."""
    import math

    from graphkit_core.speaking_box.lines import BRACKET, bracket, starts
    from qt_graphkit.widgets.pointing import plain

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display._at) or not box.isVisible():
        return wrong
    referred, lines = leader.referred, []
    rect = display._rect(display._at) if display._at else None
    if leader.tether.isVisible() and rect is not None:
        lines.append(("the box", leader.tether, box.geometry(), rect))
    for label in referred.labels:
        rect = display._rect(label.also.target)
        if label.line.isVisible() and rect is not None:
            lines.append((f"the label for {label.also.target}", label.line, label.geometry(), rect))
    solid = [box.geometry(), *(x.geometry() for x in referred.labels)]
    if referred.bubble.isVisible():
        solid.append(referred.bubble.geometry())
    for who, tether, home, rect in lines:
        start, tip = leader.line(home, rect)
        drawn_from = round(tether.start.x()), round(tether.start.y())
        if drawn_from != start or start not in starts(plain(home), leader.how()):
            wrong.append(f"{step.name}: the line of {who} does not leave it where it should")
        (x, y), (x2, y2) = start, tip
        on_it = [(x + (x2 - x) * i / 40, y + (y2 - y) * i / 40) for i in range(1, 40)]
        for r in solid:
            inside = r.adjusted(1, 1, -1, -1)
            if r != home and any(inside.contains(round(px), round(py)) for px, py in on_it):
                wrong.append(f"{step.name}: the line of {who} runs over the box or what is at it")
                break
        if tether.end == BRACKET and not tether._bracket.isNull():
            long = math.dist(*bracket(tip, plain(rect), tether.span))
            if abs(tether._bracket.length() - long) > 1:
                wrong.append(f"{step.name}: the bracket of {who} does not lie along its edge")
    return wrong


def options_that_fail(window, step, picture=lambda what: None) -> list[str]:
    """The options that fold out of the box (D105): the bubble has a place of its own, each option
    can be picked, and the box comes back to where it was when it shows how it goes. What was
    picked before is picked again."""
    from qt_graphkit._qt import QtWidgets
    from qt_graphkit.widgets.referred import TOURS

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    bubble, choices = leader.referred.bubble, display.options
    if not step.options or not leader.leads(display._at) or not box.isVisible():
        return wrong
    leader.settle()
    if not bubble.isVisible():
        return [f"{step.name}: the options do not fold out"]
    at = bubble.geometry()
    others = [box.geometry(), *(x.geometry() for x in leader.referred.labels)]
    if step.target not in WHOLE and (rect := display._rect(step.target)) is not None:
        others.append(rect)
    if not window.rect().contains(at) or any(at.intersects(r) for r in others):
        wrong.append(f"{step.name}: the options have no place of their own")
    if text := short_of_room(bubble.inside):
        wrong.append(f"{step.name}: {text} in the options is cut off")
    if at.width() < bubble.inside.width() or at.height() < bubble.inside.height():
        wrong.append(f"{step.name}: the options are cut off")
    picture("options")

    def goes(button) -> None:  # it goes away and comes back, once or twice
        home = box.geometry()
        button.click()
        end = time.monotonic() + 5
        while leader.moving and time.monotonic() < end:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.005)
        leader.settle()
        if leader.moving or box.geometry() != home or not bubble.isVisible():
            wrong.append(f"{step.name}: the box does not come back when it shows how it goes")

    for name, row in list(bubble.buttons.items()):
        before = choices.now(name)
        for key in [*row, before]:
            row[key].click()
            if choices.now(name) != key or not row[key].isChecked():
                wrong.append(f"{step.name}: {name}, the option {key} cannot be picked")
        if not bubble.compare[name].isEnabled():
            wrong.append(f"{step.name}: {name}, the last two cannot be compared")
    if bubble.show_me is not None:
        goes(bubble.compare[next(n for n in bubble.buttons if n in TOURS)])
        goes(bubble.show_me)
        picture("next-round")
    asked = list(bubble.buttons)
    bubble.settled[asked[0]].click()
    leader.settle()
    if asked[0] in bubble.buttons or asked[1:] != list(bubble.buttons)[: len(asked) - 1]:
        wrong.append(f"{step.name}: {asked[0]} is still asked once it is settled")
    picture("settled")
    referred = leader.referred
    referred._again()
    leader.settle()
    if list(bubble.buttons) != asked:
        wrong.append(f"{step.name}: the settled options are not asked again")
    return wrong


def path_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """The scriptpath in the main window (D105), where it is shown: it stands clear, shows what it
    covers, and comes back under a mouse that rests on it."""
    from graphkit_core.see_through import RESTS
    from qt_graphkit._qt import QtCore

    panel, wrong = window.path_panel, []
    if not panel.isVisible():
        return wrong
    mouse, panel.mouse = panel.mouse, lambda: QtCore.QPoint(-9999, -9999)
    panel._timer.stop()  # only the looks below count
    kept, display = panel.floats.to_json(), window.guide_display
    try:
        wrong += fold_that_fails(window, step, picture)
        panel.pin(True)
        panel.settle()
        display.leader.settle()
        at = panel.geometry()
        if not window.rect().contains(at) or at.intersects(window.bottom_bar.geometry()):
            wrong.append(f"{step.name}: the scriptpath has no place of its own")
        if panel.inside.sizeHint().height() > panel.height() + 1:
            wrong.append(f"{step.name}: the scriptpath is cut off")
        for part in (display.speaking_box, *display.leader.referred.parts):
            if part.isVisible() and part.geometry().intersects(at):
                wrong.append(f"{step.name}: {part.objectName()} stands on the scriptpath")
        if step.target == "scriptpath" and panel.through:
            wrong.append(f"{step.name}: the scriptpath is spoken of, and cannot be read")
        if panel.through:
            picture("see-through")
            panel.mouse = lambda: panel.mapToGlobal(panel.rect().center())
            panel.settle()
            if not panel.through:
                wrong.append(f"{step.name}: a mouse that passes by brings the scriptpath back")
            clock, panel.clock = panel.clock, lambda: time.monotonic() + RESTS + 0.1
            panel.settle()
            panel.clock = clock
            if panel.through:
                wrong.append(f"{step.name}: the mouse does not bring the scriptpath back")
            picture("brought-back")
            wrong += moves_that_fail(window, step, picture)
    finally:
        panel.restore(kept)
        panel.settle()
        display.room_changed()
        display.leader.settle()
        panel.mouse = mouse
        panel._timer.start()
    return wrong


def fold_that_fails(window, step, picture) -> list[str]:
    """The scriptpath folded to a bar (D107): it is whole and says the step, a mouse that rests on
    it opens it around the mouse, and it folds when that has left."""
    from graphkit_core.see_through import LEAVES, RESTS
    from qt_graphkit._qt import QtCore

    panel, wrong = window.path_panel, []
    away, mouse, clock = QtCore.QPoint(-9999, -9999), panel.mouse, panel.clock
    now = time.monotonic()

    def look(spot, later: float) -> None:
        nonlocal now
        now += later
        panel.mouse, panel.clock = lambda: spot, lambda: now
        panel.settle()

    try:
        panel.pin(False)
        look(away, 0)
        bar, folded = panel.geometry(), panel.folded
        if panel.unfolded or not window.rect().contains(bar):
            return [f"{step.name}: the scriptpath does not fold to a bar in the window"]
        if text := short_of_room(folded):
            wrong.append(f"{step.name}: {text} in the folded scriptpath is cut off")
        strip = panel.control.strip.track.strip()
        if folded.step.text() != f"step {strip.number} [{len(strip.marks)}]":
            wrong.append(f"{step.name}: the folded scriptpath says {folded.step.text()}")
        for part in (
            window.guide_display.speaking_box,
            *window.guide_display.leader.referred.parts,
        ):
            if part.isVisible() and part.geometry().intersects(bar):
                wrong.append(f"{step.name}: {part.objectName()} stands on the folded scriptpath")
        picture("bar")
        spot = folded.step.mapToGlobal(folded.step.rect().center())
        look(spot, 0.1)
        if panel.unfolded:
            wrong.append(f"{step.name}: a mouse that passes by opens the scriptpath")
        look(spot, RESTS + 0.1)
        if not panel.unfolded:
            wrong.append(f"{step.name}: the resting mouse does not open the scriptpath")
        look(away, 0.1)
        look(away, LEAVES + 0.1)
        if panel.unfolded or panel.geometry() != bar:
            wrong.append(f"{step.name}: the scriptpath does not fold again as it was")
    finally:
        panel.mouse, panel.clock = mouse, clock
    return wrong


def drag_that_fails(window, step, picture=lambda what: None) -> list[str]:
    """The box is dragged across the window with all that is open at it (D107): all goes along,
    stays in the window and apart from each other, and the box stays where it was put."""
    from qt_graphkit._qt import QtCore

    display, wrong = window.guide_display, []
    leader, box = display.leader, display.speaking_box
    if not leader.leads(display._at) or not box.isVisible() or not leader.grab():
        return wrong
    home, room = box.pos(), window.rect()
    left = box.geometry().center().x() > room.center().x()
    to = QtCore.QPoint(room.width() // (5 if left else 2), room.height() // 3)
    parts = [box, *(p for p in leader.referred.parts if p.isVisible())]
    for share in (0.25, 0.5, 0.75, 1.0):
        was, stood = [p.pos() for p in parts], box.pos()
        leader.drag(home + (to - home) * share)
        if any(p.pos() - q != box.pos() - stood for p, q in zip(parts, was, strict=True)):
            wrong.append(f"{step.name}: not all that is open goes along with the box")
    leader.drop()
    leader.settle()
    there = box.pos()
    display.room_changed()
    leader.settle()
    if box.pos() != there:
        wrong.append(f"{step.name}: the box does not stay where it was put")
    seen = [p for p in (box, *leader.referred.parts) if p.isVisible()]
    if len(seen) != len(parts):
        wrong.append(f"{step.name}: something at the box is gone after it was dragged")
    for i, p in enumerate(seen):
        others = [q.geometry() for q in seen[:i]]
        if not room.contains(p.geometry()) or any(p.geometry().intersects(r) for r in others):
            wrong.append(f"{step.name}: {p.objectName()} has no place of its own after the drag")
    picture("dragged")
    leader._put = False  # back to where it stands by itself
    display._place_callout()
    leader.settle()
    return wrong


def moves_that_fail(window, step, picture) -> list[str]:
    """What the mouse does with the scriptpath (D106): it is scaled, its options open, each depth
    is shown; then it is as before."""
    from qt_graphkit._qt import QtCore, QtWidgets

    panel, wrong = window.path_panel, []
    kept, choices = panel.floats.to_json(), window.guide_display.options
    depth, away = choices.now("depth"), lambda: QtCore.QPoint(-9999, -9999)
    for steps, what in ((4, "larger"), (-8, "smaller")):
        panel.scale(steps)
        for _ in range(4):  # its parts get their places one after the other
            QtWidgets.QApplication.processEvents()
        panel.settle()
        at, strip = panel.geometry(), panel.control.strip
        moves = sorted((b.geometry() for b in strip.buttons.values()), key=lambda r: r.x())
        inside = QtCore.QRect(QtCore.QPoint(0, 0), strip.moves.size())
        crossed = any(a.intersects(b) for a, b in zip(moves, moves[1:], strict=False))
        if crossed or not all(inside.contains(r) for r in moves):
            wrong.append(f"{step.name}: the scriptpath's buttons have no room when it is {what}")
        if not window.rect().contains(at) or panel.inside.sizeHint().height() > at.height() + 1:
            wrong.append(f"{step.name}: the scriptpath is cut off when it is {what}")
        picture(what)
    panel.restore(kept)
    panel.turn_options()
    panel.settle()
    options = panel.options
    at = options.geometry()
    if not window.rect().contains(at) or at.intersects(panel.geometry()):
        wrong.append(f"{step.name}: the options of the scriptpath have no place of their own")
    if text := short_of_room(options.inside):
        wrong.append(f"{step.name}: {text} in the options of the scriptpath is cut off")
    picture("its-options")
    for key in ("front", "behind", depth):
        options.buttons["depth"][key].click()
        panel.mouse = away
        panel.settle()
        if choices.now("depth") != key:
            wrong.append(f"{step.name}: the scriptpath cannot be {key}")
        picture(f"depth-{key}")
    options.hide()
    return wrong


def short_of_room(part) -> str:
    """The first text in this part that has less room than it needs, if any."""
    from qt_graphkit._qt import QtWidgets

    for w in part.findChildren(QtWidgets.QWidget):
        if w.width() < w.sizeHint().width() or not part.rect().contains(w.geometry()):
            return w.text()
    return ""


def _rehearsed(args: argparse.Namespace, window, script, folder: Path) -> int:
    """In the invisible desktop: the test, with pictures, and what only shows there."""
    from graphkit_core.sequence.answers import AnswerLog
    from qt_graphkit._qt import QtWidgets

    end = time.monotonic() + 10  # the desktop gives it its size in its own time
    wide, high = args.screen

    def fills() -> bool:  # but for the desktop's own title bar
        return window.width() == wide and high - TITLE_BAR <= window.height() <= high

    while not fills() and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.01)
    said = []

    def broke(kind, exc, trace) -> None:  # in the window: the person would see it stand still
        said.append("".join(traceback.format_exception(kind, exc, trace)).rstrip())
        if window.scripts.run is not None:
            window.scripts.run.finish("Broken")

    sys.excepthook = broke
    if not fills():
        said.append(f"the window is {window.width()}x{window.height()}, not the whole screen")
    if quiet := script.silent():
        said.append(f"nothing is said to change where one presses: {', '.join(quiet)}")
    said += uncaught(script)
    count, last = 0, ""

    def picture(what: str) -> None:
        nonlocal count
        if args.pictures is not None:
            count += 1
            window.grab().save(str(args.pictures / f"{count:02}-{what}.png"))
            if (beside := window.presenters.shown) is not None:
                beside.grab().save(str(args.pictures / f"{count:02}-{what}-presenter.png"))

    def seen(what: str) -> None:
        picture(f"{last}-{what}")
        if what == "asked" and args.voices:
            at = script.step(last)
            said.extend(words_in_the_box(window, at, lambda how: picture(f"{last}-{how}")))
            said.extend(box_that_strays(window, at, lambda how: picture(f"{last}-{how}")))
        if what == "asked":
            at, more = script.step(last), lambda how: picture(f"{last}-{how}")
            said.extend(lines_that_fail(window, at))
            said.extend(drag_that_fails(window, at, more))
            said.extend(options_that_fail(window, at, more))
            said.extend(path_that_fails(window, at, more))
            said.extend(labels_that_fail(window, at))
            if at.also:
                picture(f"{last}-got-one")

    def entered(step: str) -> None:
        nonlocal last
        if last and step != last:
            picture(f"{last}-after")
        last = step

    if args.pictures is not None:
        args.pictures.mkdir(parents=True, exist_ok=True)
        for old in args.pictures.glob("[0-9][0-9]-*.png"):  # of the last rehearsal
            old.unlink()
    # the answer box is there, as when it is presented (the stand-in types nothing)
    window.scripts.answers = AnswerLog(folder / "answers.jsonl", script, args.script.name)
    run = run_test(
        window,
        script,
        each=entered,
        saw=seen,
        strict=True,
        folder=args.script.parent,
    )
    picture(f"{last}-after")
    wrong = bool(said) or any(r.state == "failed" for r in run.results.values())
    wrong = wrong or run.ended != "Finished"
    if args.voices:
        kept = args.recordings or folder / "recordings"
        good, told = said_by_the_voice(window, script, kept, args.hearing or "")
        wrong = wrong or not good
        said += told
    said += [*run.report(), run.strip().says]
    window.close()
    result = args.inside / "result"  # whole, before it is there under its name
    result.write_text(f"{int(wrong)}\n" + "\n".join(said), encoding="utf-8")
    result.replace(args.inside / DONE)
    return int(wrong)


if __name__ == "__main__":
    raise SystemExit(main())
