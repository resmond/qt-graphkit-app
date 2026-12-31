"""The window's MWidget bars (qt-graphkit D63): glue only. The specs are this package's
``mwidgets/*.yaml`` (the code layer), the panels' ``mwidgets/panels/*.yaml`` (qt-graphkit D90);
the presentation rules are ``mwidgets/rules.json`` beside
them (written by publishing); the person's own layer is kept with the app's state; publishing
authority comes from ``~/.config/qt-graphkit-app/roles.toml``. Which controls stand
along the bottom of the window, and in what order, is ``bottom.yaml`` (D72)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from graphkit_core.mwidget import Defaults, Store, allows, load_roles, load_specs, roles_path
from graphkit_core.mwidget.bottom import load_order
from graphkit_core.mwidget.spec import Spec, load_spec
from qt_graphkit.widgets import Bottom, MWidgets

from qt_graphkit_app import state as app_state

HERE = Path(__file__).resolve().parent / "mwidgets"
APP = "qt-graphkit-app"


def rules_path() -> Path:
    return Path(os.environ.get("QT_GRAPHKIT_APP_MWIDGET_RULES") or HERE / "rules.json")


def store_path() -> Path:
    return app_state.state_path().parent / "mwidgets.json"


def allowed() -> tuple[bool, str]:
    """Publishing authority, read from the roles file now (a change counts at once)."""
    path = roles_path(APP)
    return allows(load_roles(path), where=str(path).replace(str(Path.home()), "~"))


def make_mwidgets(parent=None) -> MWidgets:
    specs = load_specs(sorted(HERE.glob("*.yaml")))
    return MWidgets(specs, Store(store_path()), Defaults(rules_path()), allowed, parent)


def spec_of(name: str) -> Spec:
    """One spec file of ``mwidgets``, by its name: for a component that the window makes itself
    from what the file declares (the scriptpath, the options)."""
    return load_spec(HERE / f"{name}.yaml")


def panel_specs() -> dict[str, Spec]:
    """The window's panels, each as its spec file describes it (``mwidgets/panels``), and the
    two that stand elsewhere but have their sizes there (``code``, ``properties``)."""
    return load_specs(sorted((HERE / "panels").glob("*.yaml")))


def make_bottom(window) -> Bottom:
    return Bottom(window, load_order(HERE.parent / "bottom.yaml"))


def kept_before(mwidget: str) -> bool:
    """Whether the person's store already keeps this MWidget's state (else an older setting may
    seed it once)."""
    try:
        data = json.loads(store_path().read_text())
    except (OSError, ValueError):
        return False
    entry = (data.get("mwidgets") or {}).get(mwidget) if isinstance(data, dict) else None
    return isinstance(entry, dict) and "state" in entry
