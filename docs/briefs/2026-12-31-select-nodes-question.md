---
id: brief-2026-12-31-select-nodes-question
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@01da4ef
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - docs/live-reviews.md
  - ../qt-graphkit/docs/speaking-box.md
  - ../graphkit-core/src/graphkit_core/speaking_box/selecting.py
  - ../graphkit-core/src/graphkit_core/emblems.py
---
# Brief: a script's question asks the person to select some nodes, each with a letter

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by one session opened in
`qt-graphkit-app`. **Upstream:** none is touched; a node's place is asked of the guide's display.

## Why

The step after the letter emblems in quick notes (brief `2026-12-31-letter-emblems-in-quick-notes`, qt-graphkit D121).
The entry is in the ideas journal: cadcam-kg `program/journal/ideas.md`, "Things on the screen get a letter in a circle,
and a note refers to them by it".

## Decided by the owner, 2026-12-31

1. **One question in a script asks to select nodes** from a list that the script gives; those nodes are lit.
2. **The number is exact,** and the script goes on only when so many are selected.
3. **Each node that is selected gets its letter in a circle,** and the answer refers to the nodes by letter. What is
   kept: the answer, and which letter stood for which node.
4. **A baby step:** the capability and one example question, rehearsed hidden in one window.

## Built

- **graphkit-core** (e9bdfea): `speaking_box.selecting` (`Select`, `Selection`, the target `selection:full`), a step's
  `select`, `Around.select`, an answer's `selected`.
- **qt-graphkit** (cf8da96): a click on a lit node selects it or takes it back and does nothing elsewhere in the graph;
  the letters on what is selected; the display's door (`selectable`, `select_node`, `selected`, `on_selected`). Decision
  D122, provisional; `docs/speaking-box.md`.
- **Here:** the answer is kept with what is selected, as soon as so many are selected and again with what is typed; the
  stand-in selects the first ones before it goes on; the rehearsal's check `selection_that_fails`; the example
  `examples/speaking-box/scripts/select-nodes.toml`; `docs/live-reviews.md`.

**Added while the first cut was being reviewed** (the owner): each selected node has a label close against the speaking
box, on the side of its node and with a line to it: its letter, a bracket and its name ("a) Shapes"), and a cross that
takes that one back (graphkit-core 76f236a, qt-graphkit: `widgets.referred.Chosen`).

## To know

- While Next says what is asked ("Select 2 of the 4 lit nodes first"), nothing can be selected; what was selected is
  there again when the question is.
- The person may still go on without the selection, as with any step that needs something (D87).
- Only nodes can be selected. Nothing but the dimmed rest marks a node that may be selected.

## Closing note, 2026-12-31

The owner went through the example in one window with the voice. What was selected was kept with the note that was
typed ("I would want to talk about (b) then (a)", with a as Paths and b as Shapes), and the review said "other than that
this was perfect". Three things were asked for and built the same day:

1. **A label for each selected node** at the speaking box, with a cross (above).
2. **A thin amber outline on each node that may be selected,** since leaving it undimmed did not say enough.
3. **The emblem is the guide's own:** an amber letter on a dark ground with an amber edge, a box with round corners, 15%
   smaller. It is one emblem, so quick notes have it too (graphkit-core 7c59bbe, qt-graphkit 306cc31).

Rehearsed again hidden at 2560x1440 in one window with the voice, without a failure. The three suites pass with ruff and
the import contracts: graphkit-core 1915 tests, qt-graphkit 684, this app 422. The owner then had this brief closed and
"provisional" taken off D122 (qt-graphkit 55b75c0), while the walkthrough with these changes was open.

## Done when

- The three suites pass, with ruff and the import contracts, in each repository before each commit there.
- The example rehearses hidden at 2560x1440 in one window with the voice, and its pictures were looked at.
- The owner has been through the example as a live review, presented with `--one-window`, and said what stays.

## Not in this brief

- Selecting rows, buttons or other parts of the window.
- A letter typed in the answer as a link, or checked against the letters that exist.
- The same question in the presenter's window's own words.

## Rules

- Never open a window that can be seen; `--open` is the owner's. Commit after each working change; do not push.
- Public repositories: no names of people or machines, no addresses and no home paths in code, tests or documents.
