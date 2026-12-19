"""Arrangements (qt-graphkit D70): the layers a FreeCAD class's callers view comes from, shown flat,
melded or as a stack of planes in space. A fixture, not a live source.

    qt-graphkit-app --script examples/arrangements/arrangements.py

``chain.json`` is five layers, top down: presentation (the perspective's rules and looks), return
type (the roles of the result), query (its variables), schema (the labels and steps it uses) and
lineage (the kinds of fact, the parser's elements and limits behind them). It was exported once
from the stack-and-meld draft's reading of codegraph's graph. View > Arrangement switches; the
toolbar's layer is the one a flat view shows, or the upper of a meld. Drag a node in a flat view
and it stays moved in every arrangement; click a node for its own lines through every layer.
"""

from pathlib import Path

from graphkit_core.arrangement import Layered

HERE = Path(__file__).resolve().parent

window = app_window.arrangements.show(Layered.load(HERE / "chain.json"))  # noqa: F821
window.view.arrange("meld", ["query", "schema"], "woven")
