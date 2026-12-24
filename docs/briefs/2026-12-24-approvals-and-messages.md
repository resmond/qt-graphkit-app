---
id: brief-2026-12-24-approvals-and-messages
kind: brief
track: T2
status: open
read_first:
  - CLAUDE.md
  - ../qt-graphkit/CLAUDE.md
  - ../graphkit-core/CLAUDE.md
  - ../graphkit-core/docs/briefs/2026-12-22-approved-writes-milestone.md
  - ~/src/drafts/explorer/intellij-observations.md
---
# Brief: approvals and messages - a question is seen, says what it does, and waits

**Acting repositories:** graphkit-core, qt-graphkit and qt-graphkit-app, in that order, by one session.
**After:** `brief-2026-12-24-explorer-phase-1`. Do not start until the Explorer is merged into `main` in all three.

It takes up D2, D3 and D6 to D9 of the IntelliJ observations. It is also the step "Approvals and popups" of the work item
**Surfaces** (`2026-12-22-surfaces-aligning-the-app-s-panels-overl-9209` in `~/src/drafts`). Do it once, in one of the two places: read
that work item's latest iteration first, and stop and tell the owner if the step is already done there.

## Where it stands (2026-12-24)

- **What went wrong.** On 2026-12-23 a save waited three minutes for an approval that never came. The question is a dialog box
  that belongs to the Chat panel (`ChatWidget.ask_approval`). It does not call for attention when the window is behind another,
  and it has no other sign.
- **What it says.** "The assistant wants to run save_perspective(name="…", …)", then the tool's description, with Yes and No. The
  owner has to work out what Yes does.
- **Who is asked.** Only the app's own chat and a model on the editor link (`agent`) lead to this dialog. Claude Code (`host-agent`) is
  approved once, in Claude Code. That is a recorded decision, and it stays.
- **While it is open** the dialog blocks the window: the owner cannot look at the graph or the diff the question is about.
- **After the caller gives up** (graphkit-core's Python `Client` waits 30 s) the dialog is still there, and a Yes still runs the action.
- **Messages** all go through `statusBar().showMessage(text, ms)` or the view's `MessageBubble`, which share one place in the bottom bar
  (qt-graphkit D74). A failure leaves after 8 to 10 seconds, just as a report does.
- **Why after the Explorer.** It adds four actions that need approval, and it teaches the chat's `ToolBox` to wait for a result that comes
  later. A question that does not block needs exactly that.

## The owner's to confirm

These are readings, not yet the owner's words. Build them as written unless the owner has changed them here.

1. **The question is a card above the bottom bar, at the right**, over the graph. It does not block the window. (Surfaces: everything opens
   upwards from the bar; the person and the assistant are at the right.)
2. **A failure stays until dismissed.** Reports leave by themselves, as now.
3. **The Chat button also gets a mark when a reply finished while the chat was hidden**, a quieter one than for a question.

## The task

### 1. A question that waits

- **The queue** is in graphkit-core, new module `approvals.py`, no Qt. A request holds the tool, its arguments, who asks, when, its words
  (section 2) and its state: waiting, approved, refused or withdrawn. It is answered once; later answers do nothing.
- **The card** shows who asks ("Claude, in the chat"), the question, the details and two buttons. It opens by itself and takes no
  keyboard focus, so typing goes on where it was and Enter in the chat can never approve. Clicks on it do nothing for its first half
  second, so that a click meant for what was there before is not an answer.
- **It stays until answered or withdrawn.** It has no time limit and no ×. The owner can rest it: then an item in the bottom bar says
  "1 question waiting", and a click opens the card again.
- **Several questions:** the oldest first, with "1 of 3". Each is answered by itself. There is no "allow all" and no "always allow".
- **Keys:** the item in the bar can be reached with Tab; in the card, Tab moves between the buttons and Esc rests the card. Esc never answers.
- **When the window is not in front:** `QApplication.alert(window)`, once per question, which marks it in the taskbar. The window is not
  raised and does not take the focus.
- **In the chat's transcript:** "Waiting for your answer: Save the perspective “Test bed”?", then the outcome in one line.
- **Withdrawn** when the caller is gone: *Stop*, *Clear* or a change of model in the chat, or the link's client left or gave up. The card
  then goes, and the transcript or the message place says "Withdrawn: Claude no longer waits for it". **A withdrawn question can never
  run its action.** Closing the app refuses what is waiting, with the existing "the chat window was closed".
- **Checked again on Yes:** the action runs with exactly the arguments shown. A tool that has its own check before acting (as the
  Explorer's commit) keeps it.

How it connects:
- `ToolBox._run`: `approver` may return a `Later`. The call goes on when that resolves, on the interface thread. *Stop* must release the
  waiting worker.
- `Dispatcher._call` in `rpc/protocol.py`: the same for `agent`. `can_wait` transports get the reply when it comes. Others are refused with
  "this needs the person's approval, and this connection cannot wait for it".
- `rpc/client.py`: when a call runs out of time, the client sends the notification `tools.withdraw {id}`. The dispatcher withdraws that
  request. A client that leaves withdraws all of its requests (`LinkServer.left`). For clients that do neither, a request over the
  link is withdrawn after 10 minutes. The chat's own questions have no such limit.
- `user` and `host-agent` calls behave exactly as today.

### 2. A button that says what it does

- `ToolSpec` gets one optional field: a function from the arguments to **words**: a question, the text of the Yes button, the text of the
  No button ("Don't" unless given) and a few detail lines. It is next to the tool it describes, in graphkit-core where the tool is.
- Every tool with `needs_approval` has them. A test like `tests/test_write_approval.py` fails for one that does not. For a tool without
  words at run time the card falls back to the tool's title and arguments; it never fails.
- The words use the names the owner sees (a title, not an id) and say what changes. Arguments are a model's text: shown as plain
  text, each detail cut at 300 characters with *Show all*.

| Tool | Question | Yes button |
|---|---|---|
| `save_perspective` | Save the perspective “Test bed”? (if it exists: Replace …?) | Save the perspective / Replace it |
| `create_work_item` | Create the work item “…”? | Create the work item |
| `save_iteration` | Save iteration 8 of “Surfaces”? | Save iteration 8 |
| `run_variants` | Run 12 runs of 4 variants? | Start 12 runs |
| `stop_variant_run` | Stop the run “…”? 5 of 12 are done. | Stop the run |
| `repo_commit` | Commit 2 files to main in qt-graphkit? | Commit 2 files |
| `repo_stage` | Stage 3 files in qt-graphkit? | Stage 3 files |
| `repo_switch` | Switch qt-graphkit from main to explorer? | Switch to explorer |

The rest follow the same pattern. List all of them, with their words, in the report, so the owner can read them in one go.

**The questions the app already asks the person** keep their dialog boxes, since the person has just clicked something, but lose Yes and
No. One small helper in qt-graphkit takes the question and the two button texts. Escape and closing the box always mean the second one.

| Where | Buttons |
|---|---|
| Save perspective, name exists (`main.py`) | Replace it · Keep the old one |
| Run variants (`variants_widget.py`) | Start 12 runs · Not now |
| Share material (`materials_widget.py`) | Share it · Keep it private |
| Delete recordings (`settings/dialog.py`) | Delete them · Keep them (the default) |

### 3. Messages: report, busy, problem

- A message has a kind, decided where it is said. The rule for each kind is in graphkit-core, new module `messages.py`, no Qt:
  - **report** ("Saved test-bed.toml"): leaves after 10 seconds.
  - **busy** ("Reading…"): stays while it lasts, as now.
  - **problem** ("Perspective: …"): stays until dismissed or until the same action succeeds, with a sign before the text and not only a
    colour. A report may stand in front of it for its time; then it comes back. The newest problem replaces an older one.
- A problem says what to do about it where we know, and has at most two actions (for example *Show details*, *Dismiss*). It never
  invents advice: without a known remedy it says what happened, and that is all.
- A question is never a message: it is a card (section 1).
- The place stays the one of D74, the message item of the bottom bar. One call in the app, `say(kind, text, action=None)`, replaces
  `showMessage` in the app's own code. In the repositories as they were on 2026-12-24 that is some 45 calls, most of them in `main.py`. Go
  through each and choose its kind; most `{exc}` texts are problems. A `showMessage` from elsewhere is a report.
- The warning boxes (`QMessageBox.warning` in Settings, Materials, Work items, Variants) stay as they are.

### 4. A mark on a panel's button

- The panel buttons get `set_news(name, level, why)` with the levels none, news and waiting. *Waiting* is a filled dot, *news* a ring, so shape
  tells them apart as well as colour. The button's icon does not change. The tooltip adds the reason: "Chat: 1 question waiting".
- **Chat, waiting:** while a question from the chat or the link waits, also when the panel is hidden.
- **Chat, news:** a reply finished while the panel was hidden. Showing the panel clears it.
- No other panel uses it yet. The mark also shows when the owner has moved the button to another bar.

## Rules

- Rules and texts in graphkit-core, drawing in qt-graphkit, wiring in the app (ADR 0006). `chat/` does not learn about the window.
- The look is that of the existing cards (`mwidget.design`, D72 to D74). Popups inside panels have two open briefs of their own
  (`2026-12-22-popups-in-panels-read` and `-check`): use what they have built if it is there; do not redo it here.
- Which tools need approval, and who approves for whom, do not change.
- Each repository's checks pass before each commit; the three test suites can run at the same time. A commit per section and
  repository. No push.
- Tests never open a dialog box that waits, and use throwaway folders and repositories only.
- Take the next free number in qt-graphkit's `docs/decisions.md` for what is decided here.

## Order

1. Section 2's words, since they stand alone and improve today's dialog at once.
2. Section 1, first the queue, then `ToolBox` and the dispatcher, then the card.
3. Section 4.
4. Section 3.

## Done when

1. **The case of 2026-12-23:** with the Chat panel hidden, a tool that needs approval is called from the chat. The card is in sight, the
   bar and the Chat button say that a question waits, and after a time longer than three minutes (a test clock) it still does. Yes
   then runs the action once.
2. While a question waits, the graph can be moved, a panel opened and text typed. Enter in the chat box answers nothing.
3. *Stop*, *Clear*, a change of model, a client that leaves and a client that runs out of time each withdraw the question. A click on Yes
   at that very moment does not run the action.
4. Closing the window with a question waiting releases the chat's worker, and the app ends.
5. Three questions at once are answered one by one, in order, each with its own result.
6. `host-agent` and `user` calls show no card. The existing tests for approval still pass.
7. Every tool that needs approval has words, and no question in the app has a button that says Yes, No or OK.
8. A failure is still there after a minute and after a report has passed in front of it. A report is gone after 10 seconds.
9. Pictures, looked at, in both schemes and both densities, and in a window 1000 px wide: a question, a resting question, three
   questions, a problem, both marks. The card does not cover the bar or an open card at the right.
10. The owner has tried it once: a perspective saved from the chat with the Chat panel hidden.

Then report the step "Approvals and popups" as done to the session that drives the Surfaces work item, or note it there if nobody does.

## Not in this brief

- Asking again in the app for what Claude Code approved; "always allow"; approving several at once (the write journal, planned later).
- Raising the window, sounds, spoken questions and desktop notifications. If the taskbar mark proves too quiet, that is the next step.
- A history of messages. Agent writes keeps its own list.
- The other IntelliJ observations: rows, looking inside, finding, empty panels, tooltips with keys.
