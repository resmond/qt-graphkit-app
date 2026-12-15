<!-- Made by render.py from layer-stack.yaml: edit that file, not this one. -->
# The layer stack under a view: criticisms, alternatives and design work

2026-12-14. For discussion. Nothing here is adopted but the word lineage (A10); names marked *loose* are provisional. Work items W1, W2 (jump 5) and W10 (jump 6) have a first try in the layer-shapes draft, waiting on the owner.

Each item ends with how we know it: *owner* (said by the owner), *measured* (seen in
the layer-shapes draft), *source* (read in our code), *known* (established practice
elsewhere, named so it can be looked up) or *proposal* (Claude's idea, for discussion).
The numbers, such as B3, are for referring to an item.

## A. What the stack is

- **A1** Four levels, each anchored on the one below: **schema** (what can exist), **query** (a procedure that picks things out and binds them to variables), **return type** (*loose*; the owner's first word was "results-schema": what will come back), **presentation rules** (how it is drawn).
  - *owner*
- **A2** The return type describes what comes back, not the items themselves: **roles and kinds** (the owner's "nature": one Class as k, its methods as m, their callers as c; roles can overlap), **each role's properties and links** ("types and characteristics"), and **cardinality and structure** ("shape": 1, 81, 60 and 8; a star around k, nearly bipartite between callers and methods; cut at 150).
  - *proposal*
- **A3** It has a static part, worked out from the query and the schema before a run (like type inference), and a measured part, the **return profile** (*loose*), from a run. The schema's own counts give a first estimate.
  - *proposal*
- **A4** It must stand between the query and the rules because rules need something stable to match: not the query text (a procedure) and not the items (they change every run). A layout's strategy also follows from the shape (a star, two rows, a fold, cards and pages).
  - *proposal*
- **A5** The items themselves are not a level of the stack: they flow through it and are shown on demand. Jump 3 drew the items where the return type belonged; jump 4's cards (one per role, with its count, links summed by kind) were the return type drawn without the name.
  - *measured*
- **A6** Facts about what comes back are gathered by each level from the levels below and passed up, mostly not drawn, for reasoning and for hints to the interface. Example: a field's facts in the schema travel through the query (which adds a link to the return type) to the rules, where a sentence can be built from them: "the exceptions are listed here because the module referenced n levels up contains functions with at least one can_throw".
  - *owner*
- **A7** The aim behind the sentence: knowledge is the chain of facts; wisdom is choosing which facts are worth saying, and how strongly. Hard to quantify, so it is to be worked out together.
  - *owner*
- **A8** The sentence is a frame for organising what flows up, not only an output: facts are gathered as statements of subject, predicate and object, not necessarily said in that order. The clauses come from the geometry of associations that the query level produces deterministically: each relationship in the query's pattern joins two variables, so the pattern is already a set of subject-predicate-object statements, and the walk from a returned item to the focus is the order of the clauses.
  - *owner*
- **A9** B4 confirmed from the owner's earlier implementations: traits were read late, and only those that were going to be interesting. No forward-looking collection of traits.
  - *owner*
- **A10** **Lineage** (adopted by the owner on 2026-12-15): where a kind of fact came from and what could not be seen. Graph step, then the fact-schema slot, then the outside tool's elements that feed it with the upstream's own meaning, then the limits of the parse (build options, skipped units). The bottom level under the schema, recorded since 2026-12-15 in codegraph's scan-sources records. Not the fact schema's `provenance` annotation, which keeps its own meaning (how a term relates to upstream vocabularies). Upstream discussion (comments, reviews, issues) belongs to lineage too, but is not recorded yet.
  - *owner*

## B. Criticisms

- **B1** **A strict stack is too narrow.** Rules want schema facts (a property's type, a count) directly, not only through the return type. Once facts travel up, the levels are really a graph of derivations; the levels are a way of drawing it.
  - *proposal*
- **B2** **Two four-level stacks.** The lens layers (Facts, Structure, Tags, Lenses) and this one will be confused unless their meeting is stated. They look like two axes: lens layers enrich what is known about the code; this stack is how one view is derived. The owner's *loose* "trait buckets" are most likely Tags.
  - *proposal*
- **B3** **Facts carried up need their standing**: declared (the schema says so), inferred (the query should give it), measured (this run gave it) or found (claimed, unchecked; our term "finding", D45). A sentence must say which, or it overclaims. Jump 5 added a fifth, *assumed*: a choice made to run a view (what is selected), which is neither said nor measured.
  - *proposal*
- **B4** **Pushing everything up drowns the top.** Store links, not copies; pull lazily: a rule or a "why" walks down only as far as it needs.
  - *proposal*
- **B5** **Information must also flow down.** A rule that groups by file needs the query to return the file; presentation needs should reach the query and ask for what is missing.
  - *proposal*
- **B6** **The query level is built on sand.** The draft takes Cypher apart with regular expressions, and the query returns one flat list, so the roles are lost and had to be guessed from links.
  - *measured*
- **B7** **"The later rule wins" needs a memory of losing.** An explanation that cites only the winner can't answer "why not the other look?"
  - *proposal*
- **B8** **What the levels are is mixed with how they are drawn.** The derivation model belongs in graphkit-core (no UI); the anchored drawings are one view of it.
  - *proposal*
- **B9** **The fact vocabulary needs a home**: a catalogue of traits (can_throw) and shapes (star, heavy-tailed), or each level invents its own words. That catalogue is the world-view question again.
  - *proposal*
- **B10** **Names.** "Layer" is reserved for software layers in glossary prose (D34) and "tier" is taken by interest; "level" or "stage of derivation" would avoid both. "Results" is the view's role while a query is built (D35); "shape" is the draft's word for a layout's outline; YIELD is a Cypher keyword; Structure is lens layer L1.
  - *source*

## C. Alternatives and changes

- **C1** **One derivation graph, the levels as a view of it.** Every element gets "derived from" links to its sources; each fact is attached once, where it is true. W3C PROV is the standard vocabulary (wasDerivedFrom, wasGeneratedBy).
  - *known*
- **C2** **Attribute grammars as the working model.** Synthesized attributes flow up (schema facts to role to rule), inherited attributes flow down (presentation needs to the query), with known ways to compute only what is asked.
  - *known*
- **C3** **Why- and how-provenance** from database research: which inputs made a row appear, and the derivation as a small expression, which a sentence can be built from.
  - *known*
- **C4** **The planner as the query level.** Neo4j's EXPLAIN gives operators, variables and estimated rows (a static profile without a run); queries written for presentation return each node with its role.
  - *known*
- **C5** **Sentences from templates over the chain**, not free text: facts only from the walked chain, each phrase one link with its standing; a model may smooth the wording but adds nothing.
  - *proposal*
- **C6** **Wisdom measured like the question set**: the owner rates generated explanations against a few written by hand; "true but pointless", "misses the real reason" and "overclaims" become the tuning signal for choosing which facts to say.
  - *proposal*

## W. Critical design work items

In the order proposed. Each is tried as a draft first (~/src/drafts); promotion is the owner's decision, and then the code is written afresh in graphkit-core with tests.

- **W1** **Derivation links and the standing of facts.** (First try built in layer-shapes jump 5: 12 elements, 24 facts. A fifth standing, *assumed*, was needed for choices made to run it, such as what is selected.)
  1. Give every element of the four levels an id and "derived from" links to what it came from.
  2. Attach each fact once, at the level where it is true, marked declared, inferred, measured or found.
  3. Walk the links from one element down to the schema and list the facts met on the way.
  - *proposal*
- **W2** **One why sentence.** (First try built in layer-shapes jump 5, for a node the core's resolve draws as a background dot. The template first added a claim no fact held; every fact met is said, so choosing is still open.)
  1. Pick one real presentation decision made by the core's resolve (a node's form and tier under the test-bed perspective).
  2. Fill a template from the walked chain only; each phrase carries its standing.
  3. Show the sentence beside a picture of the chain, for the owner to judge.
  - *proposal*
- **W3** **How the two stacks meet** (lens layers and this one).
  1. Name what each level of each stack holds, side by side.
  2. Decide whether Tags are where traits like can_throw live, and how this stack reads them.
  3. Agree words for the levels (B10).
  - *proposal*
- **W4** **A sound query level.**
  1. Read the planner's EXPLAIN output for the test-bed query and map its variables and estimates onto the return type.
  2. Write the test-bed query to return each node with its role, and compare the return type with the guessed one.
  3. Choose between the planner, a Cypher parser, or both.
  - *proposal*
- **W5** **Facts flowing down**: presentation needs reach the query.
  1. List what the test-bed rules and arrangement need from each returned role (file, line, counts).
  2. Mark which the query returns and which it misses.
  3. Try a query changed from those needs, by hand first.
  - *proposal*
- **W6** **Rules remember what they overrode.**
  1. Record, per node, every rule that matched and which channel a later rule took over.
  2. Use it in a "why not" sentence.
  - *proposal*
- **W7** **A catalogue of traits and shapes.**
  1. Collect the traits and shapes the first sentences need.
  2. Place them in the grammar graph with their meanings.
  3. Link the catalogue to the world-view note.
  - *proposal*
- **W8** **Rating explanations** (wisdom as a number).
  1. The owner writes three to five explanations by hand for decisions in one view.
  2. Generate explanations for the same decisions; the owner rates them with the three failure words (C6).
  3. Tune which facts are chosen; measure again.
  - *proposal*
- **W9** **Names**: return type and return profile, or others.
  1. The owner chooses; the terms go into the glossary and the grammar graph.
  2. Rename in the layer-shapes draft and its write-up.
  - *proposal*
- **W10** **Statements from the pattern** (A8): the query's pattern gives the skeleton of the sentence; facts are pulled into it late. (First try built in layer-shapes jump 6: three readings of the same dot, 4, 3 and 7 facts; the short one is 333 characters against jump 5's 969. The role, guessed in jump 5, is now checked by matching the item's path to the pattern's walk. The verbs are still a table of our own.)
  1. Turn each relationship of the query's pattern into a statement (variable, relationship, variable) and keep it as data.
  2. For one returned item, walk the statements to the focus; walking with the arrow is said actively ("c calls m"), against it passively ("m is contained in k").
  3. Read the query's own words as grammar - OPTIONAL as "may", WHERE as a relative clause ("functions that are not methods of it"), a count as a quantity.
  4. Leave the slots empty; fill only those the rule or the reader asks for (A9), each with its standing as a marker of how it is known.
  5. Say the same dot again (jump 5) and compare length and claims with the jump 5 sentence.
  - *proposal*
- **W11** **Lineage where it can be followed** (A10). From the owner's review of codegraph's scan-sources records, 2026-12-15, considered for that night's run. Jump 6 found that lineage must be keyed by the schema step (label, relationship, label), since CALLS comes from two fact-schema slots, and that finding it meant opening seven files.
  1. A generated reverse index in codegraph, schema step to fact-schema slot to tool elements to limits, checked like the other records.
  2. The same as a small part of the graph, loaded after the projects (tools, their elements, the kinds of fact they feed, each run's build limits), so lineage can be asked in Cypher.
  3. Facts to their run - keep the join by project (every fact comes from exactly one run per project); a link per fact would cost millions of links.
  4. Lineage stays per kind; per fact only the call sites and the date of first sight, as now.
  5. Upstream discussion (comments, reviews, issues) as lineage - later, with the work-and-evidence topic and the documentation claims.
  6. The word lineage in the glossary and the grammar graph.
  - *proposal*
