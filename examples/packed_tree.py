"""A real tree, packed, with the view following a cursor down it (D62).

The demo's type hierarchy from App::DocumentObject (DERIVES_FROM, read from base to derived),
with each class's properties and functions as its children. The cursor walks down to
PartDesign::Pad, one step every STEP_MS; the rich cards are the cursor, its parent and its first
child (the presentation rules' default); the view follows with the core's framing.

From the app's console:   run('examples/packed_tree.py')
From the command line:    qt-graphkit-app --script examples/packed_tree.py
Names provided by the app: gk (the graph on screen), app_window.
"""

from qt_graphkit._qt import QtCore

ROOT, GOAL = "App::DocumentObject", "PartDesign::Pad"
STEP_MS = 1800

if app_window.source_name is None:  # noqa: F821 - provided by the app
    app_window.open_source("demo")  # noqa: F821
gk.show(ROOT)  # noqa: F821

# the tree: a class's derived classes, then what it declares and contains
children: dict[str, list[str]] = {}
seen, edge = {ROOT}, [ROOT]
while edge:
    nxt = []
    for node in edge:
        gk.expand(node, direction="in", types={"DERIVES_FROM"})  # noqa: F821
        gk.expand(node, direction="out", types={"DECLARES_PROPERTY", "CONTAINS"})  # noqa: F821
        kids = gk.neighbours(node, "in", {"DERIVES_FROM"})  # noqa: F821
        kids += gk.neighbours(node, "out", {"DECLARES_PROPERTY", "CONTAINS"})  # noqa: F821
        kids = [k for k in sorted(kids) if k not in seen]
        seen.update(kids)
        children[node] = kids
        nxt += kids
    edge = nxt
parent = {k: p for p, ks in children.items() for k in ks}
path = [GOAL]
while path[-1] in parent:
    path.append(parent[path[-1]])
path.reverse()  # ROOT ... GOAL


def rich_for(cursor: str) -> list[str]:
    out = [cursor] + ([parent[cursor]] if cursor in parent else [])
    return out + children.get(cursor, [])[:1]


def step(i: int = 0) -> None:
    cursor = path[i]
    rich = rich_for(cursor)
    gk.packed(ROOT, children, rich=rich, cursor=cursor)  # noqa: F821
    gk.select(cursor)  # noqa: F821
    frame = gk.follow(cursor, *children.get(cursor, []), rich=rich)  # noqa: F821
    print(f"cursor {cursor}: frame holds {frame.held if frame else '-'}")
    if i + 1 < len(path):
        QtCore.QTimer.singleShot(STEP_MS, lambda: step(i + 1))


step()
