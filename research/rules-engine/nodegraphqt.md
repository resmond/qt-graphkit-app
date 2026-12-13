<!-- Made by render.py from nodegraphqt.yaml: edit that file, not this one. -->
# NodeGraphQt, the last stage: ground truths

2026-12-13. The third part of the chain, after Neo4j and our own graph. Sections A to G describe; H is for discussion and nothing in it is decided.

Read at NodeGraphQt 0.6.44 (commit `3a3fcc0`, the version we pin) and at our qt-graphkit `72db33c`. Each item ends with how we know it: *source* (read in the code), *measured* (run), *inferred* (follows from the code, not tried) or *proposal*. Items in the document about our own graph are cited as "graph B4". The sections answer the four questions planned for a joined version 2: the stages (A, B), what is translated (C, D), what is lost, kept and added (E), and costs and benefits (F, G).

## A. The chain of steps, from our node to pixels

NodeGraphQt is made for drawing programs, where a person builds the graph by hand. We use it as a projector: our graph goes in at one end, and it is never the truth about a node.

| Step | Object | Whose | What happens |
| --- | --- | --- | --- |
| 1 | `Node` with its `NodeLook` | ours | What it is, and how it should look |
| 2 | `ViewSync` | ours | Turns both into calls on NodeGraphQt, and remembers which belongs to which |
| 3 | `NodeGraph` | NodeGraphQt | Makes the node, gives it a free name, stores it, tells listeners |
| 4 | `GraphkitNode`, a `BaseNode` | ours, on theirs | The handle to one node: its ports, and setters for each property |
| 5 | `NodeModel`, `PortModel` | NodeGraphQt | Plain data behind the handle; what a saved session would hold |
| 6 | `GraphkitNodeItem`, a `NodeItem` | ours, on theirs | The painted node: works out its own size, places its parts, paints |
| 7 | `PortItem`, `PipeItem` | NodeGraphQt | The painted ports, and the line between two of them |
| 8 | `NodeScene`, `NodeViewer` | NodeGraphQt, on Qt | Finds what is in view, calls each item's `paint`, shows the pixels |

**Diagram 1. From our node to pixels.** Amber marks where something is lost, green where something is added (section E).

```mermaid
flowchart TB
  N["Our Node and Edge"] --> VS["ViewSync"]
  L["Looks<br/>colour, form, opacity"] --> VS
  VS -- "create_node, add_input" --> NG["NodeGraph"]
  NG --> H["Handle<br/>GraphkitNode"]
  VS -- "name, colours, position" --> H
  H --> M["NodeModel<br/>no type, no properties"]
  H --> I["Painted node<br/>works out its size"]
  VS -- "form, lines, scale, opacity<br/>straight to the item" --> I
  VS -- "connect_to" --> P["Line between two ports<br/>no edge id or type"]
  I --> S["Qt scene and view"]
  P --> S
  S --> PX["Pixels"]
  I -. "drawn size, for layout" .-> VS
  S -. "selection, clicks" .-> VS
  classDef lost fill:#f6d58a,stroke:#a8761a,color:#222
  classDef added fill:#bfe3bf,stroke:#3f8a3f,color:#222
  class M,P lost
  class I,S added
```

### Two ways in

- **A1** **The front door** is the handle: `set_property` writes the model, then the painted item, then emits a signal. Name, colours and position go this way.
  - *source: nnode 383; ncmd 25; sync 484, 894*
- **A2** **The side door** goes straight to the painted item. Form, text lines, emphasis, depth, scale and opacity go this way, because `NodeModel` has no place for them.
  - So NodeGraphQt's own data about a node is only part of what is on screen.
  - *source: sync 866; items 57*
- **A3** Writing to `NodeModel` directly changes nothing on screen, until somebody calls `update()`.
  - *measured: nnode 201; bench*

### Two ways back

- **A4** The **drawn size** comes back, because only the painted node knows how wide its text is. Our layout needs it (graph C12).
  - *source: nitem 333; sync 932*
- **A5** **Selection, double clicks and menus** come back as NodeGraphQt's ids, and `ViewSync` turns them into ours.
  - *source: ngraph 205; sync 354, 362*

## B. Its classes, and who holds whom

Each thing exists twice: a handle with data behind it, and an item that is painted. The handle holds both, and both hold copies of the same values.

| Class | One per | Holds | Tells others |
| --- | --- | --- | --- |
| `NodeGraph` | view | model, viewer, undo history, node classes by name, menus | Qt signals, such as `property_changed` and `port_connected` |
| `NodeGraphModel` | view | nodes by id, rules on which ports may connect, line style, direction | no |
| `NodeObject`, `BaseNode` | node | its model, its item, its ports, the graph | through the graph |
| `NodeModel` | node | id, name, colours, size, position, ports, and any custom properties | no |
| `Port`, `PortModel` | port | name, direction, and the **ids and port names** it is connected to | through the graph |
| `NodeItem` | node | its own copy of the name, colours, size and state; text, icon and ports as child items | through Qt |
| `PortItem` | port | the lines attached to it | redraws its lines when it moves |
| `PipeItem` | connection | the two port items, colour, line style | no |
| `NodeViewer`, `NodeScene` | view | zoom, position, mouse and key state; every item | signals with ids |

### How they are connected

**Diagram 2. NodeGraphQt's classes, with ours on top.** Data on the left, painted items on the right, the handles holding both.

```mermaid
classDiagram
  direction TB
  class NodeModel {
    id, name, colours
    size, position
  }
  class PortModel {
    connected ids and names
  }
  class NodeItem {
    its own copies
    calc_size()
    draw_node()
    paint()
  }
  class PipeItem {
    colour, style
    draw_path()
  }
  NodeGraph "1" *-- "many" BaseNode
  NodeGraph *-- NodeViewer
  NodeGraph *-- UndoStack
  BaseNode <|-- GraphkitNode
  BaseNode *-- NodeModel
  BaseNode "1" *-- "many" Port
  BaseNode *-- NodeItem
  Port *-- PortModel
  Port *-- PortItem
  NodeItem <|-- GraphkitNodeItem
  NodeItem "1" *-- "many" PortItem
  PortItem "2" o-- "many" PipeItem
  NodeViewer "1" *-- "many" NodeItem : scene
```

- **B1** **There is no edge object in the data.** A connection is a pair of names, written into the port data at both ends. Only the painted line is one object.
  - *source: nmodel 24; ncmd 334*
- **B2** Therefore two ports can be connected **once**. A second edge between them has nowhere to go; we keep a count and a list ourselves and draw one line.
  - *source: nport 226; sync 1499*
- **B3** The painted items refer to each other **directly**: port to lines, line to ports, port to node. Following edges there needs no lookup, as in your C# design, but it exists only in the painted layer.
  - *source: nportitem 148, 178; npipe 476*
- **B4** With two ports, a node is eight Qt items: the node, its icon, its name, two port names, two ports and a "disabled" overlay. A line is two, with its arrow; our label makes it three.
  - *measured: bench; items 467*
- **B5** A node's id is its data record's address in memory. It changes when a saved session is loaded, and in principle could be used again after a node is gone. We keep our own ids, and the table between them.
  - *measured: nmodel 64; bench*

### What we change by subclassing and patching

- **B6** `GraphkitNodeItem` overrides how a node is sized, arranged and painted. All our node types share this one class; what differs is data.
  - *source: items 57; sync 105*
- **B7** We also use parts that are private by name, such as `_text_item`, `_input_items`, `_proxy_mode` and `_set_viewer_pan`, and replace some methods on single lines.
  - It works because the version is pinned. A new NodeGraphQt version could break any of them without warning.
  - *source: items 57, 448, 520; sync 1367*

## C. What each property becomes

One row per property, followed across the seam.

| Ours | In `NodeModel` | In the painted item | What happens on the way |
| --- | --- | --- | --- |
| `id`, such as `Function:u1` | its own id | copy of its own id | **Replaced.** Our table in `ViewSync` connects the two |
| `type` | always the same class name | the same | **Lost** as a fact; it survives as ports, colour and tooltip text |
| `label` | `name` | `name`, and the text item | **Changed** if taken: "name [Type]", then "name [id]"; repeated spaces removed |
| `properties` | nothing | nothing | **Lost**, except the first six as tooltip text and the chosen card lines as painted text |
| colour in a look, `#336699` | four numbers | four numbers | **Translated**, with our less-colour setting worked in |
| position | `pos` | Qt's position | **Kept twice.** During a drag only the item knows; the model learns at release |
| size | copied when the node is added | worked out from text, ports and form | **Made here.** The model's copy is not kept up to date |
| opacity, scale, depth | nothing | Qt's opacity, scale and stacking order | **Straight to Qt** |
| form, card lines, emphasis | nothing | our own fields | **Straight to our item**, read when it paints |
| selected | copied when somebody asks | Qt's selection | **Made here**, then read back by us |
| edge `id`, `type`, `properties` | nothing | nothing | **Lost.** Type survives as colour and line style, or in the label |
| edge `source`, `target` | names in both ports | two port items | **Translated** from node ids to a pair of ports |
| tier, distance, matched rules | nothing | nothing | **Stay with us**, in the look |

### What stands out

- **C1** Colours and names are held **four times**: in our node or type, in the look, in `NodeModel` and in the painted item. Keeping them equal is the work of `restyle()`.
  - *source: sync 866; nnode 383*
- **C2** `NodeModel` could hold our properties (`create_property`) and show them in NodeGraphQt's own properties panel. We do not use that: it would be a second copy of the facts.
  - *source: nnode 324*
- **C3** Names must be unique in NodeGraphQt, which renames a second "main" to "main 1". In code graphs the same name is common, so we choose the name before handing it over.
  - *source: ngraph 1669; decisions D15*

## D. What happens when something changes

Three kinds of change: ours going down, a person's coming up, and Qt's own repainting.

### A person selects a node

**Diagram 3. Selecting a node, seen from NodeGraphQt.** It continues the same diagram in our own document, which starts where this one ends.

```mermaid
sequenceDiagram
  actor P as Person
  participant V as NodeViewer
  participant I as Painted node
  participant L as Its lines
  participant G as NodeGraph
  participant O as ViewSync (ours)
  P->>V: presses on a node
  V->>I: Qt selects it
  I->>L: reset, then highlight each
  Note over V,L: painted once here
  P->>V: releases
  V->>G: ids selected and let go
  G->>O: the same, as nodes
  O->>O: new looks for everything
  O->>I: colour, form, opacity
  O->>L: reset every line
  Note over V,L: painted again
```

- **D1** The highlight comes at the press; the announcement comes at the **release**. Our looks follow the announcement, so the two are painted one after the other.
  - *source: viewer 388, 512; nitem 247*
- **D2** **Selecting from code announces nothing** as a selection, only as a changed property. So `ViewSync.select()` tells its listeners itself.
  - *measured: bench; sync 371*

### Announcements

- **D3** `property_changed` says **which node, which property and the new value**. That is finer than our `GraphChange`, which names only the node (graph B7).
  - *source: ngraph 101; ncmd 52*
- **D4** But there is one signal per property per node, with no way to gather them. Our `batch()` does gather (graph B6). A good engine would need both.
  - *source: ncmd 25*
- **D5** Every change is made as an **undoable command**. We ask for it not to be kept in the history, but the command object is still made each time.
  - *source: nnode 406; ncmd 17*

### Chains inside NodeGraphQt

- **D6** It has a small cascade of its own: a moved node moves its ports, and each port redraws its lines. A line between two moved nodes is redrawn twice.
  - *source: nportitem 116, 139*
- **D7** It guards against endless loops by **comparing**: a value that is already the same is not set again.
  - The same idea as "if a recalculated value is the same, stop there" in the LINQ document (D1 there).
  - *source: nnode 397; ncmd 37*
- **D8** Its check for circles has **no memory of what it visited**: on a graph that already has a circle it never ends. We switch it off. Its automatic layout follows edges the same way; we use our own.
  - *source: viewer 1156; ngraph 2193; decisions D12*

## E. What is lost, kept and added

| Lost at the seam | Kept across it | Added here |
| --- | --- | --- |
| node type, and all properties but a few as text | name, though sometimes changed | drawn size, from fonts and ports |
| edge id, type, properties and count | which two nodes are connected | the curve of each line, and its arrow |
| why it looks so: rules, tier, distance | colours, line style | what is under the mouse, what is in view |
| that a node is computed, or cut short | position | selection, dragging, zoom and panning |

### One fact, followed all the way

**Diagram 4. The whole chain for one function, from the database to the screen.** A first sketch for version 2. Amber: what falls away at that step. Green: steps that add something.

```mermaid
flowchart TB
  A["Neo4j record<br/>all labels, all properties"] --> B["Our Node<br/>one type, our own id"]
  B --> C["NodeLook<br/>adds meaning:<br/>what matters now"]
  C --> D["NodeModel<br/>unique name, colour"]
  D --> E["Painted node<br/>adds size, selection"]
  E --> F["Pixels"]
  A -.- A1["other labels,<br/>long values cut"]
  B -.- B1["properties, unless put<br/>on the card"]
  C -.- C1["type, rules, tier"]
  E -.- E1["what is outside<br/>the view"]
  classDef lost fill:#f6d58a,stroke:#a8761a,color:#222
  classDef added fill:#bfe3bf,stroke:#3f8a3f,color:#222
  class A1,B1,C1,E1 lost
  class C,E added
```

- **E1** **Meaning is lost at the first step and at the seam, and added only in between**, when the looks are worked out. That middle step is where the schema and the rule chain belong.
  - *inferred: section C; graph A1 to A9, C4*
- **E2** Nothing lost at the seam is gone: `ViewSync` can always go from a painted item back to our node. The loss at the database step is real (graph A1, A3).
  - *source: sync 354*
- **E3** Two things are **born** in the last stage and needed by the first rules: the drawn size, and how much room there is. They have to travel back up the chain.
  - *inferred: A4; graph D1, F6*

## F. What it costs to make and change things

Milliseconds, off screen, on the desktop machine (Python 3.13). NodeGraphQt alone unless said otherwise.

| Action | Cost | Note |
| --- | --- | --- |
| Make one node with two ports | 0.6 | much the same from 300 to 2,000 nodes |
| Make one connection | 0.1 | between nodes with few connections |
| Set one property, such as a colour | 0.009 | without the repainting it causes |
| Restyle 892 lines | 46 | 34 of it is placing the small arrow again |
| Connect 500 callers to one port, each | 0.3 | 2,000 callers: 1.0 each, so about 2 s in all |
| Move a node with 500 lines | 17 | 2,000 lines: 68 |

### Where the work goes

- **F1** A node is laid out **three times** while it is made, and **five times** when made by us, because we add the ports after it is in the scene. Each time all its text is measured.
  - *measured: nitem 929; sync 1367; bench*
- **F2** **Restyling a line costs more than it should:** three quarters of it recalculates the arrow, even when only the colour changed, or nothing did. This is why leaving unchanged lines alone helped so much (graph E2).
  - *measured: npipe 467, 117; bench*
- **F3** **Busy nodes get slower with each connection**, because every new one first lists all the old ones. One of our functions has 3,535 callers: another reason to count first and fold.
  - *measured: nport 195, 226; bench*

## G. What painting costs

This was not measured in our own document, and it turns out to be the largest cost. Time for one small pan, in milliseconds, in a window of 1600 by 1000, for a graph whose edges join nodes at random, so with many long lines.

| Graph | Zoom | As it is | Lines not cached (tried) | Nothing cached (tried) |
| --- | --- | --- | --- | --- |
| 56 nodes, 400 edges | all in view | 69 | 13 | 15 |
| 300 nodes, 900 edges | all in view | 107 | 28 | 44 |
| 1,000 nodes, 3,000 edges | all in view | 355 | 105 | 159 |
| 56 nodes, 400 edges | full size | 96 | 30 | 32 |
| 300 nodes, 900 edges | full size | 352 | 113 | 124 |

### Why it is slow

- **G1** NodeGraphQt asks Qt to **keep a picture of every item**, so that it need not be painted again. A line's picture is the whole rectangle between its ends, nearly all of it empty.
  - *source: npipe 34; nitem 19*
- **G2** Qt's store for such pictures holds **10 MB**. The lines of the 300-node graph need about 460 MB in all, or 4,000 MB at full size. So pictures are thrown out before they are used again, and everything is painted every time, with the extra work of making the pictures.
  - *measured: bench*
- **G3** **Not keeping pictures of the lines makes panning three to five times faster here.** It is one public Qt call per line, made by us, with no change to NodeGraphQt. In a picture of the 300-node graph before and after, no difference could be seen.
  - Tried off screen only. Changing a colour gains about as much; zooming gains less, two to three times in the larger graphs.
  - A bigger store also works, but needs 500 MB to 2 GB or more.
  - *measured: bench*
- **G4** With short lines the problem is small: the size test of November found 11 ms at full size for a tree of 1,000 nodes, on a real window. Long lines between distant nodes are what hurts.
  - *measured: decisions D8*
- **G5** Changing **one** node's colour asks for the whole scene to be painted again. Changing its opacity asks only for its own area.
  - *measured: nitem 855; bench*

### What it does well

- **G6** Below 70 pixels wide a node drops its text and icon by itself. We use that threshold too.
  - *source: nitem 729; sync 1367*
- **G7** Qt leaves out what is outside the window, and gathers many changes into one repaint.
  - *measured: bench*
- **G8** Ports, curves, dragging, selection by rectangle, zoom and controls inside nodes all come ready made.
  - *source: viewer; nnode*

## H. Toward version 2, and choices to discuss

My suggestion comes first in each. None is decided.

### Where the seam should be

**Diagram 5. A proposal, not decided: NodeGraphQt as painter only.** Everything that means something stays above the line; size, room and selection come back into the situation.

```mermaid
flowchart TB
  SCH["Schema"] --> E
  N["Facts<br/>from the database"] --> E["Live nodes and edges<br/>the rule chain"]
  SIT["Situation<br/>target, selection, room, zoom"] --> E
  E -- "only what changed" --> VS["ViewSync<br/>translates, decides nothing"]
  subgraph NodeGraphQt
    H["Handles"] --> I["Painted items"]
  end
  VS --> H
  VS --> I
  I -. "size, selection, zoom" .-> SIT
```

- **H1** **What do we want from NodeGraphQt?**
  1. *Suggested:* painting, hit-testing and mouse work only. Its history, sessions, properties panel and connection rules stay unused, as now.
  2. Use more of it, such as its properties panel and undo. That makes it a second owner of the facts.
  3. Paint with our own Qt items instead. It would remove the double bookkeeping, but D9 chose NodeGraphQt, and the measurements above show cheaper gains first.
  - *proposal: A1, A2, C1*
- **H2** **What passes the seam?**
  1. *Suggested:* only changed values, named by node and property, gathered into one batch: the best of both kinds of announcement (D3, D4).
  2. Whole looks, compared at the seam, as now.
  - *proposal: D3, D4; graph C10*
- **H3** **Which gains first?**
  1. *Suggested:* stop keeping pictures of lines (G3), then leave unchanged lines alone (graph E2). Both are a few lines in our own code, and can be checked on your screen.
  2. Add the ports while the node is made (F1). A smaller gain.
  3. Wait for the engine, which would avoid much of the work anyway. But not the painting.
  - *proposal: F1, F2, G3*
- **H4** **Do we offer anything upstream?** The picture store (G2), the arrow (F2) and the check for circles (D8) would help every user of NodeGraphQt.
  - First its open issues and its ways of working would have to be read; I have not done that. You would write and send anything.
  - *proposal: G2, F2, D8*

### What version 2 could look like

- **H5** **One chain, one page per stage**, with the same four headings each time: what comes in, what is translated, what is lost and added, what it costs. Diagram 4 would be the opening picture.
  - *proposal: E1*
- **H6** Stages: Neo4j and its driver; our facts; meaning from the schema and rules; looks and layout; the seam; painted items; pixels.
  - *proposal: A; graph A*
- **H7** Left out: class tables, line numbers and Neo4j's record sizes. They stay in the separate documents, which version 2 would cite.
  - *proposal: A; graph A; LINQ document H*

## Questions for you

1. Is "painter only" the right role for NodeGraphQt, with everything that means something above the seam?
2. Do the seven stages in H6 match how you see the chain, or would you split or join some?

## Sources

- **ngraph**: NodeGraphQt: base/graph.py (`NodeGraph`)
- **nmodel**: NodeGraphQt: base/model.py (`NodeModel`, `PortModel`, `NodeGraphModel`)
- **nnode**: NodeGraphQt: base/node.py and nodes/base_node.py (`NodeObject`, `BaseNode`)
- **nport**: NodeGraphQt: base/port.py (`Port`)
- **ncmd**: NodeGraphQt: base/commands.py (the undoable commands)
- **nitem**: NodeGraphQt: qgraphics/node_abstract.py and node_base.py (the painted node)
- **npipe**: NodeGraphQt: qgraphics/pipe.py (the painted line)
- **nportitem**: NodeGraphQt: qgraphics/port.py (the painted port)
- **viewer**: NodeGraphQt: widgets/viewer.py and scene.py
- **sync**: ours, qt-graphkit: qt_graphkit/view/sync.py
- **items**: ours, qt-graphkit: qt_graphkit/view/items.py
- **decisions**: ours, qt-graphkit: docs/decisions.md (D8, D12, D15)
- **bench**: ours: throwaway timing scripts, off screen, 2026-12-13
