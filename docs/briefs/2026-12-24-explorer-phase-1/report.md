# Report: the Explorer panel, phase 1

2026-12-24, for the owner. Built on the branch `explorer` in the three worktrees under `~/src/explorer-build`. Nothing was
pushed or merged, and nothing outside that folder was changed.

## What works

Everything in the brief is built, look inside and find by name included. Each "Done when" item was checked on throwaway
repositories:

| | Checked |
|---|---|
| 1 | Each case of section 12 has a test. `safe.directory` is tested on git's text alone |
| 2 | Stage, unstage, commit, create and switch branch, fetch, pull and push from the real panel, checked with plain git |
| 3 | Names with spaces, a newline, `[1]`, a leading `-`, `ü` and bytes that are not UTF-8 |
| 4 | A commit made after the push question is not pushed |
| 5 | A file staged from outside stops the commit, and the message is kept |
| 6 | The chat follows on the next message only; a running reply keeps its repository; graph, work items and perspective stay |
| 7 | No tool can push, fetch or pull. The chat's four writing tools run after a Yes, and after a No nothing has changed |
| 8 | Ignored files, `.env`, `../` and links that lead outside are refused |
| 9 | With a git that takes 3 s the window keeps working; closing it releases the waiting chat within 2 s |
| 10 | List, order, colours and active repository survive a restart; a damaged file is put aside and said |
| 11 | 20,000 files: see the times below |
| 12 | All suites, ruff and import contracts pass |
| 13 | Pictures are beside this file |

**Times with 20,000 files, 3,000 of them changed** (the longest the interface stood still): opening 26 ms, unfolding Files 27 ms,
unfolding a folder of 100 files 57 ms, find by name 40 to 95 ms, a difference of 30,000 changed lines 48 to 110 ms. Reading takes
about 0.15 s, on another thread. On FreeCAD's checkout, reading only: `status` 0.04 s, `ls-files` (13,477 files) 0.03 s.

**Pictures beside the mock's.** The same five states are 1 to 5; 2b is the lower half of 2, 6 is the chat after the next message,
7 is the panel at the app's own default text size (140%) and width. For 1 to 6 the text was set to 100% and the panel widened, as
in the mock. The differences:
- Repository colours are the brief's set, not the mock's.
- The chat stands along the bottom, where the app has it, and Diff shares that row with it.
- "fetched 4 min ago" stands at the right of the path's line, so a narrow panel shortens the path instead.
- A deleted file shows no time.
- The button that stands out is Commit, or Push when nothing is changed. Commit is grey in the pictures as no message is written.
- An unfolded folder keeps its "1 changed". The match in a search is marked in a softer colour.
- Differences look as in Review, with its colours and its "20 more".
- "Your next message starts…" stands over the message box, not in the transcript, and names the repository.

## What does not

- **The panel opens narrow.** The left area starts at a fifth of the window, which is tight at 140% text (picture 7). Names go
  before times there, and the main button takes a line of its own. Drag the edge; the width is remembered. A wider start means
  changing the desk, which the brief leaves alone.
- **Claude Code's writes in "Agent writes…"** are noted when git starts, not with how it ended, as the dispatcher was not to be
  changed. A refusal is said in the status bar, and Claude Code itself gets the real answer.
- **Stop in the chat** does not interrupt a git command that a tool is waiting for; the reply stops when git is done.
- **Not tried:** a real remote over the network, a real Claude conversation, a real screen (the pictures were taken without
  one), and opening a file in a real VS Code. The tests use local remotes and stand-ins for those.

## Chosen without you

About git:
- A push goes to the upstream branch's own name. A branch that follows another local branch cannot be pushed.
- A push sends no tags and no submodules, whatever git's settings say. A fast-forward never stashes.
- The check for ignored files runs without `GIT_LITERAL_PATHSPECS`, which that git command refuses. It gets one path as `./NAME`.
- An agent can stage or unstage only files that `repo_status` lists, by their exact paths.

About what you see:
- A repository inside another that is no submodule is one row, without `+`.
- Folded folders in a plain folder show no number of files, and chains there are not joined: that would mean reading everything.
- A difference is also "too large" when either whole file is over 8 MB. The first 2,000 rows are shown, the rest on a click.
- Enter on a branch switches to it. Ctrl+Enter opens a file in VS Code. Ctrl+F finds by name.
- If the last fetch brought nothing, the card says so instead of "fetched".
- Files in Changes are in the order of their paths, new ones among them.
- While the panel is hidden, only the active repository is read, when the window becomes active, for the chat.
- The system text says how old its list of changed files is.
- Repository tool calls by Claude Code do not appear in the app's chat transcript.
- The core has four modules more than the brief's table: `words.py`, `look.py`, `schedule.py` and `view.py`.

## Existing files changed

- **graphkit-core:** `exhibit/change.py` (split as planned), `pyproject.toml` (two import contracts).
- **qt-graphkit:** `widgets/__init__.py` (exports).
- **qt-graphkit-app:** `main.py`, `mwidgets/panel-strip.yaml`, `chat/bridge.py`, `chat/widget.py`, `docs/editor-link.md`,
  `tests/test_bars.py`, `tests/test_chat.py`.
- **Not in the brief's list:** `tests/test_panels.py` and `tests/test_graph_tools.py`, whose expected lists of buttons and tools got
  the new entries.
- In `chat/widget.py`, beyond the brief: the transcript now stays at its end when a line over or under it comes or goes.

## Test results

| | Before | Now |
|---|---|---|
| graphkit-core | 1323 passed, 10 skipped | 1450 passed, 10 skipped |
| qt-graphkit | 428 passed | 444 passed |
| qt-graphkit-app | 297 passed, 3 expected failures | 319 passed, 3 expected failures |

Ruff, its format check and the import contracts (23, 5 and 4) pass in all three.

## Decision text for qt-graphkit's `docs/decisions.md`

> ## D__. The Explorer: repositories, one card open, and a chat that follows — 2026-12-24
>
> **Context.** The owner works in several repositories at once and tried two rounds of a mock.
>
> **Decision.**
> 1. **One list of repositories and plain folders, one card open.** Its repository is the active one. The order is the owner's.
> 2. **The core decides, the host carries out.** `graphkit_core.explorer` holds state, rules, texts and the command lines, without
>    threads or a clock. The app runs git on threads; the widgets draw a view and say what was clicked.
> 3. **Git is the `git` command, and never waits for a password.** Nothing forces, discards, stashes, rebases or skips a hook.
>    Fetch is never automatic. A push sends exactly the commit that was shown.
> 4. **The chat follows on the next message**, with a new conversation. A running reply keeps its repository. The policy is one
>    module, `follow.py`. The graph, the work items and the perspective do not follow.
> 5. **Agents may read, and after approval stage, commit and switch.** They have no tool to push, fetch, pull or change the list.
>    Ignored files and files named like secrets are not read.
> 6. **Differences have their own panel** and look as in Review. The graph is never replaced.
> 7. **Repositories have their own colours**, never a panel family's.
>
> **Left out on purpose:** discard, force push, merge, rebase, stash, deleting branches, resolving conflicts, amending.
>
> **Open, for the owner:** a review of how the chat follows, right after the merge.

## Conflicts with `main` today

None: `git merge-tree --write-tree main explorer` merges cleanly in all three. `main` is ahead by 2 commits in graphkit-core, 4 in
qt-graphkit and 4 in qt-graphkit-app. In the app both sides changed `main.py`, `tests/test_bars.py` and `tests/test_panels.py`, in
different places. The tests have not been run on the merged result, so run them after each merge.
