"""Sources the app offers in its Source menu: name -> factory.

Phase 1c has one built-in demo; Phase 1d adds the Neo4j / codegraph sources here.
"""

from __future__ import annotations

from collections.abc import Callable

from qt_graphkit.api import Edge, EdgeType, Graph, InMemorySource, Node, NodeType, TypeRegistry
from qt_graphkit.sources import GraphSource

DEMO_TYPES = TypeRegistry(
    [
        NodeType("DocumentObjectType", "Object type", style={"color": "#3a6ea5"}),
        NodeType("PropertyType", "Property type", style={"color": "#5a8a3a"}),
        NodeType("Function", "Function", style={"color": "#a06030"}),
    ],
    [
        EdgeType("DERIVES_FROM"),
        EdgeType("DECLARES_PROPERTY"),
        EdgeType("CONTAINS"),
        EdgeType("CALLS"),
    ],
)


def demo_source() -> InMemorySource:
    """A small PartDesign-shaped graph, named after FreeCAD's real types (226841e6cd)."""
    g = Graph()
    types = {
        "App::DocumentObject": None,
        "App::GeoFeature": "App::DocumentObject",
        "Part::Feature": "App::GeoFeature",
        "PartDesign::Feature": "Part::Feature",
        "PartDesign::FeatureAddSub": "PartDesign::Feature",
        "PartDesign::ProfileBased": "PartDesign::FeatureAddSub",
        "PartDesign::FeatureExtrude": "PartDesign::ProfileBased",
        "PartDesign::Pad": "PartDesign::FeatureExtrude",
        "PartDesign::Pocket": "PartDesign::FeatureExtrude",
    }
    for name in types:
        g.add_node(Node(name, "DocumentObjectType", name, {"origin": "cpp"}))
    for name, parent in types.items():
        if parent:
            g.add_edge(Edge(f"{name}>{parent}", "DERIVES_FROM", name, parent))
    for prop in ["App::PropertyLength", "App::PropertyVector", "App::PropertyBool"]:
        g.add_node(Node(prop, "PropertyType", prop))
    props = [
        ("PartDesign::FeatureExtrude", "Length", "App::PropertyLength"),
        ("PartDesign::FeatureExtrude", "Direction", "App::PropertyVector"),
        ("PartDesign::FeatureExtrude", "AlongSketchNormal", "App::PropertyBool"),
        ("PartDesign::Pad", "Length", "App::PropertyLength"),
        ("PartDesign::Pocket", "Length", "App::PropertyLength"),
    ]
    for owner, name, ptype in props:
        g.add_edge(Edge(f"{owner}.{name}", "DECLARES_PROPERTY", owner, ptype, {"name": name}))
    for fn, owner in [
        ("PartDesign::Pad::execute", "PartDesign::Pad"),
        ("PartDesign::Pocket::execute", "PartDesign::Pocket"),
        ("PartDesign::FeatureExtrude::buildExtrusion", "PartDesign::FeatureExtrude"),
    ]:
        g.add_node(Node(fn, "Function", fn.rsplit("::", 1)[-1] + "()", {"class": owner}))
        g.add_edge(Edge(f"{owner}/{fn}", "CONTAINS", owner, fn))  # class -> member, as codegraph
    for caller in ["PartDesign::Pad::execute", "PartDesign::Pocket::execute"]:
        callee = "PartDesign::FeatureExtrude::buildExtrusion"
        g.add_edge(Edge(f"{caller}>{callee}", "CALLS", caller, callee))
    return InMemorySource(g, DEMO_TYPES, name="demo: PartDesign types")


# Factories, so a source is only built (or connected) when chosen.
REGISTRY: dict[str, Callable[[], GraphSource]] = {"demo": demo_source}
DEFAULT_SEEDS: dict[str, tuple[str, ...]] = {"demo": ("PartDesign::Pad",)}
