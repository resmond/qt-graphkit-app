<!-- Made by render.py from linq.yaml: edit that file, not this one. -->
# LINQ for our execution chain: ground truths

2026-12-13. Facts for discussion, then choices. Nothing here is adopted, and no library named here has been installed or run.

Each item ends with how we know it: *docs* (stated by the project, or by the owner about their own system), *source* (read in the code), *measured* (run by us), *inferred* (follows from what was read, not tried) or *proposal*. Items in the second document, our graph in memory, are cited as "graph B4".

## A. What LINQ is, in its own words

### A query is a description

- **A1** Three separate steps: get the source, **create** the query, **execute** the query.
  - *docs: intro*
- **A2** **Deferred execution:** creating the query does nothing. It runs when somebody starts reading the results.
  - This is the "calculate only when asked" we want.
  - *docs: intro*
- **A3** **Streaming** operators pass on each result as they find it. **Nonstreaming** ones, such as sorting and grouping, must read everything first.
  - *docs: intro*
- **A4** **Immediate** operators give a single value or a stored collection, and run at once: `Count`, `First`, `Any`, `ToList`, `ToLookup`.
  - *docs: intro*
- **A5** Query syntax (`from … where … select`) is only another spelling: the compiler turns it into method calls.
  - *docs: operators*

### One vocabulary, several engines

**Diagram 1. One description, several engines.** LINQ on the left, our `Walk` on the right: the same shape (A6 to A8).

```mermaid
flowchart TB
  subgraph Ours
    direction TB
    W["Walk<br/>a query as data"] --> C["Checked against<br/>the schema"]
    C --> RW["run_walk()"]
    C --> WC["walk_cypher()"]
    RW --> G[("Graph in memory")]
    WC -- "Cypher" --> N[("Neo4j")]
  end
  subgraph LINQ
    direction TB
    Q["Query<br/>operators in a chain"]
    Q -- "IEnumerable" --> F["Functions, run<br/>one by one"]
    Q -- "IQueryable" --> T["Expression tree<br/>the code as data"]
    T --> P["Provider"]
    F --> MEM[("Objects in memory")]
    P -- "SQL, for example" --> DB[("Database")]
  end
```

- **A6** Over objects in memory (`IEnumerable`) the operators run ordinary functions.
  - *docs: operators*
- **A7** Over another kind of source (`IQueryable`) the query is kept as an **expression tree**: the code as data. A **provider** translates it, for example to SQL.
  - *docs: queryable, trees*
- **A8** **Our `Walk` already works this way.** It is a query held as data, checked against the schema, then either written as Cypher or run on the graph in memory.
  - *source: walk 190, 255*
- **A9** A rule's `where` is data too (`layer = {ge = 3}`), so it could also be checked, translated or indexed. Today it is only run.
  - *source: resolve 120, 152*

## B. LINQ's operators beside our needs

The dozen or so that our chain would use. The last column says what we have today.

| LINQ | How it runs | In our chain | Today |
| --- | --- | --- | --- |
| `Where` | streaming | a rule's condition | `match` and `where` in a rule |
| `OfType` | streaming | only nodes of one class, specialised ones included | type by exact name |
| `SelectMany` | streaming | **follow edges**: each node to its neighbours | `Graph.neighbors`, one node at a time |
| `Select` | streaming | a node to its look, or to a wish | `resolve()` |
| `Join`, `GroupJoin` | first input streams | bring in what has no edge: schema, lens members, saved pieces | by hand |
| `GroupBy` | nonstreaming | **fold**: many similar neighbours into one counted node | not built |
| `Aggregate`, `Sum`, `Max` | immediate | worth, the strongest wish, room used | by hand |
| `OrderBy`, `ThenBy` | nonstreaming | who gets room first | by distance only |
| `Take`, `TakeWhile` | streaming | stop when the room is used up | limits in queries |
| `Any`, `All` | immediate | "no caller is selected", "every user is a test" | cannot be said in a rule |
| `FirstOrDefault`, `DefaultIfEmpty` | immediate, streaming | first rule that applies, else the type's default | last rule wins |
| `Distinct`, `Union`, `Except` | streaming, partly both | combine lenses and selections | lenses: all or any |
| `ToLookup` | immediate | an **index**: nodes by type, edges by kind | edges per node only |

### How well it fits

- **B1** With direct references between live nodes, following an edge is a plain `SelectMany`. No join is needed, which is the usual expense in a rules engine.
  - *inferred: operators; graph E3*
- **B2** `ToLookup` gives a **one-to-many index**, where a dictionary holds one value per key.
  - *docs: lookup*
- **B3** `OfType` and a small class hierarchy belong together: a rule for `Container` would also cover `Module` and `Class`.
  - The database's labels already form such layers (a Function is also a Symbol), but we drop all but one (graph A1).
  - *inferred: operators*

## C. What LINQ leaves out, and who added it

Three things our chain needs are not in LINQ itself. Others have added each, keeping the vocabulary.

### Going on until there is nothing new

- **C1** LINQ has **no operator for recursion** or for walking a graph to the end.
  - *docs: enumerable*
- **C2** Microsoft's extension library Ix adds `Expand`, which applies a step to its own results. **It does not remember what it has visited**, so on a circle it never ends.
  - *source: rx, Ix.NET Operators/Expand.cs*

### Following changes

**Diagram 2. Three ways to follow a change.** LINQ asks again, Rx and DynamicData push, and the engine we might build marks first and calculates when asked (C3 to C5, D1, F4). The last is a proposal.

```mermaid
sequenceDiagram
  participant S as Source
  participant Q as Calculated value
  participant V as Screen
  rect rgba(120,150,200,0.15)
    Note over S,V: LINQ: ask again, all of it
    V->>Q: read
    Q->>S: read everything
    S-->>Q: all elements
    Q-->>V: all results
  end
  rect rgba(120,180,120,0.15)
    Note over S,V: Rx, DynamicData: push
    S->>Q: the new value, or what changed
    Q->>V: the new result, or what changed
  end
  rect rgba(230,180,90,0.2)
    Note over S,V: Proposed: mark now, calculate when asked
    S->>Q: mark as out of date
    V->>Q: read, when it is drawn
    Q->>S: read only what it depends on
    Q-->>V: result, kept until marked again
  end
```

- **C3** A LINQ query keeps nothing: read it twice and it runs twice. It cannot say "only this changed".
  - *inferred: intro*
- **C4** Rx turns it round: same operators, but the source **pushes** each new value through them.
  - *docs: rx*
- **C5** DynamicData passes on **change sets** (added, updated, removed) through LINQ-like operators, with one that builds a live tree.
  - *docs: dynamicdata*
- **C6** DBSP is the theory: a general way to turn a query into one that handles only the changes, covering joins, grouping and recursion.
  - *docs: dbsp*

### Rules that chain

- **C7** **NRules is the closest relative of your engine that I found:** a C# rules engine (Rete) whose conditions can be LINQ-like queries, which it calls *reactive LINQ queries*. They are kept up to date as facts come, change and go.
  - *docs: nrules, reactive-linq-queries.md*
- **C8** It offers only `Match`, `From`, `Where`, `Select`, `SelectMany`, `GroupBy`, `Collect`, `ToLookup` and the orderings. A small set was enough.
  - *source: nrules, QueryExtensions.cs*
- **C9** Rules chain with **`Yield`**: the result is a *linked fact*, updated when its inputs change and **withdrawn by itself** when the rule no longer holds.
  - This is "rules only add, never change" from our first document, proven in a working product.
  - *docs: nrules, forward-chaining.md*
- **C10** Against endless loops it has change filters: a rule wakes only when a value it *names* has changed.
  - *docs: nrules, agenda-filters.md*

## D. What exists for Python

| Library | Written in | What it gives us | Latest release | Licence | My reading |
| --- | --- | --- | --- | --- | --- |
| types-linq | Python | LINQ's operators, closest to .NET, with `to_lookup` | 1.2.1, June 2023 | BSD | good to copy the shape from; quiet since |
| py-linq | Python | LINQ's operators | 1.4.0, Feb 2023 | MIT | repeatable results through a stored copy |
| asq | Python | LINQ's operators, with a parallel version | 2.0.0, Mar 2024 | MIT | the largest; quiet since |
| pyochain | **Rust** | chained lazy operators, named after Rust's | 0.29.0, Dec 2026 | MIT | very active; needs Python 3.13; interface still changing |
| rustworkx | **Rust** | a graph holding any Python object, with fast algorithms | 0.18.1, July 2026 | Apache 2.0 | solid; for heavy graph algorithms, not rules |
| **incr** | **Rust** | **lazy recalculation, changes only, with LINQ-like collections** | 0.2.0b14, Nov 2026 | AGPL since b12; Apache to b11 | closest to our design; young, one author |
| reaktiv | Python | values that recalculate when asked, and know what they depend on | 0.25.0, Nov 2026 | MIT | small and active; a circle is an error |
| pydbsp | Python | DBSP, with incremental Datalog | 2.1.0, June 2026 | MIT | for research, by its own words |
| Pathway | **Rust** | tables that follow changes, for data streams | 0.34.0, Dec 2026 | BSL, with limits | too heavy, and the licence does not suit |
| Nemo | **Rust** | Datalog rules in memory, with recursion | 0.10.1, Sep 2026 | Apache or MIT | Python part is experimental; text rules in, tables out |

### The one worth a closer look

- **D1** `incr` does what I proposed for our engine (graph F3): a change **marks** what depends on it, and values are calculated when asked. If a recalculated value is the same, it stops there.
  - *docs: incr, README*
- **D2** Its collections have ten operators: `filter`, `map`, `count`, `aggregate`, `reduce`, `sort_by_key`, `pairwise`, `window`, `group_by`, `join`. There is none for following edges.
  - *docs: incr, README*
- **D3** **Circles are handled three ways:** the error names the members, or a fallback value is used, or it repeats until nothing changes, up to a limit. All three are offered in Python.
  - *source: incr, incr-python/src/lib.rs 1975*
- **D4** It can also try a change and take it back exactly (an *overlay*), and show part of its own dependency graph. Both would suit Backstage.
  - *docs: incr, README*
- **D5** Against it: a beta by one author, with 14 stars. The licence changed on 17 November 2026 to AGPL or a paid licence; our core is LGPL. Versions to 0.2.0b11 stay Apache 2.0.
  - *source: incr, NOTICE and CHANGELOG; pypi*

### What no library can give us

- **D6** C# can hand a lambda to a library **as a tree**. Python hands over only the finished function, which cannot be translated or explained.
  - So libraries that need to see inside use recorded expressions or plain data instead. Our rules already are plain data (A9).
  - *inferred: trees*
- **D7** A faster engine in Rust does not make **our** functions faster: each condition written in Python still runs in Python, once per element.
  - *inferred: pyochain*

## E. What a chain costs in plain Python

"Nodes of type A, follow their edges, keep layer 3 and up, take the id", over made-up live objects with direct references. Microseconds (a thousandth of a millisecond), middle of 200 runs, on the desktop machine.

| Way | 300 nodes, 900 edges | 1,000 nodes, 3,000 edges |
| --- | --- | --- |
| Written out by hand, in one expression | 10 | 37 |
| As a chain: `where`, `select_many`, `where`, `select` | 26 | 84 |
| The same, starting from an index by type | 16 | 60 |
| Reading only the first result | 1 | 0.7 |
| Building the chain, running nothing | 0.6 | 0.6 |

### What it says

- **E1** **A chain over all 300 nodes takes about 0.03 ms.** A selection today takes 45 ms (graph E). A hundred such rules would still be under 3 ms.
  - *measured: chain*
- **E2** So at our sizes speed is no reason to choose Rust. The reasons would be what it *does*: following changes, handling circles and explaining itself.
  - *inferred: chain*
- **E3** The picture could change with the whole code graph in memory, far beyond what is shown on screen. That was not measured.
  - *inferred: chain*

## F. Choices to discuss

My suggestion comes first in each. None is decided.

### Vocabulary and engine

- **F1** **Whose words do we use?**
  1. *Suggested:* LINQ's, in Python spelling: `where`, `select`, `select_many`, `of_type`, `group_by`, `order_by`, `take`, `to_lookup`. Two words are added: `follow` for edges, and `yield_` or a better name for a rule's result.
  2. Rust's and Python's own words: `filter`, `map`, `flat_map`.
  - *proposal: B, C9*
- **F2** **Who writes the engine?**
  1. *Suggested:* we do, small and in plain Python, with about a dozen operators over the live objects. It can be kept behind one interface, so a Rust engine could replace it later.
  2. Build on `incr`, in its last Apache version, or accept its present licence.
  3. Take a LINQ library as it is. That saves the easy part: none of them follows changes.
  - *proposal: D, E1*
- **F3** **How are conditions written?**
  1. *Suggested:* as data in rules, as now, with plain Python functions allowed in our own code. Data can be checked against the schema, explained, saved and tuned.
  2. As Python functions everywhere: shorter to write, but closed to all of that.
  - *proposal: A9, D6*
- **F4** **How does it follow changes?**
  1. *Suggested:* in two steps. First, each calculated value remembers what it read, and is marked when that changes. Only later, if measuring calls for it, change sets through the operators.
  2. Change sets from the start, as DynamicData and DBSP do.
  - *proposal: C5, C6, D1*
- **F5** **How does `follow` end on a circle?**
  1. *Suggested:* it always remembers what it has visited, and for values that travel, only a better one may go round again (graph F5).
  2. As `incr`: repeat until nothing changes, with a limit and the members named.
  - *proposal: C2, D3*

## G. How it would read

A sketch only, to judge the feel. First the fold we cannot do today: where more than twelve nodes of one type use the target, show one counted node instead.

```python
rule("fold many users")
    .given(target)
    .follow("CALLS", "in")
    .where(selected=False)
    .group_by("type")
    .where(count={"gt": 12})
    .yield_(wish(form="count"))
```

**Diagram 3. The same rule as a chain.** A sketch, not decided. The first steps pass nodes on one at a time; `group_by` must read them all first (A3).

```mermaid
flowchart TB
  A["given<br/>the target"] --> B["follow CALLS, in<br/>its callers"]
  B --> C["where<br/>not selected"]
  C --> D["group_by type<br/>one group per type"]
  D --> E{"where<br/>more than 12?"}
  E -- "yes" --> F["yield_<br/>wish: show one counted node"]
  E -- "no" --> G["no wish<br/>nodes shown one by one"]
  H["rule no longer holds<br/>the target moved, say"] -. "withdraws the wish" .-> F
```

### What the sketch shows

- **G1** Each line is one LINQ operator except `given`, `follow` and `yield_`.
  - *proposal: F1*
- **G2** The result is a *wish*, not a drawing order. It disappears by itself when the target moves or a user is selected.
  - *proposal: C9*
- **G3** The same rule could be written as data in a saved file, because nothing in it is a Python function.
  - *proposal: F3*
- **G4** **Suggested first step:** these operators over live objects, and today's distance and tier written with them, checked against today's answers (graph G4, G5). Then this fold.
  - *proposal: F2; graph G7*

## H. Earlier practice, and how Neo4j does it

Added after the first discussion. The C# system is a source of parts to reuse, not a pattern to follow: it was built for several hundred million edges.

### From the C# system

- **H1** It combined LINQ's own operators with several `IQueryable` implementations of its own.
  - *docs: owner*
- **H2** **Edges were objects with their own conditions.** A few classes served different purposes and memory sizes: a key-value pair, a one-way edge, a two-way edge held as one object.
  - *docs: owner*
- **H3** Loading had two phases: read and **count** first, then make the objects, choosing each node's kind of edge list from the known edge type and count.
  - *docs: owner*
- **H4** A query chose a few **anchors**, then an extended LINQ query cascaded from them.
  - Our walks start the same way, from a focus.
  - *docs: owner*

### Neo4j's record format, which our version uses by default

**Diagram 4. One relationship record, two lists.** Three functions and three calls. Each node points at the first record of its list; each record sits on the lists of both its ends (H6, H7).

```mermaid
flowchart TB
  A(["Node A"]) -- "first" --> R1["Record 1<br/>A calls C"]
  B(["Node B"]) -- "first" --> R2["Record 2<br/>A calls B"]
  C(["Node C"]) -- "first" --> R3["Record 3<br/>C calls B"]
  R1 <-- "A's list" --> R2
  R2 <-- "B's list" --> R3
  R3 <-- "C's list" --> R1
```

- **H5** Records have a fixed size: a node 15 bytes, a relationship 34, a block of properties 41. An id is a position, so finding one needs no index.
  - *source: neo4j_source*
- **H6** **A relationship is one record on two linked lists**, one for each end. It holds the previous and next relationship of both its nodes, so it can be followed either way.
  - *source: neo4j_source, RelationshipRecordFormat*
- **H7** A node holds only its first relationship. A **dense** node (50 or more by default) gets a group record per type, with separate lists for out, in and loops.
  - *source: neo4j_source, RelationshipGroupRecordFormat; Neo4j configuration settings*

### Neo4j's newer block format

- **H8** Each node has one 128-byte block: half for labels and properties, half for relationships. Up to about five relationships fit inside it.
  - *docs: neo4j_formats*
- **H9** More go to a larger record, and dense ones to a tree of their own, sorted by type and direction. **The container is chosen by count**, as in H3.
  - *docs: neo4j_formats*
- **H10** It became the default for the free edition only in version 2026.11. We run 5.26.
  - *docs: neo4j_formats*

### What carries over to us

**Diagram 5. Count first, then choose the form.** A proposal, not decided (H12).

```mermaid
flowchart TB
  T["Attention target"] --> N["Count its neighbours<br/>per edge type and direction"]
  N --> Q{"Few enough<br/>for the room?"}
  Q -- "yes" --> S["Fetch them and<br/>show one by one"]
  Q -- "no" --> F["Show one counted node<br/>per type, fetch nothing"]
  F -- "opened by the person" --> S
```

- **H11** Our edge counts are just as uneven. Of 93,801 functions, at least half have no recorded caller, 95 in 100 have four or fewer, and one has 3,535.
  - *measured: schema*
- **H12** **Count first, then choose the form.** With a few hundred nodes on screen the kind of list does not matter. What the count should choose is whether neighbours are shown one by one or folded, before any are fetched or drawn.
  - *proposal: H3, H9; graph E5*
- **H13** **Rules can stop at the edge:** `edges("CALLS", "in")` gives the edges, with their own conditions, and `follow` is the short form that goes straight to the nodes.
  - *proposal: H2; graph C7*
- **H14** One live edge object serves both its ends, as in H2 and H6. Memory is no reason for more edge classes here; different behaviour could be.
  - *proposal: H2, H6*

## Questions for you

1. Does the sketch in section G read as you would want to write a rule?
2. Is counting first, then choosing between single nodes and a fold, the right first use of the chain?

## Sources

- **intro**: [Microsoft: Introduction to LINQ queries](https://learn.microsoft.com/en-us/dotnet/csharp/linq/get-started/introduction-to-linq-queries)
- **operators**: [Microsoft: Standard query operators](https://learn.microsoft.com/en-us/dotnet/csharp/linq/standard-query-operators/)
- **enumerable**: [Microsoft: the Enumerable class](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable)
- **queryable**: [Microsoft: IQueryable](https://learn.microsoft.com/en-us/dotnet/api/system.linq.iqueryable)
- **trees**: [Microsoft: Expression trees](https://learn.microsoft.com/en-us/dotnet/csharp/advanced-topics/expression-trees/)
- **lookup**: [Microsoft: ToLookup](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.tolookup)
- **rx**: [Rx and Ix for .NET, commit 4008ef6](https://github.com/dotnet/reactive)
- **nrules**: [NRules, commit 1980708: docs/articles and NRules.Fluent/Dsl](https://github.com/NRules/NRules)
- **dynamicdata**: [DynamicData](https://github.com/reactivemarbles/DynamicData)
- **dbsp**: [DBSP: Automatic Incremental View Maintenance (2022)](https://arxiv.org/abs/2203.16684)
- **incr**: [incr, commit 793eafb](https://github.com/Anyesh/incr)
- **reaktiv**: [reaktiv, commit 4924996](https://github.com/buiapp/reaktiv)
- **pyochain**: [pyochain, commit 23c269f](https://github.com/OutSquareCapital/pyochain)
- **types_linq**: [types-linq, commit 63a4a05](https://github.com/cleoold/types-linq)
- **py_linq**: [py-linq, commit aa3446f](https://github.com/viralogic/py-enumerable)
- **asq**: [asq, commit f2b6ad1](https://github.com/sixty-north/asq)
- **rustworkx**: [rustworkx, commit 50c363d](https://github.com/Qiskit/rustworkx)
- **pathway**: [Pathway](https://github.com/pathwaycom/pathway)
- **nemo**: [Nemo, commit 7706c48](https://github.com/knowsys/nemo)
- **pydbsp**: [pydbsp, commit 5be5ac9](https://github.com/brurucy/pydbsp)
- **pypi**: [PyPI release records, read 2026-12-13](https://pypi.org/)
- **neo4j_formats**: [Neo4j: Store formats](https://neo4j.com/docs/operations-manual/current/database-internals/store-formats/)
- **neo4j_source**: [Neo4j 5.26.34 source: record-storage-engine, store/format/standard](https://github.com/neo4j/neo4j/tree/release/5.26.34)
- **schema**: ours: the FreeCAD graph's schema, counted 2026-12-13
- **owner**: The owner's account of their C# system, 2026-12-13
- **walk**: ours, graphkit-core: graphkit_core/schema/walk.py
- **resolve**: ours, graphkit-core: graphkit_core/perspective/resolve.py
- **chain**: ours: a throwaway chain class of about ten lines, for the timing in E
