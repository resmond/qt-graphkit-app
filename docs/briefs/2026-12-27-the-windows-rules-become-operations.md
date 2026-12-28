---
id: brief-2026-12-27-the-windows-rules-become-operations
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@7842013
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
1. **Read what the two earlier briefs settled:** D88 (graphkit-core's) and D89 (qt-graphkit's) in
   `../qt-graphkit/docs/decisions.md`: the words of the description block, and the one door panels and cards now take verbs
   through. If graphkit-core's is not done, stop and say so. If qt-graphkit's is not done, see the next section.
2. **The window's rules: all are still wanted unless you find a reason** (the owner, 2026-12-27). The gathered list has them by id
   (A0001 to A0073 for the main window), and all 25 recurring rules of the first harvest are the acceptance list. Do not go
   through the 73 one by one with the owner. Read them yourself, and bring only those you think should change or go, each with
   its id and one sentence of why, in one question.
3. **"Safe to press"** has no word on the term sheet. Ask the owner whether it becomes something a component declares, or
   stays a list of the app's.

## If this is started before qt-graphkit's brief is done
That chat is then still writing in qt-graphkit and in graphkit-core, so their tests may fail for reasons that are not yours.
Until its brief says `status: done`:
- **Change nothing in graphkit-core or qt-graphkit,** and commit nothing there.
- **Do only what stays inside this repository and rests on D88 alone:** the list for point 2 above; for each rule, a first
  reading of whether an existing operation and what the panels declare already give it, or a new operation is needed; and
  the panels' spec files with their description (task 1), written but not yet wired in.
- **Do not lean on a test run** that imports from the other two repositories.
- **Then stop and say so.** Tasks 2 to 8 wait.

## Started 2026-12-27, before qt-graphkit's brief was done
graphkit-core's brief was done (D88, `ce4714e`); qt-graphkit's was in progress (D89, its patterns 1 to 3 done). So only
what the section above allows was done, and nothing was changed or committed in the other two repositories.
- **The list for point 2, with a first reading of each rule:**
  `docs/briefs/2026-12-27-the-windows-rules-become-operations/rules.md`. All 73 are kept. 6 are given by an operation there
  is, 2 by the order of who set what, 7 by a declaration; 9 need a new operation (six operations, and two more in later
  cuts); 5 wait for qt-graphkit's later cuts, 6 are one component's own, and 38 are not arranging and stay wiring.
- **The panels' spec files (task 1), written and not wired in:** `src/qt_graphkit_app/mwidgets/panels/`, thirteen files; all
  are read by `load_spec`. Nothing reads the folder.
- **What a description cannot say yet:** ten points, at the end of `rules.md`, for graphkit-core and qt-graphkit. The first
  matters most: a panel cannot say that it stays open (it inherits a card's "goes back after 1.5 s").
- **The owner's answers, 2026-12-27:**
  - **A0010, Graph stays centred: changed on purpose.** The docked panel on the right takes the width of whatever stands
    docked on the left, the Explorer included; no panel is named.
  - **A0063, Guide at start: changed on purpose.** The script starts when the window is shown and the first picture has
    arrived, with a longest wait so that it never hangs; not after a fixed 2.5 s.
  - **"Safe to press" is declared by the component.** Each control it offers says its effect in the words the tools use
    (read, view, write, run); a script or an agent may press those whose effect is "view". The app's list shrinks to
    what cannot be declared (task 6).
  - **"Later cut", "its own" and "wiring" stand as outcomes** on the list of "Done when", beside an operation, a
    declaration, changed on purpose and dropped, each with its id and a line of why.
- **No test run was leant on:** only `ruff` and `lint-imports`, and reading the spec files with `load_spec`.

Tasks 2 to 8 waited for qt-graphkit's brief.

## Continued 2026-12-27, after qt-graphkit's brief was done (D89, `qt-graphkit@1dbe5b9`)
Recorded as **D90** in `../qt-graphkit/docs/decisions.md`, which says what is done, what changed on purpose and what waits.
Where each rule stands is in `rules.md` beside this brief, under "Where each rule stands after D90".

| Task | State |
|---|---|
| 1. Each panel has a spec file; the constants leave the code | **done** (the quick note's widths too) |
| 2. One route to show a panel; a fold known on every route | **done**, with the test by each former route |
| 3. Who drives is said with each change | **done at the door and for a guide's press;** the graph view's trail still learns it from a value set round each call (the graph view's cut) |
| 4. Where the person works comes from the situation | **done** for the notes, the only part that asked; spoken words (`heard`) do not ask yet |
| 5. The rules between panels become operations | **in part:** the engine runs; one review at a time, what waits behind the Console's and the Chat's button, the sizing arithmetic, the Explorer's first share and the guide's wait are logic in graphkit-core. Three operations still wait, and three of the engine's own run on these panels only after the room maker's cut (the owner, below) |
| 6. Guide targets come from what components declare | **in part:** Lenses and Review declare their controls and the effect of each; the other panels' targets are still listed by hand |
| 7. A panel's placement is remembered once | **done** |
| 8. The script check asks through the door | **done** for answering and pressing; the pointer's glide time and the run's hurry are still set as values |
| 9. Record it as the next decision | **done:** D90 |

**Of "Done when":** the rules have an outcome on the list; a test shows a panel by each former route; the tests of the three
repositories pass with their lint; the sketch pad's own hidden start check passes. **Not met yet:** the window still guards
against the order it is built in, in two places.

**Asked of the owner on the way, and answered (2026-12-27):**
1. **A guide script's press counts as the person's,** who runs the script: it may change what they set, and a walkthrough
   does not stall. The trail records it as the script's. (As it is today.)
2. **The engine's *gives way*, *keeps a way back* and *details follow* run on these panels after the room maker's cut,**
   in a brief of qt-graphkit's, not now.
3. **Whether what arrives opens a panel is said in what it opens on:** `arrival`. Built: *says what waits*.

**What is left of this brief,** each waiting on something outside it:
- *stays fresh* (A0024) needs a word for "says more about, while it shows"; *the person takes the lead by working* (A0054)
  and *acts only where it shows* (A0070) need the capture bar, the presenter's window and the graph set aside to be told to
  the engine.
- The other panels' guide targets (task 6), the two places where the window guards its build order, and the graph view's
  trail (task 3) go with qt-graphkit's later cuts.

## Closed 2026-12-27, with what waits
Closed by the owner's word after the chat that worked on it stopped, having done what it could inside this brief
(`qt-graphkit-app@7842013`, `qt-graphkit@de44458`, `graphkit-core@da174d6`; D90). Checked from outside on still checkouts: the tests,
lint and import contracts of all three repositories pass, and so do the sketch pad's hidden checks. Not yet looked at by eye in the
running app.

**What waits, each for a brief of its own** (D90, "Not done, and why"):
- joining the engine with the room maker, so that the other three operations can run on the app's panels;
- three operations that need a word each on the term sheet (stays fresh; the person takes the lead by working; acts only where it shows);
- the graph view's trail learning who made a step, with the graph view's cut;
- the two places where the window still depends on the order it is built in.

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
  dropped, each with its id; or, by the owner's answer of 2026-12-27, a later cut, its own, or wiring, each with a line of why.
- **The window no longer guards against the order things are built in** for a rule between panels.
- **A test shows a panel by each former route** and gets the same result, with who it was by.
- **The existing tests pass,** with `lint-imports`, `ruff check` and `ruff format --check`.
- **The sketch pad still starts** (`~/src/drafts/sketch/start.sh`): it runs in this app's window from a script.

## Not in this brief
- The chat, the explorer's host, the settings dialog, work items, the job builder and their dialogs, apart from giving each
  panel its description.
- What lies over the window, code windows and the graph view: later cuts in qt-graphkit first.
- Saying a state that needs content; lineage.
