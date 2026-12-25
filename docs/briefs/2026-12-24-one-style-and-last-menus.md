---
id: brief-2026-12-24-one-style-and-last-menus
kind: brief
track: T2
status: in-progress
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ../qt-graphkit/docs/style-guide.md
---
# Brief: one style through the whole app, and the last menus folded in

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order within each piece, by one session.
**Where:** a branch `one-style` in worktrees beside the checkouts. `main` stays as it is, so the owner always has an app that works.
One commit per piece and repository. The owner merges and pushes.

**What it is for:** the controls get out of the way before the First perspective trial, which follows this build.

## Pieces, in order

The order matters: if the time runs out, what is finished is useful by itself.

1. **Colours.** `design.COLOURS` as in the style guide, with the new role `control-edge` and the values of a raised button. One Qt palette
   made from the table for the whole app, in dark and light. Cards, popups and bars stop using the desktop's palette and the fixed dark
   scheme. The graph's own drawing keeps its dark scheme and its colours. Dark is the default for new settings. The usual tone becomes *one*;
   a kept layout that says *attention* moves to it.
2. **Buttons, labels, settings.** The raised button with its six states, drop-down lists, tick boxes. Labels with a fact; what belongs to them
   stepped in; values in one column. Shared by cards and panels, not written twice.
3. **Panels, bars, icons.** Plain title bars with the coloured mark, faint lines, one outline icon family instead of the desktop's icons.
   Check Lucide's licence text and add it with the files.
4. **Popups in panels readable.** The two open briefs: graphkit-core `2026-12-22-popups-in-panels-read.md`, then qt-graphkit
   `2026-12-22-popups-in-panels-check.md`. The three strict expected failures in the app's `tests/test_popups_readable.py` go.
5. **Approvals and messages.** The open brief `2026-12-24-approvals-and-messages.md`, in the new style. The First perspective trial needs it:
   a model's save waits for this approval.
6. **The Explorer takes Perspectives and Work items.** Two folding sections fixed at its bottom, under the repositories. Folded, each is
   one line ("**Perspectives** Plain look", "**Work items** 4"). They use the core's projections, as the VS Code extension does.
   - *Perspectives:* a click shows one in the graph; "Save this view..." on the section's title row. The section leaves the View card; step
     back, viewpoint and turns move to the card's **Graph** section.
   - *Work items:* unfold into charter, iterations and materials; a click opens the Work items panel, which stays. New work item is the **+** on
     the title row; Job builder is on each work item.
   - Both follow the open source, not the active repository, and the title says whose they are.
   - The Explorer is open at the start, and wide enough for its title.
7. **Menus.** The Chat menu goes into the Chat panel's ⋯ (model, "Explore only"). Settings, Agent writes and Editor link go to Windows. Open
   selected node in editor goes to the View card's **Selected nodes**. What is left: Source, Windows, Query, Journey. Every key works as before.
8. **The remaining panels, one by one:** Chat, Work items, Job builder, Lenses, Review, Console, Agent writes, dialogs. Keys in tool tips; empty
   panels say what to do.

## Done when

- The four checks pass in all three repositories, and the styling ratchet is lower than before.
- A test goes over the colour table: text at least 4.5 to 1, control edges at least 3 to 1, in dark and light.
- A test shows the app looks the same on a light and on a dark desktop.
- There are pictures of every panel and card, before and after, in dark and light, and someone has looked at them.
- A short report says what was done, what was left, and what the owner should try first.

## Stop and ask the owner when

- a rule of the style guide does not work out in practice;
- a key or a command would be lost;
- something would have to be deleted that is not named here.

## Not in this brief

Node colours and shapes; Source and Query as menus; the Journey interface; how the chat and the work items follow the active repository; Space to look
inside, find by typing and gray facts on rows from the IntelliJ notes; turning the View card's buttons into quiet rows.
