"""``ToolBox``: runs tool handlers on the Qt GUI thread, whichever thread calls them.

A backend calls tools from its worker thread, but tool handlers drive the graph widget and
must run on the GUI thread. ``ToolBox.call`` posts the call to the GUI thread (a queued
signal) and waits for its outcome; called on the GUI thread itself, it runs the call at once.
A tool with ``needs_approval`` runs only if ``approver(spec, args)`` says yes: True, or a ``Later``
that is resolved with the person's answer (``graphkit_core.approvals``), while the GUI thread goes
on. Without an approver it is refused. ``withdraw`` lets go of what still waits for an answer (the
reply was stopped): that action never runs, whatever is clicked afterwards.

A handler may give a ``Later`` (git runs, say). A worker's call waits for it, while the GUI thread
goes on; a call made on the GUI thread itself cannot wait and gets what the ``Later`` says now.

``called`` reports every call with its outcome, on the GUI thread, so the transcript can show
it in order with the reply text.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import CancelledError, Future, InvalidStateError
from typing import Any

from graphkit_core.rpc.protocol import CANNOT_WAIT
from graphkit_core.tools import (
    REFUSED,
    Later,
    ToolOutcome,
    ToolSpec,
    check_args,
    start_handler,
    when_approved,
)
from qt_graphkit._qt import Qt, QtCore, Signal

Approver = Callable[[ToolSpec, Mapping[str, Any]], "bool | Later"]
STOPPED = "the reply was stopped"
CLOSED = ToolOutcome("the chat window was closed", is_error=True)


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
        self._asked: list[Later] = []  # the questions that wait for the person
        self._turn = 0  # one more with each withdrawal: a call made before it is not asked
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
                return CLOSED
            self._pending.add(future)
        self._requested.emit((name, args, future, self._turn))
        try:
            return future.result()
        except CancelledError:
            return CLOSED
        finally:
            with self._lock:
                self._pending.discard(future)

    def close(self) -> None:
        """Refuse new calls and release any worker waiting for one (window closing)."""
        with self._lock:
            self._closed = True
            pending = list(self._pending)
        self.withdraw(CLOSED.content)
        for future in pending:
            if not future.cancel():  # its call is running: a result that comes later is ignored
                _settle(future, CLOSED)

    def withdraw(self, why: str = STOPPED) -> None:
        """Nobody waits for the answers any more: the questions go, their actions never run."""
        self._turn += 1
        for answer in list(self._asked):
            answer.resolve(why, error=True)

    def _run_request(self, request) -> None:
        name, args, future, turn = request
        if not future.set_running_or_notify_cancel():
            return
        out = self._start(name, args, turn)
        if isinstance(out, Later):
            out.then(lambda outcome, _error: self._ended(name, args, future, outcome))
        else:
            self._ended(name, args, future, out)

    def _ended(self, name: str, args: dict[str, Any], future: Future, outcome: ToolOutcome) -> None:
        if self._closed:
            _settle(future, CLOSED)
            return
        _settle(future, outcome)
        self.called.emit(name, args, outcome)

    def _run(self, name: str, args: dict[str, Any]) -> ToolOutcome:
        out = self._start(name, args, None)
        outcome = ToolOutcome(out.now) if isinstance(out, Later) else out
        self.called.emit(name, args, outcome)
        return outcome

    def _start(self, name: str, args: dict[str, Any], turn: int | None) -> ToolOutcome | Later:
        """``turn``: when a worker made the call; None on the GUI thread, which cannot wait."""
        spec, closed = self._specs.get(name), self._closed
        if spec is None:
            return ToolOutcome(f"unknown tool {name!r}", is_error=True)
        if not self._offered(spec):
            return ToolOutcome(f"{name} is not offered to this chat now", is_error=True)

        def run() -> ToolOutcome | Later:
            if self._closed and not closed:  # while the question stood there
                return CLOSED
            if self.calling is not None:
                self.calling(name)
            return start_handler(spec, args)

        # a call that is wrong is not asked about: its handler never starts
        if not spec.needs_approval or check_args(spec.current_schema(), args):
            return run()
        if self.approver is None:
            return ToolOutcome(REFUSED, is_error=True)
        if turn is not None and turn != self._turn:
            return ToolOutcome(STOPPED, is_error=True)
        answer = self.approver(spec, args)
        if isinstance(answer, Later) and not answer.done:
            if turn is None:
                answer.resolve(CANNOT_WAIT, error=True)
            else:
                self._asked.append(answer)
                answer.then(lambda _yes, _gone: self._asked.remove(answer))
        return when_approved(answer, run)


def _settle(future: Future, outcome: ToolOutcome) -> None:
    try:
        future.set_result(outcome)
    except InvalidStateError:
        pass  # it was given its outcome when the window closed
