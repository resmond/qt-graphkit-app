"""Shared parts of the app's chat windows (plan: "Queued: chat windows in the app").

Both the Claude chat and the Local LLM window are built from these pieces:

- ``tools``: what a model may call (``ToolSpec``) and the result it gets back; no Qt, so a
  script can drive a backend without a window.
- ``backend``: the ``ChatBackend`` protocol and the events a reply streams as; no Qt.
- ``bridge``: ``ToolBox``, which runs tool handlers on the Qt GUI thread for a backend that
  calls them from its worker thread, and asks the user first where a tool needs approval.
- ``session``: ``ChatSession``, which runs a backend off the GUI thread and delivers its events.
- ``widget``: ``ChatWidget``, transcript and prompt box.
- ``echo``: ``EchoBackend``, a model-free backend for trying the widget and tools.

This package must not import the app's window (``qt_graphkit_app.main``) or its source config:
the window hands it what it needs, so the package can later move out of the app unchanged
(an import-linter contract checks it).
"""

from typing import TYPE_CHECKING

from qt_graphkit_app.chat.backend import (
    ChatBackend,
    ChatEvent,
    Failed,
    Finished,
    Notice,
    TextDelta,
)
from qt_graphkit_app.chat.echo import EchoBackend
from qt_graphkit_app.chat.tools import (
    DirectTools,
    ToolOutcome,
    Tools,
    ToolSpec,
    check_args,
    grouped,
)

if TYPE_CHECKING:
    from qt_graphkit_app.chat.bridge import ToolBox
    from qt_graphkit_app.chat.session import ChatSession
    from qt_graphkit_app.chat.widget import ChatWidget

# The Qt parts load on first use, so a script that drives a backend imports no Qt.
_QT_NAMES = {
    "ToolBox": "qt_graphkit_app.chat.bridge",
    "ChatSession": "qt_graphkit_app.chat.session",
    "ChatWidget": "qt_graphkit_app.chat.widget",
}


def __getattr__(name: str):
    if name in _QT_NAMES:
        import importlib

        return getattr(importlib.import_module(_QT_NAMES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "ChatBackend",
    "ChatEvent",
    "ChatSession",
    "ChatWidget",
    "DirectTools",
    "EchoBackend",
    "Failed",
    "Finished",
    "Notice",
    "TextDelta",
    "ToolBox",
    "ToolOutcome",
    "ToolSpec",
    "Tools",
    "check_args",
    "grouped",
]
