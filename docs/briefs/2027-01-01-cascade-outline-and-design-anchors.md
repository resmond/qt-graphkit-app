---
id: brief-2027-01-01-cascade-outline-and-design-anchors
kind: brief
track: T2
status: done
closed_by: graphkit-core@b58cc06, qt-graphkit@359a536, qt-graphkit-app@7b03ba1
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ~/src/drafts/cascade-promotion/CARD.md
  - ~/src/drafts/cascade-promotion/inventory/README.md
  - ~/src/drafts/sketch/patterns/pencil-notes.md
  - ../qt-graphkit/docs/decisions.md
  - docs/live-reviews.md
  - ~/src/cascade-build/README.md
---
# Brief: the cascade, the outline panel and design anchors are promoted

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by **one** session opened in
`~/src/cascade-build`. All work is on the branch `cascade` in the three worktrees there.

On 1 January 2027 an experiment in the drafts (`~/src/drafts/sketch/`) grew a way of building a row from rules: a
**cascade** of **clauses**, worked out by a **traversal** of a hierarchy, with the palette of choices edited where it
applies, through **design anchors** on the panel itself. The owner settled that it is kept, and that similar
techniques become standard practice in the platform. This brief rewrites a small part of it onto the design
practices of these repositories: the cascade, the outline panel as its first user, and design anchors.

It is deliberately small. What it leaves out is not forgotten: it goes to a workbench for the intent engine, which
comes after this build (see "Not in this brief").

It is meant to be built unattended: where it states a rule, that is the answer, and no read-back is needed. Unlike an
ordinary promotion, **the owner reviews and tunes on this branch before the merge**, so a second round of changes
from the owner is expected and is part of this brief.

## Where it stands

- **Read the card first** (`~/src/drafts/cascade-promotion/CARD.md`), its section "this promotion is made small" above
  all, and the inventory beside it. The inventory says what the existing component families have already; its list
  "Traps found for the build" applies here.
- **The experiment's code is the description of the behaviour, not the code to copy.** Read its module texts and its
  checks: `anchor.py` (the cascade, the pieces of a row), `outline.py` (a draft and its operations),
  `outline_view.py` (the rows), `anchor_view.py` (the clause card), `design_anchors.py` (the wiring),
  `templates/anchor.template.yaml`, and `test_anchor.py`, `test_outline.py`. What it chose by reasoning, step by
  step, is in the pencil notes.
- **Of the decisions, read D66** (the Revelation-renderer: a frozen state from the core and a view that only paints;
  the outline's rows are to be split the same way) **and D88 to D90** (described components, the door, who set a
  value): they are the design strategy this code has to follow. D69 for panels on the desk.
- The worktrees started from graphkit-core `7c59bbe`, qt-graphkit `55b75c0` and qt-graphkit-app `1dbcfcd`.
  `qt-graphkit-linuxcnc` is there only because a dependency path needs it: do not change it.
- `~/src/cascade-build/README.md` says how to run the suites in parts and how to rehearse.
- Nobody else changes these units on `main` while this build runs.
- **Nothing upstream is touched** (NodeGraphQt): this build is entirely inside our own three repositories.

## What was settled (the owner, 2027-01-01)

1. **Promoted now are three things:** the cascade; the outline panel, drawn from it; design anchors. Nothing else.
2. **A clean seam at four joints,** because later work replaces what is behind each: how a clause says which rows it
   takes (matching); where a panel's choices are kept (storage); pausing a widget's activity; who wrote a clause.
3. **How a cascade runs.** Choices set at one tier flow down to every row below as the default. A clause under another
   is for the rows under the rows that one took, and says only what differs: it overrides a part that holds one
   thing, and adds to a part that holds several. What a clause overrides for a row holds for all under that row. Of
   two clauses that take the same row the later one wins. Every choice, and so every piece of a row, can say which
   clause it came from.
4. **The traversal** visits each row of a simple hierarchy once, depth first or breadth first as suits the need, a row
   always after its parent.
5. **Design anchors.** Each panel has a "…" with the option *Design anchors*. When it is on, an "@" stands beside each
   fold mark (folding is not lost), and one in the panel's head. An "@" on a row opens the clause for the rows under
   that row; the one in the head opens the clause for the rows off the root. The clause is edited in a card that
   stands beside the panel and never over it. While it is open the "@" marks go, the rows the clause takes get a
   shifted background, and the panel itself is the preview. Nothing is kept until the clause is accepted; then the
   "@" marks come back, until Esc or the option turns them off.
6. **A widget in design mode has all its activity paused, full stop.** A component attached to updates that cannot be
   paused is told to try again later. The design-in-place strategy is not bent round a component that polls.
7. **"The row keeps its id" means the id it was given when it was made, as it is, in whatever form.** A sequence
   governs the ids that follow the position.
8. **The mini-id stands with its row's tier by default,** directly under the fold mark of the row above (about half
   the indent the experiment drew), with the gutter as the other choice. There is a value called **tab-size**, 4 by
   default, for whenever something is rendered to text.
9. **A selection box** can stand at the far left of a row and at its end; it selects as lists do (click, Shift + click
   for a run, Ctrl + click for one more or less).
10. **Limited scripted review:** one rehearsed guide script over the key points.

## Names (settled by the owner as written here, 2027-01-01; they may still change on the branch)

| Word | Means | Not |
|---|---|---|
| cascade | an ordered set of clauses for one panel, and the working out of it | the harvest's "clause" and "phrase" (shapes) |
| clause | a match, what it sets, what it adds, the clause it stands under | |
| template, slot, part, choice | what may be chosen: a template has slots, a slot has parts, a part has a palette of choices | a card spec (a spec says which controls a component has) |
| instance | one panel's cascade of one template | |
| traversal | the order in which the rows are visited | |
| piece, place | what stands on a row, and where: far left, gutter, before the label, after it, the row's end | "the anchor side of a row", which is dropped so that anchor means one thing |
| mini-id | a row's short name | a mark (numbers) or an emblem (letters in a circle) on a node |
| design anchor | the "@" where a clause can be edited; always two words | the desk's anchors, a lens's review anchors |
| design mode | a panel whose design anchors are on | |

Where a class would be called `Row`, `Look` or `Card`, choose another name: each exists more than once already.

## Rules for the unattended build

1. **Stay inside `~/src/cascade-build`.** Never edit, switch, merge into or commit in the main checkouts, in
   `~/src/drafts` or in any other repository. Reading them is fine.
2. **Never push, never merge, never rebase.** Do not bring `main` into `cascade`.
3. **Do not wait for the owner.** If something is not settled here, choose what is easiest to undo and nearest to how
   the experiment acts, and list it in the report under "Chosen without you". If a step is refused or blocked, do not
   try it another way: note it, go on with what does not depend on it, and say so in the report.
4. **Keep `~/src/cascade-build/PROGRESS.md`** (not in git): checkpoint reached, commits, test results, rehearsals, what
   is next. Read it first when resuming.
5. **Each repository's own checks pass before each commit there:** `uv run --no-sync ruff format`, `ruff check`,
   `lint-imports` and the whole suite (README).
6. **Never open a window that can be seen.** `--open` is the owner's.
7. **Tests are not weakened.** An existing test changes only because what it names moved or was renamed. List every
   such test in the report.
8. **The walkthroughs that exist still pass.** Rehearse the examples under `examples/` that `docs/live-reviews.md`
   names, at the start and at the end; a failure at the start is not yours, and is recorded.
9. **Public repositories:** no names of people or machines, no addresses and no home paths in code, tests or
   documents. The speech server's address is in the build folder only.
10. No new library. `docs/decisions.md` is not edited: the decision texts go into the report and get their numbers at
    the merge.
11. **The styling check holds:** no hard-coded colours or sizes beyond what it allows. Amber is reserved for "look
    here" (the style guide); choose the design role for the "@" and for the shifted background and say which.

## The task

Seven checkpoints, graphkit-core first. At the end of each, the suites pass and there is a commit in each repository
touched and a line in `PROGRESS.md`.

### 0. The start
The three suites pass in the worktrees, and the existing walkthroughs rehearse. If not, record what fails and go on.

### 1. The cascade (graphkit-core)
A package of its own, with no UI toolkit, listed in the import contracts so that it knows the model and nothing else.
- Templates (slots, parts, choices; a part holds one thing or several), instances, clauses, the traversal, the
  working out with reach, flow-down, later-wins and the origin of every choice, and a row's pieces at the five places.
  The experiment's checks in `test_anchor.py` carry over in substance, each behaviour with a test.
- **Seam 1, matching.** What a clause takes is asked of a small interface, given a row's facts. Built in: all;
  those with rows under them; those with none. It must be possible to add the condition form the platform already has
  (`where`, as perspectives use it) without touching the working out. Do not invent another condition language.
- **Seam 2, storage.** Reading and writing an instance goes through a small interface. One implementation: a file
  beside what the panel shows, as the experiment has it. Choices are stored by their ids, never by position in a
  palette.
- **Seam 3, who wrote it.** A clause carries who wrote it, in the platform's own four words (rule, script, agent,
  hand). An origin is then two facts: which clause, and who wrote it.
- The first template: a row's pieces (mini-id with sequence, how it is counted, what happens when a row moves, where
  it stands, delimiter; the standing mark, the fold mark, the definition hint and the count with their places; what
  answers to a click; the selection box). Item 8 of "What was settled" is its default.

### 2. The outline's state (graphkit-core)
- The draft and its operations (`outline.py` in the experiment), with its checks.
- **A frozen rows state,** as the Revelation-renderer has one: from a draft, what is folded and open, the cascade and
  what is selected, it gives every row that is shown, in order, with its depth, its pieces, what changed since the
  state before (so that the view can light it) and what answers to a click. The view asks nothing else. Rows are
  built for the whole draft, so that an id does not change when something is folded.
- **Seam 4, pausing.** Design mode asks the panel's host to pause; the host answers that it is paused, or that it
  cannot be. On "cannot", design mode is not entered and the person is told to try again later. The outline panel's
  own watching of its file is paused this way. This is a door of two methods, not an event system: the event
  hierarchy is design debt (see the end).

### 3. The rows (qt-graphkit)
A view that only paints the rows state: stable keys, the glide, a row's pieces at their places, hit-testing by the
piece under the pointer, selection boxes, the definition that peeks and opens, rows that follow the panel's text
size. No rule in it: a test on the source, as D88 has them, that it makes no decision the state could make. It is
written so that the Revelation-renderer could stand on the same base later; do not change the renderer now.

### 4. Design anchors and the clause card (qt-graphkit)
- The option in a panel's "…" through the hook panels already have for their own options.
- The "@" beside each fold mark and in the head, drawn by the rows view as a piece.
- The clause card as a described component: one clause as a strip (which rows, then one bubble per slot), the palette
  for the bubble that is selected, a choice that reaches the clause from above marked with where it comes from,
  Accept and Cancel. It edits a cascade in hand; the panel draws from that while the card is open.
- It stands beside the panel, never over it. Only one is open at a time.
- Esc: with a card open it cancels the edit; with none open it turns design anchors off. Say in the report how this
  lives with the cards' own Esc.

### 5. The outline panel in the app (qt-graphkit-app)
- The outline as a panel of the app, with its spec, opened on a draft file. It can be asked through the door as
  other panels are.
- Names for its parts so that a guide script can point at a row, a mark, a fold mark, a design anchor, and the parts
  of the clause card, and can press them.
- A quick note on a row names the row (its mini-id and words), not only the panel.
- The experiment's start script in the drafts may stop working; that is expected.

### 6. The one rehearsed script, and formalised
- **A guide script over the key points,** with its own small draft under `examples/`: rows drawn from a cascade;
  design anchors switched on; a clause opened from an "@"; a choice previewed in the panel; Accept; Cancel; a clause
  for the tier below that overrides one thing and adds one; an id kept when a row moves; a selection with Shift.
  Rehearsed at 2560x1440 with the voice, every step passing.
- **Glossary:** the names above, each with what it is not called.
- **A page** for someone who uses or hosts a cascade: templates, instances, the four seams, design anchors.
- **For the report, not for the repositories:** a decision text per unit in the form of `docs/decisions.md`; the three
  design-debt notes below, each with what it waits for.

## Changed on purpose, against the experiment
1. The mini-id stands with its row's tier by default (item 8).
2. The "@" and the shifted background take a design role, not the experiment's fixed amber.
3. The rows view no longer reads files or works anything out.

## Done when
1. The three suites, ruff and the import contracts pass in all three worktrees; the styling check passes.
2. Every behaviour under "What was settled" has a test in graphkit-core, and none of it is decided in a widget.
3. Each seam has a test that puts a second implementation behind it: a match by a property; a store that is not a
   file; a host that cannot pause; a clause written by a script.
4. The outline panel, opened on the example draft with the template's default, and with a preset that reproduces the
   experiment's look, is shown in pictures in the report beside the experiment's own
   (`~/src/drafts/sketch/pictures/outline-*.png`).
5. The guide script rehearses without a failure, and the walkthroughs that existed still do.
6. No function of the app is replaced at run time, and nothing reads a private attribute of another object (a test on
   the source, as D88 has them).
7. A report, `docs/briefs/2027-01-01-cascade-outline-and-design-anchors/report.md`, for the owner, in plain words and
   in this order: what was done, by checkpoint; what was not, and why; "Chosen without you"; changed on purpose, with
   pictures; tests that were changed; test and rehearsal results; the decision texts; the design-debt notes; and
   which files would conflict with `main` today (`git merge-tree --write-tree main cascade` in each worktree).

Then stop. The owner goes through the guide script from the worktree and tunes on the branch. Merging comes after
that, on their word, in the order graphkit-core, qt-graphkit, qt-graphkit-app. Leave this brief's status `open`.

## Design debt that travels with this (none of it can be built now)
1. **Instances in the metadata repository.** The choices of each instance of a panel will be kept in, and read from,
   the platform's metadata repository. Waits for: that repository. Seam 2 is where it will go.
2. **A pattern has a name.** When an edit is started on a tier the name of the current pattern is shown; a set of
   choices that is new must be given a name before it is saved, and one identical to a stored set gets that set's id.
   Waits for: the repository's search for a repeated set of choices.
3. **A hierarchy of system event messages that can be paused at its major arteries** (active and can be paused;
   active and cannot be paused; paused with a trigger that unpauses it). Waits for: the intent engine's work. Seam 4
   is where it will go.

## Not in this brief
- **The graph side:** placement and appearance of nodes by clauses, design anchors on the graph view.
- **Matches and actions,** and the window that shows what connects two views.
- **The component families:** the graph view, the Revelation-renderer, the Explorer and its kin, cards and their
  widgets. No slice of the cascade goes into any of them here.
- **The fold-out panel** as a layout option, and the work-space that shows a whole cascade.
- **The rest of the outline panel's first phase:** several moves at once; added, removed and renamed drawn as their
  own kinds; a scale and a path drawn differently from a tree; stepping through changes; two outlines side by side;
  typing in the panel; agree and save with ids minted.
- **A condition language of our own,** an event system, and any change to the components engine.
