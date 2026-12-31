---
id: brief-2026-12-31-letter-emblems-in-quick-notes
kind: brief
track: T2
status: done
closed_by: qt-graphkit@ce6858b
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ../graphkit-core/src/graphkit_core/notes/quick.py
  - ../qt-graphkit/src/qt_graphkit/widgets/quicknote.py
  - src/qt_graphkit_app/quick_notes.py
---
# Brief: a letter in a circle on each thing a quick note is about

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by one session opened in
`qt-graphkit-app`. The rule goes in graphkit-core (no Qt), the drawing in qt-graphkit, the glue here.

**Upstream:** none is touched. NodeGraphQt is not involved: a node's place is asked of the guide's display.

## Why

In the second live review of offered answers (2026-12-31) the owner asked for a kind of answer that is made of things on
the screen and words about them: each thing selected gets a letter, and the note refers to the things by their letters.
The entry is in the ideas journal: cadcam-kg `program/journal/ideas.md`, "Things on the screen get a letter in a circle,
and a note refers to them by it".

## Decided by the owner, 2026-12-31

1. **A baby step: the emblem, and quick notes only.** A guide script's question that asks the person to select things
   of one kind is the step after, and is not in this brief.
2. **The emblem is a letter inside a circle with a modest pastel ground.** No brackets, so it is not taken for one of
   the bracket notations.
3. **What the note keeps:** which letter stood for which thing. A letter stays as given while the note is open, and is
   not handed out again when its thing is detached.

## Where it stands

- A quick note takes several things with it already: the nodes selected in the graph, the part of the window chosen with
  **Select item**, and the fields picked on a card while **Pick** is on. They are outlined and listed by name on the
  note's card. None has a letter.
- Marks (qt-graphkit D39) are numbers that the person or an agent puts on things. They stay as they are.

## What to build

1. **graphkit-core:** the rule (`emblems`): letters in the order things are attached, stable while the note is open,
   the letter in a circle for running text; a note's field `letters` (letter to thing), in the queue and in the
   Markdown the design loop reads; the circle's colours among the design values.
2. **qt-graphkit:** the emblem drawn over a window, at the corner of its thing, following it; the note's card lists
   what is attached with the letters and keeps them with the note.
3. **Here:** the card is told where each thing is (a node by the guide's display, a picked field or a chosen item by its
   widget).
4. **Documents:** the README's part on quick notes; a short decision text in qt-graphkit.

## Done when

- The three suites pass, with ruff and the import contracts, in each repository before each commit there.
- With a note open, each selected node and each picked field has its letter in a circle; taking one away leaves the
  others' letters; the saved note has `letters`.
- The owner has tried it in the app.

## Report, 2026-12-31 (built; the owner has not tried it yet)

- **graphkit-core** (d79b222): `emblems` (the letters, stable and not handed out again; the letter in a circle as a
  character for running text), `Note.letters` in the queue and in the Markdown, `design.EMBLEM`.
- **qt-graphkit** (b343281): `widgets/emblems.py` (the circle on the corner of its thing, following it; a click goes
  through it); the note's card lists what is attached with the letters, looks again five times a second at what is
  selected and where it is, keeps the letters with the note and takes the circles away when it is put away. Decision
  D121.
- **Here:** the card is told where each thing is: a node by the guide's display, the item chosen with **Select item**
  and a field picked on a card by its widget.

**To know**
- The item chosen with **Select item** has its circle on the widget that was clicked, which may be a small part of
  what its name says.
- A circle is drawn above everything in the window, so it also shows where a card lies over its thing.
- The README has no part on quick notes; what they do is said at the top of `quick_notes.py`, which now says this too.

## Closing note, 2026-12-31

The owner tried it in the app: "the emblems work", and the look of the label was liked. Two things were asked for and
built the same day: the list of what is attached takes more lines with a second and a third thing, and the card now
grows with it (qt-graphkit ce6858b); and the letter in the circle is 3/4 bigger than the window's text
(graphkit-core 1a8c607, `design.EMBLEM_TEXT`). The three suites pass: graphkit-core 1904, qt-graphkit 681, this app 420.

The step after, a script's question that asks the person to select some nodes of a lit list, is its own brief.

## Not in this brief

- The script question that asks for a selection, and lighting up everything of one kind.
- Turning a letter typed in the note into a link, or checking that a letter the words use exists.
- The numbered marks.

## Rules

- Commit after each working change; do not push.
- Public repositories: no names of people or machines, no addresses and no home paths in code, tests or documents.
