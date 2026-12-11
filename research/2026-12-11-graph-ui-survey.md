# Graph UI survey (2026-12-11)

Why: NodeGraphQt was picked two years ago for Qt, Python, a reasonable feature set and code a
Python newcomer can read. This survey looks wider, mostly for alternatives when we open similar
functions outside the thick client: (a) on the web, (b) for richer views of graphs too large for
comfortable Python memory, and (c) in 3D / VR. Scouting only; see [README](README.md).

## The three leads

### a) Nuke's node graph

Nuke's node graph (the "DAG") is Foundry's own closed code; not a library, and nothing about how
it is built is published. Open tools in the same family:

- **Gaffer** (Image Engine, BSD): the best open example of a Nuke-class graph editor in Python and
  Qt. Detail below.
- **Natron**: open-source compositor in C++/Qt that copies Nuke's workflow on purpose; a reference
  for the look, harder code.
- NodeGraphQt itself documents embedding in a Nuke panel, so the original pick is in the family.

### b) The Rust tool from the video

Not identified. Likely candidates:

- **egui-snarl**: node graphs for egui (Rust immediate-mode UI), v0.9, the most active of its kind;
  serde for saving.
- **egui_node_graph / egui-graph-edit**: the graph UI of Blackjack (procedural 3D modelling);
  original archived, the fork lives.
- **Graphite** (Apache 2.0): 2D design tool built around a node-graph engine (Graphene); Rust
  compiled to WebAssembly, runs in the browser; engine usable on its own; FOSDEM 2026 talk.

### c) Game engines and 3D glasses

- **Godot** has `GraphEdit` (its visual shader editor's graph); marked experimental, a flat 2D
  control. Godot's OpenXR support is mature, so: a 2D graph on a panel in a 3D scene, or our own
  3D graph. No existing Godot or Bevy graph-in-3D project found.
- **Browser first**: `3d-force-graph-vr` (A-Frame) and `3d-force-graph-ar`, siblings of
  `3d-force-graph` and `react-force-graph` (vasturiano, MIT). Feed nodes and links as JSON, stand
  inside the graph in a headset browser. About an afternoon to try with a Neo4j export.
- Research: **Graph2VR** (LGPL, SPARQL results as 3D graphs in VR), **GAV-VR** (Unity, AGPL, graph
  layout and analysis in VR). Lesson from the published review: most VR graph tools only display;
  few let you query or act.
- Which glasses matters: display glasses (XREAL kind) act as a big floating monitor; a VR headset
  (Quest kind) opens WebXR in the browser and OpenXR in engines.

## The wider field

| Need | Candidates |
|---|---|
| Web node editor (ports and wires, like NodeGraphQt) | React Flow / Svelte Flow (xyflow, most used, active); Rete.js (visual programming: typed sockets, dataflow); LiteGraph.js (canvas; quiet since 2024; ComfyUI's interface grew from it, unverified) |
| Web display of large graphs (dots and lines) | sigma.js + graphology (tens of thousands); cosmos.gl / Cosmograph (GPU layout, claims millions) |
| Desktop app for large graphs | Graphia (C++/Qt 6, 3D; check its licence file, metadata conflicts) |
| Other thick-client node editors | QtNodes (paceholder, C++/Qt, headless model); imgui-node-editor / imnodes (Dear PyGui bindings); Ryven, PyFlow (Python) |

Observations (not proposals):

1. "Web" is two products: a node editor and a large-graph viewer. NodeGraphQt is the first; most
   Neo4j browsing is the second.
2. The scaling limit is usually not Python holding data (Neo4j holds it, the view shows a slice)
   but one Qt scene item per node. GPU renderers take flat arrays of positions and colours; Python
   can still decide what to show and hand the arrays over.
3. Nothing seen makes swapping NodeGraphQt worthwhile inside a Python/Qt desktop app.

## Gaffer's Graph Editor in detail

Gaffer: open-source lighting and look-development application (Image Engine). C++ core (Cortex
libraries; lazy, multi-threaded evaluation), user interface in Python over Qt.

**How it is drawn.** Not Qt's scene-and-items system. Gaffer draws its own interface elements
("Gadgets") with OpenGL, the same system as its 3D viewer. `python/GafferUI/GraphEditor.py` is a
short Python class putting a `GraphGadget` in a `ViewportGadget`; nodes, plugs, connections,
backdrops, dots and annotations are C++ gadgets with Python bindings (`NodeGadget.h`,
`ConnectionGadget.h`, `BackdropNodeGadget.h`, `AnnotationsGadget.h`,
`AuxiliaryConnectionsGadget.h`, `StandardGraphLayout.h`, `NoduleLayout.h` under
`include/GafferUI`).

**Working in it** (from Controls and Shortcuts, the Box Node page and the Gaffer Bot tutorial):

- Data flows top to bottom: inputs on top of a node, outputs below. `/` hides unconnected plugs.
- **Boxes**: wrap a selection into a sub-graph; `BoxIn` / `BoxOut` stand in for its connections;
  promote a plug from inside so it is edited on the Box; nest to any depth; Down / Up arrow step
  in and out, or "Show Contents" opens the inside in a new tab; a PassThrough lets a Box be
  disabled; export a Box as a reusable reference (`.grf`).
- **Navigation**: back / forward history (`[` `]`); Ctrl+F finds a node; F frames the selection.
- **Bookmarks**: bookmark a node, Ctrl+1..9 numbers it, 1..9 jumps to it, Ctrl+B lists them;
  "Connect Bookmark" wires a plug to a bookmarked node without a long wire.
- **Focus node vs selection**: one node is the *focus* (drives the viewer and hierarchy), the
  *selection* drives the editing panel. Backtick jumps to the focus, Ctrl+backtick sets it.
- **Pinning**: every editor panel can follow the focus, follow the selection, be pinned to a
  fixed node, or pinned to a bookmark (P, N, backtick, 1..9).
- **Organising**: backdrops (coloured, titled areas), dots (reroute points), node colour (C),
  annotations on nodes, auxiliary connections (non-data links drawn in their own style),
  Ctrl+L auto-arrange of the selection; selecting upstream (Shift+Alt+click) or downstream
  (Ctrl+Alt+click) of a node.
- Saved graphs are Python scripts; the application is configured by Python.

**MCP (1.7.5, 2026).** `gaffer mcp` runs a session without the interface for an agent (stdio;
`claude mcp add gaffer-headless -- gaffer mcp`). A Python Editor setting (`mcpEnabled`) lets an
assistant run Python in a live session and screenshot the interface or image-node output for
feedback. API: `Gaffer.MCP.Server`, `HTTPServer`, `StreamServer`, `Tool` / `BasicTool` for
custom tools. No read-only mode or permission model; the docs warn it gives "full control".

**Screenshots** (linked, not copied):

- Whole application, Graph Editor at the bottom, focus ring on Group:
  <https://www.gafferhq.org/documentation/1.7.8.1/_images/mainGroupNode.png>
- A production shader graph with coloured backdrops and dots:
  <https://www.gafferhq.org/img/headers/header_graph.jpg>
- Nested Boxes diagram: <https://www.gafferhq.org/documentation/1.7.8.1/_images/illustrationBoxNesting.png>
- Wrapping nodes into a Box (animation):
  <https://www.gafferhq.org/documentation/1.7.8.1/_images/taskBoxUpNodes.gif>
- More in the tutorial: `mainDefaultLayout.png`, `graphEditorSecondShaderNodes.png`,
  `graphEditorPathFilterNode.png`, `exampleBoxBasics.png` under
  <https://www.gafferhq.org/documentation/1.7.8.1/_images/>
- Introduction video (2022): <https://vimeo.com/739829903>

## Sources

- NodeGraphQt docs: <https://docsearch.algolia.com/mcp/docs/repo/jchanvfx/nodegraphqt>; QtNodes:
  <https://qtnodes.readthedocs.io/en/latest/overview.html>
- egui-snarl <https://github.com/zakarumych/egui-snarl>; egui_node_graph
  <https://github.com/ealmloff/egui_node_graph>; egui-graph-edit
  <https://docs.rs/crate/egui-graph-edit/0.8.0>; gruph <https://github.com/cowlicks/gruph>
- Graphite <https://github.com/GraphiteEditor/Graphite>, <https://graphite.art/>, Graphene guide
  <https://www.graphite.rs/volunteer/guide/graphene>
- Godot GraphEdit <https://docs.godotengine.org/en/4.6/classes/class_graphedit.html>
- 3d-force-graph-vr <https://npmjs.com/package/3d-force-graph-vr>; react-force-graph
  <https://github.com/vasturiano/react-force-graph>
- Graph2VR <https://github.com/molgenis/Graph2VR>, paper
  <https://academic.oup.com/database/article/7613396>; VR graph review
  <https://pmc.ncbi.nlm.nih.gov/articles/PMC11184448>; GAV-VR paper
  <https://kops.uni-konstanz.de/bitstreams/67308ac6-7e41-45f9-975a-7708881b5fe6/download>
- sigma.js <https://sigmajs.org>; Cosmograph note
  <https://cesta.stanford.edu/news/seeing-shape-knowledge-network-graphs-text-embeddings-and-cosmograph>;
  Carina <https://arxiv.org/pdf/1702.07099>; MSAGLJS <https://arxiv.org/html/2605.17498v1>
- Node editor comparison
  <https://www.pistack.xyz/posts/2026-09-09-node-based-ui-editors-react-flow-rete-litegraph-comparison/>;
  xyflow <https://github.com/xyflow/xyflow>
- Graphia <https://github.com/graphia-app/graphia>, paper
  <https://pmc.ncbi.nlm.nih.gov/articles/PMC9352203>
- Gaffer: Controls and Shortcuts
  <https://www.gafferhq.org/documentation/1.7.8.1/Interface/ControlsAndShortcuts/index.html>;
  Box Node <https://www.gafferhq.org/documentation/1.7.8.1/WorkingWithTheNodeGraph/BoxNode/index.html>;
  tutorial <https://www.gafferhq.org/documentation/1.7.8.1/GettingStarted/TutorialAssemblingTheGafferBot/index.html>;
  1.7.5.0 notes <https://www.gafferhq.org/documentation/1.7.5.0/ReleaseNotes/1.7.5.0.html>;
  `gaffer mcp` <https://www.gafferhq.org/documentation/1.7.5.0/Reference/CommandLineReference/mcp.html>;
  source <https://github.com/GafferHQ/gaffer>; Digital Production on 1.7.6
  <https://digitalproduction.com/2026/11/10/gaffer-1-7-6-painting-lighting-and-mcp/>
