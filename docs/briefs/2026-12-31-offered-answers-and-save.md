---
id: brief-2026-12-31-offered-answers-and-save
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@c3cea29
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - docs/live-reviews.md
  - ../qt-graphkit/docs/speaking-box.md
  - ../qt-graphkit/docs/decisions.md
  - ../graphkit-core/src/graphkit_core/options/entries.py
  - ../graphkit-core/src/graphkit_core/speaking_box/notes.py
  - ../qt-graphkit/src/qt_graphkit/widgets/script_notes.py
  - ../qt-graphkit/src/qt_graphkit/widgets/speaking_box.py
  - src/qt_graphkit_app/scripts.py
  - src/qt_graphkit_app/rehearsal/checks/options.py
---
# Brief: offered answers in the options, and a button that says Save while an answer is typed

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by one session opened in
`qt-graphkit-app`. The rules go in graphkit-core (no Qt), the drawing in qt-graphkit, the glue and the rehearsal here. In
qt-graphkit's `docs/decisions.md` read D114 (the speaking box), D116 (options fold out of what they belong to, in rounds)
and D117 (the rehearsal: one check per unit).

**Upstream:** none is touched. NodeGraphQt is not involved.

## Why

The owner went through two live reviews of the outline panel in one window (`--one-window`), on 2026-12-31, and typed
every answer into the speaking box. Two things came out of it about the reviews themselves, not about the outline:

- Most answers were "yes". Typing "yes" into a box is more work than the question deserves, and a refinement was often
  added in a second note ("yes, but ...").
- Once, the owner typed an answer and pressed **Next** without Enter, and did not know whether the note was kept. It was
  (an answer that is typed and not kept is kept when the question goes), but nothing on the screen said so, and the owner
  typed it again at the next step.

## Decided by the owner, 2026-12-31

1. **Offered answers are tried in the options of the speaking box,** first for questions that are answered with yes or
   no.
2. **There are two ways to click an offered answer:** a plain choice, and a choice with a comment that refines it.
3. **The button Next reads Save once the person begins to type an answer,** and reads Next again when the answer is kept
   with Enter.

The entry for the first two is in the ideas journal: cadcam-kg `program/journal/ideas.md`, "Offered answers in the
options bubble: choose, or choose and add a comment".

## Where it stands

- **The data shape of an offered answer exists and is not built.** `graphkit_core.options.entries`: the kind `answer`
  with `says` (what it offers) and `comment` (it has room for a comment). `BUILT` holds `setting` only, and a step that
  names an entry of another kind is refused with "not built yet".
- **The answer box exists** (`graphkit_core.speaking_box.notes`, `qt_graphkit.widgets.script_notes`): one line until
  clicked, then three; Enter keeps the note and the box says "Saved"; every note is a line in the answers file, and the
  last is the answer that counts.
- **The answers file** has one line of JSON for each note: script, file, step, title, question, answer, at
  (`graphkit_core.sequence.answers`).
- **The button Next** is one of the box's choices (`speaking_box.py`, the `choices` of `say`).

## What to build

### 1. An offered answer can be clicked (graphkit-core, then qt-graphkit)

- `answer` joins `BUILT`. A step names its offered answers in `options`, in the order they are shown:

  ```toml
  options = [
    { kind = "answer", says = "Yes" },
    { kind = "answer", says = "No", comment = true },
  ]
  ```

- **A plain choice** (`comment` left out or false): one click keeps `says` as the answer, exactly as if it had been
  typed and kept with Enter. The entry shows that it is the one chosen. Another click on another answer replaces it; the
  earlier line stays in the file, and the last is the answer that counts, as with typed notes.
- **A choice with a comment** (`comment = true`): the click chooses it and puts the answer box in use, empty, with the
  cursor in it. What is then kept is the choice and the comment together. If the person goes on without typing, the
  choice alone is kept.
- **The answer box stays** under the question, for an answer that fits none of the offers.
- Offered answers come before settings where a step has both, and are not offered in rounds: all of a step's answers
  are shown at once. They are not a person's setting and are not remembered from step to step.

### 2. What is kept (graphkit-core, qt-graphkit-app)

- A line of the answers file for a chosen answer has the same fields as today, with `answer` set to what the entry says,
  and two more: `chosen` (what the entry says) and `comment` (what was typed with it, or ""). For a choice with a comment,
  `answer` is both, as a person would write it: `"No: the letters are too small"`. A typed note has neither new field, so
  what reads the file today still reads it.

### 3. The button says Save while an answer is typed (graphkit-core rule, qt-graphkit drawing)

- While the answer box holds text that is not kept, the box's button that goes on reads **Save**. A click on it keeps
  the note, as Enter does, and does **not** go on: the box says "Saved" and the button reads **Next** again. A second
  click goes on.
- Emptying the box (Clear, or deleting what was typed) makes it read Next again.
- This is for the answer box in the speaking box. The presenter's window has its own answer box and its own Next: give
  it the same rule if it is one change in the same place, and otherwise leave it and say so in the report.
- The rule that an answer typed and not kept is kept when the question goes stays, for every other way of going on (the
  scriptpath's Next, the space bar, the script going on by itself).

### 4. The rehearsal (qt-graphkit-app)

- `rehearsal/checks/options.py`: where a step offers answers, each has a place of its own and can be clicked; a plain
  one is kept in the answers file as it says; one with a comment puts the answer box in use.
- A check that the button reads Save once something is typed, keeps the note on a click without going on, and reads Next
  after it.
- Pictures of both in the rehearsal's folder, as for the other options (`asked`, and one with an answer chosen).
- An example script under `examples/speaking-box/scripts/` with one yes/no question, one with a choice that takes a
  comment, and one with answers and a setting together. Rehearse it at 2560x1440 with the voice.

### 5. Documents

- `docs/live-reviews.md`, section 1: how a step offers answers, and when to: a question with a predictable set of
  answers. A question that asks what is still hard, or what to add, keeps the answer box alone.
- `../qt-graphkit/docs/speaking-box.md`: the answer box's button, and offered answers among the options.
- A decision text in `../qt-graphkit/docs/decisions.md` (the next free number), provisional until the owner has been
  through its live review.

## Settle with the owner before building

1. **Where the offered answers stand.** Suggested: in the options that fold out of the box, as the owner asked ("the
   options window"), above any settings. The other answer: as buttons in the box itself, in the row of Next. Nearer to
   the question, but the box grows with every answer.
2. **Does a plain choice go on to the next step by itself?** Suggested: no. The person presses Next, so that a click by
   mistake can be put right and a comment can still be added. The other answer: yes, which is one click less for every
   yes.
3. **What a choice with a comment looks like before it is clicked.** Suggested: the same entry with a small pencil
   after its words. The other answer: two entries, "No" and "No, and say why".

## Settled with the owner, 2026-12-31 (before building)

1. **Where:** in the options that fold out of the box, above any settings. For a step that offers answers they fold out
   **by themselves** when the question is asked: an exception, for answers only, to "a step folds nothing out by itself"
   (D114). Settings stay behind the menu of the box.
2. **A plain choice goes on to the next step by itself:** one click for every yes. This changes "What to build", 1: the
   step does not stay after a plain choice, where the box offers Next.
3. **A choice with a comment** is one entry with a small pencil after its words.
4. **Also agreed:** a hidden rehearsal in one window is added (today's always has both windows, and never shows the box's
   answer box); no answers are offered while the presenter's window is open; the work is done on main in the three
   repositories, unpushed.

## Done when

- The three suites pass, with ruff and the import contracts, in each repository before each commit there.
- The example script and the nine promoted walkthroughs rehearse at 2560x1440 with the voice, and their pictures were
  looked at. The nine show no change but what this brief names (the button's word while typing).
- A step that names an `answer` entry is no longer refused; `more` and `jump` still are.
- The owner has been through the example as a live review, presented with `--one-window`, and said what stays.

## Report, 2026-12-31 (built and rehearsed; the owner's live review is still to come)

**What was built**
- **graphkit-core:** `options.entries` (the kind answer is built; `answers`, `in_order`), `sequence.script` (a step's answers,
  among its options; an answer needs a question, no two say the same), `sequence.answers` (`AnswerLog.choose`, the fields
  `chosen` and `comment`, `last_chosen`), `speaking_box.offers` (where they are offered, the pencil, what goes on) and
  `speaking_box.notes` (`saves`, `button`).
- **qt-graphkit:** the options draw offered answers first, in one row, the chosen one marked; `Referred` folds them out by
  themselves; `SpeakingBox.choose`, `keep_typed`, `show_note(text, chosen)` and the button that reads Save; the display's
  door for a stand-in (`offered`, `answer_offered`). Decision text D120, provisional; `docs/speaking-box.md`.
- **Here:** `scripts.py` keeps a chosen answer and marks it; the rehearsal runs hidden in one window (`--one-window` with
  `--screen`), with `answers_that_fail` (checks/options.py) and `save_that_fails` (checks/box.py); the stand-in takes the
  first plain answer; `examples/speaking-box/scripts/offered-answers.toml`; `docs/live-reviews.md`.

**Done another way than written, or added**
1. **A plain choice goes on by itself** (settled above), so the brief's "another click on another answer replaces it" holds
   only where the step does not offer Next, and when the person comes back to a step.
2. **A choice is kept when it is clicked,** and again with its comment when that is kept: two lines for an answer with a
   comment, of which the last counts. Nothing is lost if the script is left between the click and the comment.
3. **Every note kept while an answer with a comment is chosen goes with it,** until the question goes.
4. **The answers have a title, "Your answer",** above them in what folds out.
5. **A click on an offered answer just after the box appeared is no answer,** as with the box's own buttons: a double click
   on Yes does not answer two questions.
6. **A script that offers an answer at a step without a question is refused,** and so is one with two answers that say the
   same.
7. **The presenter's window** had the Save rule already (D100: its large button reads "Save comment?" and saves first). It
   is left as it is.

**Rehearsed, hidden, at 2560x1440, with the voice** (pictures in the build folder `offered-answers-build` beside the
checkouts, under `rehearsals/`):
- `offered-answers-one-window`: passed. The voice said 11 of 11 lines, all heard back word for word. 93 pictures.
- `offered-answers-two-windows`: passed; nothing is offered, as settled.
- `after/`: the ten earlier walkthroughs, eleven runs (`lines-and-labels` also at 3440x1440): all passed. Compared with the
  last two sets made before this brief: no picture is new or gone. What differs is the title of the Explorer's last section
  (Workshop, renamed the same day, D118) and what also differs between those two sets themselves (the graph of
  `clear-links`, one picture of `folds-and-places`). The button's word while typing shows in none of them: with both
  windows the speaking box has no answer box.

**Seen in the pictures, for the live review**
- When an answer with a pencil is clicked, the answer box opens, the box is taller, and what folds out takes a new place
  (in the example: from beside the box to above it). That is how the options always followed the box; here it happens
  under the hand.
- The answer box says "Saved" in the pictures of a step's answers, because the rehearsal types a note first.

### After the owner's live review of the first cut, 2026-12-31

The owner went through the example in one window and answered four of its five questions. What stays: the answers fold out
where they are looked for, and the button that reads Save. Three things were asked for, read back and agreed, and built:

1. **The pencil is a button of its own beside the answers, and it toggles.** On, the answer that is clicked is kept, the
   answer box is put in use, and the step stays. Off again at each question. An answer entry has no `comment` any more (a
   script that gives one is told why), and the example's second step is about the pencil.
2. **What folds out of the box stands below it,** at its left or right end, else beside it and not higher than it, above
   only at the last (`graphkit_core.options.fold`). For answers and picks alike, so the pictures of every walkthrough
   that folds a pick out change on purpose.
3. **The line comes out one and a half times as fast** (`speaking_box.travel.COMES_OUT`, 2/11); the box travels as long
   as it did.

Not built: a fold-out as wide as the box ("across the bottom"), since nothing says when it would be that and not at one
end. The owner's thought of a whole card of answers (radio buttons, check boxes) is an idea for later.

### Closing note, 2026-12-31

The owner went through the example a second time, in one window with the voice, and said that the brief is satisfied on
every count and needs no further review. D120 is no longer provisional (qt-graphkit 0a49fde).

- **The second review:** the pencil "worked perfect"; answers and a pick can be told apart; nothing was said against where
  the fold-out stands or the quicker line.
- **Rehearsed after the three changes,** hidden at 2560x1440 with the voice: the example in one window and with both
  windows, and the ten earlier walkthroughs (eleven runs), all without a failure. Against the set made before the three
  changes no picture is new or gone; what differs on purpose is where the picks fold out in `how-it-moves` and
  `lines-and-labels`.
- **The three suites** pass with ruff and the import contracts: graphkit-core 1898 tests, qt-graphkit 678, this app 419.
- **Said in the second review and not built:** a question that one click answers asks for one thing, so a script should
  not call its choices "two answers" (the example's first step still does); and going on by itself after Enter on a typed
  answer, with a switch for it in the menu of the box.
- **What follows is its own brief:** a question that asks the person to select things on the screen, each marked with a
  letter in a circle that the note can refer to, and the same letters in quick notes.

## Not in this brief

- `more` and `jump` entries.
- Offered answers in the presenter's window.
- Changing the outline reviews in the drafts repository to offer answers: that follows there, once
  this is reviewed.

## Rules

- Never open a window that can be seen; `--open` is the owner's. Commit after each working change; do not push.
- Public repositories: no names of people or machines, no addresses and no home paths in code, tests or documents.
