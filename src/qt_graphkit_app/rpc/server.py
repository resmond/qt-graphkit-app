"""``LinkServer``: the editor link's transport (Qt): a ``QLocalServer`` speaking line-delimited
JSON-RPC (``rpc.protocol``) to editors, scripts and the MCP shim (D18).

Requests are read and answered on the GUI thread, where tool handlers must run. Off until the
user turns it on; ``stop()`` removes the socket and the discovery file.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from graphkit_core.rpc import discovery
from graphkit_core.rpc.protocol import MAX_LINE, PROTOCOL, Dispatcher, Session, notification
from qt_graphkit._qt import QtCore, QtNetwork


class LinkServer(QtCore.QObject):
    def __init__(
        self, dispatcher: Dispatcher, work_items_dir: str = "", parent: QtCore.QObject | None = None
    ) -> None:
        super().__init__(parent)
        self.dispatcher = dispatcher
        self.work_items_dir = work_items_dir
        self.server = QtNetwork.QLocalServer(self)
        self.server.setSocketOptions(QtNetwork.QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._accept)
        self._clients: dict[QtNetwork.QLocalSocket, tuple[Session, bytearray]] = {}
        self.caller: tuple[object, str] = (None, "")  # whose request is read now, and its agent
        self.left: Callable[[object], None] = lambda sock: None  # a connection closed
        self.socket_name = ""
        self.discovery_file: Path | None = None

    @staticmethod
    def new_token() -> str:
        return secrets.token_urlsafe(24)

    def start(self) -> str:
        """Listen; write the discovery file. Returns the socket's name (a path on Unix)."""
        d = discovery.ensure_runtime_dir()
        discovery.prune(d)  # links of apps that were killed
        pid = os.getpid()
        name = str(d / f"{pid}.sock") if os.name == "posix" else f"qt-graphkit-app-{pid}"
        QtNetwork.QLocalServer.removeServer(name)
        if not self.server.listen(name):
            raise OSError(f"editor link: cannot listen on {name}: {self.server.errorString()}")
        self.socket_name = self.server.fullServerName()
        self.discovery_file = discovery.write(
            pid, self.socket_name, self.dispatcher.token, PROTOCOL, self.work_items_dir
        )
        return self.socket_name

    def stop(self) -> None:
        for sock, (session, _) in list(self._clients.items()):
            self.dispatcher.left(session)
            sock.disconnectFromServer()
        self._clients.clear()
        if self.server.isListening():
            self.server.close()
        if self.discovery_file is not None:
            self.discovery_file.unlink(missing_ok=True)
            self.discovery_file = None

    @property
    def listening(self) -> bool:
        return self.server.isListening()

    @property
    def clients(self) -> list[str]:
        return [s.client for s, _ in self._clients.values() if s.authenticated]

    def notify(self, method: str, params: Mapping[str, Any] | None = None) -> None:
        """Send a notification to every authenticated client."""
        line = (notification(method, params) + "\n").encode("utf-8")
        for sock, (session, _) in list(self._clients.items()):
            if session.authenticated:
                sock.write(line)

    # ---- connections -----------------------------------------------------------------------
    def _accept(self) -> None:
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            self._clients[sock] = (Session(), bytearray())
            sock.readyRead.connect(lambda s=sock: self._read(s))
            sock.disconnected.connect(lambda s=sock: self._drop(s))

    def _drop(self, sock: QtNetwork.QLocalSocket) -> None:
        client = self._clients.pop(sock, None)
        if client is not None:  # else stopped: it goes with the server
            self.dispatcher.left(client[0])  # what it asked the person goes with it
            sock.deleteLater()
            self.left(sock)

    def _read(self, sock: QtNetwork.QLocalSocket) -> None:
        if sock not in self._clients:
            return
        session, buf = self._clients[sock]
        buf += bytes(sock.readAll())
        while True:
            end = buf.find(b"\n")
            if end < 0:
                if len(buf) > MAX_LINE:
                    sock.disconnectFromServer()  # a line that never ends
                return
            line = bytes(buf[:end])
            del buf[: end + 1]
            if not line.strip():
                continue
            self.caller = (sock, session.agent)
            # some replies come later (a tool that waits for the person): the same way out
            reply = self.dispatcher.handle(session, line, lambda r: self._send(sock, r))
            if reply is not None:
                self._send(sock, reply)

    def _send(self, sock: QtNetwork.QLocalSocket, line: str) -> None:
        if sock in self._clients:  # it may have left meanwhile
            sock.write((line + "\n").encode("utf-8"))
