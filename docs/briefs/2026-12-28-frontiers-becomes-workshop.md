---
id: brief-2026-12-28-frontiers-becomes-workshop
kind: brief
track: T2
status: in-progress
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
