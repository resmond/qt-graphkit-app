"""Materials.add's control flow, shown with its rule sets (D65): a fixture, not a live source.

    qt-graphkit-app --script examples/presentation-rules/materials_add.py

The View card (bottom left) has a "Show:" choice: As written, Check, then do, Main path, Fail
fast. Each is an intent; its composite rules run with no model in the loop. A click on a row of
a box opens what was folded into it. Fail fast proposes the code in its order, in a pane on the
right; nothing is applied. ``control-flow.toml`` is the perspective with its rule sets,
``materials-add-flow.yaml`` the graph (converted once from codegraph's export).
"""

from pathlib import Path

import yaml
from graphkit_core.model import Edge, EdgeType, Graph, Node, NodeType, TypeRegistry
from graphkit_core.sources import InMemorySource

HERE = Path(__file__).resolve().parent


def flow_source(path: Path) -> InMemorySource:
    """The file's graph: a node per block, an edge per link, named by the link (yes, no, then)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    graph = Graph()
    for node_id, n in data["nodes"].items():
        props = {k: v for k, v in n.items() if k not in ("type", "name")}
        graph.add_node(Node(node_id, n["type"], n["name"], props))
    links = data.get("links") or []
    for a, link, b in links:
        graph.add_edge(Edge(f"{a}-{link}-{b}", link, a, b))
    types = TypeRegistry(
        [NodeType(t, style={"color": c}) for t, c in data["types"].items()],
        [EdgeType(x, style={"label": "always"}) for x in sorted({x for _, x, _ in links})],
    )
    return InMemorySource(graph, types, data["title"])


source = flow_source(HERE / "materials-add-flow.yaml")
gk.open(source)  # noqa: F821 - the window's console names
gk.show(*source.graph.nodes, depth=0)  # noqa: F821
gk.use(HERE / "control-flow.toml", fetch=False)  # noqa: F821
gk.show_rule_set("check-then-do")  # noqa: F821
app_window.empty_hint.hide()  # noqa: F821
app_window.setWindowTitle("Presentation rules: Materials.add")  # noqa: F821
