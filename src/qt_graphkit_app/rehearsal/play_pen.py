"""The play-pen of a rehearsal (unit 9): a main window that says PLAY-PEN, over the made-up proposed
change or a small graph from a file, with the app's settings, state and data in a folder of its
own. Nothing of the person's is read for writing, and nothing of theirs is written.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

EXAMPLES = Path(__file__).resolve().parents[3] / "examples"
SCRIPT = EXAMPLES / "scripts" / "proposed-change.toml"
CHANGE = EXAMPLES / "proposed-change"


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


def play_pen(
    changes: Path,
    checkouts: Mapping[str, Path],
    graph: Path | None = None,
    voices: Mapping[str, Any] | None = None,
):
    """A main window that says PLAY-PEN, over these proposed changes and the demo graph, or the
    one in the file ``graph``. A draft of an axis beside that file (``*.draft.yaml``) is opened in
    the outline panel, as a copy. ``voices``: ``voices``, ``voice_order``, ``speech_rate`` and
    ``speech_delay`` for its settings (none: the computer's own voice)."""
    import dataclasses

    from graphkit_core.outline.file import DRAFT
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
    for draft in sorted(graph.parent.glob(f"*{DRAFT}")) if graph is not None else ():
        copy = changes.parent / "drafts" / draft.name  # what is done to it is done to a copy
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(draft, copy)
        window.outline.open(copy)
    return window


__all__ = [
    "CHANGE",
    "EXAMPLES",
    "SCRIPT",
    "Silence",
    "isolate",
    "make_example",
    "play_pen",
    "read_graph",
]
