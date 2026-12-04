"""The window's link to graphkit-core, the repository's sidecar (proposal B5): the job being built
lives there (D23), shared with VS Code and Claude Code, and this window shows it.

The core is found by its discovery file, or started with this Python when the window first
needs it (``sidecar.ensure_running``): opening a work item in the job builder, or the chat
filling the job. It stops by itself once its last client has left.

Its notifications arrive on the link's thread; ``changed`` is emitted on the GUI thread (a
queued signal), after ``state`` (``session.state``) has been read again.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from graphkit_core import sidecar
from graphkit_core.rpc import discovery
from graphkit_core.rpc.peer import Peer
from qt_graphkit._qt import QtCore, Signal


class CoreError(RuntimeError):
    pass


class CoreClient(QtCore.QObject):
    changed = Signal()  # something the core shows changed, or the link opened or closed
    _notified = Signal()  # from the link's thread, delivered on the GUI thread

    def __init__(self, work_items_dir: Callable[[], Path], parent: QtCore.QObject | None = None):
        super().__init__(parent)
        self.work_items_dir = work_items_dir
        self.peer: Peer | None = None
        self.state: dict[str, Any] = {}
        self._notified.connect(self.refresh_state)

    @property
    def connected(self) -> bool:
        return self.peer is not None and not self.peer.closed.is_set()

    @property
    def job(self) -> dict[str, str] | None:
        """The job open in the builder (name, work_item, version), if any."""
        return self.state.get("job") if self.connected else None

    def link(self, start: bool = True) -> Peer | None:
        """The link to the core; with ``start``, the core is started if none runs."""
        if self.connected:
            return self.peer
        wid = Path(self.work_items_dir()).resolve()
        inst = discovery.for_directory(wid, discovery.runtime_dir(discovery.CORE_DIR))
        if inst is None and start:
            try:
                inst = sidecar.ensure_running(wid.parent, wid)
            except (ConnectionError, OSError) as exc:
                raise CoreError(str(exc)) from None
        if inst is None:
            return None
        try:
            self.peer = Peer(
                inst.socket,
                inst.token,
                "qt-graphkit-app",
                on_notify=self._on_notify,
                on_close=self._notified.emit,
            )
        except (OSError, ConnectionError, TimeoutError, RuntimeError) as exc:
            raise CoreError(f"cannot connect to graphkit-core: {exc}") from None
        self.refresh_state()
        return self.peer

    def call(self, method: str, start: bool = True, **params: Any) -> Any:
        peer = self.link(start)
        if peer is None:
            raise CoreError("graphkit-core is not running")
        try:
            return peer.call(method, **params)
        except (OSError, ConnectionError, TimeoutError) as exc:
            raise CoreError(f"graphkit-core: {exc}") from None
        except RuntimeError as exc:  # the core's answer: an RPC error
            raise CoreError(str(exc).split(": ", 1)[-1]) from None

    def tool(self, name: str, args: dict[str, Any]) -> Any:
        """Call one of the core's tools for this window's chat (a model, so Claude's profile)."""
        out = self.call("tools.call", name=name, args=args, initiator="host-agent")
        if out.get("is_error"):
            raise CoreError(out.get("content", ""))
        try:
            return json.loads(out["content"])
        except (ValueError, KeyError, TypeError):
            return out.get("content")

    def close(self) -> None:
        if self.peer is not None:
            self.peer.close()
            self.peer = None

    def _on_notify(self, method: str, _params: dict[str, Any]) -> None:
        if method == "describe.changed":
            self._notified.emit()  # queued: handled on the GUI thread

    def refresh_state(self) -> None:
        """Read session.state again (done on every describe.changed), then emit changed."""
        self.state = {}
        if self.connected:
            try:
                self.state = dict(self.peer.call("session.state"))
            except Exception:  # noqa: BLE001 - shown as "not connected"
                self.state = {}
        self.changed.emit()
