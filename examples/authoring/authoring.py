"""Author a query on the schema by choosing offers (D67): cards, snuggles and phantoms.

    qt-graphkit-app --script examples/authoring/authoring.py

Opens the authoring window on codegraph's FreeCAD schema (the live source's probe, or its
cache), on the eight-variable query the draft opened on, always from a Class. Click a phantom to
add it; click a tab for its card; click a card to move the cursor there; point at a tab or a
phantom for its callout. Options (bottom right), Tuning (bottom left), Focus change (top right)
and the Overview (top left) are cards: they shrink, grow and stay as you leave them; Options
turns each of the others off. The same window is View > Author a query on the schema.
"""

from graphkit_core.schema import SchemaStore

from qt_graphkit_app import state

# the draft's eight-variable query, rebuilt by choosing offers alone
MOVES = [
    ("filter", "qname"),
    ("filter", "def"),
    ("optional", True),
    ("step", "CONTAINS", "out", "Function"),
    ("step", "CALLS", "in", "Function"),
    ("step", "DECLARED_IN", "out", "File"),
    ("move", "c"),
    ("step", "INHERITS", "out", "Class"),
    ("move", "c"),
    ("step", "CONTAINS", "out", "Field"),
    ("move", "f"),
    ("step", "OVERRIDES", "out", "Function"),
    ("move", "f"),
    ("step", "READS", "out", "Field"),
]

schema = None
if app_window.source_name == "codegraph":  # noqa: F821 - provided by the app
    schema = gk.schema or gk.load_schema(wait=True)  # noqa: F821
if schema is None:  # the probe cached the last time codegraph was open
    schema = SchemaStore(state.cache_dir() / "schemas").load("codegraph", "freecad")
if schema is None:
    print("No codegraph schema: open the codegraph source once, then run this again.")
else:
    authoring = app_window.open_authoring(schema, "Class", MOVES)  # noqa: F821
    print(f"authoring on {schema.source} / {schema.project}, probed {schema.probed_at[:10]}")
