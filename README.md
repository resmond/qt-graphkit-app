# qt-graphkit-app

Standalone app that hosts and tests [qt-graphkit](https://github.com/resmond/qt-graphkit). It expects `qt-graphkit` checked
out next to it (`../qt-graphkit`, an editable uv path dependency).

```
uv sync
uv run qt-graphkit-app      # main window: graph area + Python console
uv run pytest
```

Status: Phase 1c. The window holds qt-graphkit's `GraphWidget` (scene, property panel, status
line), a **Source** menu (a built-in PartDesign demo for now; Neo4j / codegraph arrive in Phase 1d),
a **View** menu (Layout `Ctrl+L`, Expand selected `Ctrl+E`, Hide selected `Del`) and a Python
console whose `gk` drives the same graph you see:

```
gk.show('PartDesign::Pad'); gk.expand('PartDesign::Pad'); gk.selected
gk.on_selection(print)
run('examples/type_hierarchy.py')
```

Double-click a node to bring in its next batch of neighbours. Example scripts run from the
console with `run(...)` or from the command line:

```
uv run qt-graphkit-app --source demo --script examples/expand_callers.py
```

License: LGPL-2.1-or-later. See [LICENSE](LICENSE).
