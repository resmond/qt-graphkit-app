---
id: brief-2026-12-27-the-windows-rules-become-operations
kind: brief
track: T2
status: open
read_first:
  - CLAUDE.md
  - ../graphkit-core/docs/briefs/2026-12-27-component-descriptions-and-arranging-engine.md
  - ../qt-graphkit/docs/briefs/2026-12-27-panels-and-cards-follow-the-patterns.md
  - ~/src/drafts/requirements-shaping-tools/next-step/design-target-1.md
  - ~/src/drafts/requirements-shaping-tools/next-step/term-sheet-3.md
  - ~/src/drafts/requirements-shaping-tools/next-step/components/README.md
  - ~/src/drafts/requirements-shaping-tools/next-step/components/inventory.yaml
  - ~/src/drafts/requirements-shaping-tools/next-step/gathered/qt-graphkit-app.md
  - src/qt_graphkit_app/main.py
  - src/qt_graphkit_app/panels.py
  - src/qt_graphkit_app/room.py
  - src/qt_graphkit_app/guide_targets.py
---
# Brief: the window's rules between panels become operations

**Acting repository:** qt-graphkit-app. **Third of three.** It starts when graphkit-core's
`brief-2026-12-27-component-descriptions-and-arranging-engine` and qt-graphkit's
`brief-2026-12-27-panels-and-cards-follow-the-patterns` are done.

## Why
This repository's own rule is that it holds only glue. The component scan (`read_first`: the inventory, its shares "A1" and "A2")
found rules in the glue:
- **The main window holds the rules between panels:** 73 of the 174 behaviours gathered from this part of the app, such as one
  review at a time, the property panel giving way to code, and a tool's outcome opening its panel. They depend on the order in
  which the window builds things.
- **Three routes show a panel, and they do not do the same.** Only the panel switch knows about a fold. A panel's placement is kept twice.
- **Least and wished sizes are constants in code,** in pixels, characters, lines and shares of the window.
- **Who drives is one global,** switched round each tool call, not a tag on what was changed.
- **Where the person works** is worked out in one place only, for notes.
- **What a script or an agent may point at or press** is a hand-written list, with a "safe" flag per line.

graphkit-core's brief gives the description, the engine and the order; qt-graphkit's makes panels and cards use them. This brief
moves what the window decides between panels into operations, and leaves the window to build and wire.

## Before writing
1. **Read what the two earlier briefs settled:** their decisions in `../qt-graphkit/docs/decisions.md`, the final words of the
   description block, and the one door panels and cards now take verbs through. If either is not done, stop and say so.
2. **Go through the window's rules with the owner.** The gathered list has them by id (A0001 to A0073 for the main window). For
   each: still wanted as it is, wanted differently, or no longer wanted. All 25 recurring rules of the first harvest are the
   acceptance list, so the default is "still wanted".
3. **"Safe to press"** has no word on the term sheet. Ask the owner whether it becomes something a component declares, or
   stays a list of the app's.

## The task
1. **Each panel of the app has a spec file with its description,** beside the cards' and bars' in `mwidgets/`. The constants for
   sizes and first places leave the code: the note's widths, the Lenses and code sizes, the Explorer's share of the window, the
   property panel's width, the floating places.
2. **One route to show a panel.** The panel switch, a handle's show and hide, and a bare desk operation become one, through the
   door qt-graphkit's brief gave, each saying who it is by. A fold is known on every route.
3. **Who drives is said with each change,** not kept as one global. A script's act is not recorded as an agent's.
4. **Where the person works** comes from graphkit-core's situation, for every part of the app that asks.
5. **The rules between panels become operations in graphkit-core,** moved without a copy and with their tests, as this
   repository's first rule asks. For each rule kept in point 2 above: it is already given by an existing operation and what
   the panels declare; or it needs a new operation, written there. The sizing arithmetic in the window, the room for the focus,
   the quick notes' placing and the bar's fit go the same way.
6. **Guide targets come from what components declare** (the verbs they take, the events they tell of). The hand-written list
   shrinks to what cannot be declared.
7. **A panel's placement is remembered once.**
8. **The script check asks through the door,** not by reaching into a widget's buttons and timings.
9. Record it as the next free decision in `../qt-graphkit/docs/decisions.md`.

## Done when
- **Every rule from point 2 of "Before writing" has an outcome on a list:** an operation, a declaration, changed on purpose, or
  dropped, each with its id.
- **The window no longer guards against the order things are built in** for a rule between panels.
- **A test shows a panel by each former route** and gets the same result, with who it was by.
- **The existing tests pass,** with `lint-imports`, `ruff check` and `ruff format --check`.
- **The sketch pad still starts** (`~/src/drafts/sketch/start.sh`): it runs in this app's window from a script.

## Not in this brief
- The chat, the explorer's host, the settings dialog, work items, the job builder and their dialogs, apart from giving each
  panel its description.
- What lies over the window, code windows and the graph view: later cuts in qt-graphkit first.
- Saying a state that needs content; lineage.
