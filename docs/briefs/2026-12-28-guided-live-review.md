---
id: brief-2026-12-28-guided-live-review
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@e435019
read_first:
  - CLAUDE.md
  - ../qt-graphkit/docs/decisions.md
  - ../qt-graphkit/docs/style-guide.md
  - ../graphkit-core/src/graphkit_core/sequence/script.py
  - ../graphkit-core/src/graphkit_core/sequence/run.py
  - src/qt_graphkit_app/script_check.py
  - src/qt_graphkit_app/guide_targets.py
  - src/qt_graphkit_app/scripts.py
  - docs/briefs/2026-12-28-clear-links-on-the-view-card.md
---
# Brief: the first guided live review, on clear links

**Acting repository:** qt-graphkit-app, with small additions first in graphkit-core (steps 1 and 2) and qt-graphkit (step 3). In
qt-graphkit's `docs/decisions.md` read D49, D53 and D59 (guide scripts), D90 (targets), D63 (cards) and D92 (clear links).

## Why
A live review is a person looking at something new in the running app and saying what they think of it. The one for the Clear links
tick used a panel of written instructions made for the occasion, and it went wrong:
- The person opened `…` on the View card to find the tick. That is the card's editor: unticking "shown" there hid the row and left
  the setting as it was.
- They pressed Step back with the editor open, and again after closing it. Nothing visible happened, and nothing said why.
- On a fresh start on a real display the bottom bar was a thin strip. The tests had not shown it.

Guide scripts already do much of what was missing. This brief closes the gaps and does that same review again as a script.

## Decided by the owner, 2026-12-28
1. Every live review is a guide script, never a panel made for the occasion.
2. It is rehearsed first: every step, in an invisible desktop the size of the person's screen, from a clean start.
3. Every step says what should be seen to change, and the rehearsal fails if nothing visibly does.
4. The script notices detours and says the way back ("you hid this row; the switch is here").
5. The person answers in the window, step by step; the answers are read from there.
6. The app speaks up: Step back says what it undid, and a card's editor cannot be mistaken for its settings.
7. Clear links is the first review done this way.

## Settled by the owner, 2026-12-28
1. **The answers go in the presenter's window,** in its answer box, which exists and has been used.
2. **This brief comes before the three script control briefs** (2026-12-26: graphkit-core, qt-graphkit, this app), with today's
   callout. They change the callout's buttons, so the script and the stand-in are checked again after them.
3. **The card's editor** has the title "Arrange the View card" (each card by its own name) in place of "Edit: View"; "show this row"
   in place of "shown"; and one line at the top: "This changes the card, not the settings on it."
4. **Three detours come first:** a hidden row, a greyed control, and a card that is closed or has its editor open in its place. More
   only when a review shows the need.

## What was found while writing this (graphkit-core 7c3fbc0, qt-graphkit 6c8b077, this app c283728)
Read in the code; only the invisible desktop was run.

**There already:** a step can point at a real control and wait for it to be pressed; `[step.expect]` checks panels, targets on or off
the screen, a review's place and a verdict; answers are kept as lines of JSON (`graphkit_core.sequence.answers`); `script_check` has
a hidden test with a stand-in for the person, in a play-pen with its own settings and state.

**Missing:**
- **The hidden test draws nothing real.** `isolate()` sets `QT_QPA_PLATFORM=offscreen`, and the window is 1600×1000. The squashed
  bar showed only with a real platform. `kwin_wayland --virtual --width W --height H --socket NAME --exit-with-session SCRIPT` gave
  one without a visible window, and showed the fault.
- **No expectation says "something changed".** `Expect` has no field for it, nor for whether a toggle is on.
- **The rows of a card are not targets.** `bar_items` offers what stands in the bottom bar (`bar:<key>`); nothing offers
  `view-card/clear-links`. A row is on the screen only while its card is open, so a step must be able to open the card.
- **Detours are noticed only within a review of a change or a finding** (`_review_moved`, `_say_astray`).
- **Step back is silent when it works.** `Perspectives.back` speaks only when the trail is empty. It restores the perspective, the
  camera and the selection, and not view settings, so undoing a step that changed none of the three shows nothing.
- **The editor is modal,** so nothing behind it answers until it is closed, and a guide's callout cannot be used either.

## The task
1. **graphkit-core: a visible change as an expectation.** A step names what should be seen to change (for example
   `changes = ["graph"]`) and in words what the person should see. The core holds the rule and the words; the display supplies the
   comparison. Add whether a toggle is on or off, if the first script needs it.
2. **graphkit-core: detours as data.** A step or the script lists what may go wrong as a condition, a sentence and a target to
   point at. The run says it once, points, and waits at the same step. The first three:
   - the row the step needs is hidden: say so, and offer to show it again (the person presses);
   - the control is greyed: say what greys it and how to come back;
   - the card is closed, or its editor is open in its place: say which, and point at the way in.
3. **qt-graphkit: the editor's words,** as settled in point 3 above, and a way for the host to know that it is open. See whether it has
   to be modal; if it stays so, the detour is said when it closes.
4. **This app: the rows of cards as targets,** made from the cards' specs and not listed by hand, each with whether others may
   press it (D90). Bringing up a target in a resting card opens the card.
5. **This app: Step back says what it did,** in the message line: what was undone, in plain words and not the operation's name; and
   where nothing visible came of it, that too ("Undid 'Fit graph'. The view looks the same."). The words are made in Python without
   Qt, from the trail's step. Which settings it undoes does not change.
6. **This app: the rehearsal.** `script_check FILE --screen WxH` runs the hidden test in an invisible desktop of that size:
   - the window is maximised, as it is when presented; the start is clean;
   - a picture before and after each step is compared where the step says something changes. The guide's own pointer, outline and
     callout are left out, or every step would pass;
   - each step's picture is kept in a folder the caller names, so they can be looked at before the person is asked;
   - each detour is run on purpose, and must be answered with its sentence;
   - no compositor on the computer: say so and end with an error, never fall back to the plain test in silence.
   The plain hidden test stays as it is, for the test suite.
7. **The review itself: `examples/scripts/clear-links.toml`,** on a graph with enough long links to see the difference (the import
   graph used in the first review: `~/src/drafts/clear-links/modules.py`, saved as an example graph). About six steps:
   - lines as they are today: which ones run behind a node?
   - open the View card and tick **Clear links**: the lines move into the gaps. Easier to follow?
   - untick it, and tick it again;
   - a view that places the nodes itself (Node in the middle): the tick is greyed and says why;
   - Step back: the layered view returns, and the message says what was undone;
   - are the words and the place of the tick right? Anything else?
   Node in the middle was a button on the old panel. Find how the script gets there with what a guide may press; if there is no way,
   ask the owner before adding a control.
8. **Say how a live review is made** in the user documentation, on one page: write the script, rehearse, look at the pictures,
   present, read the answers.

## Done when
- The rehearsal passes at the size of the person's screen, and was seen to fail for each of these: a step that changes nothing, a
  hidden row whose detour was taken out, and the squashed bottom bar (qt-graphkit without 6c8b077).
- The pictures of every step were looked at before the owner was asked.
- The owner has done the review from the script, with no instructions outside the window, and their answers were read from the file.
- What they said about the tick is dealt with, and the View card brief is closed.
- The tests of all three repositories pass, with new ones for each part.

## Order
graphkit-core (1, 2), qt-graphkit (3), then this app (4 to 8), with a commit after each part that works. Steps 4, 5 and 7 are useful
early: a first script with today's expectations shows whether the detours are the right ones.

## Not in this brief
- Step back undoing view settings.
- An easy way to the Node in the middle view for everyday use; the owner liked it, and it is a piece of work of its own.
- The script control in the bottom bar (its three briefs), the pointer's palette, and a voice for this review (added after all, see below).
- Moving older drafts' panels to scripts.

## Added by the owner, 2026-12-28: the voice
The review is presented with a recorded voice. The script has lines for the ear, the rehearsal checks that the voice said every one of
them (qt-graphkit D94), and one more step asks what the person thinks of the voice.

## How it ended, 2026-12-29
The owner did the review from the script, with the voice. Their answers: the lines are "much clearer", and "this voice works well". The
questions about following a line before, the greyed tick, and the name and the place were left blank; the owner agreed to read that as no
remarks, so the tick stays as it is. The same answer had been written three times, and an answer typed without Enter would have been
lost: both are fixed. The owner wants the voice 25% faster.
