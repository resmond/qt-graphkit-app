---
id: brief-2026-12-28-clear-links-on-the-view-card
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@e435019
read_first:
  - CLAUDE.md
  - ../qt-graphkit/docs/decisions.md
  - ../qt-graphkit/docs/style-guide.md
  - ../qt-graphkit/src/qt_graphkit/api/session.py
  - src/qt_graphkit_app/main.py
  - src/qt_graphkit_app/mwidgets/view-card.yaml
  - tests/test_bars.py
  - tests/test_presentation.py
---
# Brief: a switch for clear links on the View card

**Acting repository:** qt-graphkit-app, after one small addition to qt-graphkit (step 1). In qt-graphkit's `docs/decisions.md` read
D92 (clear links), D76 (the View card's bands) and D32 (tunings).

## Why
With clear links on, lines in the layered layout run through the gaps between nodes instead of behind them (D92). Today one turns them on
in the backstage window's settings or by a line in the console. A tick on the View card, beside the other choices of how the graph is
shown, puts them one click away.

## Decided by the owner, 2026-12-28
- Clear links are on request, off by default.
- A view setting came first; the switch was put off until clear links had been seen in the app. They have been, and this brief was
  asked for.

- **Not remembered between starts,** and the words are **Clear links**, "Lines run between the nodes, not behind them" (both questions
  below, as suggested).

## Settle with the owner before writing
1. **Is it remembered between starts?** Suggested: no. It starts off each time, as "off by default" says; "Follow changes" beside it is
   not remembered either. The other answer: the app starts as it was left.
2. **Its words.** Suggested: **Clear links**, right under "Follow changes" in the Graph band, with the tip "Lines run between the
   nodes, not behind them".

## What was found while writing this (qt-graphkit 7a557d7, this app f67aee7)
- **The pattern is there.** "Follow changes" is a checkable action made in `main.py`, offered as `view-card/follow`, with a line of
  `kind: toggle` in `view-card.yaml`; it calls `gk.follow_changes(on)`.
- **`gk.tune("view.layout.clear_links", ...)` is not the right call for a switch.** It adds a step to the trail and counts as a tuning
  "not saved". `gk.back` takes the step away but puts back only the perspective, the camera and the selection, not a view setting. So
  after a tick made that way, **Step back** on the same card would seem to do nothing. The backstage window's own tick has this fault
  today, as every view setting has, and "Follow changes" too (`gk.follow_changes` records a step). Neither is this brief's to mend.
- **The setting can change elsewhere:** the backstage window, the console, a model in tandem. Each goes through `gk.tune`, which
  `gk.trail.subscribe` reports.
- **It acts in the layered layout only.** In a perspective that arranges the nodes, or with a host's own places, it changes nothing
  that is seen.

## The task
1. **qt-graphkit, a change and commit of its own:** `gk.clear_links(on=None)`, called like `gk.follow_changes`: it sets the view
   setting and returns whether it is on. Unlike that one it records no step of the trail, and no tuning. An open backstage window shows the new value
   (`on_backstage` listeners are told). A test for each.
2. **The switch here:** a checkable action offered as `view-card/clear-links`, its line in `view-card.yaml`. No shortcut.
3. **It always tells the truth.** Changed elsewhere, the tick follows, and following does not lay the graph out a second time.
4. **Where it does nothing it is greyed,** and its tip says why: "This view places the nodes itself". The setting keeps its value, and
   the tick works again when the layered layout is back.
5. **The record:** a line under D92 in qt-graphkit's `docs/decisions.md`, which now says that there is no such switch.

## Done when
1. A click on the tick turns clear links on in the graph that is shown, and a second click brings back the old places and lines, by test.
2. Tests show that a change by `gk.tune` moves the tick, that ticking adds nothing to the trail or to the tunings not saved, and that
   **Step back** after a tick undoes the step before it.
3. A test shows it greyed under a perspective that arranges the nodes and working again without one.
4. `tests/test_bars.py` lists the card's rows and has the new one; the card still fits where it opens.
5. The checks in `CLAUDE.md` pass here and in qt-graphkit.
6. The owner has seen it in the app: the View card, and a graph before and after the click.
7. The brief is marked done with `closed_by`.

## Not in this brief
- Making lines that share a gap easier to tell apart.
- Clear links in arranged views, and a setting for the look of corners.
- Making Step back undo view settings.
