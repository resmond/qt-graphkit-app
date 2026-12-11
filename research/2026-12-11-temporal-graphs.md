# Temporal graphs and code-paths (2026-12-11)

A conversation with the owner: temporal graphs as schema, as anchors in our data, and as user
interface and use cases; then a second angle, order without clocks (code flow, branching,
loops, state machines) and how to query it. Scouting only; see [README](README.md). Nothing here
is adopted until the elevation picks it.

## Part 1. Kinds of time

Most confusion about "temporal graphs" comes from mixing these; each is anchored to something
different.

| Time | Anchored to | Ours today | Outside model |
|---|---|---|---|
| **Valid time**: when a fact was true in the world | a commit, a date, a machine timestamp | codegraph keeps only "now": each night run replaces a project; no history per symbol or commit (`Commit`, `Repository` planned in the schema; `cg-extract-git` gives per-file churn and co-change only) | bitemporal property graphs; Graphiti |
| **Record time**: when we learned or stored it | a load, a night run, a saved version | work items, parts and materials are immutable versions (graphkit-core `versioned.py`) | Graphiti's `created_at`; "transaction time" |
| **Session time**: what was done, in what order | steps | the trail (with `gk.driver` marks); the write journal (planned, roadmap item 23) | undo stacks, event logs |
| **Media time**: what plays when | frames or seconds in a timeline | deck scripts, word timings from forced alignment, render variant 8, help scripts | OpenTimelineIO, Motion Canvas, Theatre.js |
| **Sample time**: measured signals | a clock or a frame | Axis sampling (P1a), the frame cascade (C1-C8), HAL signals | USD time samples, Gaffer's `frame` |
| **Order time** (Part 2): before / after, no clock | positions in a flow | calls between functions only (`CALLS` with `sites`) | control-flow graphs, dominators, statecharts |

## What the tools do

**Gaffer: time is a context the graph is evaluated in, not a property of the data.** Every
computation runs in a Context carrying `frame` and other variables; requests are pulled upstream
in that context. **TimeWarp** changes time upstream (`upstreamFrame = frame * speed + offset`);
ContextVariables and Wedge add variables. Values shown in editors are true "in a context". The
Animation node holds keyframe curves; the Animation Editor edits them (keys, frame and value
ranges). Diagrams: [contexts flowing through a network](https://www.gafferhq.org/documentation/1.7.8.1/_images/illustrationContextsFlow.png),
[parallel branches](https://www.gafferhq.org/documentation/1.7.8.1/_images/conceptContextsInParallelBranches.png).

**OpenTimelineIO (OTIO; Academy Software Foundation; Python API).** Timeline -> Stack of Tracks;
tracks hold Clips, Gaps, Transitions and nested Stacks; clips point to media through references;
markers carry named points. Time is rational (`RationalTime` = value and rate; `TimeRange`), so
sums never drift as floating seconds do. A rendered deck is already this shape: narration,
slides, captions, cue markers; render variant 8 adds a driven-view track.

**Motion Canvas: named time events.** The script says `waitUntil('intro-end')`, not when; the
editor holds the time as a draggable marker, and moving one shifts the later ones;
`useDuration('x')` stretches an animation to fit. The bridge between cues named in a script and
timings found by forced alignment, adjusted by hand.

**Theatre.js: editor and player apart.** The studio (editor) saves keyframed state as JSON; a
light core replays it. As ADR 0006: timeline state in the core, players thin.

**Gephi: a timeline slider is a range filter.** Nodes and edges carry "spells" (one or more
intervals of existence); the slider shows the sub-graph inside a time window.

**Graphiti (Zep): two times on each fact, for agents.** Fact edges carry `valid_at`,
`invalid_at` (empty while true) and `created_at`; a contradiction closes the old fact rather
than deleting it, giving point-in-time queries; facts are timed to when they happened
(`reference_time`), not when processed.

**Bitemporal patterns in Neo4j.** Nothing built in. Half-open intervals as properties
(`valid_from` / `valid_to`, `tx_from` / `tx_to`); never overwrite, close and add. The research
model TPGM+ does this per node, edge and property value.

## Anchoring in our data (sketch)

1. **Revision time for codegraph.** The axis is commit order, not wall-clock time. Instead of
   replacing a project at load, compare with the previous load: close facts that disappeared,
   open new ones (Graphiti's "invalidate, don't delete"); facts carry `[from_commit, to_commit)`.
   `Commit` nodes hold dates and authors. Dossiers already freeze evidence "at commit X" by hand.
2. **Events as nodes for session time.** Trail steps, journal entries and night runs as nodes
   linked to what they touched: "what did the agent change between 2 and 3 pm" as a query.
3. **Samples stay out of the graph.** HAL traces and frame-cascade timings in a time series a
   node points to (node + channel + range); the graph holds summaries (as USD keeps time samples
   on an attribute).
4. **Media time as OTIO-shaped timelines held by the core**, with named events (Motion Canvas)
   linking script cues to timings.

## User interface (much of it reuses what we have)

- **A time slider over the graph** sets the "as of" context; the change between two times is
  drawn with the change steps (D31: leaving nodes fade, staying ones glide, new ones fade in).
- **A time axis in the arrangement**: already "not yet: a time axis (first or last commit)" in
  qt-graphkit `docs/perspectives.md`.
- **Diff of two times**: two contexts side by side; palette roles for added, removed, changed.
- **A timeline panel with tracks** (dope-sheet style): for decks and help scripts (narration,
  cues, driven-view clips, draggable named events); for the trail and journal (a lane per
  driver: owner, chat, agent; selecting a span could approve a batch of journal entries).
- **An "as of" card in the backstage graph**: Gaffer's TimeWarp.

## Use cases

Code history (when a call appeared, what changed with it, proposals and dossiers at a commit);
agent sessions (replay, audit, batch approval); decks and help scripts (one timeline format, one
cue engine); LinuxCNC (HAL signals and axis sampling, the frame cascade per frame); FreeCAD (a
document's recompute and undo history).

## Part 2. Order time: code-paths, branches, loops and trace-points

The owner's angle: anchor points that are pseudo-temporal. `obj.Init()` comes before anything
else and from there flow branches several ways; `acc.compute()` is always after `acc.lock()` and
always before `acc.TestAndRelease()`. Flow diagrams and state machines: nodes with arrows,
branching, and loops back to earlier nodes, always with arrows in and an exit out. Pick a
code-path you care about, resolve in the graph where logging points with timing go, and when
they fire log tick time and the point's id, tied to external serialized data (a script
timeline, etc.).

### Three layers

| Layer | From | Example |
|---|---|---|
| **Structural flow** | the code: control flow inside functions, calls between them, state machines written in code | every code-path from `Init()` to `TestAndRelease()` |
| **Declared order** | rules a person or an agent writes | "`compute` always after `lock`, always before `TestAndRelease`" |
| **Observed order** | logs from trace-points, with times | "`lock` -> `compute`: 2.1 ms; seen 340 times; once released without `compute`" |

The value is in comparing them: observed against declared finds bugs or wrong rules; structural
allowing what declared forbids finds risks. This lines up with the lens layers (facts,
structure, tags with provenance).

### Prior art (from memory; check before relying on it)

- **Dominators** (compilers): "`Init()` before anything" = Init dominates every node (every
  route from the entry passes through it); "always before `TestAndRelease`" is post-dominance.
  Loops are found from back edges (to a node that dominates their source). All computable.
- **Property specification patterns** (Dwyer, Avrunin, Corbett, 1999): precedence, response,
  absence, existence, each within a scope ("between Q and R", "after Q"). A ready language for
  the declared layer; `lock` / `compute` / `release` is two of them combined.
- **Typestate**: object protocols (open, read, close) checked by static analysis.
- **Statecharts** (Harel); **SCXML** (W3C state-machine format); **XState** with its visual
  editor (Stately); Python `transitions` (draws its machines). Nested states, guards, loops back,
  history states.
- **Process mining**: event logs (case, activity, timestamp) -> discovered flow (directly-follows
  graph, Petri net); **conformance checking** compares a log with a model. **PM4Py** (Python);
  **OCEL 2.0** (object-centric event log standard). Check before designing our own log format.
- **Ball-Larus path profiling** (1996): the fewest counters that tell which whole code-path ran,
  in a graph with branches and loops. "Choose the code-path, let the graph place the pins."
- **Probes and traces**: USDT / DTrace probes, eBPF uprobes, LTTng tracepoints (named, cheap when
  off); OpenTelemetry spans; the Chrome / Perfetto trace format and Perfetto's timeline viewer;
  LinuxCNC's halscope and sampler.

### How it fits what we have

- **Rank is already logical time.** The layered layout puts nodes on ranks along an edge family;
  along a flow graph with no loops, rank is the order. Loops: set back edges aside, lay out,
  draw back edges as curves returning upward (B2's quiet edge group gives them their own style).
- **State machines** want another arrangement (states around their transitions): a pose or
  arrangement, not a core change.
- **Help scripts branch too**: their variations by context are branches in a small flow, so
  decks, help scripts and code flow could share one "ordered steps with branches and loops"
  model, with only media timelines adding clock time.
- **A trace-point's log** `(trace-point id, tick time, run id, thread, values)` loads back as the
  observed layer and a track in the timeline panel; the graph is coloured by counts and
  durations per edge.
- **Use cases**: FreeCAD recompute (C5) and the frame cascade itself (an ordered flow C1-C8);
  object protocols in the code graph; agent sessions with the journal's order rules; LinuxCNC
  state machines (task and motion modes). Constraint: the Machine link (P0) contract keeps us
  read-only and outside realtime threads, so trace-points in realtime code use LinuxCNC's own
  realtime-safe sampling, not our logging.

### The query: "all trace-points between `obj.load()` and `obj.checkAndSave()`"

The owner's example: data was fine when loaded, corrupt at `checkAndSave()`. The query must cope
with branches, loops and calls into other functions.

**Do not enumerate code-paths; intersect two reachable sets.** Branches multiply paths and loops
make them endless, but only the points on *some* code-path are needed. Program slicing calls it
a **chop** (Jackson and Reps, 1994):

> chop(A, B) = reachable forward from A, intersected with reachable backward from B.

Loops do not matter (reachability visits each node once); every branch that can still reach B is
in. The answer is the trace-points attached to the chop.

**What the graph needs** (codegraph has calls between functions with `sites` = `file:line:col`,
but no order inside a function):

```
(:Point)          a statement or basic block, inside a (:Function)
-[:NEXT {kind}]-> the next point: fall-through, true, false, loop_back, exception
-[:OVER]->        a call site straight to the point after the call
-[:INTO]->        a call site to the called function's entry point
(:TracePoint {id, label, watch, ...})-[:AT]->(:Point)
```

`OVER` keeps it correct: if `helper()` is called from two places, a search must not go in from
one and come out at the other ("teleporting"); stored edges cannot remember where they came in.
So: walk the caller with `NEXT` and `OVER`, and count everything inside a called function as
lying between the call and its return.

**The query** (APOC Core is enabled on the codegraph Neo4j, homelab notes 2026-11-27;
`apoc.path.subgraphNodes` is breadth-first, each node once, so linear, not exploding):

```cypher
// trace-points on any code-path from the load() call to the checkAndSave() call
MATCH (a:Point {site: $load_site}), (b:Point {site: $save_site})
CALL apoc.path.subgraphNodes(a, {relationshipFilter: 'NEXT>|OVER>'}) YIELD node
WITH b, collect(elementId(node)) AS fwd
CALL apoc.path.subgraphNodes(b, {relationshipFilter: '<NEXT|<OVER'}) YIELD node
WITH [n IN collect(node) WHERE elementId(n) IN fwd] AS chop
UNWIND chop AS p
// the point itself, plus everything inside functions called from it
CALL apoc.path.subgraphNodes(p, {relationshipFilter: 'INTO>|NEXT>|OVER>'}) YIELD node AS q
MATCH (t:TracePoint)-[:AT]->(q)
RETURN DISTINCT t
```

**Where Python takes over:**
- building the flow layer on demand, only for the functions in the question's call cone
  (Python `ast`; Clang's control-flow graph for C++): the owner's "virtual node-graph" is our
  **derived graph** (D29), stored with what derived it;
- `load()` and `checkAndSave()` in different functions: find common callers, chop at that level;
- calls the code does not show: virtual calls (`OVERRIDES`), callbacks (`REFERENCES`), Qt
  signals and FreeCAD observers (static analysis cannot see them; the observed layer helps).

**For corruption, a data-flow chop.** The control chop gives every point where things *could*
happen; the points that **write that data** come from the same idea over "writes this object or
field" / "reads it" edges, usually shrinking hundreds of points to a handful. codegraph has no
per-field write / read facts yet (a graph-gaps entry if elevated).

**Then trace-points with a `watch`** (e.g. a checksum of the object): each firing logs
`(trace-point id, tick time, run id, watch value)`; along the chop's order, the last good and
first bad value bracket the culprit. A bisection over code-paths, with the graph saying where the
pins go.

### Precision levels

1. Today's data: functions `load()` reaches that can reach `checkAndSave()`, by `CALLS` only
   (sites as rough line order). Coarse, no new extraction.
2. The flow layer on demand (a derived graph) and the chop query.
3. Data-flow edges, narrowing the chop to writes.
4. Trace-points with watch values and logs: what actually happened at runtime.

Cheap first experiment: levels 1-2 on our own Python in graphkit-core (`ast` makes the flow layer
easy; code we know).

## Words

- **trace-point** (agreed with the owner 2026-12-11): a named, addressable point on the flow,
  with properties, that can log when it fires. Not "anchor" (close to **anchored**, a panel
  attached to a node), not "pin" (a HAL pin), not "marker" (OTIO's point in a timeline), not
  "checkpoint" (saved state), not "milestone" (the programme's).
- **code-path** (agreed 2026-12-11): a route through branching, looping flow; a term of art for
  code, stretched to other uses, with aliases per use case. Not **walk** (outward from a focus,
  ring by ring); not "pathway" (the runtime pathways, and listed as not-a-word for walk).
- **chop**: the points on some code-path between two points (term of art, Jackson and Reps).
- A trace-point's id: once named, perhaps the code symbol's stable id plus a local label
  (`<function uid>#lock`), so it survives code moving within a file. Open.

## Sources

- Gaffer: [Contexts](https://www.gafferhq.org/documentation/1.7.8.1/WorkingWithTheNodeGraph/Contexts/index.html),
  [TimeWarp](https://www.gafferhq.org/documentation/1.7.8.1/Reference/NodeReference/Gaffer/TimeWarp.html),
  [Animation](https://www.gafferhq.org/documentation/1.7.8.1/Reference/NodeReference/Gaffer/Animation.html),
  [Controls and Shortcuts](https://www.gafferhq.org/documentation/1.7.8.1/Interface/ControlsAndShortcuts/index.html)
- OTIO: [timeline structure](https://opentimelineio.readthedocs.io/en/v0.15/tutorials/otio-timeline-structure.html),
  [serialized schema](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/v0.16.0/docs/tutorials/otio-serialized-schema.md),
  [core data model specification](https://sandflow.github.io/otio-core-specification),
  [architecture](https://opentimelineio.readthedocs.io/en/v0.13/tutorials/architecture.html)
- Motion Canvas [time events](https://motioncanvas.io/docs/time-events); [Revideo mirror](https://docs.re.video/time-events)
- Theatre.js [sequences](https://www.theatrejs.com/docs/0.5/manual/sequences), [core API](https://theatrejs.com/docs/0.5/api/core)
- Gephi [GEXF dynamics](https://gephi.org/gexf/dynamics.html), [importing dynamic data](https://docs.gephi.org/desktop/User_Manual/Import_Dynamic_Data),
  [dynamics slides](https://www.slideshare.net/slideshow/gephi-dynamic-features/16082594)
- Graphiti [GitHub](https://github.com/getzep/graphiti), [temporal model](https://mintlify.com/getzep/graphiti/concepts/temporal-model),
  [summary](https://zby.github.io/commonplace/sources/graphiti-temporal-knowledge-graph)
- Bitemporal graphs: [Rost 2021](https://old.dbs.uni-leipzig.de/file/Rost_2021_Bitemporal%20Property%20Graphs%20to%20Organize.pdf),
  [arXiv 2111.13499](https://ar5iv.labs.arxiv.org/html/2111.13499),
  [Neo4j versioning guide](https://dev.to/satyam_shree_087caef77512/a-practical-guide-to-temporal-versioning-in-neo4j-nodes-relationships-and-historical-graph-1m5g),
  [telamentis](https://prodfact.github.io/telamentis/docs/temporal_semantics), [TGMS](https://arxiv.org/pdf/2607.10265),
  [snapshot retrieval](https://arxiv.org/pdf/1207.5777)
- From memory, not re-checked: Jackson and Reps 1994 (program chopping); Dwyer, Avrunin and
  Corbett 1999 (specification patterns); Ball and Larus 1996 (path profiling); PM4Py, OCEL 2.0;
  SCXML, XState / Stately, `transitions`; USDT, eBPF, LTTng, OpenTelemetry, Perfetto.
- Ours: codegraph `docs/schema-guide.md` (relationships), `docs/extraction-tools.md` §5
  (history); qt-graphkit `docs/perspectives.md` (time axis), `docs/glossary.md`; homelab
  `hosts/amd-speech/codegraph.md` (APOC Core).

## Elevation (2026-12-11)

Decided with the owner:
- **Elevated: T1** code-paths and trace-points, levels 1-2: cadcam-kg
  `program/briefs/2026-12-11-code-paths-and-trace-points.md` (codegraph acting).
- **Elevated: T2** revision time in codegraph: codegraph `docs/briefs/2026-12-11-revision-time.md`.
- **Notes attached: T4** (OTIO-shaped timelines, named time events) to cadcam-kg roadmap item
  23.3 / 23.4; **T5** (trail and journal as timeline lanes, approval by span) to the
  headless-core plan, H3.
- **Future considerations** (cadcam-kg roadmap item 24.4): T3 "as of" context and time slider
  (after T2); T6 code-paths levels 3-4; T7 samples outside the graph; T8 record time and
  bitemporal facts (after T2); T9 state-machine arrangement, back edges, one steps-with-branches
  model.
- **Static analysis** (roadmap item 24.5): when we cycle back to it, look for where static
  analysis spiced up with reasoning makes any of these worth elevating or implementing; T1
  likely early (codegraph `experiments/static-dag/` already reasons about "every valid path" ad
  hoc and lacks field writes).
- Graph gaps logged in codegraph `docs/graph-gaps.md` (2026-12-11, two entries).
- Words in the qt-graphkit glossary: trace-point, code-path, chop.
