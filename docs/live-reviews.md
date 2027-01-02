# How a live review is made

A live review is a person looking at something new in the running app and saying what they think of it. It is a guide script
that leads them through the window, so they need no instructions beside it. You write it, rehearse it, look at the pictures, present
it, and read the answers. `examples/clear-links/` is a whole one; the commands below use it.

## 1. Write the script

Put the script in a folder `scripts`, and beside it the graph to show. Views that the script goes to are files in
`scripts/perspectives/`, and a step gets there with `press = ["perspective:<file name>"]`. For each step, write:

- **What to do or to look at:** `target`, `text` and `question`. `wait = "press"` waits until the person has pressed the target.
- **What should be seen to change:** `changes` names where, and `sees` says it in words, which the presenter's window shows.

  ```toml
  [step.expect]
  on = ["card:view-card/clear-links"]
  changes = ["graph"]
  sees = "The lines move out from behind the boxes, into the gaps between them."
  ```

- **What can go wrong, and the way back:** a `[[step.detour]]` for each. `when` is `hidden` (they took the row off the card), `editor`
  (the card's editor is open), `closed` (the card is closed) or `greyed`. `say` is the sentence, and `at` is where to point. The script
  says it once, offers a button where one press puts it right, and then goes on with the same step.

- **What is said, if a voice reads it:** `spoken`, for the script, each step and each detour. Write it for the ear: one or two short
  sentences that are enough by themselves. `spoken_question` is the question for the ear, asked after them; without it the
  `question` is not read aloud. `spoken_more` is the
  rest, for who asks for it. Without `spoken`, the text on the screen is read. While the voice reads, `spoken` glides along
  with it, in the speaking box in the main window and smaller in the presenter's window. `text` is what the speaking box
  shows without a voice. The question stands only in the presenter's window, while that is open.
- **What belongs to it:** `scope = ["card:view-card"]` names targets that the speaking box must not cover. The panel that holds
  the step's own target is always kept clear. Where the box stands follows from that and from the free room.
- **What else is pointed at:** `also = [{ target = "node:x", says = "uses it" }]`, at most three. Each has a label at the box. `kind`
  says how it belongs to the step: `together` (left out: with the main target), `instead` (several equal ones; the step then has no
  `target`), or `standing` (not about this step: it stays from here on until it is ticked). Give equal ones in the order they have on the
  screen, so that their lines do not cross. Only a label that stays has a check box; `tick = true` gives one to a label that the person
  should look at, `tick = false` takes it away. Nothing waits for a tick. All the nodes of the graph together are the target `graph.nodes`.
- **How much the rest is dimmed:** `dim`, from 0 to 0.6; left out it is 0.3. A step that refers to nothing in the window dims nothing.

- **What the person can pick:** `options = ["pace", "across"]` names the picks that a step is about. Three picks are still open: `pace` for
  how long it takes to move, and `across` and `down` for how far it stands from its target. Nothing folds out by itself: the person
  presses **⋯** on the speaking box, which lists the open picks and marks those the step names, and chooses one. It folds out of the
  box and stays from step to step, until they choose it again or press Settled. So say in the step's words that they should press ⋯,
  and which pick it is about. The same menu has "Show quiet zones". The picks are kept, and a review presented with `--open` prints them at the end. What was settled in
  earlier reviews is no longer offered at a step, and a script that names it is refused when it is read, with the reason: `start`,
  `bracket`, `small-size` and `blur` are fixed; `way`, `end`, `small-shows`, `depth` and `look` are a person's settings, which they
  reach with Ctrl + right-click on the speaking box or on the scriptpath. Of the other kinds of entry, "more about this" and a
  jump are defined and not built: a script that names one is refused too.
- **Answers that the step offers to its question,** in the same list:

  ```toml
  options = [
    { kind = "answer", says = "Yes" },
    { kind = "answer", says = "No" },
  ]
  ```

  They fold out below the speaking box by themselves when the question is asked, above any pick. One click keeps an answer, and
  the script goes on at once. Beside them stands a pencil, which the person turns on to say more: the answer they click then is
  kept, the answer box is put in use, and what is typed there is kept with the answer. A script does not say which answer takes a
  comment. Offer answers where a question has a predictable set of them, as yes and no. A question that asks what is still hard,
  or what to add, keeps the answer box alone. Say in the step's words that one click answers, the first time. They are offered
  only where the speaking box has the question: present such a review with `--one-window`.
- **Nodes that the question asks the person to select:**

  ```toml
  select = { of = ["node:shapes", "node:sketch", "node:paths", "node:views"], count = 2 }
  ```

  The nodes of `of` are lit and the rest is dimmed. A click on one selects it and puts a letter in a circle on it; a click on it
  again takes it back. Each selected node also has a label at the speaking box ("a) Shapes"), with a cross that takes it back. Exactly `count` are asked for, and Next goes on only then; before that it says what is asked. The answer
  the person types refers to the nodes by their letters ("a comes before b") and is kept with which letter stood for which node.
  Say in the step's words how many to select, and that the answer uses the letters. Such a step has a question, goes on with
  Next, and does not offer answers as well.
- **The scriptpath in the main window:** press `scriptpath.show`; the target `scriptpath` is the control itself.

- **What is said on the first pass only:** put it in `<first>...</first>`, in `text`, `spoken` and `spoken_more`, and in the script's own
  `about` and `spoken`: what explains what is shown and what is asked, where it comes from, and what a practised person knows by now.

  ```toml
  spoken = "This is a row in the Explorer. <first>An arrow would run into its words.</first> So my line ends in a bracket."
  ```

  A first pass says all of it, as if the marks were not there. A repeat leaves the marked parts out, and the speaking box then has a
  button **Explain again**, which says the step once more in all its words. What is left must stand by itself: read it without the
  marked parts. A question, and what a detour says, are the same at every pass and take no mark.
- **For whom it is written:** `level = "journeyman"` at the top, one of `pleb` (an absolute new user, who may be giving themselves a
  demonstration), `able-seaman` (uses the platform, and meets a basic function for the first time), `journeyman` (has seen everything in
  its basic form, and still comes across new details) and `shipwright` (builds and reviews the platform itself). These are words for
  writers: a person is not shown the name of their level. Nothing follows from the level yet; it is there so that rules can be written for it.

- **Somebody else who asks:** a script's own press counts as the person's, so it cannot show what happens when an agent asks
  for something. A play-pen has a stage for that (`qt_graphkit_app/rehearsal/stage.py`), and the app itself has no way to it:
  `stage.agent-shows.<panel>` (an agent asks for a panel, as a published page does), `stage.console-output` (a line arrives in the
  console), `refused` and `refused.allow` (the line that says a change was not made, and its button, which is the person's to
  press), `stage.motion.reduced` and `.on`, `stage.properties.docked` and `.floating`. `examples/components/` uses them.
  `draft:Brace it before Cut the posts` is an assistant that moves a row of the draft in the outline panel.
- **The outline panel:** a draft beside the graph file (`*.draft.yaml`) is opened in the play-pen, as a copy, so a walkthrough never
  changes the example. Its rows are `outline:The frame`, their pieces `outline:The frame/fold`, with a key held
  `outline:The roof/box+shift`; the parts of the clause card are `clause:signs`, `clause:signs.standing=end`, `clause:accept`
  (`outline_host.py` has them all). `examples/outline/` uses them.
- **To undo what a press did,** write ` off` behind it: `press = ["panel.lenses off"]` closes a panel that is open, and does
  nothing where it is closed. A press of something that is so already is left out.

### A question that can be answered

- **Ask about one thing that can be seen now.** Two things are two steps.
- **Use everyday words,** and name what is on the screen: "Does the open View card hide any boxes you need to see?", not "Is enough of
  the graph free?"
- **Say what the answer changes:** "If it does, say which, and the card will stand elsewhere."
- **End it with a question mark if you want an answer.** Then the presenter's window marks the question and the answer box in amber.
  "Press Next to go on." and "Click View." are not questions: there the amber goes to the button, or to what is to be clicked.

Targets you will need: `graph`; `bar:view` for an item of the bottom bar; `card:view-card/clear-links` for a row of a card. Press
`graph.clear` where the person works on a card and has to see the graph: it keeps the graph clear of the open cards.

## 2. Rehearse it

```sh
uv run python -m qt_graphkit_app.script_check examples/clear-links/scripts/clear-links.toml \
    --graph examples/clear-links/graph.toml --screen 2560x1440 --pictures pictures
```

Give the size of the screen the person will use. The script runs from a clean start in an invisible desktop of that size, and a
stand-in does what the person would do, detours included. It needs KWin (`kwin_wayland`). The rehearsal fails if

- a step changes nothing that can be seen, or presses something without saying what should change;
- a detour is not noticed, or a row the person must press can be lost without a way back;
- what a step points at, or an item of the bottom bar, is cut off;
- with a voice: the speaking box covers what is in scope, or stands too near or too far, in its full form or shrunk;
- a line does not leave the box or a label where it should, runs over the box or what stands at it, or its bracket does not lie
  along the edge that it meets;
- a label has no place of its own, a tick does not take it away, or the rest is not dimmed as the step says;
- the options have no place of their own, one cannot be picked, or the speaking box does not come back from "Show me";
- in one window: the answers a step offers do not fold out by themselves, stand above the box, have no place of their own, cannot
  be clicked or are not kept as they say; the pencil beside them is missing, does not put the answer box in use, or stays on; or
  the button that goes on does not read Save while an answer is typed, goes on when it should keep, or does not read Next after it;
- a node that a question lets the person select is not on the screen, cannot be selected or taken back, gets no letter, or one
  more is taken than is asked for; or what was selected is not kept with the answer;
- the speaking box cannot be dragged with its labels and options, or does not stay where it was put;
- the scriptpath in the main window does not fold to a whole bar, does not open under a mouse that rests on it, does not show what it
  covers, does not come back, has no room for its buttons when it is scaled, or its options have no place of their own;
- an expectation is not met, or the app raises an error.

### In one window

A rehearsal has both windows unless you say otherwise, and then the presenter's window has the questions. A review that will be
presented with `--one-window` is rehearsed so as well, since only then the speaking box shows the questions, takes the answers and
offers those that a step names:

```sh
uv run python -m qt_graphkit_app.script_check examples/speaking-box/scripts/offered-answers.toml \
    --graph examples/speaking-box/graph.toml --screen 2560x1440 --one-window --pictures pictures
```

The stand-in then answers as a person who says yes: where a step offers answers it clicks the first one, which goes on. Before
that it types a note at each question, presses Save and looks at the button, and turns the pencil on, clicks an answer and types
a comment to it.

### With a voice

Where a voice fails, the next one speaks, and at the last this computer's own. Nobody would notice that in a rehearsal, which is
silent. So have the voice rehearsed too:

```sh
uv run python -m qt_graphkit_app.script_check examples/clear-links/scripts/clear-links.toml \
    --graph examples/clear-links/graph.toml --screen 2560x1440 \
    --voices ~/.config/qt-graphkit-app/settings.toml --recordings ~/recordings --hearing speech-server
```

The first voice of the settings file records every line, and the rehearsal fails if it did not say one. `--hearing` names a speech
server (Wyoming protocol, such as Whisper) that writes down each recording; it fails where less than nine words in ten are right, and
prints every difference. Listen for yourself whether it is pleasant, and whether the loudspeaker cuts off the first word. The report also says how many lines
can be followed word by word. If the words light up before they are heard, as with a wireless loudspeaker, set `speech_delay` in the
settings file, in milliseconds.

## 3. Look at the pictures

Look at every one of them. The rehearsal knows that something changed, but not whether it is what you meant, whether it can be read, or
whether the speaking box covers what it is about. They are numbered in the order they were taken, and named after the step and what
they show:

- `asked` (what the person sees when the question is there) and `after`; each detour has its own (`detour-hidden`, ...);
- with `--voices`: `voice` (the speaking box with the voice's words in it, as the person will see it), `small` (its small form) and
  `zones` (the free room it looks for);
- `dragged` (the box dragged across the window with all that is open at it), and `got-one` (a label ticked);
- where a step offers picks: `options`, `next-round` and `settled`;
- where a question asks to select nodes: `select` (the nodes lit) and `selected` (as many selected as are asked for, each with
  its letter);
- in one window: `typed` (a note in the answer box, and the button reads Save) and `saved`; where a step offers answers: `answers`
  (folded out), `answer-chosen` (the pencil on and one clicked: marked, and the answer box in use) and, where a step waits for
  something else than Next, `answer-kept`;
- where the scriptpath is in the main window: `bar` (folded), `see-through`, `brought-back`, `larger`, `smaller`, `its-options` and
  `depth-front`, `depth-behind`, `depth-gives`.

Those that end in `presenter` show the presenter's window at the same moment. The stand-in hears no voice and types nothing, so its
words are never amber there. Change the script and rehearse again until they are right.

**Two runs of the same script do not give the same pictures everywhere:** a message in the bottom bar comes and goes, a row of the
Explorer stands at the top or at the bottom, the bars of the small form move with the voice, and a picture named `asked` may catch the
box on its way. Compare two rehearsals with that in mind.

## 4. Present it

```sh
uv run python -m qt_graphkit_app.script_check examples/clear-links/scripts/clear-links.toml \
    --graph examples/clear-links/graph.toml --open --answers ~/answers
```

If this is not the person's first trip through the script, say so: add `--pass repeat`, and what the script marks for the first pass
only is left out. `--level shipwright` says who is there; nothing follows from it yet. Rehearse a repeat as well (`--pass repeat` with
`--screen`), so that its shorter lines are recorded and checked too.

With `--one-window` the presenter's window stays away. The speaking box then shows each question, with an answer box under it: one
line until it is clicked, then three. While they type the box is twice as wide and stays where it is, and the script waits. Enter
keeps the answer and goes on to the next step; while words are typed that are not kept, the button that goes on reads **Save**,
and a click on it does the same. At a step that waits for something else (a press in the window) the answer is kept and the
step stays: the answer box is put away and says "Saved", and a click takes it up for another note.
Going on any other way keeps what was typed. Where a step offers answers they fold out of the box, and one click keeps one. Every
note and every chosen answer is a line in the answers file, and the last one is the answer. The scriptpath is shown in the main
window, and the start is asked there. Rehearse it with `--one-window` too (section 2).

Without it, two windows open: the app, and the presenter's window, where the person types their answers. Nothing of theirs is changed: the app
runs in a play-pen, which is deleted at the end. With a voice, add the same `--voices` and `--recordings`: the person hears the
recordings that were checked.

## 5. Read the answers

They are in the folder given with `--answers`, in a file named after the script, one line of JSON for each answer. Without `--answers`
they go into `answers` beside the script. An offered answer that was clicked has two more fields: `chosen`, what it says, and
`comment`, what was typed with it; its `answer` is both ("No: the letters are too small"). A typed note has neither. Where the
question asked to select nodes the line has `selected`: which letter stood for which node. It is kept as soon as so many are
selected, with the letters and names as its `answer` until the person types one.

## Where the rehearsal is

`python -m qt_graphkit_app.script_check` is the command. The rest is the package `qt_graphkit_app/rehearsal/`: `tool.py` (the options,
the invisible desktop, the run, the pictures and the report), `play_pen.py`, `stand_in.py`, and one check for each unit in `checks/`:
the box, its lines, the labels, the options, the scriptpath and its fold, dragging, the mouse moves, the voice. A check asks through
what a component offers in public, and says what fails in words for a person.

A guide script can be run for one of three things, which are named and not told apart by anything yet: a **review** (it asks,
records answers and offers picks: every walkthrough so far), **tutoring** (it explains, and offers more), and a **rehearsal** (any
script, run by the stand-in as a check).
