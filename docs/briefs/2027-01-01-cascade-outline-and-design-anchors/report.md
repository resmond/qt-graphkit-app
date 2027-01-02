# Report: the cascade, the outline panel and design anchors

The build of `../2027-01-01-cascade-outline-and-design-anchors.md`, done unattended on 2027-01-01 on the branch `cascade` in
graphkit-core, qt-graphkit and qt-graphkit-app. Nothing was pushed or merged. To see it, run the guide script from the
qt-graphkit-app worktree in `~/src/cascade-build`:

```sh
uv run --no-sync python -m qt_graphkit_app.script_check examples/outline/scripts/design-anchors.toml \
    --graph examples/outline/graph.toml --open --one-window
```

## What was done

| Checkpoint | Where | What |
|---|---|---|
| 0. The start | - | Suites and three walkthroughs ran before any change (results below). |
| 1. The cascade | `graphkit_core.cascade` | Templates, clauses, the traversal, the working out with origins, a row's pieces, matching, storage, and the first template `row`. |
| 2. The outline's state | `graphkit_core.outline`, `cascade.design`, `.card`, `.pausing` | The draft and its operations (also as a command), the frozen rows state, design mode, and what the clause card shows. |
| 3. The rows | `qt_graphkit.widgets.gliding_rows`, `.outline_rows` | A base of rows that glide, and the outline's rows on it. |
| 4. Design anchors | `qt_graphkit.widgets.outline_panel`, `.clause_card` | The option, the @ marks, and the card beside the panel. |
| 5. In the app | `qt_graphkit_app.outline_host`, `mwidgets/panels/outline.yaml` | A panel of the desk; its parts as a guide's targets; a quick note that names the row. |
| 6. Script and pages | `examples/outline/`, qt-graphkit `docs/cascades.md` and `docs/glossary.md` | One guide script of 17 steps, the page, the terms, this report. |

**How Esc lives with the cards' own Esc.** Esc goes to what has the keyboard. The clause card takes the keyboard when it opens, so Esc
cancels the edit. It then gives the keyboard back to the rows, where Esc turns design anchors off. In any other card or panel Esc does
what it did before. The experiment caught Esc for the whole window; this does not. So after a click elsewhere, for example in the
graph, Esc no longer reaches the clause card until you click in it. While a guide script leads, Esc is the script's Pause.

**Colours.** The @ has the role `accent-text`. The rows that a clause takes have `accent-soft` as their ground, and those that only
have something from it have the same, fainter. Both are blue, which means "chosen". Amber stays for a row that has just changed.

## What was not done, and why

- **The Revelation-renderer does not stand on the new base.** The brief asks only that it could. The base knows keys, heights and
  places and nothing of what a row says, but nobody has tried it with the renderer yet.
- Everything under "Not in this brief" was left alone.
- The mini-id stands directly under the fold mark, **but that is not half the experiment's indent**, as the brief expected. At the
  app's text size one tier is 38 px, and the experiment's was 36 px. The width comes from the widest id ("W)") and a gap. A
  narrower step would put the id to the left of the fold mark.

## Chosen without you

What you would notice first:

1. **No button for the outline at the graph's edge.** It opens from Source > Open a draft outline, and is in Layout > Show panels. A
   test lists the buttons one by one, and a button is easy to add.
2. **It docks on the right.** That side begins at 26% of the window's width, so the script makes it larger.
3. **Esc is not caught for the whole window** (above).
4. **Where no side has room for the clause card, no clause opens** and the panel says why. If the panel or the window changes while a clause
   is open, the card goes out of sight and comes back when there is room.
5. **In design mode a click on a standing mark does nothing.** It would write to the draft while all activity is paused.
6. **A folded row shows its rows while the clause for them is open,** then folds again.
7. **Only you can press Accept and a standing mark.** A script or an agent may press everything else in the panel.
8. **A plain click on a selection box ticks or unticks it.** A plain click on a row selects that row alone, where the cascade says that
   rows select.
9. **Of two rows that changed places, the one with less under it is lit.**
10. **A changed row is lit in amber.** The experiment used the blue of a selection.

Underneath:

11. The file beside the draft is `<name>.cascades.yaml` (the experiment: `.templates.yaml`), and the template is `row` (was `anchor`).
    Choices that the experiment wrote are not read.
12. A panel with nothing written is drawn from the template's first preset, and nothing is written before Accept.
13. The draft's log names who in the platform's four words (rule, script, agent, hand).
14. An accepted edit makes its clause "by the hand", also where a script wrote it first.
15. **Opening an @ can add an empty clause above.** This happens where no clause took the row that was pressed. It can change which
    clauses reach the rows further down. The experiment does the same. Cancel takes it back.
16. In a play-pen, a draft beside the graph file is opened as a copy, and `draft:<row> before <row>` stands for an assistant that
    moves a row. The app itself has no way to that.
17. Two small additions to the guide: it can point at a part that a widget paints itself, and the speaking box counts painted rows
    as words that it should not cover while there is room elsewhere.

**Worth a look:** "numbers" has no effect on a row that keeps its id, and the default keeps ids. That follows from what was settled
(item 7), but somebody who tries it first will think nothing happens. They have to choose "the id follows the position" as well.

## Changed on purpose, with pictures

The example draft with the template's default. The mini-id stands with its row's tier:

![The default](pictures/default.png)

The same draft with the preset `ids-in-gutter`, which reproduces the experiment's look. Compare it with the experiment's own,
`~/src/drafts/sketch/pictures/outline-1-start.png` (not copied here, since this repository is public):

![The ids in the gutter](pictures/ids-in-gutter.png)

Design anchors on, and a clause open with one choice made in it:

![Design anchors](pictures/design-anchors.png)

![The clause card](pictures/clause-card.png)

1. The mini-id stands with its row's tier by default.
2. The @ and the shifted background take a design role (above), not a fixed amber.
3. The rows view reads no file and works nothing out.

## Tests that were changed

| Test | Change | Why |
|---|---|---|
| graphkit-core `test_design.py`, `test_what_else_moves_has_its_length_by_name` | two entries more | It lists every length by name, and the rows' glide and the light on a changed row are two new ones. |
| qt-graphkit-app `test_panels.py`, `test_the_layout_card_shows_and_changes_what_the_desk_has` | 11 panels, not 10; "Outline" is among them | It counts the panels, and there is one more. |

## Test and rehearsal results

**At the end,** in the three worktrees: `ruff format`, `ruff check` and the import contracts pass, and so does the styling check.

| Repository | Tests | Import contracts |
|---|---|---|
| graphkit-core | 1993 passed, 10 skipped | 29 kept |
| qt-graphkit | 721 passed | 5 kept |
| qt-graphkit-app | 440 passed | 4 kept |

**Rehearsals** at 2560x1440 with the voice, each ended without an error:

| Walkthrough | Before any change | At the end |
|---|---|---|
| `outline/design-anchors` (new, in one window) | - | 17 passed |
| `clear-links` | 8 passed, 2 not checked | 8 passed, 2 not checked |
| `components` | 19 passed | 19 passed |
| `speaking-box/offered-answers` (in one window) | 5 not checked | 5 not checked |

"Not checked" is a step whose script says nothing about what should be true after it.

- **One test failed before any change:** qt-graphkit `test_selecting.py::test_a_click_on_a_lit_node_selects_it_with_the_next_letter`, in the suite
  run in parts. Alone it passed three times out of three, and it has not failed since. It seems to depend on how busy the machine is.
- **The command that runs the suites in parts leaves out graphkit-core's `tests/explorer`** (127 tests). So the checks before the
  commits there did not include them. The whole suite was run in one go at the end, and that is the number above.
- **One commit in graphkit-core** (`4423b9b`) has two lines that are too long for ruff. The next commit repairs them.

## Decision texts

To get their numbers at the merge.

## Dxx. What a panel's rows are built from is a cascade of clauses — 2027-01-01

**Context.** What stands on a row, where, and what a click on it does was fixed in each view. An experiment in the drafts built rows
from rules that a person can change.

**Decision.** A template says what may be chosen (slots, parts, choices). A panel's instance is a cascade: an ordered set of clauses,
each with a match, what it sets, what it adds, the clause it stands under, and who wrote it. A traversal visits each row once, after
its parent. A clause holds for all below; one under another overrides a part that holds one thing and adds to a part that holds
several; of two that take the same row the later wins. Every choice says which clause it came from and who wrote that. Matching and
storage are behind small interfaces. Choices are stored by their ids. It is `graphkit_core.cascade` and knows no panel.

**Checked.** By `test_cascade.py`, with a second matching (by a property) and a second store (no file).

**Left open.** Instances in the metadata repository. Names for patterns. The platform's `where` as a match: the place for it is there,
and nothing uses it yet.

## Dxx. The outline is a frozen state that a view paints — 2027-01-01

**Context.** The experiment's view read the draft's files and worked out the cascade while it drew. D66 already separates the two for
the Revelation-renderer.

**Decision.** `graphkit_core.outline` makes one frozen state from the draft, what is folded, open and selected, and the cascade: every row
that is shown, its pieces, what answers to a click, and which rows changed. The view paints it and tells which piece was pressed. It
stands on a base of gliding rows that knows only keys, heights and places. Rows are built for the whole draft, so folding changes no
id.

**Checked.** By `test_outline_panel.py` and `test_outline_rows.py`, with a check on the source that the view makes no decision.

**Left open.** The Revelation-renderer on the same base. The rest of the outline panel's first phase.

## Dxx. A panel is edited in place through its design anchors — 2027-01-01

**Context.** A template editor in a window of its own shows a rule far from what it changes.

**Decision.** A panel's ⋯ has *Design anchors*. While they are on, an @ stands beside each fold mark and in the head, and opens the
clause for the rows there. The clause is edited in a card beside the panel, never over it, and the panel is the preview. One clause is
open at a time. Nothing is kept until it is accepted. All the panel's activity is paused from when the anchors are turned on until they
are off. A host that cannot pause says so, and the person is told to try again later. Esc goes to what has the keyboard.

**Checked.** By `test_cascade_design.py` and qt-graphkit's `test_outline_panel.py`, with a host that cannot pause and a clause written by a
script.

**Left open.** A hierarchy of messages that can be paused. Design anchors on other panels, above all on the graph view.

## Dxx. The outline is a panel of the app, and its parts can be pointed at — 2027-01-01

**Context.** A guide could point at widgets, nodes and lines of code, and not at a row that a view paints itself.

**Decision.** The outline is a panel of the desk with a spec, opened on a draft file and asked through the door. Rows, their pieces and the
clause card's parts are targets by name. What only changes the view may be pressed by a script or an agent; a standing mark and Accept
are the person's alone. A quick note on a row names the row.

**Checked.** By `test_outline_window.py`, and by the rehearsal of `examples/outline/scripts/design-anchors.toml`.

**Left open.** A button for it at the graph's edge. Typing in the panel.

## Design debt

| What | Where it will go | Waits for |
|---|---|---|
| **Instances in the metadata repository.** Each instance's choices are kept in it and read from it, not in a file beside the draft. | Seam 2: another `Store` | that repository |
| **A pattern has a name.** The pattern's name is shown when an edit starts. A new set of choices gets a name before it is saved, and one identical to a stored set gets that set's id. | `DesignMode.accept`, and the store | the repository's search for a repeated set of choices |
| **A hierarchy of system event messages that can be paused at its major arteries:** active and can be paused; active and cannot be paused; paused, with a trigger that unpauses it. | Seam 4: behind `Pausing` | the intent engine's work |

## What would conflict with main

None today. `git merge-tree --write-tree main cascade` is clean in all three worktrees, and `main` has no commit that `cascade` lacks.
Files that existed before and were changed:

- **graphkit-core:** `pyproject.toml`, `mwidget/design.py`, `mwidget/kinds.py`, `mwidget/placing.py`, `tests/test_design.py`.
- **qt-graphkit:** `README.md`, `docs/glossary.md`, `widgets/__init__.py`, `widgets/guide.py`.
- **qt-graphkit-app:** `README.md`, `docs/live-reviews.md`, `main.py`, `note_context.py`, `quick_notes.py`, `rehearsal/play_pen.py`,
  `rehearsal/stage.py`, `tests/test_panels.py`.
