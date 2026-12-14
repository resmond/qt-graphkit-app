"""What the app remembers between runs (no Qt), apart from the settings the person edits: for
now the source last opened, reopened at the next start unless ``--source`` names another.

One JSON file per user: ``$QT_GRAPHKIT_APP_STATE``, else
``$XDG_STATE_HOME/qt-graphkit-app/state.json`` (``~/.local/state/...``). A file that cannot be
read is ignored: nothing in it is worth stopping for.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def state_path() -> Path:
    env = os.environ.get("QT_GRAPHKIT_APP_STATE")
    if env:
        return Path(env)
    base = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(base) / "qt-graphkit-app" / "state.json"


def cache_dir() -> Path:
    """Where the app keeps what it can work out again (a source's probed schema, D35):
    ``$XDG_CACHE_HOME/qt-graphkit-app`` (``~/.cache/...``)."""
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "qt-graphkit-app"


def data_dir() -> Path:
    """What the person wrote in the app and cannot be worked out again (comments on code, D41):
    ``$XDG_DATA_HOME/qt-graphkit-app`` (``~/.local/share/...``)."""
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "qt-graphkit-app"


def load() -> dict[str, Any]:
    try:
        data = json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def remember(**values: Any) -> None:
    """Keep these values with the rest; quietly skipped if the file cannot be written."""
    path = state_path()
    data = load() | values
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def last_source() -> str | None:
    value = load().get("last_source")
    return value if isinstance(value, str) and value else None


def properties_mode() -> str | None:
    """Where the person last put the property panel: "floating" or "docked" (D27)."""
    value = load().get("properties_mode")
    return value if value in ("floating", "docked") else None


def panel_placement(name: str) -> str | None:
    """Where the person last put a panel shown from the graph's buttons (D28)."""
    value = load().get("panel_placement", {})
    value = value.get(name) if isinstance(value, dict) else None
    return value if value in ("floating", "docked") else None


def panel_share(name: str) -> tuple[float, float] | None:
    """The size the person gave a floating panel, as shares of the graph view."""
    value = load().get("panel_share", {})
    value = value.get(name) if isinstance(value, dict) else None
    try:
        width, height = (float(v) for v in value)
    except (TypeError, ValueError):
        return None
    return (width, height) if 0 < width <= 1 and 0 < height <= 1 else None


def remember_panel_share(name: str, width: float, height: float) -> None:
    shares = load().get("panel_share", {})
    shares = dict(shares) if isinstance(shares, dict) else {}
    remember(panel_share=shares | {name: [round(width, 3), round(height, 3)]})


def advance() -> str:
    """How the person last had a guide script go from step to step (D59); "": not chosen yet."""
    value = load().get("advance")
    return value if isinstance(value, str) else ""


def spoken_log() -> Path:
    """What was read aloud, as JSON lines (D40): beside the state file, on this computer only."""
    return state_path().parent / "spoken.jsonl"


def heard_log() -> Path:
    """What was heard and what the person made of it (D51), as JSON lines: text only."""
    return data_dir() / "heard.jsonl"


def speech_dir() -> Path:
    """The recordings, their index, what was sent and which voice was preferred (D42): with what
    the person wrote, since a recording may have cost money."""
    return data_dir() / "speech"


def talk() -> dict[str, Any]:
    """The talk panel as it was left (D40): ``speaking``, ``shown``, ``place``, and how it
    speaks (D42): ``pace``, ``detail``, ``voice``, ``questions``, and ``how`` (that part is
    open)."""
    kept = load().get("talk", {})
    kept = dict(kept) if isinstance(kept, dict) else {}
    kept.pop("place", None)  # from before the panel could rest: chosen for its full size
    try:
        x, y = (float(v) for v in kept.pop("rest_place"))
    except (KeyError, TypeError, ValueError):
        return kept
    return kept | {"place": (x, y)} if 0 <= x <= 1 and 0 <= y <= 1 else kept


def remember_talk(**values: Any) -> None:
    """``place`` is in the file as ``rest_place`` (D48)."""
    kept = talk()
    if any(kept.get(key) != value for key, value in values.items()):
        made = kept | values
        if "place" in made:
            made["rest_place"] = made.pop("place")
        remember(talk=made)


def code_window(name: str = "code_window") -> dict[str, Any]:
    """The code window's place and size (``share``, as shares of the main window) and ``zoom``, as
    the person left them (D41), or the ``change_window``'s (D45); what is not usable is left out."""
    kept = load().get(name, {})
    out: dict[str, Any] = {}
    try:
        share = tuple(float(v) for v in kept["share"])
        if len(share) == 4 and all(0 <= v <= 1 for v in share) and min(share[2:]) > 0:
            out["share"] = share
    except (KeyError, TypeError, ValueError):
        pass
    try:
        out["zoom"] = min(max(float(kept["zoom"]), 0.5), 4.0)
    except (KeyError, TypeError, ValueError):
        pass
    return out


def remember_code_window(kept: dict[str, Any], name: str = "code_window") -> None:
    share = [round(float(v), 4) for v in kept["share"]]
    remember(**{name: {"share": share, "zoom": round(float(kept["zoom"]), 3)}})


def presenter_window() -> dict[str, Any]:
    """The presenter's window as it was left (D49): ``geometry``, ``screen`` (its name) and
    ``full`` (it filled the screen)."""
    kept = load().get("presenter_window", {})
    kept = kept if isinstance(kept, dict) else {}
    out = {k: kept[k] for k in ("geometry", "screen") if isinstance(kept.get(k), str)}
    return out | {"full": kept.get("full") is True}


def remember_presenter_window(**values: Any) -> None:
    remember(presenter_window=presenter_window() | values)


def remember_panel_placement(name: str, placement: str) -> None:
    placements = load().get("panel_placement", {})
    placements = dict(placements) if isinstance(placements, dict) else {}
    remember(panel_placement=placements | {name: placement})
