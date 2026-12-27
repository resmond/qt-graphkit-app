---
id: brief-2026-12-26-script-control-in-the-bar
kind: brief
track: T2
status: open
read_first:
  - CLAUDE.md
  - ~/src/drafts/sketch/promotion-script-control.md
  - ../graphkit-core/docs/briefs/2026-12-26-script-control-rules.md
  - ../qt-graphkit/docs/briefs/2026-12-26-script-control-drawing.md
  - src/qt_graphkit_app/scripts.py
  - src/qt_graphkit_app/appearance.py
  - src/qt_graphkit_app/script_check.py
---
# Brief: the script control in the bottom bar

**Acting repository:** qt-graphkit-app. **Last of three,** after graphkit-core's and qt-graphkit's briefs of the same date.

## The task
1. **Seat the control in the bottom bar,** in the middle of the window, as a real part of the bar's layout: while a script
   leads it has the place of the messages, and `BarFit` knows its size. Messages that come meanwhile are not lost; a
   problem must still be seen. Say how, and ask the owner if there is a real choice.
2. **Remember** the narrative's settings in the app's state, and the pace where it is kept already.
3. **Keep the skips** where the app keeps such things, apart from the quick notes, with what `note_context` says was open.
   A session that reviews them must be able to find them: say in the user documentation where they are.
4. **The presenter's window** and the Explorer's Journey show the same place in the same words, and still work beside it.
5. **`script_check.py`** presses the callout's button by the name "Next": follow what the core's brief decided.
6. **Check every example script** by hand and with `script_check`; and a script on the graph, on code pages and in a review,
   where the callout beside the pointer matters most.
7. The user documentation, and the glossary's words if new ones came.

## Done when
- The app's tests pass, with new ones for the seat (wide and narrow), for a message that comes while a script leads, and
  for the app started with `--guide`.
- The owner has run one walk with the voice and one without, and says it is right.
- Then: report to the owner that `~/src/drafts/sketch` may freeze its control and point here.

## Not in this brief
Guided choices, the pointer's palette, the drafts' Placing panel.
