---
id: brief-2026-12-22-open-in-editor-menu-item
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@5c81719
read_first:
  - src/qt_graphkit_app/presenter.py
  - ../graphkit-core/docs/briefs/2026-12-22-locate-editor-positions.md
  - ../qt-graphkit-vscode/docs/briefs/2026-12-22-vscode-trees-reveal-and-open.md
---
# Brief: "Open in editor" on a graph node - the app sends events.open

**Acting repository:** qt-graphkit-app. Part of milestone **VS Code trees** ("steers the app (reveal, open)"),
for qt-graphkit-vscode's brief `brief-2026-12-22-vscode-trees-reveal-and-open`.

## Where it stands (2026-12-22)

- graphkit-core (graphkit-core@a08a408) takes the app's notification `events.open` {id} on the presenter link,
  finds the node's place (`graphkit_core.locate`) and sends every editor `editor.open` {path, line, end, revision,
  moved, message}.
- qt-graphkit-vscode 0.0.13 opens the file at the line when `editor.open` arrives, and has Reveal in Graph
  (`locate.at`, which ends in `present.select` here) and Open Graph Selection in Editor.
- The app sends no `events.open` yet: nothing in the graph asks for it.

## The task

1. An **Open in editor** item on a graph node's context menu (and, if it fits, a key), offered while the presenter
   link to graphkit-core is up. It sends `events.open` {id} for the node under the menu; nothing else (the rule of
   where the node's text is stays in graphkit-core).
2. Put the item in through qt-graphkit's (or the app's) own menu extension point; NodeGraphQt itself is not changed.
3. A test with the presenter link faked: the item is offered with the link and sends `events.open` with the id;
   without the link it is not offered (or is disabled).
4. `docs/editor-link.md`: `events.open` in the list of events the app sends.

## Done when

- Right-click on a FreeCAD function node in the codegraph preset, Open in editor: VS Code opens the file at the
  function's first line.
- Reported back to qt-graphkit-vscode's brief.

## Not in this brief

The extension's side and the core's methods (both done).
