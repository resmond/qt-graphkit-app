"""Tools a model may call: their description, their result, and a plain (Qt-free) runner.

A ``ToolSpec`` carries what a backend sends to its model (name, description, JSON Schema for
the arguments) and the Python handler that does the work. Backends call tools through the
``Tools`` protocol; ``DirectTools`` runs handlers in the calling thread (scripts, tests), and
``chat.bridge.ToolBox`` runs them on the Qt GUI thread (the app).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Protocol

NO_ARGS: Mapping[str, Any] = MappingProxyType({"type": "object", "properties": {}})


@dataclass(frozen=True)
class ToolSpec:
    """One action a model may trigger.

    ``schema`` is the JSON Schema of the arguments (an object). ``needs_approval`` marks
    tools that change something or run code: the app asks the user before each call.
    """

    name: str
    description: str
    handler: Callable[..., Any]
    schema: Mapping[str, Any] = field(default=NO_ARGS)
    needs_approval: bool = False


@dataclass(frozen=True)
class ToolOutcome:
    """What the model is told: the result as text, and whether it is an error."""

    content: str
    is_error: bool = False


def run_handler(spec: ToolSpec, args: Mapping[str, Any]) -> ToolOutcome:
    """Call ``spec``'s handler with ``args``; the result (or the exception) as an outcome."""
    try:
        result = spec.handler(**dict(args))
    except Exception as exc:  # noqa: BLE001 - reported to the model, which can try again
        return ToolOutcome(f"{type(exc).__name__}: {exc}", is_error=True)
    return ToolOutcome(as_text(result))


def as_text(result: Any) -> str:
    if result is None:
        return "ok"
    if isinstance(result, str):
        return result
    return json.dumps(result, default=str, ensure_ascii=False)


class Tools(Protocol):
    """What a backend sees: the tool descriptions, and a way to call one by name."""

    @property
    def specs(self) -> Sequence[ToolSpec]: ...

    def call(self, name: str, args: Mapping[str, Any]) -> ToolOutcome: ...


class DirectTools:
    """Runs handlers in the calling thread, no approval. For scripts and tests."""

    def __init__(self, specs: Iterable[ToolSpec] = ()) -> None:
        self._specs = {s.name: s for s in specs}

    @property
    def specs(self) -> Sequence[ToolSpec]:
        return tuple(self._specs.values())

    def call(self, name: str, args: Mapping[str, Any]) -> ToolOutcome:
        spec = self._specs.get(name)
        if spec is None:
            return ToolOutcome(f"unknown tool {name!r}", is_error=True)
        return run_handler(spec, args)
