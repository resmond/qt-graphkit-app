---
id: brief-2026-12-24-explorer-phase-1
kind: brief
track: T2
status: open
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ~/src/drafts/explorer/CARD.md
  - ~/src/drafts/explorer/main.py
---
# Brief: the Explorer panel, phase 1

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by **one** session opened in
`~/src/explorer-build`. All work is on the branch `explorer` in the three worktrees there.

The Explorer lists the owner's repositories and plain folders. One card is open; its repository is the active one, and the
chat is about it. The owner tried two rounds of a mock and settled the design on 2026-12-24. This brief is meant to be built
unattended: where it states a rule, that is the answer, and no read-back is needed.

## Where it stands

- The mock, `~/src/drafts/explorer/main.py`, has made-up data and no git. Its round 2 pictures
  (`~/src/drafts/explorer/pictures/r2-*.png`) are the look to match. Take the look, not the code: it redraws everything on
  every click.
- Where the mock and this brief differ, this brief wins. The known difference is the repository colours (see Colours).
- The worktrees started from graphkit-core 26f0ce7, qt-graphkit a710d62 and qt-graphkit-app 8a2b2ac.
  `qt-graphkit-linuxcnc` is there only because a dependency path needs it: do not change it.
- No Python environments exist there yet. `uv sync --offline` worked in a copy of this layout, and all three test suites
  passed in that copy.
- Another session is changing the interface controls on `main` of the same three repositories.

## Rules for the unattended build

1. **Stay inside `~/src/explorer-build`.** Never edit, switch, merge into or commit in the main checkouts (`~/src/graphkit-core`
   and the others). Reading them is fine.
2. **Never push, never merge, never rebase.** Do not bring `main` into `explorer`.
3. **Tests act on throwaway repositories only**, made in pytest's `tmp_path`, with a local bare repository as the remote. No
   test uses the network or a real repository. One exception, by hand and reading only: timing `status` and `ls-files`
   on `~/src/FreeCAD`.
4. **New code goes in new files.** The existing files that may change are listed under Files. If another one must, make the
   smallest change and name it in the report.
5. **Leave alone:** `bottom.yaml`, the panel frame, the desk, and every file in `mwidgets/` except the one row named below.
6. **Do not wait for the owner.** If something is not settled here, choose what is easiest to undo and changes least outside
   the new files, and list it in the report under "Chosen without you". If a step is refused or blocked, do not try it
   another way: note it, go on with what does not depend on it, and say so in the report.
7. **Keep `~/src/explorer-build/PROGRESS.md`** (not in git): checkpoint reached, commits, test results, what is next. Read it
   first when resuming.
8. No new library. Git is the `git` command.
9. Each repository's own checks pass before each commit there: `uv run ruff check`, `uv run ruff format --check .`,
   `uv run lint-imports`, `uv run pytest`. The three test suites are independent, so run them at the same time.

## The task

### 1. The list and the cards

- **Roots.** The owner adds repositories and plain folders with *+ Add a repo or folder*, a folder chooser. A folder inside a
  repository adds that repository's top folder and says so. A path already listed (compared after resolving links) is not
  added twice; its card opens instead.
- **Order** is the owner's. The active repository does not move. The right-click menu has *Move up*, *Move down*, *Colour*,
  *Copy path* and *Remove from the list*. Removing deletes nothing on disk.
- **Same names.** Two roots with one name show the parent folder too: `drafts (src)`. That label is the root's name
  everywhere, tools included.
- **One card open.** Clicking a closed card's line opens it, closes the other and makes it active. Clicking the open card's line
  folds it; it stays active.
- **A closed card is one line:** stripe, name, branch, `● n` changed files, `↑n`, `↓n`. With none of the three, the time of the
  last commit. A plain folder says "folder". A file both staged and changed again counts once.
- **The open card** first shows its path and "fetched 4 min ago", "never fetched" or "no remote". Then its parts: **Changes**,
  **Files**, **Branches**, **Recent commits**. Each folds alone; several may be open. A repository opens with Changes open,
  a plain folder with only Files, which is its only part.
- **Kept between runs:** roots, order, colours and the active root, in `explorer.json` in the app's `data_dir()`. Write it to a
  temporary file and replace. An unreadable file is renamed to `explorer.json.bad`, the list starts empty, and the panel says
  so.
- **Header buttons:** ↻ reads every root again; ⇡ folds the open card's parts.
- **Redrawing** keeps the scroll position, the focused row and the text being typed. Nothing is redrawn when nothing changed.
  The commit message being written is kept per repository until the app closes.

### 2. Changes

- Message box, then the buttons **Commit**, **Fetch**, **Pull**, **Push…**, then **Conflicts**, **Staged** and **Not staged**, each shown only
  if it has files. A file staged and then changed again is in both lists, each with its own diff.
- A row: type icon, name in its status colour, folder in grey, time in grey, status letter (M, A, U, D, R, `!`). A deleted name
  is struck out. The tooltip of a renamed file gives its old path.
- Row buttons: ↗ opens the file in VS Code, `+` stages, `−` unstages. *+ all* and *− all* stand on the list titles.
- **Commit** reads "Commit 2 staged". It is off until something is staged ("Commit (nothing staged)") and while the message is
  empty. Ctrl+Enter in the box commits. Just before committing, status is read again; if the staged files are not the ones
  shown, nothing is committed and the card says: "The staged files changed since they were shown. Look again, then commit."
- **Fetch, Pull, Push** are off, with the reason in the tooltip, when there is no remote. Pull is off with no upstream. Push is off
  with nothing ahead.
- **Pull** is a fetch, then a fast-forward only. If refused: "Pull stopped: main and origin/main have both moved, so it cannot
  fast-forward. Nothing was changed."
- **Push…** opens a question in the card: `main → origin/main`, then each commit (20 at most, then "and 7 more"), then "Push 3 commits"
  and "Cancel". It pushes exactly the commit shown at the top of that list, even if a newer one exists by then.
- **A branch with no upstream** can be pushed. The question then says "explorer → origin/explorer (new branch there)", and
  afterwards the upstream is set. The remote is `origin`, or the only one. With several and none called `origin`, Push is off:
  "Set this branch's upstream first."
- **Nothing changed:** "Nothing changed since the last commit, 40 min ago." with Fetch, Pull and "Push 3 commits…" or
  "Nothing to push".

### 3. Files

- A repository's files are what git tracks plus new files it does not ignore. Ignored files are not shown. A plain folder is
  read one level at a time; `.git` is skipped and links to folders are not followed.
- Folders first, then files, by name without regard to case. Folders start folded. A chain of folders with a single child each
  is one row (`src/qt_graphkit/widgets`). Guide lines show depth. A folded folder shows its number of files; one with changes takes
  the changed colour and says "3 changed".
- At most 200 rows per folder, then "Show 200 more". The same limit applies to each list in Changes.
- Clicking a changed file shows its diff. Clicking an unchanged one selects it. Double-click or ↗ opens it in VS Code.
- **Find by name** (⌕ on the Files title): a box replaces the tree and matches part of the name or path, without regard to
  case, in folded folders too. The match is marked. Names that start with the text come first. At most 100 rows, with
  "12 of 109 files" below. Esc returns to the tree. In a plain folder the search stops after 20,000 entries or 2 seconds and
  says that it stopped.

### 4. Branches and recent commits

- **Branches:** local ones, the current one first, then by latest commit. Each shows its upstream with ↑ and ↓, or "not pushed".
  *Switch* is on every other branch, except one open in another worktree: that one says "open in ~/src/explorer-build/…".
- **New branch from here** opens a name box in the card. It creates the branch and switches to it. A name git does not allow is
  refused in the box.
- **Recent commits:** 20, then "Show more" adds 20. `↑` marks those not pushed. A click unfolds a commit into its short id, whether
  it is pushed, and the files it changed. A merge commit is compared with its first parent, the first commit with nothing. A
  click on such a file shows that commit's diff of it.

### 5. Look inside

- Space on the focused file row, or on the one under the mouse, opens a small card beside the row with the start of the file, in
  syntax colours: at most 400 lines or 256 KB. Space on another row moves it there. Esc, a click elsewhere or a card switch closes
  it. Nothing else moves, and it takes no focus.
- Space does nothing special while a text box has the focus.
- A deleted file shows its last committed text. A file under a commit shows that commit's text. A binary file shows "Binary
  file, 340 KB".

### 6. The Diff panel

- Its own panel: id `explorer-diff`, title "Diff", area `bottom`, family `review`, hidden until a file is clicked, docked at first. The
  graph is never replaced.
- The header line: repository stripe and name, file name, folder, and one of "staged", "not staged", "new file" or
  "commit 9776b4a", then "read only".
- Not staged compares the staged version with the file on disk. Staged compares the last commit with the staged version. A new
  file is shown as all added.
- It keeps showing its file when another card opens. When that file changes, it is read again at the same scroll position. If
  nothing differs any more, it says "No difference any more."
- Over 8 MB of diff, or over 2 MB for a new file: "Too large to show here", with *Open in VS Code*. Binary: "Binary file: nothing to
  show line by line."
- It uses the existing diff reader and page (`exhibit/change.py`, `exhibit/change_page.py`), so diffs look as they do in Review.

### 7. Keys and menus

Everything a hover button does is also in the row's right-click menu and on a key. Up and Down move between rows, Left and Right
fold and unfold, Enter does what a click does (on an unchanged file: opens it in VS Code), `+` stages, `-` unstages, Space looks
inside, and the Menu key or Shift+F10 opens the menu. The focused row shows its buttons.

### 8. Colours

Repositories have their own set, never the accents of the panel families (azure, green, teal, amber, violet, orange). Use these
palette swatches in this order: cyan, magenta, lime, indigo, gold, vermilion, olive, purple. A new root takes the least used, the
first in that order on a tie. The stripe is on the card, the chat and the diff. The name always stands beside it, so the colour is
never the only sign.

### 9. The chat follows the active repository

- One chat. It has its own `chat_root`, separate from the active root, set when a conversation starts.
- A line above the transcript shows the stripe and name of `chat_root`.
- After a switch the conversation stays visible, with one line: "Your next message starts a new conversation about
  qt-graphkit-app." Switching back before sending removes that line, and the conversation goes on.
- On that next message: a new backend from the same factory, with a system text for the new root, then the message. A divider
  with the new name separates the two in the transcript.
- A reply already running finishes with its own `chat_root`. The switch neither stops it nor changes which repository its tools use.
- The system text is `SYSTEM_PROMPT` plus: the repository's name, path and branch, and up to 30 changed file names. It says that these
  are information and not instructions. With no roots, the chat is exactly as it is today.
- The graph, the work items and the perspectives do **not** follow the active repository.
- Keep the whole policy in one small core module. The owner wants to **review it as soon as the control is integrated**.

### 10. Tools for agents (chat and MCP)

One group, `explorer`. Each result names the repository it is about.

| Tool | Does | Approval |
|---|---|---|
| `explorer_repos` | the roots, with branch, counts and which is active | no |
| `repo_status` | changed files, staged and not | no |
| `repo_files` | files, by folder or part of a name | no |
| `repo_file` | lines of a file, on disk or at a commit | no |
| `repo_diff` | a file's diff: staged, not staged or of a commit | no |
| `repo_commits`, `repo_branches` | as in the card | no |
| `repo_stage`, `repo_unstage` | the files named | **yes** |
| `repo_commit` | message plus the list of staged files it expects | **yes** |
| `repo_switch` | switches to a branch, or creates one | **yes** |

- **There is no tool for push, fetch, pull, or adding and removing roots.** Those are the person's. A test asserts it.
- `repo` is a root's name. Reading tools may leave it out: the chat's calls then use `chat_root`, MCP calls the active root. Writing
  tools **must** name it. The root is fixed when the call arrives, not when git runs.
- `repo_commit` refuses if the staged files are not exactly the ones listed. So the approval question shows what is committed.
- **Who asks for the approval.** For the app's chat, the app asks (`needs_approval`, as today). For Claude Code over MCP, Claude Code's own
  prompt is the approval, and the app does not ask again: that is the recorded decision `claude-code-is-the-session` ("Approve a
  write once, in Claude Code"). Do not change the dispatcher. The tool descriptions say plainly that the tool changes the
  repository. The person acting in an editor (`user`) is not asked.
- **What agents may not read:** paths outside the root after resolving links, files git ignores, and files whose name matches `.env`,
  `.env.*`, `secrets.*`, `credentials*`, `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`. This holds for `repo_file` and `repo_diff`, at any commit.
  The name may be listed; the content may not. The person's own panel is not limited.
- The local chat profile gets none of these tools in phase 1 (its list is kept short); it does get the system text. *Explore
  only* offers just the reading ones: the existing profile rule already does that.

### 11. Running git

- **Never on the interface thread.** Reads run in a small pool. Writes run one at a time per repository. While one runs, that card's
  git buttons are off and it says "Pushing…".
- **Reads:** `git --no-optional-locks status --porcelain=v2 --branch -z --untracked-files=all`, and `-z` output everywhere. It took at most
  60 ms on each of the owner's checkouts, FreeCAD included.
- **Environment:** drop `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`; set `LC_ALL=C.UTF-8`, `LANGUAGE=en`, `GIT_TERMINAL_PROMPT=0`, `GIT_ASKPASS=/bin/false`,
  `SSH_ASKPASS_REQUIRE=never`; standard input is closed or is our own. Set `GIT_SSH_COMMAND="ssh -o BatchMode=yes"` only if neither it nor
  `core.sshCommand` is set. Nothing may wait for a password.
- **Every call names its folder** with `git -C <root>`. No code asks for "the active repository" below the interface.
- **File names** go in through `--pathspec-from-file=- --pathspec-file-nul` with `GIT_LITERAL_PATHSPECS=1`. Names that are not UTF-8 survive a round trip
  (`os.fsdecode`, `os.fsencode`) and are shown with a replacement mark.

| Action | Command |
|---|---|
| Stage | `git add -A`, files as above |
| Unstage | `git reset -q`, files as above (works before the first commit); for a rename, both names |
| Commit | `git commit --cleanup=whitespace -F -`, message on standard input |
| Switch, create | `git switch --no-guess NAME`, `git switch -c NAME`, after `git check-ref-format --branch` |
| Fetch | `git fetch REMOTE` |
| Pull | the fetch, then `git merge --ff-only @{upstream}` |
| Push | `git push --porcelain REMOTE COMMIT:refs/heads/BRANCH` |

- **Never used:** `--force` in any form, `--no-verify`, `reset --hard`, `restore` on the working tree, `clean`, `stash`, `rebase`, a merge that is not
  a fast-forward. A test checks every command the module can build against this list.
- **Time limits:** reads 30 s, fetch and push 120 s, commit 15 min (hooks can be slow). Switch and the fast-forward have none:
  stopping them halfway could leave files half written.
- **When it reads again:** after its own writes, on ↻, when the window becomes active (at most every 2 s), every 5 s for the open
  card and every 60 s for the others. The timers run only while the panel is visible and the window active. A root never has two
  status reads at once. A read slower than 0.5 s is repeated at ten times its duration. A result that started before the last
  write is dropped.
- **Fetch is never automatic.**
- **Closing the app** ends reads, fetch and push. A commit, switch or fast-forward already running is left to finish.

**Tools that wait for git.** Handlers run on the interface thread, so a git tool returns a `Later`, resolved on that thread when git
is done. The editor link already waits for a `Later`. The chat's `ToolBox` (`chat/bridge.py`) does not: it uses `run_handler`, which reports
"not finished yet". Change it to use `start_handler` for calls from a worker thread, and to set the future and emit `called` when the
`Later` resolves. `close()` must also release a worker waiting on such a call: that future is already running, so `cancel()` has no
effect on it. Give it the "window was closed" outcome and ignore a result that comes later.

### 12. When something is not as expected

A refusal is shown in the card with *Show details* (git's own words) and *Dismiss*. Never a dialog box.

| Case | What happens |
|---|---|
| Folder gone | The card stays, greyed: "Folder not found". It recovers when the folder is back |
| Not a repository (any more) | It is shown as a plain folder |
| `git` missing | Everything is a plain folder; the panel says why |
| No commits yet | "no commits yet"; stage, unstage and the first commit work |
| Detached | "detached at 9776b4a"; Commit is off ("Create a branch first"); New branch works |
| Merge, rebase, cherry-pick or revert in progress | "A merge is in progress. Finish it in VS Code or a terminal." Only Fetch stays on |
| Conflicts | Their own list, no `+`; a click opens the file in VS Code |
| `index.lock` exists | "Another git command is working in this repository. Try again in a moment." The lock is never removed |
| A hook refuses the commit | "The commit was refused by a hook." The message is kept |
| No name or email set in git | "Git does not know your name yet", with git's words in the details |
| Password or key needed | "The remote asked for a sign-in, which this panel cannot answer. Do it once in a terminal." |
| Push rejected | "The remote has commits you do not have. Fetch, then pull." Nothing else is tried |
| Switch refused by local changes | "Switching would overwrite changes in 2 files", with their names. Nothing was changed |
| Remote or upstream gone | "origin/main is gone"; ↑ and ↓ are not shown |
| Git refuses the folder's owner (`safe.directory`) | Git's words in the details. The setting is not changed |
| Submodule | One row; the panel does not go into it |
| `code` not found | ↗ is off: "VS Code's command, code, was not found" |
| Root removed during a write | The write finishes; the card is already gone; a failure goes to the status bar |

### Files

**graphkit-core**, new package `src/graphkit_core/explorer/`. No Qt, no stores, no app. Add an import contract in `pyproject.toml`: only its
`tools.py` may import `graphkit_core.tools`, and nothing in the package may import `sources`, `work_items`, `perspective.store` or `rpc`.

| Module | Holds |
|---|---|
| `roots.py` | the list, its file, names, order, colours |
| `git.py` | the environment, the command lines, running them, sorting refusals into the cases above |
| `read.py` | status, branches, commits, files, as frozen dataclasses. Each row carries repository, path and revision, so that blame, history and comparisons can attach later. Use VS Code's git names where one fits |
| `actions.py` | the writing actions and the checks before them |
| `diff.py` | the four kinds of diff, as a `Change` |
| `tree.py` | folders, compact chains, find by name |
| `state.py` | which card and parts are open; the view the panel draws, built from state and readings, all texts included |
| `follow.py` | the chat's policy |
| `tools.py` | the tools of section 10 |

Existing files that may change: `exhibit/change.py` (split `read_change` so that the part after its two commits are resolved can be
given other sides; what it does today stays the same), `pyproject.toml`.

**qt-graphkit**, new: `widgets/explorer.py` (the panel), `widgets/explorer_row.py`, `widgets/look_inside.py`, `widgets/diff_panel.py`. They draw the core's view and
emit what the person did; no rule and no git. Qt only through `qt_graphkit._qt`; colours, sizes and motion from `mwidget.design`. Existing:
the exports in `widgets/__init__.py`. Reuse `CodePage` for the diff if it works without its window; otherwise a plain `QTextBrowser`.

**qt-graphkit-app**, new: `explorer_host.py` (threads, timers, the wiring). Existing:
- `main.py`: a few lines. Create the host; add the panel (id `explorer`, area `left`, family `code`, hidden at first), the tools and the switch
  button; add `explorer` to `DOCKED_FIRST`; let the backends' `system=` come from a method; close the host in `closeEvent`. No
  shortcut in phase 1: Ctrl+Shift+E is already taken in the app.
- `mwidgets/panel-strip.yaml`: one row, `explorer`, at the top, and the expected list in `tests/test_bars.py`.
- `chat/bridge.py` as in section 11.
- `chat/widget.py`: the subject line, the notice and a hook before sending. These are general; `chat/` must not know about the Explorer.
- `docs/editor-link.md`: the new tools.

Files are opened with `code --goto PATH`, started as `widgets/evidence.py` does it (`find_editor`, `_start`), so that the tests' `no_editor` fixture
covers it too.

### Checkpoints

A commit in each repository touched, and a line in `PROGRESS.md`, at each one.

0. `uv sync --offline` in the three worktrees; the three suites pass before anything changes. If they do not, record which
   tests fail and go on: those are not yours.
1. **Core, reading:** roots, git, read, diff, tree.
2. **Core, acting:** actions, state, follow, tools.
3. **Widgets:** the panel, rows, the Diff panel, keys and menus.
4. **App:** host, tools, `ToolBox`, chat. From here the panel is usable.
5. **Look inside, then find by name.** These are last, being the most work for the least risk if left out. If one cannot be
   finished, remove its entry points so that nothing half made shows.
6. **The whole:** acceptance, pictures, report.

## Done when

All of this is tested on throwaway repositories, except where it says otherwise.

1. Every row of the table in section 12 has a test, except `safe.directory`, which may be tested on git's text alone.
2. Stage, unstage, commit, create and switch branch, fetch, pull and push work from the panel. The result is checked with
   plain git and not with our own reader.
3. Names with spaces, a newline, `[1]`, a leading `-`, `ü` and bytes that are not UTF-8 can be listed, staged, diffed and committed.
4. A commit made between the push question and the click is **not** pushed.
5. A file staged from outside between the view and the click stops the commit.
6. Opening another card changes the chat's subject only on the next message. A reply running during the switch still reads its own
   repository. The graph's source, the work items folder and the perspective are the same objects before and after.
7. No agent tool can push, fetch or pull. The four writing tools run from the chat only after a Yes; after a No, the repository is
   unchanged. All four carry `needs_approval` and the effect `write`.
8. `repo_file` and `repo_diff` refuse an ignored file, `.env`, `../` and a link that leads outside.
9. With a git that sleeps for 3 s, the interface keeps handling events. Closing the window releases a waiting chat worker.
10. The list, order, colours and active root survive a restart. A damaged `explorer.json` does not stop the app.
11. A repository of 20,000 files opens, and its Files part unfolds, without the interface stopping for more than 100 ms at a time.
    Record the measured times. If it is slower, say so in the report.
12. The three full suites, ruff and the import contracts pass in all three worktrees.
13. Pictures of the real app on throwaway repositories, in the same five states as the mock's round 2, in
    `docs/briefs/2026-12-24-explorer-phase-1/`. Look at each beside the mock's and list the differences.
    Use temporary `XDG_*` folders and `QT_GRAPHKIT_APP_STATE`, so that the owner's own settings are not touched.
14. A report, `docs/briefs/2026-12-24-explorer-phase-1/report.md`, for the owner, in plain words and in this order: what works; what
    does not; "Chosen without you"; existing files changed; test results; the decision text for qt-graphkit's
    `docs/decisions.md` (it gets the next free number at the merge, so do not add it there now); which files would conflict with `main`
    today (`git merge-tree --write-tree main explorer` in each worktree, which changes no branch).

Then stop. The owner tries it: offer to start it from the worktree, with their real settings left alone. Merging comes after
that, on their word, in the order graphkit-core, qt-graphkit, qt-graphkit-app. Right after the merge comes the review of how the
chat follows (section 9). Leave this brief's status `open` until then.

## Not in this brief

- **Phase 2:** several cards open at once; several chats about several repositories, through the API or local models.
- **Left out of the panel on purpose:** discard, force push, merge, rebase, stash, deleting branches, remote-only branches, resolving
  conflicts, staging part of a file, amending.
- **Later:** blame, file history, comparisons, selecting in the tree the file open in VS Code, adding every repository in a
  folder at once, creating, renaming or deleting files.
- The IntelliJ notes for our other controls (`~/src/drafts/explorer/intellij-observations.md`).
