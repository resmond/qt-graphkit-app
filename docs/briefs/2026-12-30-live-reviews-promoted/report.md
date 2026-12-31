# Report: live reviews, the speaking box and the options are promoted

2026-12-31, for the owner. Brief: `docs/briefs/2026-12-30-live-reviews-promoted.md`. Built on the branch `live-review` in the
three worktrees of the build folder. Nothing was pushed, merged or rebased, `main` was not brought in, and nothing outside the
build folder was changed. The brief's status is still `open`.

| Repository | Started from | `live-review` ends at | Commits |
|---|---|---|---|
| graphkit-core | `181f2eb` | `33e2c22` | 7 |
| qt-graphkit | `d2b3c39` | `02673dc` | 9 |
| qt-graphkit-app | `21d7727` | `a5f6b9e`, and the commit that adds this report | 8 and this one |

**After this report was written** the owner went through the walkthroughs and asked for additions on the same branch. They are
in section 12, with the commits the branches end at now. Sections 1 to 11 describe the build up to checkpoint 10 and are left
as they were written.

**In short.** All ten checkpoints are done. The three suites, ruff and the import contracts pass. The nine walkthroughs rehearse
without a failure, and their pictures are the start's but for what varies from run to run and for the four things the brief
lists under "Changed on purpose". No unit was left behind and nothing was reverted. Nothing would conflict with `main` today.

| Done when | Checked |
|---|---|
| 1 | Core 1720 passed (10 skipped, as at the start), qt-graphkit 662, the app 407. Ruff and the contracts pass in all three |
| 2 | Ten rehearsals at the end (`rehearsals/cp9` in the build folder), each without a failure. The pictures: section 6 |
| 3 | The voice said every line of every walkthrough and was heard back (section 6) |
| 4 | qt-graphkit `tests/test_live_review_source.py`: no timer, no animation, no private attribute of another object; the fence is left out by name |
| 5 | Ticks, "Show me" and "Compare", and when a dragged box stays are classes of graphkit-core with tests (section 1, units 6 to 8) |
| 6 | A test for each: the refusal (9 names), the settings of the box and of the scriptpath with Ctrl + right-click, an earlier pick that is still there |
| 7 | `mwidgets/scriptpath.yaml` and `mwidgets/options.yaml`; a test asks each through its door as a script and as the hand |
| 8 | `graphkit_core.avatar` and `.moving` are imported nowhere. `widgets/guide.py` has 1783 lines (2101 at the start), and the fenced functions have the text of the start |
| 9 | Glossary, `sequences.md`, the new `speaking-box.md`, `live-reviews.md`, and the module documentation |
| 10 | This file |

## 1. What was done, by unit

**Before the units: the patterns were extended** (checkpoint 4), since units 4 and 8 are built on them.
- A description can now say what a floating component does while it is in the way (stays in front, lets what is behind show
  through, lies behind the boxes of the graph), that it opens only when the pointer rests, for how long, and not on its own
  buttons. A bad block names the file and the word.
- "Shows through" is a term that a verb sets. The four mouse moves of what floats are four asks through the door, by the hand.
- Two kinds, each "as X, but": the *floating panel* and the *fold-out*.
- The arranger runs a share from nothing to all over a time (`arranger.run`). It stands still under a pressed mouse and is
  at its end at once with "reduced motion". Looking again many times a second is its `every`.
- The lengths are named entries of the core's design table (`LENGTHS_MS`, `LOOKS_MS`), with the values they had.
- `components.engine` and `components.operations` were not touched.

**1 Guide scripts and their run.** As they are. The reader of a script now refuses a step that offers a pick which is not
open, and an entry of a kind that is not built (section 4, point 4). The module documentation names the unit. The run
(`sequence/run.py`) was not split, as the brief says.

**2 Presenter's window.** As it is. Its card wears the look that the person chose, the same value as the box and the
scriptpath in the main window. The switch for the quiet zones is still there.

**3 Words that follow the voice.** As they are. The bars of the small form are in `speaking_box/forms.py`.

**4 Scriptpath in both windows.** The one in the main window was built again as a described component.
- It has a spec, `mwidgets/scriptpath.yaml`: hidden, strip or open; it starts as a strip; it opens when the pointer has
  rested 0.35 s, but not on Prev, Next or Done; it goes back 0.8 s after the pointer has left; it floats and begins at the
  bottom left of the graph; in the way it lets what is behind show through.
- Everything that changes it goes through one door (`PathPanel.op`) and says who it is by: the hand, a script
  (`scriptpath.show`) or the rule. A script's press counts as the person's.
- It tells on the one channel: asked, opened, closed, moved, resized, changed, stopped.
- It has no timer and no animation of its own. Place, scale and how much shows through are values set by hand until
  asked again, and "reset" asks for the default. The app keeps them under the same key as before.
- The card itself (`scriptpath.py`) is used by both windows and is as it was.

**5 Screen map.** As it is. One function was added for unit 6 (`screen_map.passes`).

**6 Speaking box.**
- The rules are a package, `graphkit_core/speaking_box/`: `stand`, `lines`, `travel`, `forms`, `referred`, `settings`.
  The old modules `avatar` and `moving` are gone, with no stand-in.
- The box's widget has a file of its own (`widgets/speaking_box.py`), and an agent's guiding uses the same one. What leads
  the box is `widgets/box_leader.py`.
- The display offers a small interface (`widgets/scene.py`): where a named target is, the room, the graph, what must be
  kept clear, the text size, whether things glide. The leader, the labels, the veil and the scriptpath use that and nothing
  private.
- The travel, the mending while a step is on and the tour are the arranger's.
- When a dragged box stays is a value of the core (`stand.Put`): set by hand and held until the work moves on.
- The agent's older placing and the loose pointer are fenced in `widgets/guide.py`, under one comment, with the text they
  had at the start.

**7 What a step refers to.** The labels and the veil are built against the same small interface. Which labels are ticked
is a class of the core (`referred.Ticks`): a tick is no gate, it stays over a pause, and a label that stands apart stays
until it is ticked.

**8 Options.**
- The rules are a package, `graphkit_core/options/`: `rounds`, `fold` (where a fold-out stands; it knows no speaking
  box), `showing` ("Show me" and "Compare", written once) and `entries` (the four kinds, as data).
- One widget for both owners (`widgets/options.py`), a described component of the kind fold-out, with the spec
  `mwidgets/options.yaml`. It draws entries: one drawer per kind, and today the kind "setting" has one.
- "Show me", "Compare" and "Settled" ask the core's class. A pick moves nothing under the hand. Unfolding is the arranger's.

**9 Rehearsal.** `script_check.py` is the entry only (51 lines), with every option as before. The tool, the play-pen and
the stand-in are modules of `qt_graphkit_app/rehearsal/`, and there is one check per unit in `rehearsal/checks/`: the box,
its lines, the labels, the options, the scriptpath and its fold, dragging, the mouse moves, the voice. The checks ask
through public names. Every sentence a check can say was compared with the file at the start: the same, one for one.

**The picks** (checkpoint 2), through all units:

| End | Picks | Where |
|---|---|---|
| Open | pace, distance to the side, distance above or below | Still offered in rounds when a step names them |
| Fixed | where the line leaves, the bracket's width, what lies behind a see-through panel, the small form's size | Constants beside their rule (`START`, `SPAN`, `BLUR`, `SIZE`). The other options and their code are gone. Nothing of the strip colours that were not picked is left |
| A person's setting | how the box moves, where a line ends, what the small form shows, the look; for the scriptpath: a panel in the way, the look | Reached with Ctrl + right-click on the box or on the scriptpath. Kept where the picks were kept, under the same names |

**Formalised** (checkpoint 9): the glossary has a section "Live reviews" with every term the brief lists and what each is
not called; "sidecar" is said at both places; "provisional" is off the settled terms. `sequences.md` says what is so.
`speaking-box.md` is new, and says that dragging is not yet reviewed. Every command and name in `live-reviews.md` was
checked against the code.

## 2. What was not, and why

Nothing of the ten checkpoints was left out, no unit was left at an earlier commit, and no rehearsal is owed.

**Left as it is, as the brief says:** `docs/decisions.md` (the texts are in section 7); the engine's operations on the new
components; joining the lengths to the desk's one glide; splitting the run; the agent's loose pointer and older placing.

**Found on the way and not mended, since it would change what is seen:**
1. **The blur is missing for up to 0.4 s after a pick of the depth.** The old fade began with a step that threw the
   blurred picture away just after it was made. It is kept, so that the pictures are the start's. Mending it is one line.
2. **The title of the step `frame-ball` is still "A ball on the frame",** though the line now ends in a bracket there.
   Titles are on every picture of that walkthrough.

**Not ours, for you to know:** two tests of the core failed once each while all three suites ran at the same time, passed
three times alone, and passed in the next whole run: `test_sidecar.py::test_the_bridge_restarts_a_core_on_older_code`
(it starts and stops a process) and `test_capture.py::test_discard_empties_the_line_and_then_puts_the_window_away` (a
deadline of its own). The two tests of `test_channel_and_arranger.py` that the brief names did not fail.

## 3. Chosen without you

Each was the nearest to how it acted, and is easy to undo.

**Names (checkpoints 1 and 7)**
1. `AvatarFace` (unit 3) and the display's verb `callout()` keep their names. The brief takes the old names out of units
   4, 6, 7 and 8 only.
2. The object names in style sheets stay ("guide-callout", "guide-options"). The rehearsal prints them in its failure
   words, which must stay the same.
3. The fence is a class of its own, `OwnGuiding`, which the display inherits, right after `Pointer`. So all of it is
   together under one comment. The old names `callout_box` and `avatar` are properties in there.

**The picks (checkpoint 2)**
4. The look is one value for the box with its lines and labels, the scriptpath in the main window and the card in the
   presenter's window.
5. The box's settings fold out in the same place as a step's picks, instead of them while they are open. Ctrl +
   right-click again folds them away and the step's picks are back. A new step closes them. They have "Show me" and
   "Compare the last two", and no "Settled".
6. `ends-and-depth`, step `frame-ball`: the words now say that the line ends in a bracket, since that is what was chosen.
7. `folds-and-places`, step `drag-the-box`: "its options" became "its options too where a step has some".
8. A name that is no spread of ours (another host's) is still refused only when its step is reached, as before.
9. Kept picks of the four fixed spreads are ignored, and leave the file at the next write.
10. The scriptpath's own spread (`DEPTH`) stays in `see_through.py`, where the brief names it; `speaking_box/settings.py`
    lists it with the scriptpath's settings.

**The scriptpath (checkpoint 5)**
11. **A pinned scriptpath is the person's until they let it go.** An agent's ask to fold or hide it is refused with the
    line of D89. Before, an agent that pressed the switch hid it.
12. When a script is over, the host tells the panel (`over()`). That is no ask.
13. It tells of three more events than the brief names: moved, resized, changed. The app keeps its state by them.
14. The spec's `register` holds what a description has no word for: beside the graph, 46 em wide, text at 0.8.
15. `arranger.run` begins with its first step at once, as the widgets' own animations did (section 2, point 1).

**The options (checkpoint 6)**
16. On the channel they are "options" (the box's) and "scriptpath options".
17. What was asked of them is held until the work moves on: a step is over, or the scriptpath folds.
18. `Options.changed` and `Options.resets` stay signals to their owner. They are no events for others.
19. An entry of a kind without a drawer fails when it is filled. The reader of a script refuses it long before.

**The box and the labels (checkpoint 7)**
20. `widgets/guide.py` is checked by the source test too, with the fence left out by name. So the display's own waits
    moved to the arranger as well. The loose pointer keeps its own animation, inside the fence.
21. The veil's fade and the light's flash follow "reduced motion" too, since they are the arranger's now.
22. What the arranger runs stands still under a pressed mouse. That holds for the box's travel and its tour too.

**The rehearsal (checkpoint 8)**
23. `script_check.py` keeps no stand-in names for what moved: it has `main` and the words of `--help`.
24. `said_by_the_voice` is in `checks/voice.py`, and `fold_that_fails` in `checks/scriptpath.py`.

**How the pictures were compared**
25. From checkpoint 3 on, the four changed walkthroughs were compared with four runs of the code of checkpoint 2, since
    their steps differ from the start's on purpose. The other five were compared with the start throughout.
26. The comparing tool of the build folder now matches pictures by step and kind, not by number, and leaves out two
    more things that vary: the timer when it gets a figure wider, and the Explorer's share of a wider screen.
27. The pictures below are taken just after a step is asked, so that the voice's name is on none of them. The picture of
    the box's settings was made hidden by a small tool of the build folder, since no walkthrough opens them.

## 4. Changed on purpose, with pictures

In each pair the start is on the left and the end is on the right, cut to where the two differ.

### 1. A step no longer offers a pick that is fixed or a person's setting

Ten steps of four walkthroughs. What follows from it and is in the pictures too:
- the pictures of the options at those steps are not made any more (52 of them);
- where the options are gone, the box may stand elsewhere, since it has more room;
- the presenter's window at the step before shows the new words under "Next";
- the scriptpath's own options show the look where they showed "What lies behind it".

**`how-it-moves`, step `which-way`** (the way is a person's setting)
![which-way](pictures/how-it-moves-which-way.png)

**`how-it-moves`, step `through-it`** (blurred is fixed), with the box dragged
![through-it](pictures/how-it-moves-through-it.png)

**The scriptpath's own options,** at the same step
![the scriptpath's options](pictures/scriptpath-its-options.png)

**`ends-and-depth`, step `frame-ball`** (the end is a person's setting; the two distances and the pace are still asked)
![frame-ball](pictures/ends-and-depth-frame-ball.png)

**`ends-and-depth`, step `three-depths`** (the depth is a person's setting, blurred is fixed)
![three-depths](pictures/ends-and-depth-three-depths.png)

**`folds-and-places`, step `drag-the-box`** (the end)
![drag-the-box](pictures/folds-and-places-drag-the-box.png)

**`folds-and-places`, step `bar-and-box`** (the depth)
![bar-and-box](pictures/folds-and-places-bar-and-box.png)

**`folds-and-places`, step `small-form`** (its size is fixed, what it shows is a person's setting)
![small-form](pictures/folds-and-places-small-form.png)

**`lines-and-labels`, step `where-a-line-leaves`** (fixed)
![where-a-line-leaves](pictures/lines-and-labels-where-a-line-leaves.png)

**`lines-and-labels`, step `bracket-from-above`** (fixed)
![bracket-from-above](pictures/lines-and-labels-bracket-from-above.png)

**`lines-and-labels`, step `drag-it-around`** (both fixed)
![drag-it-around](pictures/lines-and-labels-drag-it-around.png)

### 2. Ctrl + right-click on the box opens its settings, and the look can be chosen

New, so there is no picture of the start. At `how-it-moves`, step `which-way`:

![the box's settings](pictures/box-settings.png)

### 3. With "reduced motion" nothing glides, unfolds or fades

No picture shows it: a rehearsal runs with motion on. With the setting, the box is at its place at once, the options are
open at once, and the scriptpath is folded, open or see-through at once. The veil and the light follow it too (section 3,
point 21). Test: qt-graphkit `test_with_reduced_motion_the_options_and_the_scriptpath_do_not_unfold_or_fade`, and the
arranger's own tests.

### 4. A script that offers such a pick, or names a kind of entry that is not built, is refused when read

With the file, the step and the reason:

    walk.toml: step try: options: 'way' is a person's setting, and no step offers it any more
    walk.toml: step try: options: 'blur' is fixed, and no step offers it any more
    walk.toml: step try: options: an entry of the kind 'more' is not built yet

## 5. Tests that were changed

No test was weakened. New tests are not listed here; the suites grew by 50, 34 and 1.

**Because what they name moved or was renamed**

| Repository | Test files | What changed |
|---|---|---|
| graphkit-core | `test_avatar.py`, `test_moving.py`, part of `test_screen_map.py` | Split, one file per module: `test_speaking_box_{lines,stand,travel,forms,referred,settings}.py`, `test_options_{rounds,fold}.py`, `test_see_through.py`. The two tests of the fold call `options.fold.fold` with its new arguments |
| graphkit-core | `test_components_describe.py` | The test that loads every spec of the app accepts a file with a block of its own |
| qt-graphkit | `test_avatar.py` | Renamed `test_box_leader.py`; `box._fit()` is `box.fit()` |
| qt-graphkit and the app | `conftest.py`, and the tests that use the box | `Callout` is `SpeakingBox`, now from `widgets.speaking_box`; `callout_box` is `speaking_box`; `.avatar` is `.leader` |
| qt-graphkit | `test_options.py`, `test_box_lines.py` | `referred.bubble` is `referred.options`; `panel.turn(True)` is an ask through the door; `panel._timer.stop()` is `panel.watch(False)`; the signals `floated` and `done` are what it tells on the channel; `panel.reset()` is the ask "reset"; `panel._compared()` is `panel.options.end()`; `d.leader._nodes` is `d.nodes` |
| qt-graphkit | `test_options.py` | A mouse that was only pressed is now let go, in 8 places: a held mouse holds still what the arranger runs |
| qt-graphkit | `tests/styling_baseline.json` | The box's literals are counted in `speaking_box.py`, not in `guide.py`. The totals are the same |
| the app | `test_live_review.py` | `panel.turn(True)` is an ask through the door |
| the app | `test_live_review.py`, `test_cues.py`, `test_presenting.py`, `test_scripts.py`, `test_script_check_voices.py` | They import from `qt_graphkit_app.rehearsal` what they took from `script_check` |

**Because of "Changed on purpose", point 1** (a fixed pick has no other options, a person's setting is not offered by a step)

| Repository | Test file | What changed |
|---|---|---|
| graphkit-core | `test_speaking_box_lines.py` | Corners only, side middles only and the half bracket are gone. One test was deleted with them: `test_from_corners_only_or_middles_only_it_is_the_best_of_those` |
| graphkit-core | `test_speaking_box_stand.py`, `test_speaking_box_referred.py` | They no longer pass where the line leaves |
| graphkit-core | `test_speaking_box_settings.py` | The small form's size is a constant |
| graphkit-core | `test_options_rounds.py` | "A settled one makes room" uses the distance to the side where it used the end |
| qt-graphkit | `test_box_lines.py` | Its script offers the two distances; the half bracket is gone; "leaves where the person picked" is now "where it is cleanest, and a pick moves nothing" |
| qt-graphkit | `test_options.py` | Its script offers pace and distance; the way and what the small form shows are reached through the box's settings; blurred and the small form's size are gone; the scriptpath's options are the depth and the look |

## 6. Test results and rehearsal results

**The suites** at the end of each checkpoint, all passed (the core's 10 skipped tests are skipped at the start too):

| Checkpoint | graphkit-core | qt-graphkit | qt-graphkit-app |
|---|---|---|---|
| Start, 0 and 1 | 1670 | 628 | 406 |
| 2 | 1684 | 629 | 407 |
| 3 | 1708 | 629 | 407 |
| 4 | 1720 | 634 | 407 |
| 5 | 1720 | 637 | 407 |
| 6 | 1720 | 641 | 407 |
| 7, 8, 9 and with this report | 1720 | 662 | 407 |

`ruff format`, `ruff check` and `lint-imports` passed before every commit. The core has two new import contracts:
`options` imports nothing of `speaking_box`; `speaking_box` imports no store, no tool and nothing of `sequence`.

**The rehearsals.** At the end of every checkpoint the nine walkthroughs were rehearsed at 2560x1440 and
`lines-and-labels` also at 3440x1440: ten runs, hidden, with the voice. All ten passed every time. The speech server
answered every time, so none is owed. Eleven whole sets and four part sets were made, and none was deleted.

**The voice,** in the last set: it said every line of every walkthrough (127 lines in the ten runs), every line can be
followed word by word, and every line was heard back within the rule (nine words in ten). Five lines were not heard back
word for word. Four of them are the same as at the start. The fifth is a new line of `folds-and-places`, where "Control"
was heard as "Ctrl".

**The pictures.** What the comparison still reported was looked at, picture by picture, at every checkpoint:

| Checkpoint | Reported | What it was |
|---|---|---|
| 0 | `clear-links` 22 to 28 | A few pixels at the dots where links meet the ports. The code was the start's: it varies |
| 1 | `clear-links` 22 to 36; `folds-and-places` small-form-larger; `how-it-moves` 07 to 16 | Port dots; the small form's bars; a row of the Explorer stood at the bottom in this run, so a label changed sides. Three more runs of the same code: two were the start's |
| 2 | 296 pictures differ and 52 are gone, in the four changed walkthroughs; 0 in the other five | All of it under "Changed on purpose", point 1, by the kinds listed in section 4 |
| 3 | `folds-and-places` small-form-larger | The bars |
| 4 | `clear-links` 22 to 36 and 61 to 73; two `-after` pictures; `lines-and-labels` 01 to 06; the wide run 07 to 09 | Port dots; the timer, one figure wider after ten minutes; the folded bar firm or see-through; a dotted focus frame; the ring around a row of the Explorer on the wide screen. No widget changed in this checkpoint |
| 5 | The `-depth-gives` pictures, 32,000 to 37,000 pixels | **Mended before the commit** (section 2, point 1): the panel was blurred where the start shows it sharp. After that: port dots, the bars, and the folded bar caught on its way |
| 6 | `folds-and-places` small-form-larger; `how-it-moves` 44 to 48 | The bars; the folded bar firm or see-through |
| 7 | `clear-links` 22 to 36 and 47 to 60; two more | Port dots; 41 pixels at a link's label; the folded bar; the bars |
| 8 | `clear-links`; `ends-and-depth` 01 to 06 and 53; `folds-and-places` 42 to 46 and 66 | Port dots and a link's label; the dotted focus frame; the folded bar; the bars |
| 9 | `clear-links` 22 to 36; `folds-and-places` 66; `how-it-moves` 58 | Port dots; the bars; the folded bar |

So, but for checkpoint 2's changes on purpose, the only picture that ever differed because of the build was the one of
checkpoint 5, and it was mended. What varies by itself is written down in the build folder (`baseline/NOISE.txt`).

## 7. The nine decision texts

In the form of `docs/decisions.md`, one per unit, each the end state. They get their numbers at the merge; here they are
"unit 1" to "unit 9". D95 is not about live reviews and is not touched by any of them.

"Decided by the owner" holds only what the brief, the card of the promotion or the earlier decisions say you decided.
What grew while building is under "How".

### D__. Guide scripts and their run (unit 1)

**Context.** D49 proposed sequences and guide scripts, and D93 made every live review a rehearsed guide script. Both were
tried in nine walkthroughs.

**Decided by the owner.**
- **D49 is accepted as proposed,** all eight points. An agent does not ask for the lead while a script runs: the person
  leaves the script first.
- **Every live review is a guide script,** rehearsed before the person is asked. Each step says what should be seen to
  change. Detours are noticed, with the way back. The answers are typed in the presenter's window.
- **A step offers only picks that are still open.** A script that offers a fixed pick or a person's setting is refused
  when it is read, with the file, the step and the reason.
- **A step's `options` are entries.** Four kinds are defined as data: a setting; an offered answer, with room for a
  comment; "more about this"; a jump to a document, a view or another script. Only settings are built; naming another
  kind is refused with "not built yet".
- **Three modes are named and nothing is built for them:** review, tutoring, rehearsal.

**How.** graphkit-core `sequence/` (the script, the run, the track) and `options/entries.py`.

**What it does not do.** Only four ways of getting lost are noticed. The run is one class and is not split yet.

**Takes the place of** D49 (no longer proposed) and D93 (no longer provisional). **Amends** D105, point 5: a pick that is
not open is refused when the script is read, not when its step is reached.

### D__. The presenter's window (unit 2)

**Context.** D49 proposed it; D96 and D100 shaped it in live reviews.

**Decided by the owner.**
- **It is for the second screen** and is never drawn on the main window: the scriptpath, the present step with its words,
  what comes next, the voice's words, the time, the answer box. It has no button for a verdict.
- **One thing is amber at a time:** the words while they are read, then what is to be done or the question with its
  answer box, then the button that goes on.
- **A large button goes on, and so does the space bar,** except in the answer box. The button does not hurry who types,
  and saves first while something typed is not saved. "Clear comment" empties the box.
- **A step with a question stands in the person's lane.**
- **The switch for the quiet zones is here for now.**

**How.** graphkit-core `sequence/presenting.py` (the attention, the button's times); qt-graphkit `widgets/presenter.py`;
the host opens it. Its card wears the look the person chose, the same as the box (chosen in the build: section 3,
point 4). There are no radio buttons for it.

**What it does not do.** It was not tried on a real second screen yet.

**Takes the place of** D49, point 4, D96 and D100. **Amends** D99 and D103: the look is a person's setting, reached from
the options of the box or of the scriptpath.

### D__. Words that follow the voice (unit 3)

**Context.** D98 to D102 grew this in five steps.

**Decided by the owner.**
- **The emphasis glides with the voice:** the next word rises, the heard one is strongest, and three behind it sink.
- **The voice's own words glide in the box in the main window,** where the eye belongs. In the presenter's window they
  are smaller, for reference.
- **The box says who speaks, and a mark moves with the voice.**
- **Amber is only for where to look.**

**How.** graphkit-core `talk/` (timing, emphasis, loudness) and `speaking_box/forms.py` (the bars of the small form).
qt-graphkit `widgets/spoken.py` and `voice_mark.py`. Letters are thickened where they stand, so no line shifts. A voice
that tells no word times is followed sentence by sentence.

**What it does not do.** The delay of a loudspeaker is set by hand, not measured.

**Takes the place of** D98, D99 (the emphasis), D100 (the strengths), D101 and D102.

### D__. The scriptpath in both windows (unit 4)

**Context.** D97 made the top of the presenter's window one card; D105 to D107 put it into the main window, let it show
through, and folded it. There it was built beside the component patterns (D88 to D90).

**Decided by the owner.**
- **One card, the scriptpath,** in both windows: a title bar, two lanes (the voice's and the person's), the names of the
  steps, the moves in a box of their own. The strip is blue.
- **In the main window it is a described component** of the kind floating panel. It has three levels: hidden, a narrow
  bar (icon, "step 3 [12]", Prev, Next, Done), and open. It begins as the bar.
- **A resting pointer opens it,** not one that passes by. It folds when the pointer has left. A click on free ground
  pins it open; the icon folds it.
- **In the way, it lets what is behind show through, blurred.** "Always in front" and "behind the boxes of the graph" are
  a person's setting.
- **One set of mouse moves for what floats:** drag places it, Ctrl + wheel scales it, Alt + wheel sets how much shows
  through, Ctrl + right-click shows its options.

**How.** The spec is the host's (`mwidgets/scriptpath.yaml`). qt-graphkit `widgets/path_panel.py` goes by it, with
`path_bar.py` and the card `scriptpath.py`. The rules are graphkit-core's (`floating`, `see_through`). Each mouse move is
an ask through its one door, by the hand. It tells on the one channel, has no timer of its own, and what the person set
is a value set by hand until asked again. The pointer rests 0.35 s before it opens, and not on Prev, Next or Done; it
folds 0.8 s after the pointer has left. Done leaves the script, which can be taken up again. It begins at the bottom
left of the graph.

**What it does not do.** The engine's operations do not run on it. Its lengths are its own, not the desk's one glide.

**Takes the place of** D97, D99 (the lanes and the looks), D100 (the control bar), D104 and D105 (the strip's colour, the
scriptpath in the main window), D106 (the mouse moves and the depths) and D107 (the fold). **Amends** D88 to D90: a
description can say what a component does in the way and that it opens on a resting pointer.

### D__. The screen map (unit 5)

**Context.** D103 made a map of the window part of the architecture.

**Decided by the owner.**
- **A map of the window is part of the architecture:** panels, elements, what is in focus and in scope, and the quiet
  zones. It is used wherever it gives value, and its limits are mended as they are met.
- **The layer that shows the quiet zones stays.** Its switch is in the presenter's window for now.

**How.** graphkit-core `screen_map.py`, with no toolkit. The display measures the window anew at each step.

**What it does not do.** It is of one window. A target under a card is not noticed. Quiet zones are the largest free
rectangles on a grid; tiling was never compared with that.

**Takes the place of** D103, as far as it is about the map.

### D__. The speaking box (unit 6)

**Context.** D101 to D108 grew the box in live reviews, each amending the last.

**Decided by the owner.**
- **One name: the speaking box.** It goes along with a script from step to step, never while the person reads, and
  covers nothing in scope. It holds the explanation; the question stands in the presenter's window.
- **It stands at a corner around its target,** the one that faces away from the window's edges, at two distances: to the
  side and above or below.
- **Its line leaves where it is cleanest,** of eight places, and meets a side sooner than the top or bottom. A bracket
  above or below lies along the whole width. Both are fixed.
- **The person can shrink it** to a face and a few bars that move with the voice. Its size is fixed.
- **Still open, and offered in rounds:** the pace (0.45 times as long) and the two distances (1.5 and 0.75 inch).
- **A person's settings,** opened with Ctrl + right-click on the box: how it moves (the line first), where its line ends
  (a bracket), what the small form shows (face and bars), and the look (rich).
- **It can be dragged,** and stays where it was put until the next step. This is as built and not yet reviewed.
- **Scripts only.** An agent's own guiding keeps its loose pointer and its older placing. That code is fenced, not
  promoted, and first to retire.

**How.** The rules are graphkit-core's package `speaking_box/`, one module per thing: `stand`, `lines`, `travel`,
`forms`, `settings`. In qt-graphkit the box is `widgets/speaking_box.py`, and `widgets/box_leader.py` leads it against a
small interface of the display (`widgets/scene.py`). Its travel is the arranger's.

**What it does not do.** It has no spec: it stays a part of the guide's display. The weights of its placing were tuned
against rehearsal pictures and are not decided one by one.

**Takes the place of** D103 (the box), D105 (pace and way), D106 (the ends), D107 (two distances, dragging) and D108 (the
lines), and of D101 and D102 as far as they name the box.

### D__. What a step refers to (unit 7)

**Context.** D104 to D108 added labels for what a step refers to beside its main target, and dimmed the rest as a trial.

**Decided by the owner.**
- **A secondary target has a label close against the box,** with its own line. There are three kinds: with the main
  target; equal ones in its place, numbered and strong; standing apart, calm and dotted.
- **A check box only where it is needed.** A tick means "got it": label and line go. A label that stands apart stays
  from step to step until it is ticked.
- **What is not referred to is dimmed.** This is a rule, no longer a trial. A script can turn it down or off for a step.
- **All of a graph has a frame around its nodes.**
- **Labels have their places before the options,** each on the side of its own target.

**How.** graphkit-core `speaking_box/referred.py` (the kinds, where labels stand, what is dimmed, which are ticked).
qt-graphkit `widgets/referred.py` and `pointing.py` (the veil, the frame, the lines). A tick is no gate, and what was
ticked stays ticked over a pause. A step has at most three labels. Without a word of the script the rest is dimmed by 0.3.

**What it does not do.** The second use of a check box, choosing things, is not built.

**Takes the place of** D104, and of D105 to D108 as far as they are about labels.

### D__. Options (unit 8)

**Context.** D103 found a look in rounds; D105 and D106 put that into options that fold out of the box.

**Decided by the owner.**
- **Options fold out of what they belong to:** the speaking box or the scriptpath. One kind of component for both.
- **What is still being found out is asked in rounds,** when a step names it. After "Show me" there is a new range
  around the pick. "Settled" closes one and brings in the next. The last two picks can be compared.
- **Each pick has one of three ends:** open, fixed, or a person's setting.
- **They hold entries of four kinds;** settings are built.

**How.** graphkit-core's package `options/`: `rounds` (spreads and what is picked), `fold` (where it stands), `showing`
("Show me" and "Compare", once for both owners), `entries`. qt-graphkit `widgets/options.py`, a described component of
the kind fold-out with the host's spec (`mwidgets/options.yaml`). The host keeps the picks. A pick moves nothing
under the hand. A person's settings have "Show me" and "Compare", and no "Settled".

**What it does not do.** No answers, no "more about this", no jumps yet.

**Takes the place of** D105 (the bubble) and D106 (the rounds), and of D103, D107 and D108 as far as they are about
options. **Amends** D88: the kind fold-out.

### D__. The rehearsal (unit 9)

**Context.** D93 and D94 made the rehearsal the check before a person is asked. One check was added per round of
reviews, in one tool.

**Decided by the owner.**
- **A live review is rehearsed** at the size of the person's screen, hidden, by a stand-in, in a play-pen only.
- **It checks the voice:** every line is recorded ahead, said by the chosen voice, and heard back.
- **One check per unit:** the box, its lines, the labels, the options, the scriptpath and its fold, dragging, the mouse
  moves, the voice. A check asks only what a component offers in public.

**How.** The app's package `rehearsal/` (the tool, the play-pen, the stand-in, `checks/`); `python -m
qt_graphkit_app.script_check` starts it as before. The rules of the voice check are graphkit-core's (`talk/proof.py`).

**What it does not do.** It sees that something changed, not that it is the right thing: somebody looks at the pictures.
It does not compare pictures, and they are not the same from run to run. It needs KWin for the invisible desktop.

**Takes the place of** D94, and of the rehearsal's part in D93, D101, D103, D104 and D108.

## 8. The nine trajectory pages

### 1 Guide scripts and their run
- **What it is.** A file of steps that a guide follows, shown to a person or run hidden as a check; and the run that
  steps, pauses, notices detours and tests.
- **Firm.** The script's shape and its names. What a step expects to change. The four detours. That a step offers open
  picks only. The four kinds of entry, as data.
- **Still found out.** Which other ways of getting lost matter. What tutoring needs of a script beyond a review.
- **Named to go.** Nothing.
- **Next step.** "More about this" as the second kind of entry that is built. Later: the run is split.

### 2 Presenter's window
- **What it is.** A window for the second screen, for the one who presents: the scriptpath, the words, what comes
  next, the answer box, the button that goes on.
- **Firm.** One amber thing at a time. The large button and the space bar. How the button waits for who types.
- **Still found out.** How it does on a real second screen.
- **Named to go.** The switch for the quiet zones moves to the Backstage window.
- **Next step.** The trial on a second screen.

### 3 Words that follow the voice
- **What it is.** The words light up as the voice says them, in the box and in the presenter's window, with a mark that
  moves with the voice.
- **Firm.** The gliding emphasis and its strengths. The main window is where the words are large. Amber only for where
  to look.
- **Still found out.** The delay of a loudspeaker, which is set by hand.
- **Named to go.** Nothing. `AvatarFace` is the last class named after the avatar (section 3, point 1).
- **Next step.** None planned.

### 4 Scriptpath in both windows
- **What it is.** The card with the steps of a script and the moves. In the main window it floats over the graph,
  folds to a bar and lets the graph show through.
- **Firm.** The card. The fold and what opens it. The four mouse moves. That it is a described component with one door.
- **Still found out.** Whether other floating windows get the same mouse moves. Whether its lengths join the desk's
  one glide. Whether the engine's operations should run on it.
- **Named to go.** Nothing.
- **Next step.** A second floating component on the same kind, when one is wanted.

### 5 Screen map
- **What it is.** A map of the window with no toolkit: panels, elements, what is in scope, and the quiet zones where
  something may stand.
- **Firm.** That there is one, and that the box and the labels are placed by it.
- **Still found out.** How the quiet zones are best found (free rectangles on a grid today). Targets under a card.
  More than one window.
- **Named to go.** Nothing.
- **Next step.** Mend a limit when one is met.

### 6 Speaking box
- **What it is.** The box that goes along with a script: it stands beside what is spoken of, points at it with a line,
  holds the words, and can shrink.
- **Firm.** Where it stands and how its line runs. The line first, a bracket at its end, the small form. Its settings
  with Ctrl + right-click.
- **Still found out.** The pace and the two distances, in rounds. Dragging, which nobody has reviewed. The weights of
  its placing.
- **Named to go.** The agent's loose pointer and its older placing, which are fenced in `widgets/guide.py`.
- **Next step.** Ask about dragging in the first refinement round.

### 7 What a step refers to
- **What it is.** Labels for what a step refers to beside its main target, a frame around a large target, and a veil
  over the rest.
- **Firm.** The three kinds of label. What a tick means. Dimming as a rule. Labels before options.
- **Still found out.** How many labels a step can carry (three today). The second use of a check box.
- **Named to go.** Nothing.
- **Next step.** Build the choosing check box when a query needs it.

### 8 Options
- **What it is.** What a person can choose about the thing the options fold out of: a step's open picks in rounds, and
  the settings of the box or of the scriptpath.
- **Firm.** Rounds, "Show me", "Compare", "Settled". The three ends of a pick. One component for both owners. The data
  shape of four kinds of entry.
- **Still found out.** How an answer, "more about this" and a jump look and act.
- **Named to go.** Nothing.
- **Next step.** "More about this", first as the rest of the step's explanation.

### 9 Rehearsal
- **What it is.** A script run hidden by a stand-in at the size of the person's screen, with the voice, checking each
  unit at each step and taking pictures.
- **Firm.** That every live review is rehearsed first. One check per unit, through public names. The voice is heard
  back.
- **Still found out.** Comparing pictures as part of the tool. Making the pictures the same from run to run: a message
  in the bottom bar, a row of the Explorer, the small form's bars, the folded bar and the ports' dots vary today.
- **Named to go.** Nothing.
- **Next step.** Bring the picture comparison of this build into the tool.

## 9. The milestone line

For the programme's roadmap, in the form of its table:

    | **Live reviews** | in-progress | A live review is a rehearsed guide script with a presenter's window, a speaking box and options; the code is on the main branches, on the component patterns, and the owner has gone through a walkthrough from it. | | graphkit-core, qt-graphkit, qt-graphkit-app | qt-graphkit `docs/speaking-box.md`, `docs/sequences.md`; qt-graphkit-app `docs/live-reviews.md` |

"Comes after" is left empty: it is for you to say which milestone it follows. It is reached at the merge.

## 10. Prior art

Searched on the web with general words only, nothing of this project. What these things are called elsewhere:

| Ours | Elsewhere | Where the name is used |
|---|---|---|
| Live review, walkthrough | *Product tour*, *guided tour*, *interactive walkthrough*, *onboarding flow* | Tools that lay a tour over a web application |
| Speaking box, label | *Tooltip*, *hotspot*, *coach mark*, *callout* | The same tools, and interface guidelines |
| Veil | *Spotlight*, *scrim*, *backdrop*, *overlay* | The same tools; "scrim" in design guidelines |
| Presenter's window | *Presenter view*, with *speaker notes* | Presentation programs |
| Rehearsal | *Rehearse timings* | Presentation programs: practising a talk |
| Words that follow the voice | *Read-along*, *read aloud*, *synchronized narration*, *media overlays*, *karaoke-style highlighting* | E-books and their standards |
| The times of the words | *Speech marks*, *word boundary* events, *word timestamps* | Speech services |
| Options in rounds | *Checklist*, *survey* | Tour tools ask with these; none was found that asks in rounds |

**Names that collide with ours:**
1. **Walkthrough** and **tour** mean a tour for onboarding a new user. Ours reviews something with its maker.
2. **Presenter view** is the usual name for our presenter's window. It is no collision, but the nearer word.
3. **Spotlight** is the usual name for what our veil does. Ours is named after what is dimmed.
4. **Speech marks** are also quotation marks. We say "the times of the words".
5. **Quiet zone** is the clear margin around a barcode.
6. **Label** is also a kind of node in a graph database, and a toolkit's text widget.
7. **Frame** is also a toolkit's border widget and a frame of an animation.
8. **Tick** is also a beat of a clock or a timer.
9. **Spread** has meanings in statistics and in finance.
10. **Scriptpath** reads like "script path", the path of a script file.
11. **Small form** is near "small form factor", a size of computer.
12. **Lane** is near "swimlane" in process diagrams, which is close to what ours means.
13. **Rehearsal** elsewhere is a person practising. Ours is a check that a stand-in runs.
14. **Stand-in** is near "stub" and "mock" in testing. Ours plays the person, not a part of the program.

None of these was changed. The glossary says for each term what it is not called.

## 11. Which files would conflict with `main` today

None. `git merge-tree --write-tree main live-review` ends without a conflict in each of the three worktrees. `main` has no
commit that `live-review` lacks, in any of the three, so each merge would be a fast-forward today.

The order of merging is graphkit-core, qt-graphkit, qt-graphkit-app, on your word, after you have gone through a
walkthrough from the worktree as `docs/live-reviews.md` says.

## 12. After the report: what was added on the owner's word (2026-12-31)

The owner went through five walkthroughs from the worktrees (`how-it-moves`, `folds-and-places`, `ends-and-depth`,
`lines-and-labels` as a repeat pass, and the new `box-by-itself` in one window) and asked for the additions below, on this
branch. They change behaviour, which the brief had kept the same; each was read back to the owner or asked in a dialog first.
Nothing was pushed, merged or rebased, and the brief's status is still `open`.

| Repository | `live-review` ends at | Commits since the report |
|---|---|---|
| graphkit-core | `7a2d0be` | 4 |
| qt-graphkit | `c4c1558` | 5 |
| qt-graphkit-app | the last commit that changes this section | 6 and that one |

### What was added

1. **A guide script is told for a level and a pass** (`graphkit_core.sequence.telling`).
   - *The comprehension level* has four names: `pleb`, `able-seaman`, `journeyman`, `shipwright`. A script says for whom it
     was written (`level = "..."`), and whoever runs it says who is there (`--level`). Nothing follows from either yet: they
     are labelled so that rules can be written for them.
   - *The pass* is `first` or `repeat`, and the context above the script says which (`--pass`). A script marks what only a
     first pass says with `<first>...</first>`, in `text`, `spoken`, `spoken_more` and its own `about` and `spoken`. On a
     repeat those parts are left out, with the cues whose words went with them.
   - *Explain again* is a button in the speaking box at a step that left something out. It says the step once more in all
     its words, and the step keeps them for the rest of the walkthrough.
   - The nine walkthroughs mark their explaining sentences. As a first pass each says exactly what it said before; as a
     repeat `lines-and-labels`, for one, says 271 words where a first pass says 571.
2. **The speaking box has a menu** (its "⋯": beside the voice's name, in the small form, and in the last row where no voice
   speaks). It lists the three picks that are still open, marks those the step is about, and has "Show quiet zones". What
   the person chooses folds out and stays from step to step, until they choose it again or press Settled. **A step folds
   nothing out by itself any more:** `options = [...]` now only names the picks a step is about.
3. **An option says what it does:** "33% quicker", "as it began", "67% slower" (against the pace it began with), "1.5 inch
   to the side", "0.75 inch above or below".
4. **The lines are calm while the box moves** (`travel.course`). The lines of the step before go at once, only the target
   is lit on the way, and the line comes out to the target once the box stands, in the last quarter of the time. "Line
   first" is kept as a name and goes as "Glides" does. A box that is small on its way has its line when it opens, as before.
5. **The speaking box takes the answers** where no presenter's window has the question (`speaking_box.notes`,
   `widgets.script_notes`). Under the question is one line that is not in use until it is clicked, then three. The line
   below the typed one stays empty, and the Clear button stands in it. While an answer is typed the box is twice as wide,
   it stays where it is, and the script waits: the voice stops and nothing goes on by itself, until Enter, or until the
   box is emptied or left. Enter keeps the answer: the box is emptied, one line again at its own width, and says "Saved".
   A click takes it up for another note, empty and without that word. Every note is kept, and the last one is the answer
   that counts. Going on keeps what was typed and not kept.
6. **A walkthrough can be presented in one window** (`script_check --one-window`): no presenter's window, the scriptpath in
   the main window, and the start asked there.
7. **A tenth walkthrough, "The box by itself"** (`examples/speaking-box/scripts/box-by-itself.toml`), tries the menu, the
   calm lines, the quiet zones and the answer box. Eight steps of four older walkthroughs say to press the three dots.
8. **The arranger resumes only a glide that it paused.** A glide that began between a press of the mouse and its release
   gave a Qt warning; it showed with the new menu and answer box.
9. **Every switch for the quiet zones says the same:** the menu of the box and the tick in the presenter's window.
10. **A rehearsal looks for "Explain again"** at each step: the box offers it where a repeat pass left something out, and
    nowhere else.

### Changed on purpose, with pictures

The pictures of every walkthrough differ from the start's now, as they must: the menu button is in the box, no options stand
at a step unless they were chosen, the options have other words, and eight steps have other text. A sample was looked at, not
each picture. Three pictures of what no rehearsal shows (the box without the presenter's window):

![The menu button in the last row of the box, and the pace folded out from it with its new words](pictures/after-the-menu-and-a-pick.png)

![The answer box while an answer is typed: three lines, the lowest one empty with Clear in it, and the box twice as wide](pictures/after-the-answer-box-typing.png)

![After Enter: the answer box is one line again and says Saved](pictures/after-the-answer-box-saved.png)

### Tests that were changed, and why

| Repository | Test | What changed | Why |
|---|---|---|---|
| graphkit-core | `test_speaking_box_travel.py`, the top speed | measured on the way `small`; the other ways are checked to take that time and the line's share | the line comes out after the move, and has its share of the time |
| graphkit-core | the same file, "each way begins here and ends there" | no longer expects the line to go ahead in "line first" | "line first" goes as a glide does |
| qt-graphkit | `test_options.py` and `test_box_lines.py`, the fixture | chooses the picks as a person does in the menu | a step folds nothing out by itself |
| qt-graphkit | `test_options.py`, the options fold out of the box | at the next step they are still there, and fold away when chosen again | what the person adjusts stays from step to step |
| qt-graphkit | the same file, Ctrl + right-click and the one door | "what the step asks" is "what they adjust"; the options are folded away before the step that asks for none | the same |
| qt-graphkit | the same file, each way brings it there whole | no line while it moves in any way, and one once it stands (not from a small box) | the calm lines |

No test was deleted. New: graphkit-core `test_telling.py` (31) and `test_speaking_box_notes.py` (8), and two tests of the
course; qt-graphkit eight tests (Explain again, the menu, the options' words, the answer box, the menu button); the app four
(the two options, a script opened for a pass, `--one-window`, answers typed in the box).

### Test and rehearsal results

- **Suites, run in parts as before:** graphkit-core 1763 passed (10 skipped), qt-graphkit 670, the app 413, none failed.
  Ruff and the import contracts pass in all three.
- **Rehearsals:** the ten walkthroughs, and `lines-and-labels` also at 3440x1440, were rehearsed on the final code with the
  voice, as a first pass and as a repeat pass: all twenty-two passed. As a first pass the voice said all 138 lines, and as
  a repeat all 174 (a repeat also records each shortened step in all its words, for "Explain again"); it was heard back,
  and the fourteen lines that were not heard word for word passed the rule. After the last change to the answer box the
  first pass was rehearsed once more: all eleven passed, 138 of 138 lines said.
- **By hand, since no rehearsal shows it:** the box without the presenter's window (the three pictures above), and the
  `--one-window` path of the command run hidden and silent at 2560x1380: the start is asked, the question and the answer
  box are in the box, the scriptpath is shown, and an answer that was typed and not kept is kept on going on.
- **The owner's last walkthroughs** (`box-by-itself`, in one window, three times): the menu, the options, the calm lines
  and the quiet zones were accepted as they are, and at the third the answer box too ("the script paused and typing works
  well"). That was also the first try of the wait with a real voice; the tests use a stand-in voice. The remarks on the answer box are built: wider while typing; emptied, folded
  and "Saved" on Enter; the script waits and the box stays while they type; empty and without "Saved" for a new note.

### Chosen without you (continues the list of section 3)

28. **The names:** `Telling`, `--pass`, `--level`, `<first>...</first>`, "Explain again", `--one-window`.
29. **Which sentences are marked for the first pass,** in all nine walkthroughs.
30. **`level = "shipwright"`** for the walkthroughs that review the platform's own guide, and `"able-seaman"` for
    `clear-links`.
31. **The level is shown nowhere on the screen.** In the glossary the term is "comprehension level", since "level" alone is
    how far a card has unfolded.
32. **A step that was explained again keeps its words** for the rest of the walkthrough.
33. **The menu button is the character "⋯",** and stands in the box's last row where no voice speaks (the row with the name
    is not there then).
34. **The box's Options button stays** while something is folded out, to fold it away and out again.
35. **A pick that is settled folds away.** The box no longer shows "All settled" with "Ask again"; the menu asks it again.
36. **The old lines go at once** when the box sets out; they are not drawn in over a moment.
37. **The line takes the last quarter of the time** to come out (`COMES_OUT`), and has an arrow until it meets the target.
38. **The words of a pace:** "33% quicker", "as it began", "67% slower", and from twice the time on "2.2 times as long".
39. **Typing widens the whole box,** so its words flow anew. It grows from where it stands, and is moved only as far as
    the window makes it; its line may leave it at another place once.
40. **Clear only empties what is typed.** A note that was kept stays kept: the answers are a log, and nothing in it is
    taken back from the speaking box.
41. **Where the voice was reading when typing began, the step is said on from there** when the person is done; where it
    had finished, nothing is said again.
42. **`--one-window` shows the scriptpath** and asks the start by itself.

### Said by the owner in the walkthroughs, and not built

- **The scriptpath should fold at half its speed,** since it is wide and folds along its long side. Left for a later brief,
  on the owner's word.
- **A bracket above or below should always be as wide as what it points at.** Today a row, or anything wider than 480 px,
  keeps a short one (D108). Not changed.
- **A notes control at the bottom of the scriptpath panel** was the owner's first idea for the answer box. They then chose
  the speaking box; the panel has none.

### What is open or not checked

- **The level changes nothing yet.** It is read, checked against the four names and kept.
- **The rehearsal does not press Explain again:** it looks whether the box offers it. And it has no check of the answer
  box, since it always has both windows. Unit tests cover both.
- **The decision texts of section 7 are amended below.** They go into `docs/decisions.md` with these amendments.
- **Nothing would conflict with `main` today:** `main` has no commit that `live-review` lacks in any of the three, so each
  merge is a fast-forward.

### Amendments to the decision texts of section 7

What the owner decided on 2026-12-31, in the form of section 7. Each line is added to the text it names, or takes the place
of the line it quotes.

**Guide scripts and their run (unit 1).** Add under "Decided by the owner":
- **A script is told for a comprehension level and a pass.** The level is one of `pleb`, `able-seaman`, `journeyman`,
  `shipwright`; a script says for whom it was written, and whoever runs it says who is there. It is only labelled: nothing
  follows from it yet. The pass is about the work the script is a part of, not about the person: the context above the
  script says whether this is the first trip through it or a repeat.
- **What explains is marked for the first pass only,** where it is written. A repeat leaves it out, and the person can
  ask to have a step explained again.
- **A step names the picks it is about and folds nothing out.** In place of "A step offers only picks that are still
  open": a step *names* only picks that are still open, and the refusal stays as it is.
- **The answers are typed in the presenter's window, or in the speaking box** where no presenter's window is open.

Add under "How": graphkit-core `sequence/telling.py`; `read_script` takes what the context above says (`Telling`).
In place of "Three modes are named and nothing is built for them": the three modes are still only named; the pass is the
first thing that tells two runs of a script apart.

**The speaking box (unit 6).** Add under "Decided by the owner":
- **Its lines are calm while it moves.** The lines of the step before go when it sets out, only the target is lit on the
  way, and its line comes out once it stands. This holds inside each way of moving; the four ways stay a person's setting,
  and "line first" goes as a glide does.
- **It has a menu,** where the person says what folds out of it: the picks that are still open, and the quiet zones.
- **It takes the answer itself** where no presenter's window has the question: one line until it is clicked, then three,
  with the line below the typed one kept empty and the Clear button in it. While an answer is typed the box is twice as
  wide and stays where it is, and the script waits until Enter or Clear. Enter keeps the answer and puts the answer box
  away, which then says "Saved"; taken up again it is empty, for another note.
- **It offers "Explain again"** at a step that left out what only a first pass says.

In place of "It holds the explanation; the question stands in the presenter's window": the question stands in the
presenter's window while that is open, and in the box otherwise. In place of "how it moves (the line first)": how it moves
(four ways; "line first" and "glides" are the same now). Add under "How": `speaking_box/notes.py`,
`widgets/script_notes.py`; `travel.COMES_OUT`.

**What a step refers to (unit 7).** In place of "Labels have their places before the options": labels have their places
before the options that the person has folded out. Add under "How": what the person adjusts stays with the box from step
to step (`Referred.adjust`), and a step's own `options` only mark the menu.

**Options (unit 8).** In place of "What is still being found out is asked in rounds, when a step names it": it is asked
in rounds when the person chooses it in the menu of the box; a step names the picks it is about. "Settled" closes one and
folds it away; the menu asks it again. Add under "Decided by the owner":
- **An option says what it does,** and not only a value and a unit: a pace against the one it began with, a distance
  with its direction.

**The rehearsal (unit 9).** Add under "How": at a step that names picks the stand-in chooses them in the menu of the box,
as a person does, and it fails where options are folded out that nobody asked for. At each step it looks whether the box
offers "Explain again" where a repeat left something out. A rehearsal can be run as a repeat pass.

