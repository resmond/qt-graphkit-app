"""The app's sources: graphkit-core's source config (``graphkit_core.source_config``), plus
LinuxCNC HAL configurations (``kind = "hal"``, from qt-graphkit-linuxcnc), registered here.

The config's format is documented in ``graphkit_core.source_config``.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from graphkit_core.source_config import (
    BUILTIN,
    ConfigError,
    SourceEntry,
    Start,
    config_path,
    load_config,
    load_llms,
    register_kind,
    registry,
    start_of,
)
from graphkit_core.sources import GraphSource

__all__ = [
    "BUILTIN",
    "ConfigError",
    "SourceEntry",
    "Start",
    "config_path",
    "hal_entry",
    "load_config",
    "load_llms",
    "registry",
]


def hal_entry(name: str, cfg: Mapping[str, Any]) -> SourceEntry:
    """A LinuxCNC HAL configuration from its INI file (or HAL files), read when chosen."""
    if ("ini" in cfg) == ("files" in cfg):
        raise ConfigError(f"[sources.{name}]: give either ini or files")
    files = cfg.get("files", [])
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        raise ConfigError(f"[sources.{name}]: files is a list of paths")
    unknown = set(cfg) - {"kind", "ini", "files", "hallib", "linuxcnc_src", "start"}
    if unknown:
        raise ConfigError(f"[sources.{name}]: unknown keys {sorted(unknown)}")

    def factory() -> GraphSource:
        from qt_graphkit_linuxcnc import HalSource

        hallib = cfg.get("hallib")
        pins = cfg.get("linuxcnc_src")  # a LinuxCNC checkout: read for pin directions
        if "ini" in cfg:
            return HalSource.from_ini(Path(cfg["ini"]).expanduser(), hallib, pins=pins)
        paths = [Path(f).expanduser() for f in files]
        return HalSource.from_files(paths, hallib, name=name, pins=pins)

    first = cfg["ini"] if "ini" in cfg else files[0] if files else None
    home = Path(first).expanduser().parent if first else None

    def text(source: GraphSource):
        from qt_graphkit_linuxcnc import HalText  # the lines of the HAL files naming a node

        return HalText(source.config)

    return SourceEntry(factory, start_of(cfg, Start(query="overview")), home, text=text)


register_kind("hal", hal_entry)
