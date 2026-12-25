"""qt-graphkit-app as ui-srv, the presenter (proposal B5): graphkit-core sends ``present.*``
over the editor link and the window shows it; the window sends back only events of note.

graphkit-core holds the job and its rules (D23); this window keeps no builder state. It:

- runs ``present.query`` (a source's named query; opening that source first if another is
  open) and reports the outcome (``events.query``);
- selects and frames ``present.select``'s nodes, without echoing ``events.selection``;
- on ``present.input`` shows the core's prompt in the status bar with Done and Cancel; Done
  sends the selected nodes (``events.input``);
- shows ``present.perspective`` (a perspective's file form, with params; its selection's query
  runs unless ``fetch`` is false) and turns the view on ``present.camera`` (a viewpoint, or
  yaw / pitch) (D25 step 5);
- sends the person's own selections (``events.selection``), only the last of a burst, after
  ``QUIET_MS`` of quiet; never hover, zoom or panning;
- sends the perspective shown after each step of ``gk.trail`` (``events.perspective``, the
  file form with the camera, and the number of steps), the last of a burst;
- shows ``present.write`` (a write Claude Code made, approved in its own prompt) as a notice
  in the status bar, without taking focus or asking again (milestone Approved writes);
- says ``events.closing`` before the link closes.
"""

from __future__ import annotations

from typing import Any

from graphkit_core.messages import REPORT
from graphkit_core.rpc.protocol import INVALID_PARAMS, RpcError
from qt_graphkit._qt import QtCore, QtWidgets

QUIET_MS = 300


class PresenterHost(QtCore.QObject):
    def __init__(self, window: Any) -> None:
        super().__init__(window)
        self.w = window
        self._echo = False  # a selection made because the core asked for it
        self._pending: list[str] = []
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(QUIET_MS)
        self._timer.timeout.connect(self._send_selection)
        self.asking: dict[str, str] | None = None  # the present.input being answered
        self.bar = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(self.bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.prompt = QtWidgets.QLabel()
        done = QtWidgets.QPushButton("Done")
        done.setToolTip("Send the selected nodes to the job in VS Code")
        done.clicked.connect(self.done)
        cancel = QtWidgets.QPushButton("Cancel")
        cancel.clicked.connect(self.cancel)
        row.addWidget(self.prompt)
        row.addWidget(done)
        row.addWidget(cancel)
        window.statusBar().addPermanentWidget(self.bar)
        self.bar.hide()
        window.gk.on_selection(self._selected)
        self._step_timer = QtCore.QTimer(self)
        self._step_timer.setSingleShot(True)
        self._step_timer.setInterval(QUIET_MS)
        self._step_timer.timeout.connect(self._send_perspective)
        window.gk.trail.subscribe(lambda _step: self._step_timer.start())

    def methods(self) -> dict[str, Any]:
        return {
            "present.query": self.query,
            "present.select": self.select,
            "present.input": self.input,
            "present.clear": self.clear,
            "present.perspective": self.perspective,
            "present.camera": self.camera,
            "present.write": self.write,
        }

    # ---- present.* ---------------------------------------------------------------------
    def query(self, params: dict[str, Any]) -> dict[str, Any]:
        name = str(params.get("query") or "")
        source = str(params.get("source") or "")
        args = params.get("params") or {}
        if not name or not isinstance(args, dict):
            raise RpcError(INVALID_PARAMS, "present.query takes query and params")
        if source and source != self.w.source_name:
            if source not in self.w.sources:
                self._report(name, False, f"no source {source!r} in this app's config")
                raise RpcError(INVALID_PARAMS, f"no source {source!r} here")
            self.w.open_source(source)
            if self.w.source_name != source:
                self._report(name, False, f"{source} could not be opened")
                raise RpcError(INVALID_PARAMS, f"{source} could not be opened")
        started = self.w.run_query(name, **{str(k): str(v) for k, v in args.items()})
        self._report(name, bool(started), "" if started else "another load is running")
        purpose = str(params.get("purpose") or "")
        if purpose:
            self.w.say(REPORT, f"{purpose}: {name}")
        return {"started": bool(started)}

    def select(self, params: dict[str, Any]) -> dict[str, Any]:
        ids = [str(i) for i in params.get("ids") or []]
        self._echo = True
        try:
            self.w.show_anchors(ids)
        finally:
            self._echo = False
        return {"shown": list(self.w.gk.selected)}

    def perspective(self, params: dict[str, Any]) -> dict[str, Any]:
        p, args = params.get("perspective"), params.get("params") or {}
        if (p is not None and not isinstance(p, dict)) or not isinstance(args, dict):
            raise RpcError(INVALID_PARAMS, "present.perspective takes perspective and params")
        try:
            self.w.gk.use(p, fetch=params.get("fetch", True) is not False, **args)
        except (ValueError, KeyError) as exc:  # PerspectiveError is a ValueError
            raise RpcError(INVALID_PARAMS, str(exc)) from None
        name = p.get("name", "") if p else ""
        self.w.say(REPORT, f"Perspective: {name}" if name else "Plain look", "perspective")
        return {"shown": name}

    def camera(self, params: dict[str, Any]) -> dict[str, Any]:
        viewpoint = str(params.get("viewpoint") or "")
        try:
            if viewpoint:
                turned = self.w.gk.viewpoint(viewpoint)
            else:
                yaw, pitch = float(params.get("yaw", 0)), float(params.get("pitch", 0))
                turned = self.w.gk.pivot(yaw, pitch)
        except (TypeError, ValueError) as exc:
            raise RpcError(INVALID_PARAMS, str(exc)) from None
        return {"turned": turned}

    def write(self, params: dict[str, Any]) -> dict[str, Any]:
        if not params.get("tool"):
            raise RpcError(INVALID_PARAMS, "present.write takes an agent write's entry")
        self.w.show_agent_write(dict(params))
        return {"shown": True}

    def input(self, params: dict[str, Any]) -> dict[str, Any]:
        node, key = str(params.get("node") or ""), str(params.get("key") or "")
        if not node or not key:
            raise RpcError(INVALID_PARAMS, "present.input takes node and key")
        self.asking = {"node": node, "key": key}
        self.prompt.setText(str(params.get("prompt") or "Select nodes") + ", then:")
        self.bar.show()
        self.w.showNormal()
        self.w.raise_()
        self.w.activateWindow()
        return {"ok": True}

    def clear(self, _params: dict[str, Any]) -> dict[str, Any]:
        self.cancel()
        return {"ok": True}

    # ---- events.* ----------------------------------------------------------------------
    def done(self) -> None:
        if self.asking is not None:
            self.w.notify_link("events.input", {**self.asking, "ids": list(self.w.gk.selected)})
        self.cancel()

    def cancel(self) -> None:
        self.asking = None
        self.bar.hide()

    def closing(self) -> None:
        self.w.notify_link("events.closing", {})

    def _report(self, query: str, ok: bool, error: str) -> None:
        self.w.notify_link("events.query", {"query": query, "ok": ok, "error": error})

    def _selected(self, ids: list[str]) -> None:
        if self._echo:
            return
        self._pending = list(ids)
        self._timer.start()  # restarts: a burst sends only its last selection

    def _send_perspective(self) -> None:
        steps = self.w.gk.trail.steps
        self.w.notify_link(
            "events.perspective",
            {
                "perspective": dict(steps[-1].perspective)
                if steps and steps[-1].perspective
                else None,
                "steps": len(steps),
                "source": self.w.source_name or "",
            },
        )

    def _send_selection(self) -> None:
        self.w.notify_link(
            "events.selection", {"ids": self._pending, "source": self.w.source_name or ""}
        )
