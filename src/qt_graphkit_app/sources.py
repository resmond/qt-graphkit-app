"""Sources the app offers in its Source menu: the built-in demo plus those in a local config.

The config is the user's own file, never in a repo (it says where a database is and how to get
its password)::

    # ~/.config/qt-graphkit-app/sources.toml  (or $QT_GRAPHKIT_APP_CONFIG)
    [sources.codegraph]
    kind = "neo4j"
    uri = "bolt://192.168.1.16:7687"
    preset = "codegraph"              # or: mapping = "~/maps/movies.toml" (a mapping file)
    write = false                     # true: allow the edits the mapping's [write] lists
    # prints "user/password" or "NEO4J_AUTH=user/password" (or the password alone, with user=)
    auth_command = "ssh amd-speech grep ^NEO4J_AUTH /opt/codegraph/.env"
    start = { query = "class_callers", name = "PartDesign::FeatureExtrude" }

A password in the file itself is refused: keep it where it already lives.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from qt_graphkit.api import Edge, EdgeType, Graph, InMemorySource, Node, NodeType, TypeRegistry
from qt_graphkit.sources import GraphSource

DEMO_TYPES = TypeRegistry(
    [
        NodeType("DocumentObjectType", "Object type", style={"color": "#3a6ea5"}),
        NodeType("PropertyType", "Property type", style={"color": "#5a8a3a"}),
        NodeType("Function", "Function", style={"color": "#a06030"}),
    ],
    [
        EdgeType("DERIVES_FROM"),
        EdgeType("DECLARES_PROPERTY"),
        EdgeType("CONTAINS"),
        EdgeType("CALLS"),
    ],
)


def demo_source() -> InMemorySource:
    """A small PartDesign-shaped graph, named after FreeCAD's real types (226841e6cd)."""
    g = Graph()
    types = {
        "App::DocumentObject": None,
        "App::GeoFeature": "App::DocumentObject",
        "Part::Feature": "App::GeoFeature",
        "PartDesign::Feature": "Part::Feature",
        "PartDesign::FeatureAddSub": "PartDesign::Feature",
        "PartDesign::ProfileBased": "PartDesign::FeatureAddSub",
        "PartDesign::FeatureExtrude": "PartDesign::ProfileBased",
        "PartDesign::Pad": "PartDesign::FeatureExtrude",
        "PartDesign::Pocket": "PartDesign::FeatureExtrude",
    }
    for name in types:
        g.add_node(Node(name, "DocumentObjectType", name, {"origin": "cpp"}))
    for name, parent in types.items():
        if parent:
            g.add_edge(Edge(f"{name}>{parent}", "DERIVES_FROM", name, parent))
    for prop in ["App::PropertyLength", "App::PropertyVector", "App::PropertyBool"]:
        g.add_node(Node(prop, "PropertyType", prop))
    props = [
        ("PartDesign::FeatureExtrude", "Length", "App::PropertyLength"),
        ("PartDesign::FeatureExtrude", "Direction", "App::PropertyVector"),
        ("PartDesign::FeatureExtrude", "AlongSketchNormal", "App::PropertyBool"),
        ("PartDesign::Pad", "Length", "App::PropertyLength"),
        ("PartDesign::Pocket", "Length", "App::PropertyLength"),
    ]
    for owner, name, ptype in props:
        g.add_edge(Edge(f"{owner}.{name}", "DECLARES_PROPERTY", owner, ptype, {"name": name}))
    for fn, owner in [
        ("PartDesign::Pad::execute", "PartDesign::Pad"),
        ("PartDesign::Pocket::execute", "PartDesign::Pocket"),
        ("PartDesign::FeatureExtrude::buildExtrusion", "PartDesign::FeatureExtrude"),
    ]:
        g.add_node(Node(fn, "Function", fn.rsplit("::", 1)[-1] + "()", {"class": owner}))
        g.add_edge(Edge(f"{owner}/{fn}", "CONTAINS", owner, fn))  # class -> member, as codegraph
    for caller in ["PartDesign::Pad::execute", "PartDesign::Pocket::execute"]:
        callee = "PartDesign::FeatureExtrude::buildExtrusion"
        g.add_edge(Edge(f"{caller}>{callee}", "CALLS", caller, callee))
    return InMemorySource(g, DEMO_TYPES, name="demo: PartDesign types")


@dataclass(frozen=True)
class Start:
    """What a source shows when opened: seeds, or a named query with its parameters."""

    seeds: tuple[str, ...] = ()
    query: str | None = None
    params: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SourceEntry:
    factory: Callable[[], GraphSource]  # called when chosen, so nothing connects at start-up
    start: Start = Start()


BUILTIN: dict[str, SourceEntry] = {
    "demo": SourceEntry(demo_source, Start(seeds=("PartDesign::Pad",))),
}


class ConfigError(ValueError):
    pass


def config_path() -> Path:
    env = os.environ.get("QT_GRAPHKIT_APP_CONFIG")
    return Path(env) if env else Path.home() / ".config" / "qt-graphkit-app" / "sources.toml"


def command_auth(command: str, user: str | None = None) -> Callable[[], tuple[str, str]]:
    """Credentials from a command's output, read when the source connects (never stored)."""

    def auth() -> tuple[str, str]:
        out = subprocess.run(
            shlex.split(command), capture_output=True, text=True, check=True, timeout=30
        ).stdout.strip()
        value = out.partition("=")[2] if "=" in out.split("/", 1)[0] else out
        value = value.strip().strip("\"'")
        if user is not None:
            return user, value
        name, sep, password = value.partition("/")
        if not sep:
            raise ConfigError("auth_command printed no user/password; set user = ...")
        return name, password

    return auth


def neo4j_entry(name: str, cfg: Mapping[str, Any]) -> SourceEntry:
    if "password" in cfg:
        raise ConfigError(f"[sources.{name}]: no passwords in the config; use auth_command")
    for key in ("uri", "auth_command"):
        if key not in cfg:
            raise ConfigError(f"[sources.{name}]: missing {key}")
    if ("preset" in cfg) == ("mapping" in cfg):
        raise ConfigError(f"[sources.{name}]: give either preset or mapping")
    if not isinstance(cfg.get("write", False), bool):
        raise ConfigError(f"[sources.{name}]: write is true or false")

    def factory() -> GraphSource:
        from qt_graphkit.sources import Neo4jSource, load_mapping
        from qt_graphkit.sources.presets import PRESETS

        if "mapping" in cfg:
            mapping = load_mapping(Path(cfg["mapping"]).expanduser())
        else:
            mapping = PRESETS[cfg["preset"]]
        auth = command_auth(cfg["auth_command"], cfg.get("user"))
        return Neo4jSource(
            cfg["uri"],
            auth,
            mapping,
            cfg.get("database", "neo4j"),
            writable=cfg.get("write", False),
        )

    start = dict(cfg.get("start", {}))
    query = start.pop("query", None)
    seeds = tuple(start.pop("seeds", ()))
    return SourceEntry(factory, Start(seeds, query, start))


def load_config(path: Path | None = None) -> dict[str, SourceEntry]:
    path = path or config_path()
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text())
    entries = {}
    for name, cfg in data.get("sources", {}).items():
        kind = cfg.get("kind", "neo4j")
        if kind != "neo4j":
            raise ConfigError(f"[sources.{name}]: unknown kind {kind!r}")
        entries[name] = neo4j_entry(name, cfg)
    return entries


def registry(path: Path | None = None) -> dict[str, SourceEntry]:
    """Built-in sources, then the config's (a config entry may replace a built-in)."""
    return BUILTIN | load_config(path)
