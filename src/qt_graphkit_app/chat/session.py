"""``ChatSession``: runs a ``ChatBackend`` off the GUI thread and delivers its events on it.

One reply at a time (``send`` returns False while busy). ``stop`` asks the backend to stop;
the reply ends with ``Finished("stopped")``. ``reset`` stops and forgets the conversation;
events still arriving from the old reply are dropped (a generation counter, as in
qt-graphkit's ``GraphWidget``).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from graphkit_core.chat.backend import ChatBackend, ChatEvent, Failed, Finished
from graphkit_core.tools import Tools
from qt_graphkit._qt import QtCore, Signal


class ChatSession(QtCore.QObject):
    event = Signal(object)  # ChatEvent, on the GUI thread
    busy_changed = Signal(bool)
    _delivered = Signal(int, object)  # worker -> GUI thread: (generation, ChatEvent)

    def __init__(
        self, backend: ChatBackend, tools: Tools, parent: QtCore.QObject | None = None
    ) -> None:
        super().__init__(parent)
        self.backend = backend
        self.tools = tools
        self._pool = ThreadPoolExecutor(1, thread_name_prefix="chat")
        self._generation = 0
        self._cancel = threading.Event()
        self._busy = False
        self._delivered.connect(self._deliver)

    @property
    def busy(self) -> bool:
        return self._busy

    def send(self, prompt: str) -> bool:
        """Start a reply to ``prompt``; False (nothing sent) if one is still running."""
        if self._busy or not prompt.strip():
            return False
        self._set_busy(True)
        self._cancel = cancel = threading.Event()
        generation = self._generation
        self._pool.submit(self._work, prompt, cancel, generation)
        return True

    def stop(self) -> None:
        self._cancel.set()
        self._let_go()

    def _let_go(self) -> None:
        """A question to the person that the reply waits for goes with it (``ToolBox``)."""
        withdraw = getattr(self.tools, "withdraw", None)
        if withdraw is not None:
            withdraw()

    def reset(self) -> None:
        """Stop any reply, drop its remaining events, and forget the conversation."""
        self._cancel.set()
        self._let_go()
        self._generation += 1
        self._set_busy(False)
        # the backend's history is changed on the worker thread, after any running reply
        self._pool.submit(self.backend.reset)

    def replace_backend(self, backend: ChatBackend) -> None:
        """Talk to ``backend`` from now on; the old one is reset and closed (after any reply
        still running stops)."""
        self.reset()
        old, self.backend = self.backend, backend
        self._pool.submit(_close, old)

    def shutdown(self) -> None:
        """Stop, close the backend and release the worker thread (the window is closing)."""
        self._cancel.set()
        self._generation += 1
        self._pool.shutdown(wait=False, cancel_futures=True)
        _close(self.backend)

    # ---- worker thread -----------------------------------------------------------------
    def _work(self, prompt: str, cancel: threading.Event, generation: int) -> None:
        last: ChatEvent | None = None
        try:
            for ev in self.backend.send(prompt, self.tools, cancel):
                if cancel.is_set():
                    break
                self._delivered.emit(generation, ev)
                last = ev
                if isinstance(ev, Finished | Failed):
                    return
        except Exception as exc:  # noqa: BLE001 - shown in the transcript
            self._delivered.emit(generation, Failed(f"{type(exc).__name__}: {exc}"))
            return
        if not isinstance(last, Finished | Failed):
            self._delivered.emit(generation, Finished("stopped" if cancel.is_set() else "done"))

    # ---- GUI thread --------------------------------------------------------------------
    def _deliver(self, generation: int, ev: ChatEvent) -> None:
        if generation != self._generation:
            return
        if isinstance(ev, Finished | Failed):
            self._set_busy(False)
        self.event.emit(ev)

    def _set_busy(self, busy: bool) -> None:
        if busy != self._busy:
            self._busy = busy
            self.busy_changed.emit(busy)


def _close(backend: ChatBackend) -> None:
    """``backend.close()`` where a backend has one (e.g. an ssh tunnel to shut)."""
    close = getattr(backend, "close", None)
    if callable(close):
        close()
