---
id: brief-2026-12-30-live-reviews-promoted
kind: brief
track: T2
status: done
closed_by: graphkit-core@7a2d0be, qt-graphkit@c4c1558, qt-graphkit-app@5770340
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ~/src/drafts/live-review-promotion/CARD.md
  - ../qt-graphkit/docs/decisions.md
  - ../graphkit-core/docs/briefs/2026-12-27-component-descriptions-and-arranging-engine.md
  - ../qt-graphkit/docs/briefs/2026-12-27-panels-and-cards-follow-the-patterns.md
  - docs/briefs/2026-12-27-the-windows-rules-become-operations.md
  - docs/live-reviews.md
  - ~/src/live-review-build/README.md
---
# Brief: live reviews, the speaking box and the options are promoted

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by **one** session opened in
`~/src/live-review-build`. All work is on the branch `live-review` in the three worktrees there.

Between 28 and 30 December the live reviews grew a presenter's window, words that follow the voice, a scriptpath in both
windows, a speaking box that goes along with a script, labels for what a step refers to, and options that fold out of the
box. All of it is on the main branches, marked provisional (qt-graphkit D49, D93, D94, D96 to D108). The owner went
through nine rehearsed walkthroughs and settled what is kept. This brief makes that code ready to be relied on: the same
behaviour, in units that match their files, on the component patterns of D88 to D90.

It is meant to be built unattended: where it states a rule, that is the answer, and no read-back is needed.

## Where it stands

- **Read the card first** (`~/src/drafts/live-review-promotion/CARD.md`). It has the nine units, what in each was meant
  and what just happened, what the owner carried over, and what the review of the code found. "Meant" is kept as it is.
  "Happened" is kept where this brief says so, and is otherwise yours to restructure, as long as it looks and acts the same.
- **Of the decisions, read D49, D88 to D90 and D93 to D108.** D88 to D90 are the design strategy this code has to follow.
- The worktrees started from graphkit-core `181f2eb`, qt-graphkit `d2b3c39` and the commit of qt-graphkit-app that added
  this brief. `qt-graphkit-linuxcnc` is there only because a dependency path needs it: do not change it.
- `~/src/live-review-build/README.md` says how to run the suites in parts, how to rehearse, and how to compare pictures.
  `baseline/` there holds four runs of the nine walkthroughs as they are at the start, and what varies between runs
  of the same code. The suites and all nine walkthroughs passed there before this build began.
- Nobody else changes these units on `main` while this build runs. Other work may go on there.

## What was settled (the owner, 2026-12-30)

1. **Three things are promoted:** the presenter's window with scripted review and the words that follow the voice; the
   speaking box with the scriptpath in both windows; the options.
2. **Scripts only.** What an agent does when it guides by itself keeps its loose pointer and its older placing. That code
   is fenced and not changed (see checkpoint 7).
3. **It looks and acts as it was reviewed.** The nine walkthroughs and their pictures are the check. What changes on
   purpose is listed under "Changed on purpose", and nothing else does.
4. **Sequences, the presenter's window and guide scripts (D49) are accepted** as proposed. An agent does not ask for the
   lead while a script runs.
5. **Dimming what is not referred to is a rule,** no longer a trial. A script can still turn it down or off for a step.
6. **The layer that shows the quiet zones stays,** and its switch stays in the presenter's window for now.
7. **Dragging the box is carried over as built,** and marked "not yet reviewed" where it is documented.
8. **Each pick has one of three ends:**

   | Pick | Spread today | Value | End |
   |---|---|---|---|
   | Pace | `pace` | 0.45 | Open |
   | Distance to the side | `across` | 1.5 inch | Open |
   | Distance above or below | `down` | 0.75 inch | Open |
   | Where the line leaves | `start` | where it is cleanest | Fixed |
   | Bracket above or below | `bracket` | the whole width | Fixed |
   | What lies behind a see-through panel | `blur` | blurred | Fixed |
   | The small form's size | `small-size` | as it is | Fixed |
   | The control strip's colour | (none left) | blue | Fixed |
   | How the box moves | `way` | line first | A person's setting |
   | Where a line ends | `end` | bracket | A person's setting |
   | A panel in the way | `depth` | see-through | A person's setting |
   | What the small form shows | `small-shows` | face and bars | A person's setting |
   | The look of the card and the box | (the table `PATH_CHOICES`) | rich | A person's setting |

   - **Open:** still offered in rounds, when a step names it.
   - **Fixed:** the value stays as a named constant beside its rule. The other options and the code that only they need
     leave.
   - **A person's setting:** kept, and reached from the options of the box or of the scriptpath. A step of a script can
     no longer offer it.
9. **The options can hold four kinds of entry:** a setting; an offered answer to the step's question, with room for a
   comment; "more about this"; a jump to a document, a view or another script. **Only the data shape is defined now.**
   Settings stay the only kind that is built.
10. **Three modes are named and nothing is built for them:** review (asks, records answers, offers picks), tutoring
    (explains, and offers more), rehearsal (any script, run by a stand-in as a check).
11. **How the parts come in:**

    | Units | How |
    |---|---|
    | 1 guide scripts and their run, 2 presenter's window, 3 words that follow the voice, 5 screen map | As they are. Their code changes only where another unit's move needs it. They get terms, documents and a decision text |
    | The rules of 6, 7 and 8 in graphkit-core | As they are, split into one module per unit. The rule state that sits in the drawing layer moves to them |
    | 4 scriptpath in the main window, 8 the options | Built again in the drawing layer, as described components on the patterns. The patterns are extended first |
    | 6 speaking box, 7 labels | They stay parts of the guide's display, and are built again against a small interface |
    | 9 rehearsal | Split into the tool and one check per unit |

## Rules for the unattended build

1. **Stay inside `~/src/live-review-build`.** Never edit, switch, merge into or commit in the main checkouts, in
   `~/src/drafts` or in any other repository. Reading them is fine.
2. **Never push, never merge, never rebase.** Do not bring `main` into `live-review`.
3. **Do not wait for the owner.** If something is not settled here, choose what is easiest to undo and nearest to how it
   acts today, and list it in the report under "Chosen without you". If a step is refused or blocked, do not try it
   another way: note it, go on with what does not depend on it, and say so in the report.
4. **Keep `~/src/live-review-build/PROGRESS.md`** (not in git): checkpoint reached, commits, test results, rehearsals,
   what is next. Read it first when resuming.
5. **Each repository's own checks pass before each commit there:** `uv run --no-sync ruff format`, `ruff check`,
   `lint-imports` and the whole suite. The three suites are independent: run them at the same time, in parts, as the
   build folder's README says.
6. **A checkpoint ends with the nine walkthroughs rehearsed and compared** (README). At most four rehearsals at a time.
   Each goes into a new folder; delete nothing. The comparison leaves out what varies between runs of the same code.
   A picture it still reports is looked at: it is something that varies, or it is under "Changed on purpose", or it
   is mended before the checkpoint's commit. `PROGRESS.md` says which, picture by picture.
7. **Never open a window that can be seen.** `--open` is the owner's.
8. **A rehearsal needs the voice.** If the speech server does not answer, try again after a few minutes, twice. If it
   still does not, note the checkpoint's rehearsals as owed in `PROGRESS.md`, go on, and run them when it answers. The
   build is not done while any are owed.
9. **Tests are not weakened.** An existing test changes only because what it names moved or was renamed, or because of
   an item under "Changed on purpose". List every such test in the report.
10. **If a unit cannot be made to act the same,** leave it at its last commit that did, say so in the report, and go on
    with the units that do not depend on it. Undo with a new commit (`git revert`), never by rewriting history.
11. **Public repositories:** no names of people or machines, no addresses and no home paths in code, tests or documents.
    The speech server's address is in the build folder only.
12. No new library. `docs/decisions.md` is not edited: the decision texts go into the report and get their numbers at
    the merge.

## The task

Ten checkpoints. Each is one theme through as many of the three repositories as it needs, graphkit-core first. At the
end of each, all three suites pass, the nine walkthroughs rehearse, and there is a commit in each repository touched and
a line in `PROGRESS.md`.

### 0. The start

The three suites pass in the worktrees, and the nine walkthroughs rehearse and compare against the baseline as its own
runs do against each other. If not, record what fails and go on: those are not yours. Two tests of qt-graphkit's `tests/test_channel_and_arranger.py` are
known to fail in some orders and to pass alone.

### 1. The rules, one module per unit (graphkit-core, then its users)

`graphkit_core/avatar.py` holds five things and `moving.py` a sixth. They become a package, with no change in what any
function gives:

| Module of `graphkit_core/speaking_box/` | Holds | Unit |
|---|---|---|
| `stand.py` | where the box stands: the weights, the corners and distances, staying where it is | 6 |
| `lines.py` | where a line leaves and meets, the bracket, the end that fits, what a line may not run over | 6 |
| `travel.py` | pace and way (today `moving.py`) | 6 |
| `forms.py` | full or small, when it may shrink, the bars that follow the voice | 6, 3 |
| `referred.py` | secondary targets and their three kinds, where labels stand, what is dimmed | 7 |
| `settings.py` | every spread of these units, each marked open or a person's setting | 6, 7 |

`graphkit_core/options.py` becomes the package `graphkit_core/options/`: `rounds.py` (`Spread`, `Choices`), and
`fold.py` (where a fold-out stands beside what it belongs to, today `avatar.fold`).

- The old module names are gone, with no stand-in for them: `graphkit_core.avatar`, `graphkit_core.moving`. Every import
  in the three repositories is changed.
- A rule module declares no spread. It takes the value as an argument, as most do today.
- Import contracts: `options` imports nothing of `speaking_box`; `speaking_box` imports no store, no tool and nothing of
  `sequence`.
- The tests are split in the same way, one file per module.
- **One name:** it is the *speaking box*. "Avatar" and "callout" leave the names of modules, classes and attributes in
  the files of units 4, 6, 7 and 8, in all three repositories. Inside the fenced code of the agent's guiding the old
  names stay.

### 2. The picks (all three)

As the table under "What was settled", point 8.

- **Fixed:** `START`, `SPAN`, `BLUR` and `SIZE` are no spreads any more. Their values are constants, and what only the
  other options needed is removed: lines from corners only or from side middles only, the half bracket, the sharp
  ground behind a panel, the other sizes. Check that nothing of the strip colours that were not picked is left.
- **A person's setting:** `WAY`, `END`, `DEPTH`, `SHOWS`, and a new spread for the look (calmer, rich, stronger), which
  no control reaches today.
  - The box's settings are how it moves, where its line ends, what the small form shows, and the look. They open with
    Ctrl + right-click on the box, as the scriptpath's do on the scriptpath (D106). The scriptpath's are the panel in
    the way and the look. The look is one value for both.
  - They are kept where the picks are kept today, under the same names, so that what the owner picked survives.
- **Open:** `PACE`, `ACROSS`, `DOWN`.
- **A script that offers a pick which is not open is refused when it is read,** with the file, the step and the reason
  ("fixed" or "a person's setting").
- **The walkthroughs are changed as little as that needs.** These steps offer a pick that is not open any more:
  `how-it-moves` (`way`, `blur`), `ends-and-depth` (`end`, `depth`, `blur`), `folds-and-places` (`end`, `depth`,
  `small-size`, `small-shows`), `lines-and-labels` (`start`, `bracket`, `end`). Take the name out of the step's
  `options`. Where the step's words ask the person to pick, they say instead what was chosen. A step stays even if it
  only explains now. Keep to the writing rules of `docs/live-reviews.md`.

### 3. Rule state out of the drawing layer (graphkit-core, then qt-graphkit)

Each becomes a small class in graphkit-core with no toolkit, with tests, and the widget only asks it:

- **Which labels are ticked.** A tick is no gate; it stays over a pause; a label that stands apart stays from step to
  step until it is ticked (`speaking_box/referred.py`).
- **"Show me" and "Compare".** What is shown, in which order and for how long: there and back, the pick before and then
  this one. Written once, in `options/showing.py`, and used by the box and by the scriptpath, which each have a copy
  today.
- **When a dragged box stays put:** until the next step. This is a value set by hand that is held until the work moves
  on (`components.values`), not a flag of the widget.
- **The kinds of entry** (`options/entries.py`): setting, answer, more, jump, as data. A step's `options` gives entries
  of the kind setting. Naming another kind in a script is refused with "not built yet".

### 4. The patterns are extended (graphkit-core, then qt-graphkit)

The scriptpath and the options are the same things as the patterns describe, in other words: the folded bar is the
level *strip*; opening on a resting mouse is "opens on the pointer"; folding 0.8 s after the mouse has left is "goes
back after"; a place the person dragged it to is a value set by hand. What the patterns cannot say yet is added, in the
words of `components.describe` and with a bad block naming the file and the word:

- **What a floating component does while it is in the way:** stays in front, lets what is behind show through, or lies
  behind the boxes of the graph (`see_through.DEPTH`). Do not call this "gives way" in a description: that is the name
  of an operation of the engine, which shrinks a component.
- **That it opens only when the pointer rests,** for how long, and not when it rests on one of its own buttons.
- **How much shows through** is a term a verb sets, as showing, place and zoom are. So the four mouse moves of what
  floats (D106) are four asks through the door, by the hand: place, zoom, how much shows through, and show its options.
- **Two kinds** in `mwidget.kinds`, each "as X, but": a panel that floats over the work for a while, and a fold-out that
  belongs to another component and stands beside it.
- **The arranger runs a share from nothing to all over a time** (`widgets.arranger`), for a way that is no glide of a
  widget's geometry: the box's travel with its line ahead, an unfolding, a fade. It stands still under a pressed mouse
  and is at its end at once with "reduced motion", as the arranger's glide is. Looking again many times a second is the
  arranger's `every`.
- **The lengths stay what they are.** D89 set one glide for the desk (220 ms). The times here were looked at in reviews
  (the pace) or grew with them (unfolding, fading). They become named entries of `mwidget.design`, not constants in
  widgets. Whether they join the desk's one length is not for this brief.
- The engine's operations do not run on these components. Nothing here changes `components.engine` or
  `components.operations`.

### 5. The scriptpath in the main window, built again (qt-graphkit, then the app)

`path_panel.py` and `path_bar.py`, as a described component:

- A spec in the app, `mwidgets/scriptpath.yaml`: its levels (hidden, strip, open), that it starts as a strip, what it
  opens on, after how long it goes back, that it floats, where it begins, what it does in the way, the verbs it takes
  and the events it tells of.
- Everything that changes it goes through one door and says who it is by: the hand, the script (its switch
  `scriptpath.show`), the rule. A script's press counts as the person's, as D90 says.
- It tells on the one channel: that it was asked for, its level, that the person is done with the script.
- It has no timer and no animation of its own.
- Where the person put it, its scale and how much shows through are values set by hand until asked again; "reset" asks
  for the default. The app keeps them under the same key as today.
- `scriptpath.py` (the card itself, D97) is used by both windows and stays as it is.

### 6. The options, built again (qt-graphkit, then the app)

`options_bubble.py`, as a described component of the kind fold-out:

- One widget for both owners: the box (a step's open picks in rounds, and the box's settings) and the scriptpath (its
  settings). A spec in the app, `mwidgets/options.yaml`.
- It draws entries. Today every entry is a setting; it must not need changing in its structure when the other three
  kinds are built.
- "Show me", "Compare" and "Settled" ask the core's class of checkpoint 3. A pick moves nothing under the hand.
- Unfolding is the arranger's.

### 7. The speaking box and the labels, against a small interface (qt-graphkit)

They stay parts of the guide's display and get no spec.

- **The box's widget leaves `widgets/guide.py`** for a file of its own. An agent's guiding uses the same widget.
- **The display offers a small interface** to what goes along with a script: where a named target is, the room, the
  graph, what must be kept clear, the text size, whether things glide. The class that leads the box, the labels, the
  veil and the scriptpath use that and nothing private. Today they reach into the display in about forty places.
- **Its travel, the mending while a step is on and the tour are the arranger's.** No timer and no animation in these
  files.
- **The dragged place and the ticks are asked from the core** (checkpoint 3).
- `pointing.py` (what is drawn over a window and takes no click) stays one file.
- **Fence the agent's older placing.** `_place_callout`, `_by_place`, `_stand`, `_least_cover`, `_free_spot` and the
  loose pointer stay in `widgets/guide.py`, together, under one comment that says: an agent's own guiding, not promoted,
  first to retire. Do not change what they do.

### 8. The rehearsal, split (the app)

`script_check.py` is about 1,080 lines: the tool, the play-pen, the stand-in for the person, and eight checks.

- `python -m qt_graphkit_app.script_check` and all its options stay as they are.
- The tool, the play-pen and the stand-in become modules of a package `qt_graphkit_app/rehearsal/`. Each check becomes
  a module of `rehearsal/checks/`, named after its unit: the box, its lines, the labels, the options, the scriptpath
  and its fold, dragging, the mouse moves, the voice.
- A check asks through what a component offers in public. Where it reads something private today, the component gets a
  method that says it.
- Every failure a check can report today is still reported, in the same words.

### 9. Formalised (all three)

- **Glossary** (`qt-graphkit/docs/glossary.md`): live review, guide script, walkthrough, rehearsal, stand-in,
  presenter's window, scriptpath, lane, speaking box, small form, label, tick, veil, frame, screen map, quiet zone,
  options, spread, round, entry, a person's setting, and the three modes. Each with what it is not called. "Sidecar" is
  the core's process and not the presenter's window; say so at both. Take out "provisional" where this brief settles a
  term.
- **Documents:** `qt-graphkit/docs/sequences.md` still opens with "nothing here is decided": bring it to what is so. A
  new `qt-graphkit/docs/speaking-box.md` for someone who uses or hosts it: the box, its lines and labels, the options,
  the mouse moves, a person's settings, and that dragging is not yet reviewed. `docs/live-reviews.md` in the app:
  check every command and name against the code.
- **Module documentation:** each module of the nine units says which unit it is and what it offers; "provisional"
  leaves.
- **For the report, not for the repositories:**
  - one decision text per unit, in the form of `docs/decisions.md`: the end state, and which of D49 and D93 to D108 it
    takes the place of or amends;
  - a trajectory page per unit, half a page: what it is, what is firm, what is still found out, what is named to go, and
    the next step;
  - a milestone for live reviews, as a line for the programme's roadmap;
  - prior art: if this session can search the web, look how guided tours, presenter views and read-along text are named
    elsewhere, and list names that collide with ours. Use general words only in a search, nothing of this project. If
    it cannot, say so.

### 10. The whole

Acceptance, pictures and the report, as under "Done when".

## Changed on purpose

Only these may look or act differently from the baseline:

1. A step no longer offers a pick that is fixed or a person's setting; its words say what was chosen (checkpoint 2).
2. Ctrl + right-click on the box opens its settings, and the look can be chosen (checkpoint 2).
3. With "reduced motion" the box, the options and the scriptpath do not glide, unfold or fade (checkpoint 4).
4. A script that offers such a pick, or names a kind of entry that is not built, is refused when read.

## Done when

1. The three suites, ruff and the import contracts pass in all three worktrees.
2. The nine walkthroughs rehearse without a failure at 2560x1440, and `lines-and-labels` also at 3440x1440. Their
   pictures are the baseline's, but for what varies from run to run, except at the steps listed under "Changed on
   purpose"; for each of those the report has the old picture beside the new one.
3. The voice says every line of every walkthrough and is heard back, as the rehearsal checks it.
4. A test on the source, as D88 has them: no file of units 4, 6, 7 and 8 in qt-graphkit makes a timer or an animation,
   and none reads a private attribute of another object. The fenced code is left out by name.
5. No rule of these units is left in a widget: ticks, "Show me" and "Compare", when a dragged box stays. Each has tests
   in graphkit-core.
6. A test for each: a script that offers a fixed pick or a person's setting is refused; the box's settings and the
   scriptpath's open with Ctrl + right-click and change what they name; a pick made before this build is still there.
7. The scriptpath and the options have a spec, take what they are asked through the door, and tell on the channel; a
   test asks each as a script and as the hand.
8. `graphkit_core.avatar` and `graphkit_core.moving` are not imported anywhere. `widgets/guide.py` is shorter by the
   box's widget, and the fenced code in it is unchanged (compare it with the start).
9. The glossary, the three documents and the module documentation are done.
10. A report, `docs/briefs/2026-12-30-live-reviews-promoted/report.md`, for the owner, in plain words and in this order:
    what was done, by unit; what was not, and why; "Chosen without you"; changed on purpose, with pictures; tests that
    were changed; test results and rehearsal results; the nine decision texts; the nine trajectory pages; the milestone
    line; prior art; and which files would conflict with `main` today (`git merge-tree --write-tree main live-review`
    in each worktree, which changes no branch).

Then stop. The owner looks at the report and goes through a walkthrough from the worktree. Merging comes after that, on
their word, in the order graphkit-core, qt-graphkit, qt-graphkit-app. Leave this brief's status `open` until then.

## Not in this brief

- **The first refinement round after the merge:** asking about dragging; the quiet-zones switch moves to the Backstage
  window; "more about this" as the second kind of entry; a trial of the presenter's window on a second screen.
- **Retiring the agent's loose pointer and its older placing.**
- **Outside the promotion:** listening, the capture window, trigger words and spoken answers; the code renderer (D66);
  the review of proposed changes; the FreeCAD and VS Code hosts.
- **Unit 1's run** (`sequence/run.py`, one class of about 1,000 lines) is not split here.
- Running the engine's operations on the new components; joining their times to the desk's one glide.
- Comparing pictures as part of the rehearsal tool itself, and making its pictures the same from run to run (a
  message in the bottom bar, a row of the Explorer and the small form's bars vary today).
