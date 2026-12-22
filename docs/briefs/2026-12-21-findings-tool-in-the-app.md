---
id: brief-2026-12-21-findings-tool-in-the-app
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@7a00e20
read_first:
  - ../graphkit-core/src/graphkit_core/findings_tools.py
  - src/qt_graphkit_app/main.py
  - tests/test_graph_tools.py
  - docs/editor-link.md
---
# Brief: offer the findings probe in the app's chat and over the editor link

**Acting repository:** qt-graphkit-app. The probe itself is done in graphkit-core (`873a691`, `f7671e4`): the tool
`findings_for` and, in codegraph's mapping, *Measures* and *Findings* tables for functions and files. The tables
already show in the text viewer after the source text, with no change here. The tool is not offered yet: this
brief registers it, so the chat and agents over the editor link (and so MCP) can ask it.

## To build

1. **Register the tool** in the window's tool list (`main.py`, beside `near_miss_tools` and `reveal_tools`):

   ```text
   from graphkit_core.findings_tools import findings_tools
   ...
   + findings_tools(lambda: self.gk.widget.text, lambda i: self.gk.widget.graph.nodes.get(i))
   ```

   `self.gk.widget.text` is the open source's node text provider (`NoText` when it has none; the tool then says so),
   and the lookup gives a shown node or None. If `Graphkit` offers these without reaching into its widget, use that.
2. **The tool-list test** (`tests/test_graph_tools.py`) names every tool in order: add `findings_for` where it
   lands.
3. **The editor-link doc,** if it lists tools by group: `findings_for` is in the `node-text` group, read-only, no
   approval.

**Not here:** anything in the probe's queries or its answer (graphkit-core), new findings (codegraph's night run).

## Check

- With the codegraph source open and a function shown (e.g. `PartDesign::FeatureExtrude::buildExtrusion`), the chat's
  `findings_for` gives its measures (522 lines, complexity 83) and its clang-tidy findings, with the notes on what it
  cannot see.
- On the demo source it says the source has no tables of node text, and does not fail.
- Over the editor link, `tools.list` includes it and `tools.call` returns the same answer.

## Done when

The tool is offered in the chat and over the editor link, the app's tests pass, and the owner has asked it once about
a function in the app.
