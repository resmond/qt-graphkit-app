"""``ClaudeBackend``: a ``ChatBackend`` over the Anthropic Messages API, streamed, with tools.

The turn loop is written out here, not the SDK's beta tool runner: tool calls must go through
the app's ``Tools`` (the GUI-thread bridge, with approval), the conversation lasts across
prompts, and Stop is checked between stream events.

Per request: ``claude-opus-5-5`` by default (thinking is adaptive on it, so ``thinking`` is not
sent), ``effort`` set explicitly (the model's default is medium), the system prompt and the
conversation cached (``cache_control``), and each tool's input streamed as it is generated
(``eager_input_streaming``). The server then no longer checks tool input against the schema,
so the app does (``chat.tools.check_args``) before a handler runs.

Refusals: requests opt into server-side fallback (``fallbacks: "default"``), so a request the
model declines is retried on Anthropic's recommended fallback model in the same stream. After a
fallback, the reply is sent back without the declined attempt's thinking and tool-use blocks
(``echo_content``), and only the tools the serving model asked for are run. A refusal that
remains is shown, and the prompt is taken out of the conversation so it can be rephrased.

Credentials come from the SDK's own lookup (``ANTHROPIC_API_KEY``, or a profile stored by
``ant auth login``), never from the app's config.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator, Sequence
from typing import Any

import anthropic

from qt_graphkit_app.chat.backend import ChatEvent, Failed, Finished, Notice, TextDelta
from qt_graphkit_app.chat.tools import Tools, ToolSpec

DEFAULT_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOOL_ROUNDS = 25  # model calls per prompt before the backend stops asking
JSON_RETRIES = 2  # re-asks when a streamed tool input is not JSON at all

SYSTEM = """\
You are the assistant inside qt-graphkit, a desktop graph browser. The user sees a graph view \
beside this chat: nodes and edges from one source, such as a code graph (classes, functions, \
calls, files) stored in Neo4j, or another graph.

Your tools act on that view, and the user sees every change:
- describe_view tells you which source is open, its named queries and what is shown. Start \
with it when you do not know what is on screen.
- query runs one of the source's named queries; prefer it to show and expand for anything a \
named query answers.
- show, expand, select and node work on node ids exactly as the tools return them.

Keep replies short and concrete: say what you showed or selected and what it means. The chat \
shows plain text, so do not use Markdown formatting. If a tool returns an error, read it and \
correct the call, or tell the user what is missing.
"""

NOT_SIGNED_IN = (
    "Claude: no credentials. Set ANTHROPIC_API_KEY, or run `ant auth login`, then send again."
)


def tool_param(spec: ToolSpec) -> dict[str, Any]:
    return {
        "name": spec.name,
        "description": spec.description,
        "input_schema": dict(spec.schema),
        "eager_input_streaming": True,  # streamed request: inputs arrive as generated
    }


def _type(block: Any) -> str | None:
    return getattr(block, "type", None) or (block.get("type") if isinstance(block, dict) else None)


def _boundary(content: Sequence[Any]) -> int:
    """Index of the last ``fallback`` block, or -1."""
    for i in range(len(content) - 1, -1, -1):
        if _type(content[i]) == "fallback":
            return i
    return -1


def echo_content(content: Sequence[Any]) -> list[Any]:
    """A reply's content as it must be sent back: after a mid-output fallback, the blocks before
    the last ``fallback`` block keep only text (and fallback blocks, where they appeared)."""
    cut = _boundary(content)
    if cut < 0:
        return list(content)
    before = [b for b in content[:cut] if _type(b) in ("text", "fallback")]
    return before + list(content[cut:])


class ClaudeBackend:
    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        effort: str = "medium",
        max_tokens: int = 64000,
        system: str = SYSTEM,
        client_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.system = system
        self._client_factory = client_factory or anthropic.Anthropic
        self._client: Any = None
        self.messages: list[dict[str, Any]] = []  # the conversation, as the API takes it

    @property
    def title(self) -> str:
        return f"Claude ({self.model})"

    def reset(self) -> None:
        self.messages.clear()

    # ---- one prompt --------------------------------------------------------------------
    def send(self, prompt: str, tools: Tools, cancel: threading.Event) -> Iterator[ChatEvent]:
        start = len(self.messages)
        self.messages.append({"role": "user", "content": prompt})
        try:
            yield from self._turns(tools, cancel, start)
        except anthropic.AuthenticationError:
            del self.messages[start:]
            yield Failed(NOT_SIGNED_IN)
        except anthropic.PermissionDeniedError as exc:
            del self.messages[start:]
            yield Failed(f"Claude: not allowed ({exc.message})")
        except anthropic.NotFoundError as exc:
            del self.messages[start:]
            yield Failed(f"Claude: model {self.model!r} not found ({exc.message})")
        except anthropic.RateLimitError as exc:
            del self.messages[start:]
            wait = exc.response.headers.get("retry-after")
            yield Failed("Claude: rate limited" + (f"; retry in {wait} s" if wait else ""))
        except anthropic.APIStatusError as exc:
            del self.messages[start:]
            yield Failed(f"Claude: API error {exc.status_code}: {exc.message}")
        except anthropic.APIConnectionError:
            del self.messages[start:]
            yield Failed("Claude: cannot reach the API (network)")
        except anthropic.AnthropicError as exc:
            del self.messages[start:]
            yield Failed(f"Claude: {exc}")
        except TypeError as exc:
            # SDK 2.x raises TypeError("Could not resolve authentication method ...") when it
            # finds no credentials at all
            del self.messages[start:]
            if "authentication method" not in str(exc):
                raise
            yield Failed(NOT_SIGNED_IN)
        except BaseException:
            del self.messages[start:]  # keep the conversation valid for the next prompt
            raise

    def _turns(self, tools: Tools, cancel: threading.Event, start: int) -> Iterator[ChatEvent]:
        for _ in range(MAX_TOOL_ROUNDS):
            message = yield from self._stream_with_retries(tools, cancel)
            if message is None:  # stopped while streaming: nothing of this round is kept
                yield Finished("stopped")
                return
            if message.stop_reason == "refusal":
                del self.messages[start:]
                yield Failed(_refusal_text(message))
                return
            self.messages.append({"role": "assistant", "content": echo_content(message.content)})
            if message.stop_reason == "pause_turn":
                continue
            content = list(message.content)
            tool_uses = [b for b in content[_boundary(content) + 1 :] if _type(b) == "tool_use"]
            if message.stop_reason == "max_tokens":
                if tool_uses:  # truncated input: never run it, but answer every call
                    self._answer_unrun(tool_uses, "the reply hit max_tokens before this call")
                yield Finished("max_tokens")
                return
            if not tool_uses:
                yield Finished("done")
                return
            results = []
            for block in tool_uses:
                if cancel.is_set():
                    results.append(_result(block.id, "stopped by the user", True))
                    continue
                args = block.input
                if not isinstance(args, dict):
                    results.append(_result(block.id, "tool input must be a JSON object", True))
                    continue
                outcome = tools.call(block.name, args)
                results.append(_result(block.id, outcome.content, outcome.is_error))
            self.messages.append({"role": "user", "content": results})
            if cancel.is_set():
                yield Finished("stopped")
                return
        yield Notice(f"(stopped after {MAX_TOOL_ROUNDS} model calls for one prompt)")
        yield Finished("max_tool_rounds")

    def _stream_with_retries(self, tools: Tools, cancel: threading.Event):
        for attempt in range(JSON_RETRIES + 1):
            try:
                return (yield from self._stream_once(tools, cancel))
            except ValueError:
                # a streamed tool input that is not JSON at all; the SDK raises before the
                # tool_use block completes, so there is no call to answer: ask again
                if attempt == JSON_RETRIES:
                    raise anthropic.AnthropicError(
                        "the model's tool input was not valid JSON"
                    ) from None
                yield Notice("(tool input was not valid JSON; asking again)")
        return None

    def _stream_once(self, tools: Tools, cancel: threading.Event):
        client = self._get_client()
        with client.beta.messages.stream(**self._request(tools.specs)) as stream:
            for event in stream:
                if cancel.is_set():
                    return None
                if event.type == "text":
                    yield TextDelta(event.text)
                elif (
                    event.type == "content_block_start" and _type(event.content_block) == "fallback"
                ):
                    to = getattr(getattr(event.content_block, "to", None), "model", None)
                    yield Notice(f"(declined by {self.model}; continued on {to or 'a fallback'})")
            return stream.get_final_message()

    def _request(self, specs: Sequence[ToolSpec]) -> dict[str, Any]:
        params: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": self.system,
            "messages": list(self.messages),
            "output_config": {"effort": self.effort},
            "cache_control": {"type": "ephemeral"},
            "betas": [FALLBACK_BETA],
            "fallbacks": "default",
        }
        if specs:
            params["tools"] = [tool_param(s) for s in specs]
        return params

    def _get_client(self) -> Any:
        if self._client is None:
            self._client = self._client_factory()
        return self._client

    def _answer_unrun(self, tool_uses: Sequence[Any], why: str) -> None:
        self.messages.append(
            {"role": "user", "content": [_result(b.id, why, True) for b in tool_uses]}
        )


def _result(tool_use_id: str, content: str, is_error: bool) -> dict[str, Any]:
    result = {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}
    if is_error:
        result["is_error"] = True
    return result


def _refusal_text(message: Any) -> str:
    details = getattr(message, "stop_details", None)
    category = getattr(details, "category", None)
    explanation = getattr(details, "explanation", None)
    text = "Claude declined this request"
    if category:
        text += f" ({category})"
    if explanation:
        text += f": {explanation}"
    return text + ". It was taken out of the conversation; rephrase and send again."
