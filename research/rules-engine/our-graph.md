<!-- Made by render.py from our-graph.yaml: edit that file, not this one. -->
# Our graph in memory: ground truths

2026-12-13. How it is now, for discussion. Sections A to E describe; F and G are proposals, and nothing in them is decided.

Read at graphkit-core `c6d2159`, qt-graphkit `72db33c` and qt-graphkit-app `a3c5b67` (local, not pushed yet). Each item ends with how we know it: *source* (read in our code), *measured* (run), *inferred* (follows from the code, not tried) or *proposal*. The numbers, such as B7, are for referring to an item.

## A. From a Cypher query to our nodes and edges

One query result passes through seven hands before anything is drawn:

| Step | Object | Where it lives | What happens |
| --- | --- | --- | --- |
| 1 | `GraphQuery` | core | What to fetch: a neighbourhood, a named query or a walk, always with a limit |
| 2 | driver record | Neo4j driver | Rows with the driver's own node and relationship objects; used once, then dropped |
| 3 | `Node`, `Edge` | core | Our own objects, made by the mapping; nothing of the driver is kept in them |
| 4 | `Subgraph` | core | The result as one package: nodes, edges, whether cut short, the total, the rings |
| 5 | `Graph` | core | What is shown now. The result is merged in and one `GraphChange` is announced |
| 6 | `Looks` | core | How each node and edge should look: a new set for the whole graph, every time |
| 7 | scene objects | Qt | `ViewSync` makes and adjusts the drawn items to match |

**Diagram 1. From Cypher record to screen.** Amber marks where something is lost on the way (A1, A3, A7 to A9).

```mermaid
flowchart TB
  Q["GraphQuery<br/>what to fetch"] --> DB[("Neo4j")]
  DB --> M["Mapping<br/>one label kept, long values cut"]
  M --> SG["Subgraph<br/>Node and Edge objects"]
  SG --> G["Graph<br/>what is shown now"]
  SG -.-> MSG["message: cut short, total"]
  SG -.-> RING["session: rings"]
  SCH["Schema: not connected"] ~~~ RING
  G -- "GraphChange" --> VS["ViewSync"]
  VS -- "asks for looks" --> R["resolve()"]
  P["Perspective, selection"] --> R
  R --> L["Looks<br/>one per node and edge"]
  L --> VS
  VS --> I["Drawn items"]
  classDef lost fill:#f6d58a,stroke:#a8761a,color:#222
  class M,MSG,RING,SCH lost
```

### Nodes

- **A1** The mapping picks **one** label per node, the most specific it knows. That becomes the node's `type`.
  - The node's other labels are dropped: a rule cannot ask "is this also a Symbol?"
  - *source: neo4j 151, 156*
- **A2** The node's id is `<type>:<key>`, such as `Function:u1`, so it is the same after every reload.
  - The database's own id is kept in the source object, not in the node.
  - *source: neo4j 156, 381*
- **A3** Values are **cut for display while the node is made**: text at 200 characters, lists after 8 entries (then "... 4 more" as a ninth entry).
  - So a rule that counts a list, or searches a long text, sees the cut value. Display has leaked into the facts.
  - *measured: neo4j 43, 221*
- **A4** Nodes a query *computes* (a Component, counts) become ordinary nodes too. That they are computed is known only to the source object.
  - *source: neo4j 173, 528*

### Edges

- **A5** After a neighbourhood, a walk or a list of nodes, a **second query** fetches the edges among what came back and what is already on screen.
  - *source: neo4j 267, 485*
- **A6** An edge's id is the database's own id; a computed edge gets one made from its type, ends and ports.
  - Unlike a node's id, a stored edge's id is not promised to survive a reload of the database.
  - *source: neo4j 173, 485*

### What the result knows that the graph forgets

- **A7** Whether the result was cut short and how many matched go into a message for the person, not into the graph. No node knows "13 more callers were left out".
  - *source: explore 75, 131; widget `describe_load`*
- **A8** The ring of each node (steps from a walk's start) is kept in the session object, beside the graph. Rules cannot see it.
  - *source: session 87, 389*
- **A9** The schema (how many of what, typical and worst fan-out) is loaded separately and is not connected to the nodes.
  - *source: schema 72; session 404*

### Threads

- **A10** The app's usual load runs the query on one worker thread; merging, rules and drawing happen on the window's thread. One query runs at a time.
  - *source: widget `load_async`, `_submit`*

## B. Nodes and edges in memory

Both are small, read-only records. They hold facts and no behaviour, and refer to each other by id, never directly.

| Class | Holds | Methods |
| --- | --- | --- |
| `Node` | `id`, `type`, `label`, `properties` | none |
| `Edge` | `id`, `type`, `source` and `target` (node ids), `properties`, `source_port`, `target_port` | none |
| `NodeType` | `name`, `title`, `ports`, `style` | `port` |
| `EdgeType` | `name`, `title`, `directed`, `style` | none |
| `TypeRegistry` | the types by name | `node_type`, `edge_type` (an unknown name gives a plain type, never an error) |
| `Graph` | nodes by id, edges by id, outgoing and incoming edge ids per node, listeners | `node`, `edges_of`, `neighbors`, `add_node`, `update_node`, `add_edge`, `remove_node`, `remove_edge`, `merge`, `clear`, `batch`, `subscribe` |
| `GraphChange` | `added_nodes`, `updated_nodes`, `removed_nodes`, `added_edges`, `removed_edges` | `merge` |

**Diagram 2. Today's classes, and who holds whom.** Facts on one side, the view on the other; only ids connect them (B4, C1).

```mermaid
classDiagram
  direction TB
  class Graphkit {
    trail, walk, rings, schema
  }
  class Graph {
    neighbors()
    edges_of()
    subscribe()
  }
  class Node {
    id, type, label
    properties
  }
  class Edge {
    id, type
    source and target ids
    properties
  }
  class ViewSync {
    restyle()
    layout()
    camera, selection, overlay
  }
  Graphkit *-- GraphWidget
  GraphWidget *-- Explorer
  GraphWidget *-- Graph
  GraphWidget *-- ViewSync
  Explorer --> GraphSource : queries
  Explorer --> Graph : merges into
  Graph "1" *-- "many" Node
  Graph "1" *-- "many" Edge
  ViewSync --> Graph : listens to
  ViewSync *-- Looks
  Looks "1" *-- "many" NodeLook
  Looks "1" *-- "many" EdgeLook
  ViewSync "1" *-- "many" GraphkitNode
  GraphkitNode *-- GraphkitNodeItem
```

### How they behave

- **B1** **A node or edge never changes.** A new value means a new `Node` under the same id, put in the old one's place.
  - Safe to hand to another thread or keep as history. But a kept reference goes stale without notice: keep the id.
  - *source: graph 20, 176*
- **B2** The read-only promise stops at the first level: a list inside `properties` can still be changed in place, and nobody is told.
  - *measured: graph 26*
- **B3** A node cannot be put in a Python set or used as a key, because its properties cannot be hashed. Ids are used everywhere instead.
  - *measured: graph 20*
- **B4** A node does not know its edges, and an edge does not know its nodes. Every step goes through `Graph`, which looks up ids, sorts them and builds a new list.
  - *source: graph 115, 127*

### Events

- **B5** The **graph** has the only event: `subscribe` calls back with each `GraphChange`. Nodes and edges have none of their own.
  - *source: graph 137, 162*
- **B6** `batch()` gathers many changes into one event, so a whole query result is announced once.
  - *source: graph 143*
- **B7** An event says *which* node changed, not *which property*, nor what it was before.
  - *source: graph 59, 176*
- **B8** There is no "edge updated": a changed edge is announced as added.
  - *measured: graph 183*
- **B9** **A defect:** a node added and then removed inside one batch stays drawn, although the graph no longer has it, because the event loses the order.
  - I found nothing of ours that does that today, so probably nobody has seen it. An engine that adds and withdraws results in one cascade would.
  - *measured: graph 77; sync 385*

### Loading again

- **B10** When a new result replaces the old, a node in both keeps its place, and keeps old properties that the new result does not mention.
  - Good for a smooth move. But a value can outlive the query that gave it, with nothing recording where it came from.
  - *source: explore 75*

## C. From nodes and edges to the screen

The view is a projection: facts go one way, towards the screen. The scene never becomes the truth about a node.

| Object | One per | Holds | Made or changed by |
| --- | --- | --- | --- |
| `NodeLook` | node, every restyle | form, card lines, colours, opacity, tier, distance, depth, scale, emphasis, position, size, ports, and which rules matched | `resolve()`; read-only |
| `EdgeLook` | edge, every restyle | colour, line style, opacity | `resolve()`; read-only |
| `Looks` | graph, every restyle | all of the above, the focus, camera, labels, boxes | `resolve()`; replaced whole |
| `GraphkitNode` | node | NodeGraphQt's node: name, ports, colours in its own `NodeModel` | `ViewSync` |
| `GraphkitNodeItem` | node | what is painted: form, lines, size, emphasis, tooltip | `ViewSync.restyle` |
| pipe, with a `PipeText` | pair of ports | the drawn line and its label | `ViewSync`; several edges may share one |

### How they are connected

- **C1** `ViewSync` holds the connection in tables: node id to scene node and back, edge id to its pair of ports, pair of ports to its edges. The scene objects themselves do not refer to our `Node` or `Edge`.
  - *source: sync 180, 1367, 1499*
- **C2** Each node therefore exists four times: our `Node`, its `NodeLook`, NodeGraphQt's node with its data record, and the painted item (with seven smaller items inside it).
  - *measured: sync 105, 1367; engine*
- **C3** Edges between the same two ports share one drawn line with a label such as "×3 calls". The line takes the look of the first of them.
  - *source: sync 913, 1527; labels 34*

### How a look is worked out

- **C4** `resolve()` is one plain function: the perspective, the graph, the types, the selection and the extra values in; `Looks` out. It knows nothing of Qt.
  - *source: resolve 242*
- **C5** Order for a node: the type's colour, then distance and tier, then each rule from top to bottom, later ones winning, then the highlight.
  - *source: resolve 242*
- **C6** A node rule can match on type, id, selected, tier, lens and properties. It **cannot** match on neighbours, number of edges, ring, the schema, or what an earlier rule set.
  - So rules do not chain today: each looks at the facts alone, once.
  - *source: resolve 196; format 220*
- **C7** An edge rule can match on type and properties, **not on the nodes at its ends**. One effect does cross an edge: it is never drawn stronger than its fainter end.
  - *source: resolve 220, 242*
- **C8** Distance from the focus is the only thing that spreads along edges. It is written by hand, spreads one step at a time and visits each node once, so circles do no harm.
  - *source: resolve 163*
- **C9** Each `NodeLook` keeps the numbers of the rules that matched it. That is what Backstage's "why" shows. Edges keep none, and neither says which rule set which value.
  - *source: resolve 37, 62; session 464*

### What is recalculated, and when

**Diagram 3. Selecting a node,** when a rule depends on the selection. Times are for 300 nodes and 900 edges (section E).

```mermaid
sequenceDiagram
  actor P as Person
  participant S as Qt scene
  participant V as ViewSync
  participant R as resolve()
  participant I as Drawn items
  participant O as Listeners
  P->>S: clicks a node
  S->>V: selection changed
  V->>R: whole graph, perspective, selection
  R-->>V: Looks for every node and edge (about 10 ms)
  loop every node
    V->>I: compare, set what differs
  end
  loop every drawn line
    V->>I: redraw, changed or not
  end
  Note over V,I: about 35 ms, mostly lines
  opt the perspective arranges the nodes
    V->>I: move to new places
  end
  V->>O: selected ids (properties panel and others)
```

- **C10** Everything. A changed graph, overlay, lens, highlight or perspective, and a new selection if a rule depends on it, gives new looks for every node and edge, and goes through every drawn item.
  - The `GraphChange` says what changed, but `restyle()` is not given it.
  - *source: sync 362, 385, 866*
- **C11** Values are compared before most node items are touched. Lines are not: every drawn line is redrawn on every restyle, changed or not.
  - *measured: sync 866; items 438*
- **C12** Sizes run backwards: how large a node is drawn is known only to its painted item, and the layout asks for it there. With a pose, looks may be worked out twice for that reason.
  - *source: sync 866, 932, 1215*
- **C13** The choice between a name and a card by available space ("roll-out") is made in `ViewSync`, after the rules and only without a perspective. The looks do not mention it.
  - *source: sync 866, 1171*

## D. The context around them

What we keep beside the graph that says what is going on. Most of it is state; the last column says where behaviour has settled.

| Context | Object | Owner | Tells others | Behaviour in it |
| --- | --- | --- | --- | --- |
| What is shown | `Graph` | `GraphWidget` | yes, `GraphChange` | keeping edges and ends consistent |
| What can still be fetched | `Explorer` | `GraphWidget` | no | builds queries, merges results, remembers which nodes have no more |
| Database ids, computed nodes | `Neo4jSource` | `Explorer` | no | finds a node by key, runs queries |
| Selection | the Qt scene | `ViewSync` | yes, ids | none |
| Perspective, looks, camera | fields | `ViewSync` (Qt) | no | `restyle`, `layout`, all movement |
| Extra values, lens members, highlight | fields | `ViewSync` (Qt) | no | each setter restyles |
| Walk, rings, schema, tunings | fields | `Graphkit` session (Qt package) | one "Backstage changed" call | loading and checking a walk, `why`, `trace` |
| History of steps | `Trail` | `Graphkit` session | yes, last step | going back; who made each step (person, chat or agent) |
| Who is driving now | `driver` | `Graphkit` session | no | marks each trail step |
| Everything Backstage tunes | `Backstage` | made anew on each request | no | none: a read-only snapshot |
| Subject on stage, way back | `Path`, `Stage` | app window | through the window | what opens, what comes back |
| Which panel has attention and room | `Attention`, `Plan`, `Presence` | app window | through the window | panels ask for room and are granted it |
| What the guide points at | `Guide`, `Marks`, `CueRun` | app window | through the window | one callout at a time, cues in step with speech |

### What stands out

- **D1** There is **no single object for the situation**: target, zoom and free space, selection, perspective, walk and schema are spread over the scene, `ViewSync`, the session and the window.
  - *source: sync 156; session 65*
- **D2** Selection, extra values, perspective and looks live in the Qt layer. Without a window there is nowhere to keep them, so a rule chain for prompts or batch work could not reuse them.
  - *inferred: sync 156*
- **D3** The graph, the selection, the trail and Backstage each announce changes in their own way; zoom, perspective and looks announce nothing. Nobody can ask "what depends on the zoom?"
  - *source: graph 137; sync 338; trail 65; session 454*
- **D4** Backstage shows its cards with **the same classes**: its own `Graph`, `ViewSync` and scene, and a second set for the trace. What we build for one view, all get.
  - *source: backstage 445, 469*
- **D5** The panels already work by wishes and grants of room. The graph's nodes do not.
  - *source: graphkit-core: graphkit_core/space.py 55, 82*

### Where behaviour lives

- **D6** Almost all view behaviour is in one class of about 1,400 lines, `ViewSync`: matching the graph, styling, layout, camera, text and movement.
  - *source: sync 155*
- **D7** In short: **facts are passive, the rules are one function, and behaviour sits in the managers around them.** In the C# design, as I understand it, the nodes and edges carry the behaviour themselves.
  - *inferred: sections B to D*

## E. What it costs now

Made-up graphs, a perspective with five rules, off screen, on the desktop machine (Python 3.13). Middle value of at least three runs (making the items: one run), in milliseconds. Painting comes on top: it was measured later, and is often the larger part (the NodeGraphQt document, section G).

| Step | 56 nodes, 400 edges | 300 nodes, 900 edges | 1,000 nodes, 3,000 edges |
| --- | --- | --- | --- |
| Merge a result into `Graph` | 0.4 | 1.1 | 3.8 |
| Work out all looks | 2.9 | 10 | 34 |
| Select another node, all of it | 17 | 45 | 154 |
| The same, leaving unchanged lines alone (tried) | 5.6 | 16 | 53 |
| Place the nodes (layered layout) | 1 | 3 | 12 |
| Make the drawn items, once | 135 | 430 | 1,450 |
| Find every node's neighbours, through `Graph` | 0.15 | 0.49 | 1.6 |
| The same, with direct references (tried) | 0.02 | 0.06 | 0.19 |
| Build those references, once | 0.05 | 0.21 | 0.56 |

### What the numbers say

- **E1** **The rules are not the slow part.** At 300 nodes they take 10 of 45 ms. The rest is handing the result to the scene.
  - *measured: sync 866*
- **E2** Leaving unchanged lines alone makes a new selection about three times faster. It is a change of a few lines.
  - *measured: items 438*
- **E3** Direct references make following edges about eight times faster, and building them costs less than one walk through `Graph`. This is the part of the C# idea that carries over at once.
  - *measured: graph 127*
- **E4** With five rules, a new target changed the looks of 164 of 300 nodes but 11 of 900 edges. How much lazy work saves depends on the rules: "everything else fades" touches nearly everything.
  - *measured: resolve 242*
- **E5** Making drawn items is the largest cost by far: about 1.4 ms per node with its edges in the two larger graphs. Nodes folded into a count are never made, so folding saves more than any faster rule.
  - *inferred: sync 1367*

## F. Choices to discuss

My suggestion comes first in each. None is decided.

### The shape of the engine

**Diagram 4. A proposal, not decided: live partners beside the facts** (the suggestions in F1, F2, F4 and F6). `LiveContainer` stands for the few specialised classes.

```mermaid
classDiagram
  direction TB
  class Situation {
    target, selection
    room, zoom
  }
  class Node {
    read-only fact
  }
  class Edge {
    read-only fact
  }
  class LiveNode {
    calculated values
    needs recalculating?
    follow()
    edges()
  }
  class LiveEdge {
    conditions of its own
    carry() a value along
  }
  class Rule {
    given, where, yield
  }
  Rule ..> Situation : depends on
  Rule ..> LiveNode : reads and sets values
  Rule ..> LiveEdge : conditions
  LiveNode <|-- LiveContainer
  LiveNode --> "1" Node : fact
  LiveNode "2" <--> "many" LiveEdge : direct references
  LiveEdge --> "1" Edge : fact
```

- **F1** **Where does the behaviour go?**
  1. *Suggested:* a live partner for each fact. `Node` and `Edge` stay read-only facts; beside each stands a live object with direct references to its neighbours, its calculated values and the rule-chaining interface.
  2. Put the interface on `Node` and `Edge` themselves, closest to the C# design. Facts and conclusions then mix, and every source and test is affected.
  3. Keep passive facts and grow `resolve()`. Least work, but rules still would not chain along edges.
  - *proposal: B1, B4, D7*
- **F2** **What does an edge do in the chain?**
  1. *Suggested:* it carries values. Per relationship type it says what passes, which way, and how it changes on the way (distance plus one, worth times a half, opacity no more than its ends).
  2. It only connects, and the nodes' rules look across it.
  - *proposal: C7, C8*
- **F3** **How are values calculated?**
  1. *Suggested:* mark now, calculate when asked. A change marks what depends on it, along the edges; the screen asks first for what it shows, and the rest is filled in during pauses.
  2. Calculate everything that changed at once, in order.
  - *proposal: C10, E4*
- **F4** **How does it stay general** where the C# one was rebuilt per use?
  1. *Suggested:* a few specialised classes where **behaviour** differs, such as a container, and data for everything else: one record per property (who may set it, from what, allowed values), taken from the schema where it can be. A new class has to show behaviour that data cannot express.
  2. One class for all nodes and one for all edges, with only data to tell them apart.
  3. A class per node type and relationship. Easier to read one by one, but refactored per use.
  - *From the C# engine:* node classes went at least two layers above the base `Node`; edge classes were shallower. Most instances were covered by these. Unique classes with extra interfaces were mostly experiments. Specialised classes are in scope here, with "less is more".
  - *proposal: A9, C6*
- **F5** **What about circles?** Our graphs have them (recursion, mutual calls).
  1. *Suggested:* a value may travel round a circle only if it can get better and never worse, such as the shortest distance. Any other rule that depends on itself is refused when it is loaded, with the circle named.
  2. A limit on the number of rounds, with a warning.
  - *proposal: C8*
- **F6** **One object for the situation?**
  1. *Suggested:* yes, in the core and without Qt: target, selection, zoom and room, perspective, walk, schema. Its values are facts like any other, so rules can depend on them, and prompts and batch work get the same engine.
  2. Leave them where they are, and pass them in on each run.
  - *proposal: D1, D2, D3*

## G. Possible work items

In the order I would take them. The first three are worth doing whatever we choose in F.

### Repairs that help either way

- **G1** Leave unchanged lines alone when restyling. Small; about three times faster on each selection.
  - *proposal: C11, E2*
- **G2** Make a batch announce its net result, with edges updated and, for nodes, which properties changed. This also cures the ghost node.
  - *proposal: B7, B8, B9*
- **G3** Keep facts whole: all labels, uncut values, whether computed, and how many were left out. Cut for display where the text is drawn.
  - *proposal: A1, A3, A4, A7*

### The smallest engine that earns its place

- **G4** Live partners for nodes and edges with direct references, kept in step with `Graph`. No Qt.
  - *proposal: F1*
- **G5** One chain on top: target, then distance, then tier, the same result as today. It must give exactly the same answers as `resolve()`, which makes today's code the test.
  - *proposal: F2, F3, C8*
- **G6** Every calculated value remembers what it came from, so "why" can walk back through the chain, and a loop can be blamed on a rule.
  - *proposal: C9, F5*
- **G7** The first thing we cannot do today: many similar neighbours become one counted node, using the schema's fan-out.
  - *proposal: A9, E5*

### Growing from there

- **G8** The situation object, first with target, selection and room.
  - *proposal: F6*
- **G9** Forms as wishes, granted from the room there is, as the panels do.
  - *proposal: C13, D5*
- **G10** Draw Backstage through the same chain, as our yardstick.
  - *proposal: D4*

## Questions for you

1. What stopped a cascade in the C# engine when it came round to a node it had already visited?

## Sources

- **graph**: graphkit-core: graphkit_core/model/graph.py
- **types**: graphkit-core: graphkit_core/model/types.py
- **labels**: graphkit-core: graphkit_core/model/labels.py
- **neo4j**: graphkit-core: graphkit_core/sources/neo4j.py
- **protocol**: graphkit-core: graphkit_core/sources/protocol.py
- **explore**: graphkit-core: graphkit_core/sources/explore.py
- **resolve**: graphkit-core: graphkit_core/perspective/resolve.py
- **format**: graphkit-core: graphkit_core/perspective/format.py
- **trail**: graphkit-core: graphkit_core/perspective/trail.py
- **tuning**: graphkit-core: graphkit_core/backstage/tuning.py
- **schema**: graphkit-core: graphkit_core/schema/model.py
- **sync**: qt-graphkit: qt_graphkit/view/sync.py
- **items**: qt-graphkit: qt_graphkit/view/items.py
- **widget**: qt-graphkit: qt_graphkit/widgets/graph_widget.py
- **backstage**: qt-graphkit: qt_graphkit/widgets/backstage.py
- **session**: qt-graphkit: qt_graphkit/api/session.py
- **engine**: NodeGraphQt 0.6.44: base/model.py, nodes/base_node.py, qgraphics/
