<!-- Made by render.py from one-chain.yaml: edit that file, not this one. -->
# One chain, from the database to the screen

2026-12-13. Version 2: it joins the documents about our graph, LINQ and NodeGraphQt, and adds the Neo4j driver. Sections A to D describe; E to G are proposals, except where an item says *agreed*.

Read at the Neo4j Python driver 6.4.1, graphkit-core `c6d2159`, qt-graphkit `72db33c` and NodeGraphQt 0.6.44. Items of the other documents are cited as "graph B4", "LINQ H12" and "NGQ F1". Each item ends with how we know it: *source* (read in the code), *measured* (run), *inferred* (follows from the code, not tried), *proposal*, or *agreed* with you.

**In short**

1. Three systems each make their own copy of a node. They can share **one live object** instead, which lives in our core and knows nothing of Qt or Neo4j.
2. NodeGraphQt's classes can be extended to read that object, by subclassing and without a fork. A throwaway trial worked, and made unchanged lines almost free to restyle.
3. **Our own object can be the first and the last**, made straight from the decoded data. The public interface allows it; the driver's private callback is not needed, and is slower.
4. The fetch is about 3% of the time to show 300 nodes. Building and painting the scene is nearly all of the rest.

## A. The chain as it is

Seven stages. The same four questions are asked of each.

| Stage | What is translated | Lost | Added |
| --- | --- | --- | --- |
| 1. Neo4j and its driver | bytes into the driver's `Node` and `Relationship` | nothing | a small graph object that ties one result together |
| 2. Our facts | driver objects into our `Node` and `Edge` | all labels but one; long values are cut; how many were left out | an id that survives a reload |
| 3. Meaning | facts, selection and target into tier, distance and matched rules | nothing, but the schema is not asked | what matters now |
| 4. Looks and layout | meaning into colour, form, opacity and place | which rule set which value | place, and a form that fits |
| 5. Handover | our node into a handle, a data record and a painted item; our ids into theirs | type, properties, and the edge as a thing of its own | unique names, which we did not want |
| 6. Painted items | values into shapes | nothing new | drawn size, selection, what is under the mouse |
| 7. Pixels | shapes into pixels | what is outside the window | the picture |

**Diagram 1. One node today.** Each box is a separate object with its own copy of the values. Amber: dropped right after use.

```mermaid
flowchart LR
  B["Bytes"] --> D["Driver's Node"]
  D --> R["Record"]
  R --> N["Our Node"]
  N --> L["NodeLook"]
  N --> M["NodeModel"]
  L --> M
  M --> I["Painted node"]
  L --> I
  I --> P["Pixels"]
  classDef temp fill:#f6d58a,stroke:#a8761a,color:#222
  class D,R temp
```

### What the whole table shows

- **A1** **Only stages 3 and 4 add meaning.** The others carry values from one set of classes to the next.
  - *inferred: table; NGQ E1*
- **A2** Two losses are real: the cut values and labels at stage 2, and the missing count. Everything else can be looked up again.
  - *source: adapter; graph A1, A3, A7*
- **A3** Two things are born at stage 6 and needed at stage 4: the drawn size and the room there is. They travel back up.
  - *source: NGQ E3*

## B. Where the time goes

300 nodes and 900 edges, in milliseconds, on the desktop machine.

| Step | Time | Remark |
| --- | --- | --- |
| Fetch 300 nodes, with all properties | 15 | the fetch of the edges was not measured |
| Our own `Node` and `Edge` objects | 2 |  |
| Build the scene, with the first looks | 430 | without layout |
| First painting | 120 |  |
| Each new selection | 45 | the rules are 10 of it (graph E1) |
| Each small pan | 107 | 28 if the lines are not cached (NGQ G3) |

### What follows

- **B1** **The scene is where the time goes.** A fetch that cost nothing would save about 15 of 570 ms.
  - *measured: bench*
- **B2** The fetch counts when we read **many nodes and draw few**: a whole module in memory, folded into counts on screen. That is where your C# design was going.
  - *inferred: B1; LINQ H3, H12*

## C. The driver, and a callback from it

How a node gets from the network to us, and what we could do without.

**Diagram 2. Inside the driver, for one row.** Green: public, we can use it today. Amber: private, it can change in any version.

```mermaid
sequenceDiagram
  participant S as Network
  participant U as Unpacker
  participant H as Converter
  participant R as Result
  participant W as Our loop
  S->>U: bytes of one row
  U->>U: reads every value
  rect rgb(246, 213, 138)
  U->>H: "a node": private hook
  H->>R: on_records: private callback
  end
  rect rgb(191, 227, 191)
  W->>R: next row
  R->>W: Record
  end
```

### Is there a callback?

- **C1** **Not a public one.** The public way is a loop: `for record in result`. It does give each row as it arrives, and the first came after 1 ms of 130.
  - *measured: result 390; bench*
- **C2** **Inside there are two.** `on_records` gets each row as it is read. A table of converters decides what a node in the bytes becomes, so our own maker could stand there.
  - I tried the second by replacing it from outside. It works: the driver never makes a node of its own.
  - *measured: result 235; hydrate: v1 62; bench*
- **C3** Users have asked for public hooks. A maintainer wrote that they still come up in internal discussions, and the issue is closed.
  - *source: hooks*

### What each way costs, for 3,000 functions

- **C4** **All properties: 139 ms as now**, as one list in one row. Row by row it is 159, and with our own maker inside the driver 140, so the private callback saves 12%.
  - With one list in one row, nothing can be used until the last node is there.
  - *measured: bench*
- **C5** **Asking for five values per function instead of everything: 57 ms**, through the public loop. Memory falls from 10.4 to 1.8 MB.
  - A function in our database has 16 properties, and a card shows a few.
  - *measured: bench*
- **C6** **The cost is the reading, not the objects.** Most of the time goes to turning bytes into Python text and numbers, which a callback cannot avoid.
  - *measured: unpack 293; bench*
- **C7** **You are right about the garbage.** The driver's nodes and their graph refer to each other, so they wait for Python's garbage collector: 8,800 objects and 3 MB here, about 12 ms to clean up.
  - With fields only, or with our own maker, there is almost nothing to collect.
  - *measured: dgraph; bench*
- **C8** Neo4j publishes a Rust extension that replaces this reading step, with no change to our code. It claims up to ten times faster. Not installed and not tried.
  - *source: rust*

### Our own object, straight from the decoded data

- **C10** **Yes, and without the private callback.** If the query returns a node's id, labels and properties in place of the node itself, the driver makes no node. It hands us the very dictionary it filled while decoding, and our node keeps that one as its facts.
  - Checked: it is the same dictionary in memory, and the facts are the same as by the private way, for 3,000 functions.
  - *measured: bench*
- **C11** **It is faster than both other ways.** All properties: 111 ms, against 139 now and 150 with the private callback. Three properties: 54 ms.
  - Nothing is left for the garbage collector. The private way is slower because the driver first packs the node in a wrapper of its own.
  - *measured: bench*
- **C12** Two small things are still temporary: the row itself, and a node's dictionary when that node is already in memory. Then our object stays and takes the new facts.
  - *inferred: result 235*
- **C13** **Agreed: we build our objects this way.** The same holds for edges: ask for type, ends and properties.
  - *agreed: your answer of 2026-12-13*

### One thing to watch

- **C9** The fetch runs on a second thread. Live objects must be handed to the window's thread in whole batches, never changed while they are being painted.
  - *inferred: graph A10*

## D. Where NodeGraphQt can be extended

Checked in its code, then tried with a throwaway program.

| What we want to replace | The way in | How safe |
| --- | --- | --- |
| The view, `NodeViewer` | `NodeGraph(viewer=...)`, documented as *for overriding internal objects* | public |
| The graph's data, the undo history, the node factory | the same | public |
| The painted node | a class passed to `BaseNode`; we do this already | public |
| The painted line | no direct way; our own `NodeViewer` overrides `establish_connection` | public method, 8 lines copied |
| The node's data record, `NodeModel` | no way; it is made by name in the constructor, and we replace it just after | private name |
| The ports, and their data | no way; made by name | leave alone |

### The trial

- **D1** **One live object was enough for name and colour.** The data record and the painted node both read it. Setting its colour reached all of them at once.
  - *measured: bench*
- **D2** Two nodes could both be called "main". The renaming sits in `create_node`, and we added the nodes another way.
  - *measured: ngraph 1258; bench*
- **D3** I checked timing and values, not how it looks on your screen. Edge types and labels, undo, sessions and our card forms were not part of it.
  - *measured: bench*

### What it gained, 300 nodes and 900 lines, in ms

- **D4** Restyling lines that did not change: **38 before, 0.2 after**. With a new colour: 38 before, 9.5 after.
  - The line remembers its style, and moves its arrow only when its path changes.
  - *measured: npipe 117, 467; bench*
- **D5** One small pan: **about 100 before, 31 after**, because lines are not cached.
  - *measured: npipe 34; bench*
- **D6** Making a node: 0.67 before, 0.47 after. Setting the colour of all nodes, without painting: 2.6 before, 0.05 after.
  - Making nodes remains the largest cost, because most of it is Qt items and measuring text. Only making fewer nodes helps, so folding stays important (graph E5).
  - *measured: bench*

### What upstream is doing

- **D7** **An open issue asks for exactly our main gap:** a way to give another class for the lines. Its author offers to write it, and nobody has answered since January 2025.
  - Colour and width of lines, slow painting on Linux and circles in the layout are open too.
  - *source: i443; i371; i396; i393*
- **D8** The project is alive: small contributions were merged until March 2026. Larger ideas tend to wait.
  - *source: its pull requests, read 2026-12-13*

## E. Proposal: one live object, read by all

Not decided. It builds on the live partners suggested for our own graph (graph F1).

**Diagram 3. One node, harmonized.** One object holds the values. The others refer to it and add only what is theirs. Green: new or changed code of ours. Whether `NodeModel` takes part is choice G2.

```mermaid
flowchart LR
  B["Bytes"] -- "only the fields<br/>a rule or form needs" --> F["Feeder<br/>batches"]
  F --> L["LiveNode, LiveEdge<br/>facts, conclusions, looks"]
  S["Situation<br/>target, room, zoom"] --> L
  SCH["Schema<br/>counts"] --> L
  L -. "read by" .-> M["LiveModel, optional<br/>a NodeModel"]
  L -. "read by" .-> I["Painted node<br/>a NodeItem"]
  L -. "read by" .-> E["Painted line<br/>a PipeItem"]
  I -- "drawn size, selection" --> S
  classDef added fill:#bfe3bf,stroke:#3f8a3f,color:#222
  class F,L,S,M,I,E added
```

### Who keeps what

- **E1** **The live object is ours, in graphkit-core, without Qt.** NodeGraphQt's side refers to it, never the other way round. Then prompts, batch work and tests use the same objects without a window.
  - *proposal: adr6; graph D2*
- **E2** **Each layer adds only what it alone knows:** the painted node its size, the view the zoom, the rules their conclusions.
  - *proposal: A3; D1*
- **E3** **The edge becomes a thing again.** The painted line refers to a list of live edges, so type, count and conditions are there when you point at it.
  - *proposal: NGQ B1, B2; LINQ H2*
- **E4** **Facts and conclusions stay apart inside it.** A reload replaces the facts; conclusions are marked and calculated when asked.
  - *proposal: graph F1, F3*

### What falls away

- **E5** The four copies of name and colour, and most of `restyle()`: an item repaints when its own values changed, and is not visited otherwise.
  - *proposal: NGQ C1; D4*
- **E6** What stays: ids on both sides, ports, and Qt's own copy of position, scale and opacity. Qt needs those to paint quickly.
  - *proposal: NGQ C*

### What it costs us

- **E7** **Closer contact with NodeGraphQt's insides.** A new version could break us, as already today (NGQ B7). The pinned version and a small test per replaced class would show it at once.
  - *proposal: D; NGQ B7*

### What is inside one live node

**Diagram 4. One live node, opened up.** Values flow from left to right, and rules do the two steps inside. The painted node reads only the last part. Green: the core. Blue: Qt.

```mermaid
flowchart LR
  DB["Source"] --> F
  NB["Neighbours,<br/>along the edges"] --> C
  SIT["Situation<br/>target, room, zoom"] --> C
  subgraph LN["One LiveNode"]
    F["Facts<br/>name, file"] -- "rules" --> C["Conclusions<br/>distance, tier"]
    C -- "rules" --> K["Look<br/>colour, form"]
  end
  K -- "read when<br/>painting" --> P["Painted node"]
  P -. "size, selection" .-> SIT
  classDef core fill:#bfe3bf,stroke:#3f8a3f,color:#222
  classDef qt fill:#bcd3f0,stroke:#3c669c,color:#222
  class F,C,K,SIT,NB core
  class P qt
```

- **E8** **Facts** come from the source, and no rule changes them.
  - *proposal: E4*
- **E9** **Conclusions** are what the rules worked out, and other rules may build on them. This is where the chain lives: the target gives a distance, the distance a tier, the tier a look.
  - *proposal: graph F1, F2*
- **E10** **The look** is the last conclusion, in words the painter understands. The painted node never asks *why* it is orange, and holds no rule.
  - *proposal: NGQ H1*

### What happens when you choose another target

**Diagram 5. One change, step by step.** Green is the core, blue is Qt. The only thing that crosses upward is a list of the nodes whose look changed.

```mermaid
sequenceDiagram
  actor P as Person
  participant V as View, on Qt
  participant S as Situation
  participant R as Rules
  participant L as Live nodes
  participant I as Painted nodes
  P->>V: clicks a node
  V->>S: target is now this one
  rect rgb(191, 227, 191)
  S->>R: the target changed
  R->>L: distance, along the edges
  R->>L: tier, where distance changed
  R->>L: look, where tier changed
  end
  R->>V: these 83 of 300 look different
  rect rgb(188, 211, 240)
  V->>I: repaint these 83
  I->>L: what is my colour now?
  end
  I->>P: new picture
```

- **E11** **Each rule stops where nothing changed.** In a trial with 300 nodes, a new target changed 167 distances, 88 tiers and 83 looks. Choosing the same target again reached no painted node.
  - *measured: bench*
- **E12** **It took 0.16 ms**, rules and telling the view together, but without the painting. Today's rules and restyling take 45 ms with a full perspective; the trial had three simple rules, so expect a smaller gain.
  - *measured: bench; graph E1*
- **E13** **Reading alone is not enough:** Qt paints only when it is told to. So the core sends one batch, *these changed*, to whoever listens. It does not know that a view is listening.
  - *proposal: NGQ D4*
- **E14** **Some values must be handed over, not read:** place, size, scale and opacity. Qt needs them before it paints, to know what lies where. The same batch carries them.
  - *proposal: E6; NGQ C*

### What it costs to keep Qt in the upper layer

- **E15** **Almost nothing.** Reading a colour through our object takes 63 billionths of a second, against 48 for a copy of its own.
  - *measured: bench*
- **E16** What it does cost is care: the core never paints and never asks Qt, so a text's width has to come back as part of the situation (A3).
  - *inferred: A3; graph C12*
- **E17** **Agreed: Qt stays in the upper layer**, as long as it does not cost dearly. By E15 it does not.
  - *agreed: your answer of 2026-12-13*

## F. How it would read

A sketch, to judge the shape. None of it exists.

```python
# graphkit-core: no Qt, no Neo4j
class LiveNode:
    fact: Node  # what the source said; replaced on reload
    edges: LiveEdges  # direct references; the count is known first
    distance: int  # conclusions, written by rules
    tier: int
    look: NodeLook  # the last conclusion, read by the painted node


# a rule reads facts, conclusions, neighbours and the situation, and writes one conclusion
@rule(gives="tier")
def tier(node, situation):
    return min(node.distance, 3)


# graphkit-core, the Neo4j source: the decoded properties become the node's facts
for key, labels, properties in result:  # the driver's public loop
    batch.append(LiveNode(key, labels, properties))  # first and final object


# qt-graphkit: NodeGraphQt's classes, reading ours
class LiveItem(NodeItem):  # the painted node
    color = property(lambda self: self.live.look.color)


class LivePipe(PipeItem):  # the painted line
    edges: list[LiveEdge]  # all edges it stands for


class LiveViewer(NodeViewer):  # passed to NodeGraph(viewer=...)
    def establish_connection(self, start, end): ...  # makes a LivePipe
```

### What the sketch shows

- **F1** **The rules say which fields they need**, and the query asks for those. The rest of a node is fetched when somebody opens it: your lazy calculation, taken back to the database.
  - *proposal: C5*
- **F2** Batches are handed to the window's thread. Rules can start on the first one, while the rest is still arriving.
  - *proposal: C1*

## G. Choices and work items

You went with the first option in each choice, on 13 December 2026.

### Choices

- **G1** **How do we extend NodeGraphQt?**
  1. *Chosen, 2026-12-13:* subclass what we need, in qt-graphkit, through its public ways in. Offer the two missing ways in upstream: a class for lines, and a class for the data record.
  2. Only contribute upstream, and wait. The cleanest, but the pace is not ours.
  3. Our own fork. Most freedom, but ADR 0007 rules out a long-lived one.
  4. Our own painting on Qt. It ends the double bookkeeping; we would rewrite ports, curves, dragging and selection.
  - *agreed: D; adr7*
- **G2** **How far does the sharing go?**
  1. *Chosen, 2026-12-13:* the painted node and line read the live object, and `NodeModel` stays as it is with a minimum in it. That needs no private name. The few places where our code still reads `NodeModel` would move to the live object.
  2. `NodeModel` reads it too, as in the trial. Complete, but through a private name until upstream offers a way.
  - *agreed: D1, E7*
- **G3** **How much do we ask for at first?** That our object is made directly is agreed (C13).
  1. *Chosen, 2026-12-13:* the fields that rules and forms need, and the rest when a node is opened. Half the time and memory.
  2. Everything at once. Simpler, and no node is ever incomplete.
  - *agreed: C11*
- **G10** **When are looks worked out?**
  1. *Chosen, 2026-12-13:* after each change, at once for the nodes in view, and for the others in pauses or when they come into view.
  2. At once for all. With 300 nodes the difference cannot be felt; with a whole module in memory it could.
  - *agreed: E11; LINQ E1*

### Work items, in the order I would take them

- **G4** **Our own line class and view class.** The largest gain you would feel, independent of the engine, and small. The present `restyle()` can stay.
  - Built as D55 on the branch `lines` of qt-graphkit; you tried it and it looked fine. Restyling 300 nodes and 900 lines takes 9 ms where it took 50, and a selection with its painting 43 where it took 155.
  - *proposal: D4, D5*
- **G5** **Facts kept whole, or marked as incomplete.** A node knows which fields it has and how many neighbours were left out.
  - Built as D56 on the branch `live`. Old and new code gave the same nodes, edges and order for every named query, the neighbourhoods and a walk on the live graph. All fields are still fetched; asking for fewer is G8.
  - *proposal: A2; graph G3*
- **G6** **Live nodes and edges in the core**, with target, distance and tier as the first chain. It must give the same answers as today's code.
  - Built as D57 on the branch `live`: the same distances and tiers as today, checked after each of 150 steps in 60 random histories. With 300 nodes a new target takes 0.27 ms and one more edge 0.02. The view uses it since G7.
  - *proposal: graph G4, G5*
- **G7** **The painted items read the live objects**, one value at a time: colour first, then name, form and lines.
  - Built as D58 on the branch `live`. Nodes read their colours and lines their colour and style; form and text are handed over when they change, because they decide the size. With 300 nodes and 900 lines another target takes 4 ms where it took 20, and with its painting 48 where it took 70. The pictures are the same.
  - *proposal: E5*
- **G8** **The feeder:** count first, then fields in batches, then folding by count.
  - *proposal: F1; LINQ H12; graph G7*
- **G9** **Upstream:** you decide whether to answer issue 443. I can gather the evidence and the measurements.
  - *proposal: D7*

## Questions for you

1. In the C# engine, did the client feed your nodes directly, or through temporary objects as here?

## Sources

- **result**: Neo4j driver 6.4.1: _sync/work/result.py (`Result`)
- **hydrate**: Neo4j driver 6.4.1: _codec/hydration/ (bytes become `Node` objects)
- **unpack**: Neo4j driver 6.4.1: _codec/packstream/v1 (the bytes themselves)
- **dgraph**: Neo4j driver 6.4.1: graph/ (`Graph`, `Node`, `Relationship`)
- **hooks**: [Neo4j driver, issue 576: custom conversion functions](https://github.com/neo4j/neo4j-python-driver/issues/576)
- **rust**: [Neo4j's own Rust extension for the driver](https://github.com/neo4j/neo4j-python-driver-rust-ext)
- **adapter**: ours, graphkit-core: graphkit_core/sources/neo4j.py
- **model**: ours, graphkit-core: graphkit_core/model/graph.py
- **sync**: ours, qt-graphkit: qt_graphkit/view/sync.py
- **ngraph**: NodeGraphQt: base/graph.py (`NodeGraph`)
- **nmodel**: NodeGraphQt: base/model.py (`NodeModel`)
- **nnode**: NodeGraphQt: base/node.py (`NodeObject`)
- **nitem**: NodeGraphQt: qgraphics/node_abstract.py (the painted node)
- **npipe**: NodeGraphQt: qgraphics/pipe.py (the painted line)
- **viewer**: NodeGraphQt: widgets/viewer.py (`NodeViewer`)
- **i443**: [NodeGraphQt, issue 443: allow another class for the lines (open)](https://github.com/jchanvfx/NodeGraphQt/issues/443)
- **i371**: [NodeGraphQt, issue 371: colour and width of lines (open)](https://github.com/jchanvfx/NodeGraphQt/issues/371)
- **i396**: [NodeGraphQt, issue 396: slow painting on Linux (open)](https://github.com/jchanvfx/NodeGraphQt/issues/396)
- **i393**: [NodeGraphQt, issue 393: automatic layout fails on circles (open)](https://github.com/jchanvfx/NodeGraphQt/issues/393)
- **adr6**: programme decision ADR 0006: rules in Python without a UI toolkit
- **adr7**: programme decision ADR 0007: join upstream efforts, no long-lived forks
- **bench**: ours: throwaway scripts of 2026-12-13, against our database and off screen
