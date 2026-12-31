---
id: brief-2026-12-28-frontiers-becomes-workshop
kind: brief
track: T2
status: done
closed_by: graphkit-core@42912b7
read_first:
  - CLAUDE.md
  - ~/src/graphkit-core/docs/briefs/2026-12-28-frontiers-becomes-workshop.md
  - ~/projects/cadcam-kg/build/docs/glossary.md
  - src/qt_graphkit_app/frontiers.py
  - src/qt_graphkit_app/explorer_foot.py
  - src/qt_graphkit_app/main.py
  - tests/test_arrangements_app.py
  - tests/test_journeys.py
---
# Brief: Frontiers becomes Workshop in the app, and the old names go

**Acting repository:** qt-graphkit-app, with one last step in graphkit-core. **Third of three.** Start it when
graphkit-core's brief of the same name is done (`read_first`); read its closing note first, it lists what this brief
must do and says whether the old act names are still emitted. It does not wait on qt-graphkit's brief.

## Why
On 2026-12-28 the owner took the word Frontier back for work at the leading edge (cadcam-kg glossary, set Maturity).
The Explorer's section that gathers unfinished work is now **Workshop**. graphkit-core has renamed it and kept the old
names as aliases so that this app went on working. This brief moves the app to the new names and then removes the
aliases. It is a rename only: what the section lists, what each line opens and every shortcut stay as they are.

## What to change here
| Today | Becomes |
|---|---|
| module `src/qt_graphkit_app/frontiers.py` | `workshop.py` (moved with `git mv`) |
| `frontiers(window)`, `open_frontier`, `choose_frontier` | `workshop(window)`, `open_workshop`, `choose_workshop` |
| `Frontier(...)` from graphkit-core | the new class (`WorkshopPiece`, or the name core's closing note gives) |
| `explorer_foot.py`: the import, `lambda: frontiers(window)` passed as `frontiers=`, `_open_frontier`, `_choose_frontier`, the acts `"open-frontier"`, `"choose-frontier"` | the new names and acts throughout |
| `main.py`: `FRONTIER_KEYS`, `open_frontier` | `WORKSHOP_KEYS`, `open_workshop` |
| `settings/dialog.py`: "in the Explorer's Frontiers" | "in the Explorer's Workshop" |
| `arrangements.py`: the docstring | Workshop |
| `README.md`: three paths "Explorer > Frontiers > ..." | "Explorer > Workshop > ..." |
| tests: imports, `foot.act("open-frontier" ...)`, `foot.act("choose-frontier" ...)`, test names and docstrings | the new names |

Then search the whole checkout once more for "frontier" in any case (source, tests, guide scripts, saved journeys,
spec files, documents). Whatever names the section moves over.

## Things to watch
- **The voice called Workshop.** The README's voice settings have a voice with the key `workshop` and the title
  "Workshop". It is a narration voice and has nothing to do with the section. Leave it; do not let a search-and-replace
  touch it, and do not let a new name collide with it in code.
- **Saved state.** If the app saves which Explorer sections are unfolded, graphkit-core now reads a saved
  `"frontiers"` as `"workshop"`. Check that an unfolded section stays unfolded across the change, by test.
- **Guide scripts and saved journeys.** If any names a row `frontier:<key>` or one of the old acts, move it to the new
  name in the same commit as the code that answers it.

## Last step, in graphkit-core
When this app runs on the new names only and its tests pass:
1. In `~/src/graphkit-core`, remove the aliases the first brief left (the old imports, `frontiers=`, any old act names
   still emitted) and the tests that show them working. Keep the reading of a saved `"frontiers"`: that is a person's
   saved state, not a name in code.
2. Check first that qt-graphkit and the other hosts (`~/src/qt-graphkit-freecad`, `~/src/qt-graphkit-linuxcnc`) do
   not use an old name. If one does, stop and say so; do not edit it from here.
3. Run the tests of graphkit-core, qt-graphkit and this app against the result. Commit in graphkit-core with a message
   naming this brief.

## Done when
1. The Explorer shows a section titled Workshop, and every line in it opens what it opened before, by click and by its
   shortcut. Shown by the existing tests under their new names.
2. No current source, test, script or README line in this repository calls the section Frontiers.
3. graphkit-core has no alias left, and the three repositories' tests, lint and import contracts pass.
4. The brief is marked done with `closed_by`, and the closing note says what the owner should see when they open the
   Explorer: the section's title, and one line to click.

## Not in this brief
- Any change to what the section holds.
- The word Frontier in its new meaning: nothing here needs it yet.

## Closing note, 2026-12-31
Done as written, in one sitting with graphkit-core's brief of the same name, which was still open when this one was
started: the owner chose to have both done from this chat, in order.

**What was done**
1. **graphkit-core's brief** (graphkit-core e4150f0, closed in 5a860cd): the rename, with the old names kept. Its closing note
   says what was found: the acts are produced in the core and answered here, and one guide script named a row of the section.
2. **This app** (1074fb1): `frontiers.py` is `workshop.py`; the Explorer's foot passes its pieces as `workshop=` and answers
   `open-workshop` and `choose-workshop`; `main.py`, the settings text, the docstring of `arrangements.py` and the README's three
   paths follow.
3. **The last step** (graphkit-core 42912b7): no alias is left. The reading of a saved `"frontiers"` stays.
4. **The decision** is qt-graphkit D118 (qt-graphkit f28fb7e).

**Beyond the table**
- **`examples/speaking-box/scripts/ends-and-depth.toml`**, step `row-bracket`, pointed at `explorer:frontiers|head`; it points at
  `explorer:workshop|head`. No saved journey named the section.
- **`tests/test_live_review.py`** imported the old names too. It has a `WORKSHOP` of its own, the example's made-up graph;
  the two do not clash.
- **Saved state.** The app keeps the unfolded sections (`explorer_sections` in its state file) and read them through a filter
  of its own, which would have dropped `"frontiers"`. It now reads them through the core's `kept_sections`.
  `tests/test_explorer.py::test_a_section_left_unfolded_as_frontiers_is_unfolded_as_workshop` shows that the section stays
  unfolded, is written back as `"workshop"`, and that each of its lines sends an act the foot answers.
- **The voice with the key `workshop`** in the README and `tests/test_talk.py` was left alone.

**Checked:** no other host uses an old name (qt-graphkit, qt-graphkit-freecad, qt-graphkit-linuxcnc, qt-graphkit-vscode). Against
the core without aliases: graphkit-core 1892 tests, qt-graphkit 670, this app 414; lint, format and import contracts in all
three. Outside the briefs, the word is left in this repository nowhere, and in graphkit-core only as the saved key and as the edge
of a search.

**Still open elsewhere:** qt-graphkit's own brief of this name (its glossary entry and one docstring). Its decision entry is D118
already.

**What the owner should see:** the Explorer's last section is titled **Workshop**, with 6 beside it. Unfolded, click
**Backstage** (or press Ctrl+Shift+K): the backstage window opens as before. The owner saw both on 2026-12-31.
