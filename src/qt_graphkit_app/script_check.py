"""Try a guide script in a play-pen, or run it as a test (D49, proposed).

    python -m qt_graphkit_app.script_check                     a hidden test of the example
    python -m qt_graphkit_app.script_check --open              the same, presented in two windows
    python -m qt_graphkit_app.script_check my.toml --graph FILE      over a small graph from a file
    python -m qt_graphkit_app.script_check my.toml --changes DIR --checkout NAME=PATH
    python -m qt_graphkit_app.script_check my.toml --open --voices SETTINGS --voice-order NAME

Both use a play-pen of their own: a new folder with copies of the proposed changes and with the
app's settings, state and data, which is deleted at the end. Nothing of the person's is written.

**Presented** (``--open``), the presenter's window takes the answer to each step's question; the
answers are kept outside the play-pen, in ``--answers`` (a folder; by default ``answers`` beside the
script). ``--voices`` reads the voices of a settings file (only read: ``voices``, ``voice_order``,
``speech_rate``), ``--voice-order`` keeps only the voices named (this computer's own voice is
always the last), and the lines are recorded ahead, so the voice does not wait.

**The test** is hidden, makes no sound, and has a stand-in for the person (``StandIn``), which
accepts the start, presses Next and what a step waits for, and gives the verdict the script names.
It refuses a window that is not a play-pen, and the app itself has no way to it. It ends with 1 if a
step failed.
"""

# ruff: noqa: E402  (the environment is set before Qt and the app are loaded)
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"
SCRIPT = EXAMPLES / "scripts" / "proposed-change.toml"
CHANGE = EXAMPLES / "proposed-change"
LIMIT = 120.0  # seconds for a whole test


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
    into no widget."""

    def __init__(self, window) -> None:
        if not window.settings.play_pen:
            raise ValueError("a script is tested in a play-pen only")
        self.display = window.guide_display

    def start(self) -> None:
        self.display.choose("Start")

    def act(self, step) -> None:
        if step.wait == "press":
            self.display.press(step.target)  # by the hand: it stands in for the person
        elif step.wait == "verdict":
            if not step.test_press:
                raise ValueError("a verdict is awaited, and test_press does not say which")
            self.display.press(step.test_press)
        else:
            self.display.choose("Next")


def play_pen(
    changes: Path,
    checkouts: Mapping[str, Path],
    graph: Path | None = None,
    voices: Mapping[str, Any] | None = None,
):
    """A main window that says PLAY-PEN, over these proposed changes and the demo graph, or the
    one in the file ``graph``. ``voices``: ``voices``, ``voice_order`` and ``speech_rate`` for
    its settings (none: the computer's own voice)."""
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


def run_test(window, script, each: Callable[[str], None] = lambda step: None, advance: str = ""):
    """Run ``script`` in ``window``, with its presenter's window open; ``each(step)`` after each
    step was entered (for pictures). ``advance``: how it goes on (D59), without the time for
    reading."""
    from graphkit_core.sequence.run import ScriptRun
    from qt_graphkit._qt import QtWidgets

    presenters = window.presenters
    window.guide_display.glide_ms = 60
    run = window.scripts.run = ScriptRun(script, window.guide_display.guide, StandIn(window))
    run.hurry = 0.02
    if advance:
        run.set_advance(advance)
    presenters.open()
    run.watch(lambda what: each(run.cursor.at) if what == "step" else None)
    run.next()
    end = time.monotonic() + LIMIT
    while not run.ended and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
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
    }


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
    ap.add_argument("--voices", type=Path, help="a settings file to read the voices from (--open)")
    ap.add_argument(
        "--voice-order", default="", help="the voices to use, first to last, by name (a,b)"
    )
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    folder = Path(tempfile.mkdtemp(prefix="play-pen-"))
    try:
        isolate(folder, hidden=not args.open)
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
    voices = read_voices(args.voices, args.voice_order) if args.open and args.voices else None
    window = play_pen(changes, checkouts, args.graph, voices)
    if args.open:
        window.showMaximized()
    else:
        window.show()
    window.open_source("demo")
    if args.open:
        window.scripts.answers_to = (args.answers or args.script.parent / "answers").expanduser()
        window.presenters.open()
        window.scripts.open(args.script)
        if voices:
            window.scripts.prepare(script)  # every line recorded ahead, in the background
        if args.continuous:
            window.scripts.set_advance(CONTINUOUS)
        return app.exec()
    run = run_test(window, script, advance=CONTINUOUS if args.continuous else "")
    print("\n".join(run.report()))
    print(run.strip().says)
    if args.picture is not None:
        window.presenters.shown.grab().save(str(args.picture))
    failed = any(r.state == "failed" for r in run.results.values())
    window.close()
    return 1 if failed or run.ended != "Finished" else 0


if __name__ == "__main__":
    raise SystemExit(main())
