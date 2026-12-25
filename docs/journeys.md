# Journeys

A **journey** (working name) is a thought experiment that we want to make reproducible. It starts
from a known view, moves step by step towards a purpose (the `[x]`), and asks two questions at
each step:

- What does the view reveal to the person looking at it?
- What does the same view tell the chat session, and what should the chat ask or suggest?

`[x]` is not a node. It is a context brought together for a purpose, for example:

- understanding how something works (the render loop);
- deciding where a new capability goes;
- finding where an operation goes wrong;
- finding the right place to walk through a chain of events.

The journey framework is experimental. Once we understand it better, it becomes something more
refined. The same tools (MCP controls for context and view changes) could later drive scripted
presentations that teach complex material to new users.

Each journey is written down here first. It becomes runnable as we build what it needs.

## How we explore: guesses on buttons

Open questions are explored by showing **best guesses** rather than by discussing them in the
abstract. A journey file (`examples/journeys/*.toml`, opened from the **Journey** menu) lists the
guesses. Each guess is offered under Journey in the Explorer (until 2026-12-16 also as a button along the bottom of
the graph; that row was dropped while the bars become malleable). Choosing one shows the guess:

- its perspective and parameters, which set what is fetched, the layout, the looks and the camera;
- the nodes it selects and the panels it shows or hides;
- a card that gives the question, the best guess, what the view shows, what the chat would be
  told, and what is not built yet.

After trying them, we discuss what works and what to change. The file then changes, and
the running understanding below is updated. The format is graphkit-core's `graphkit_core.journey`
and the buttons are qt-graphkit's (D29).

## Mutations: buttons around a node (D30)

While a journey is open, selecting a node brings up buttons around it: the **mutations** it
offers (`examples/journeys/mutations.toml`). They fade in while the cursor is near the node.
They fade out when it moves away or a button is pressed, and fade back when the cursor returns.
Each mutation shows the node's neighbourhood another way. The node stays selected, and the
nodes that are new glide out from it.

| Node | Mutation | What it shows |
|---|---|---|
| A module (Gui, Part, ...) | Dependencies | A **pose**: the module across the top, one port per kind of thing it uses (resource allocation, compute, threading and flow control, communication, scene graph, user interface, data and text), and under each port what it uses most of that kind |
| A module | Inside | A **nest**: the module's box holds its areas (directories), each area's box its largest classes, with the calls between them |
| Coin3D | Called by | A pose: Coin3D across the bottom, one port per kind of call (scene graph, fields, rendering, actions and picking, camera and view, math), the areas that make those calls above |
| Coin3D | Rendering, Data, Scene and camera pathways | A pose: Coin3D on the right, one port per step of the pathway (render manager, render action, GL state; fields, engines, sensors; camera, view volume, picking), the classes that take those steps on the left, and the calls between them |
| Any component | Back to the layers | The components in their layers, each layer a **container** (a virtual node) |

Two guesses start here: **Layers as containers** and **Coin3D, by its buttons**.

## Running understanding

What each journey needs, sorted into three groups. This list is updated after each discussion.

**a) Saved, parameterized context (produced by reasoning, then kept as data)**

- The `components` query in the codegraph preset: which files make a component, which layer it
  is in, which libraries count, and display names. These are judgements written down as Cypher.
- Perspective files (`examples/journeys/perspectives/`): layers as bands, colour per layer, size
  and line style in steps, focus and fading.
- Guesses (`examples/journeys/from-top-to-x.toml`): which focus answers a purpose (for example,
  the render loop is Gui, Coin3D, Qt and OpenGL), with parameters and the text for the chat.
- Mutations (`examples/journeys/mutations.toml`): which nodes offer which change, and the
  port categories. The categories are name patterns for now (for example `^SoGLRenderAction(::.*)?`
  is a render action), and their names are judgements: resource allocation, compute, threading
  and flow control, communication.
- Pose and nest perspectives: which face the focus takes for a question (dependencies at the
  top, callers at the bottom, pathways on the right), and what a container is.

**b) New coded capabilities**

- Built (D29):
  - named queries that return a derived graph (nodes and edges computed by the query);
  - journey files with guesses;
  - the row of buttons along the bottom of the graph (dropped 2026-12-16: guesses are under Journey in the Explorer);
  - the guess card.
- Built (D30):
  - poses: the focus on one face with a port per category, its nodes beyond each port;
  - nests: containers within containers, virtual (by a property) or real (by containment);
  - ports added for a derived graph's categories, and taken away when unused;
  - nodes that stay across a change keep their place and glide to the new one;
  - the action ring: mutations as buttons around the selected node, fading with the cursor.
- Built (D31):
  - a change in three steps: nodes leaving fade out, the nodes in both glide while the view
    moves to fit them, and new nodes, placed while hidden, fade in;
  - the layered layout shaped to the room, with long layers wrapped and wider gaps;
  - roll-out: few nodes with room to spare show their properties as cards, and many go back to
    names, so the view zooms out rather than shrink them.
- Built (D32, slice 1):
  - the backstage window: the presentation chain from query to change steps as a graph, tuned
    live with guided controls, each tuning a trail step;
  - Why: the rules, port and form behind a selected node's look;
  - tuning sets: named, saved collections of tunings.
- Built (D33):
  - editing inside the backstage cards, with channels added and taken away there;
  - a palette of named colours with roles (a first step towards themes), chosen on a wheel;
  - emphasis besides colour: strong border, halo, dashed border, bold name;
  - guideposts around the selected card: ways on and quick settings.
- Needed:
  - labelled ports as a roll-out, and roll-out under a perspective;
  - node size and line width that follow the data (now in steps);
  - drill-down: open a component into its parts in place, with the layers kept as context;
  - the files behind a derived edge;
  - edge rules by their ends' tier (now an edge to a faded node fades only as far as that node);
  - band labels at the side of the view, kept on screen;
  - saving and replaying a trail as a journey's steps;
  - the view as text for the chat;
  - port categories from tags or lenses, not from name patterns;
  - containers that open and close in place, with the lines between boxes summed;
  - a list inside a focused node, unrolled with a port per item;
  - stepping back through mutations (the trail has the steps, but no button for them);
  - pipes that do not run behind the nodes they pass (a pose's columns share one line);
  - more roles in the palette as they are found, and palettes per theme;
  - editing a rule's match, and adding or removing rules, in the backstage window;
  - Cypher as a graph, and the tool surface and view scripts in the backstage window (D32
    slices 2 and 3, after slice 1 has been used).

**c) Left to the chat and reasoning (for now)**

- Choosing `[x]` for a purpose, and the focus that serves it.
- Explaining what the view shows, and why a dependency exists.
- Judging whether an upward or same-layer dependency is intended.
- Proposing the next step down, and writing new guesses.
- Which mutation to offer for a node, and which categories its ports should have.
- Reading a pathway: which call comes first, and where to look next.

## The starting view: what a view's state consists of

| Element | Today | Gap |
|---|---|---|
| Source and revision | The source config; the loaded revision (`:Run.rev` in codegraph) | A journey does not record the revision, and nothing warns when the loaded revision differs |
| Selection (Cypher or a named query, with parameters) | Perspective `[selection]` | A named query returns nodes only. Edges are the stored relationships between those nodes, so derived edges (for example "module A depends on module B, n = 732") cannot be shown |
| Lenses in use | D26 lenses; rules match on `lens` | - |
| Interest (focus, edge types followed, context depth) | Perspective `[interest]`; tiers: focus, context, background | - |
| Arrangement (a dimension per axis) | Perspective `[arrangement]`: rank along edge types, band by a property, measure | - |
| Camera (viewpoint, pivot, target, zoom) | Perspective `[camera]`, `gk.viewpoint`, `gk.pivot`, `gk.frame` | - |
| How each kind of node and edge is drawn | Perspective `[[rules]]`: form, colours, opacity, scale, desaturate, edge style | Size and line width cannot follow data (scale is a constant). The `aggregate` and `expanded` forms are in the glossary but not built |
| Panels and cards shown (Cypher, Console, Lenses, Properties) and their placement | `state.json` (the last placement only) | Not part of a perspective or a journey |
| Selected node (what Properties shows) | - | Not recorded |
| What the chat is told and asked | - | Not built |
| The steps from the start to `[x]` | The trail records operations and can step back | A trail cannot be saved, named or replayed |

## The list

1. **from-top-to-[x]** (below): `examples/journeys/from-top-to-x.toml`

## 1. from-top-to-[x]

**Intent.** The overview at the start of most technical presentations. The application is at
the top. Below it are the large sub-systems it is built from, then the libraries they use, and
at the bottom the platform libraries (Qt and others). From there the journey descends towards
`[x]`: a workbench, a type (for example `PartDesign::Pad`) or a library. Along the way, the layers
above stay visible as faded context.

**The FreeCAD layers** (codegraph, FreeCAD revision `weekly-2026.12.02-65-g344524bb07`):

| Layer | Members (files in the graph) |
|---|---|
| Application | `Main` (the entry points of the executables) |
| Workbenches | `Mod/*`, for example Part 1101, CAM 968, TechDraw 834, PartDesign 453, Sketcher 340, Assembly 335; 22 `:Workbench` nodes |
| Core | `Gui` 1477, `App` 316, `Base` 302. None of these includes a header from `Mod/`, so the layering is clean |
| Bundled libraries | `3rdParty`: coin 299, salomesmesh 219, WildMagic4 166, boost 93, OndselSolver 33, ... |
| Platform libraries | Headers from the build environment: OpenCASCADE 585, Qt 6 346, Boost 103, VTK 91, SMESH 46, Xerces 38, PCL 30, Eigen 10, Python 3 |

Include counts between modules already show the layers. For example: Gui → platform headers
3922, Part → Base 732, Gui → Base 532, Gui → App 426, App → Base 396, PartDesign → Part 149.

**What the graph needs first**

- A `:Module` is a top-level directory. All platform headers are one module (`.pixi`), so Qt,
  OpenCASCADE and VTK cannot be told apart.
- Modules that exist only in git history are still nodes: `Mod/Drawing`, `Mod/Ship`, `Mod/Path`
  and `Mod/Arch` have files but no symbols. Generated files under `build/` are counted in `Gui`.
- Python workbenches (Draft, BIM, OpenSCAD, AddonManager) depend on the rest through Python
  imports, not includes. Include edges alone would leave them unconnected.

**The steps** (to be refined)

1. The overview. One node per component, with layers top to bottom. Each node is sized by its
   files or symbols, and each edge is drawn thicker the more includes and imports it carries.
2. Choose `[x]`. The chosen component expands into its parts (for a workbench: App, Gui and its
   main classes). The layers above and below stay visible as faded context.
3. Repeat until `[x]` is a single type or function. The trail can step back up at any point.

**What it reveals.** The layers, and the ones that are skipped (does a workbench call Qt
directly, or only through Gui?). Which libraries carry most of the weight. Where a dependency
runs upward, against the layering.

**What it tells the chat.** The components on screen, their layers, and the heaviest and the
upward edges. This lets the chat ask questions like "why does X include Y?" or "which part of
Gui does PartDesign use?" and offer the next step down.
