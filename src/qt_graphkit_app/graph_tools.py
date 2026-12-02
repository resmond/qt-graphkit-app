"""Graph actions offered to the chat windows: show, expand, select, describe, named queries.

Temporary app glue: the plan puts this tool registry over ``Graphkit`` in qt-graphkit's
``api/`` ("Queued: AI scripting interface"); when it lands, this module adapts that registry
instead. Handlers run on the GUI thread (``chat.ToolBox``), like the console's ``gk``.
"""

from __future__ import annotations

from typing import Any

from qt_graphkit.api import Graphkit

from qt_graphkit_app.chat import ToolSpec

NODE_ID = {"type": "string", "description": "A node id as shown by describe_view."}


def _obj(props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }


def graph_tools(gk: Graphkit) -> list[ToolSpec]:
    def describe_view(limit: int = 50) -> dict[str, Any]:
        nodes = list(gk.graph.nodes.values())
        source = gk.widget.explorer.source.describe() if gk.widget.explorer else None
        return {
            "source": source.name if source else None,
            "named_queries": [
                {"name": q.name, "params": list(q.params), "doc": q.doc}
                for q in (source.queries if source else ())
            ],
            "shown": len(nodes),
            "selected": gk.selected,
            "nodes": [{"id": n.id, "type": n.type, "label": n.label} for n in nodes[:limit]],
        }

    def show(node_id: str) -> list[str]:
        return gk.show(node_id, depth=1)

    def expand(node_id: str) -> dict[str, Any]:
        e = gk.expand(node_id)
        return {"added": list(e.added), "more_waiting": e.truncated, "remaining": e.remaining}

    def select(node_ids: list[str]) -> list[str]:
        gk.select(*node_ids)
        return gk.selected

    def node(node_id: str) -> dict[str, Any]:
        n = gk.node(node_id)
        return {"id": n.id, "type": n.type, "label": n.label, "properties": dict(n.properties)}

    def query(name: str, params: dict[str, Any] | None = None) -> list[str]:
        return gk.query(name, **(params or {}))

    return [
        ToolSpec(
            "describe_view",
            "What the graph view shows now: the open source, its named queries, the shown "
            "nodes (up to limit) and the selection.",
            describe_view,
            _obj({"limit": {"type": "integer", "minimum": 1}}, []),
        ),
        ToolSpec(
            "show",
            "Show a node and its neighbours, replacing what is shown.",
            show,
            _obj({"node_id": NODE_ID}, ["node_id"]),
        ),
        ToolSpec(
            "expand",
            "Add the next batch of a shown node's neighbours.",
            expand,
            _obj({"node_id": NODE_ID}, ["node_id"]),
        ),
        ToolSpec(
            "select",
            "Select these nodes in the view (the user sees them highlighted).",
            select,
            _obj({"node_ids": {"type": "array", "items": NODE_ID}}, ["node_ids"]),
        ),
        ToolSpec(
            "node",
            "A shown node's type, label and properties.",
            node,
            _obj({"node_id": NODE_ID}, ["node_id"]),
        ),
        ToolSpec(
            "query",
            "Run one of the source's named queries (see describe_view) and show the result.",
            query,
            _obj(
                {"name": {"type": "string"}, "params": {"type": "object"}},
                ["name"],
            ),
        ),
    ]
