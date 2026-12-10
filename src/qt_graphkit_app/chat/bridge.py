"""``ToolBox``: runs tool handlers on the Qt GUI thread, whichever thread calls them.

A backend calls tools from its worker thread, but tool handlers drive the graph widget and
must run on the GUI thread. ``ToolBox.call`` posts the call to the GUI thread (a queued
signal) and waits for its outcome; called on the GUI thread itself, it runs the call at once.
A tool with ``needs_approval`` runs only if ``approver(spec, args)`` returns True (the chat
widget asks the user); without an approver it is refused.

``called`` reports every call with its outcome, on the GUI thread, so the transcript can show
it in order with the reply text.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import CancelledError, Future
from typing import Any

from graphkit_core.tools import ToolOutcome, ToolSpec, run_handler
from qt_graphkit._qt import Qt, QtCore, Signal

Approver = Callable[[ToolSpec, Mapping[str, Any]], bool]


class ToolBox(QtCore.QObject):
    called = Signal(str, object, object)  # (name, args, ToolOutcome), on the GUI thread
    _requested = Signal(object)  # worker -> GUI thread: (name, args, Future)

    def __init__(
        self,
        specs: Iterable[ToolSpec] = (),
        approver: Approver | None = None,
        parent: QtCore.QObject | None = None,
        available: Callable[[ToolSpec], bool] | None = None,
    ) -> None:
        """``available``: which tools are offered now (a tool profile); default all."""
        super().__init__(parent)
        self._specs = {s.name: s for s in specs}
        self.approver = approver
        self.available = available
        # told the tool's name just before its handler runs (after any approval); the host
        # learns that a call is under way, e.g. to mark what it changes as the chat's
        self.calling: Callable[[str], None] | None = None
        self._pending: set[Future] = set()
        self._lock = threading.Lock()
        self._closed = False
        self._requested.connect(self._run_request, Qt.ConnectionType.QueuedConnection)

    @property
    def specs(self) -> Sequence[ToolSpec]:
        """The tools offered now (the profile); ``all_specs`` has every one."""
        return tuple(s for s in self._specs.values() if self._offered(s))

    @property
    def all_specs(self) -> Sequence[ToolSpec]:
        return tuple(self._specs.values())

    def _offered(self, spec: ToolSpec) -> bool:
        return self.available is None or self.available(spec)

    def add(self, spec: ToolSpec) -> None:
        self._specs[spec.name] = spec

    # ---- calling -----------------------------------------------------------------------
    def call(self, name: str, args: Mapping[str, Any]) -> ToolOutcome:
        args = dict(args)
        if QtCore.QThread.currentThread() == self.thread():
            return self._run(name, args)
        future: Future = Future()
        with self._lock:
            if self._closed:
                return ToolOutcome("the chat window was closed", is_error=True)
            self._pending.add(future)
        self._requested.emit((name, args, future))
        try:
            return future.result()
        except CancelledError:
            return ToolOutcome("the chat window was closed", is_error=True)
        finally:
            with self._lock:
                self._pending.discard(future)

    def close(self) -> None:
        """Refuse new calls and release any worker waiting for one (window closing)."""
        with self._lock:
            self._closed = True
            pending = list(self._pending)
        for future in pending:
            future.cancel()

    def _run_request(self, request) -> None:
        name, args, future = request
        if not future.set_running_or_notify_cancel():
            return
        future.set_result(self._run(name, args))

    def _run(self, name: str, args: dict[str, Any]) -> ToolOutcome:
        spec = self._specs.get(name)
        if spec is None:
            outcome = ToolOutcome(f"unknown tool {name!r}", is_error=True)
        elif not self._offered(spec):
            outcome = ToolOutcome(f"{name} is not offered to this chat now", is_error=True)
        elif spec.needs_approval and not (self.approver and self.approver(spec, args)):
            outcome = ToolOutcome("the user did not approve this call", is_error=True)
        else:
            if self.calling is not None:
                self.calling(name)
            outcome = run_handler(spec, args)
        self.called.emit(name, args, outcome)
        return outcome
