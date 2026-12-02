"""``LocalLLMBackend``: a ``ChatBackend`` for a local model server (OpenAI-compatible API).

Talks to ``<url>/chat/completions`` with ``stream: true`` over the standard library's
``http.client`` (no SDK): llama.cpp's server, vLLM, LM Studio and others offer this API. Tool
calls use the API's ``tools`` / ``tool_calls`` form; the server must support them (llama.cpp:
a model whose chat template has tools, run with ``--jinja``), else set ``tools = false``.

The reply's text streams as it comes. A thinking model's reasoning (``reasoning_content``) is
not shown, only a "(thinking...)" line, and is not sent back. Sampling is left to the server
(its command line follows the model card). Stop works while the server is still reading the
prompt: a watcher thread shuts the socket, so the worker does not wait for the next token.

The conversation stays valid after a failure or a stop: a failed prompt is taken out, and every
tool call the model made is answered before the next request.
"""

from __future__ import annotations

import http.client
import json
import socket
import threading
from collections.abc import Iterator
from typing import Any
from urllib.parse import urlsplit

from qt_graphkit_app.chat.backend import ChatEvent, Failed, Finished, Notice, TextDelta
from qt_graphkit_app.chat.tools import Tools, ToolSpec
from qt_graphkit_app.local_llm.config import LocalLLMConfig

MAX_TOOL_ROUNDS = 25
SYSTEM = "You are an assistant inside a desktop app. Use the tools offered when they help."


class LocalLLMError(Exception):
    pass


class Stopped(Exception):
    pass


def tool_param(spec: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": spec.name,
            "description": spec.description,
            "parameters": dict(spec.schema),
        },
    }


class LocalLLMBackend:
    def __init__(self, config: LocalLLMConfig, system: str = SYSTEM) -> None:
        self.config = config
        self.system = system
        self.messages: list[dict[str, Any]] = []  # without the system message

    @property
    def title(self) -> str:
        return self.config.title or f"Local LLM ({self.config.name})"

    def reset(self) -> None:
        self.messages.clear()

    # ---- one prompt --------------------------------------------------------------------
    def send(self, prompt: str, tools: Tools, cancel: threading.Event) -> Iterator[ChatEvent]:
        start = len(self.messages)
        self.messages.append({"role": "user", "content": prompt})
        try:
            yield from self._turns(tools, cancel)
        except LocalLLMError as exc:
            del self.messages[start:]
            yield Failed(f"{self.title}: {exc}")
        except BaseException:
            del self.messages[start:]
            raise

    def _turns(self, tools: Tools, cancel: threading.Event) -> Iterator[ChatEvent]:
        for _ in range(MAX_TOOL_ROUNDS):
            try:
                reply = yield from self._stream_once(tools, cancel)
            except Stopped:
                yield Finished("stopped")
                return
            text, calls, finish = reply
            assistant: dict[str, Any] = {"role": "assistant", "content": text}
            if calls:
                assistant["tool_calls"] = calls
            self.messages.append(assistant)
            if finish == "length":
                for call in calls:  # cut off: never run, but answer every call
                    self._tool_message(call["id"], "ERROR: the reply was cut off (max tokens)")
                yield Finished("max_tokens")
                return
            if not calls:
                yield Finished("done")
                return
            for call in calls:
                if cancel.is_set():
                    self._tool_message(call["id"], "ERROR: stopped by the user")
                    continue
                self._tool_message(call["id"], self._run_call(tools, call))
            if cancel.is_set():
                yield Finished("stopped")
                return
        yield Notice(f"(stopped after {MAX_TOOL_ROUNDS} model calls for one prompt)")
        yield Finished("max_tool_rounds")

    def _run_call(self, tools: Tools, call: dict[str, Any]) -> str:
        fn = call["function"]
        try:
            args = json.loads(fn["arguments"] or "{}")
        except json.JSONDecodeError:
            return "ERROR: " + json.dumps({"INVALID_JSON": fn["arguments"]})
        if not isinstance(args, dict):
            return "ERROR: tool arguments must be a JSON object"
        outcome = tools.call(fn["name"], args)
        return ("ERROR: " if outcome.is_error else "") + outcome.content

    def _tool_message(self, call_id: str, content: str) -> None:
        self.messages.append({"role": "tool", "tool_call_id": call_id, "content": content})

    # ---- one request -------------------------------------------------------------------
    def _request_body(self, tools: Tools) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.config.model,
            "messages": [{"role": "system", "content": self.system}, *self.messages],
            "stream": True,
        }
        if self.config.max_tokens:
            body["max_tokens"] = self.config.max_tokens
        if self.config.tools and tools.specs:
            body["tools"] = [tool_param(s) for s in tools.specs]
        return body

    def _stream_once(self, tools: Tools, cancel: threading.Event):
        """Stream one reply; returns (text, tool_calls, finish_reason). Raises Stopped."""
        cfg = self.config
        url = urlsplit(cfg.url)
        conn_cls = (
            http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        )
        conn = conn_cls(url.hostname, url.port, timeout=cfg.timeout)
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        try:
            key = cfg.api_key()
        except Exception as exc:  # noqa: BLE001 - the command's failure, shown to the user
            raise LocalLLMError(f"api_key_command failed: {exc}") from None
        if key:
            headers["Authorization"] = f"Bearer {key}"
        body = json.dumps(self._request_body(tools)).encode()
        done = threading.Event()
        try:
            try:
                conn.request("POST", f"{url.path}/chat/completions", body, headers)
                sock = conn.sock
                _watch(cancel, done, sock)
                resp = conn.getresponse()
            except (OSError, http.client.HTTPException) as exc:
                if cancel.is_set():
                    raise Stopped from None
                if isinstance(exc, TimeoutError):
                    raise LocalLLMError(
                        f"no reply from {cfg.url} within {cfg.timeout:g} s"
                    ) from None
                raise LocalLLMError(f"cannot reach {cfg.url} ({exc})") from None
            if resp.status != 200:
                detail = resp.read(500).decode(errors="replace").strip()
                raise LocalLLMError(f"HTTP {resp.status} from the server: {detail}")
            return (yield from self._read_stream(resp, cancel))
        finally:
            done.set()
            conn.close()

    def _read_stream(self, resp, cancel: threading.Event):
        text: list[str] = []
        calls: dict[int, dict[str, Any]] = {}
        finish = None
        thinking_shown = False
        while True:
            try:
                raw = resp.readline()
            except (OSError, ValueError, http.client.HTTPException) as exc:
                if cancel.is_set():
                    raise Stopped from None
                if isinstance(exc, TimeoutError):
                    raise LocalLLMError(f"no token for {self.config.timeout:g} s") from None
                raise LocalLLMError(f"the stream broke ({exc})") from None
            if cancel.is_set():
                raise Stopped
            if not raw:
                break
            line = raw.decode(errors="replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            if "error" in chunk:
                err = chunk["error"]
                raise LocalLLMError(err.get("message", str(err)) if isinstance(err, dict) else err)
            for choice in chunk.get("choices", ()):
                delta = choice.get("delta") or {}
                if delta.get("reasoning_content") and not thinking_shown:
                    thinking_shown = True
                    yield Notice("(thinking...)")
                if delta.get("content"):
                    text.append(delta["content"])
                    yield TextDelta(delta["content"])
                for tc in delta.get("tool_calls") or ():
                    slot = calls.setdefault(
                        tc.get("index", len(calls)),
                        {"id": "", "type": "function", "function": {"name": "", "arguments": ""}},
                    )
                    if tc.get("id"):
                        slot["id"] = tc["id"]
                    fn = tc.get("function") or {}
                    slot["function"]["name"] += fn.get("name") or ""
                    slot["function"]["arguments"] += fn.get("arguments") or ""
                if choice.get("finish_reason"):
                    finish = choice["finish_reason"]
        ordered = [calls[i] for i in sorted(calls)]
        for i, call in enumerate(ordered):
            call["id"] = call["id"] or f"call_{len(self.messages)}_{i}"
        return "".join(text), ordered, finish


def _watch(cancel: threading.Event, done: threading.Event, sock) -> None:
    """Shut ``sock`` when ``cancel`` is set before ``done``: unblocks a worker waiting to read."""
    if sock is None:
        return

    def watcher() -> None:
        while not done.is_set():
            if cancel.wait(0.1):
                if not done.is_set():
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                return

    threading.Thread(target=watcher, name="local-llm-stop", daemon=True).start()
