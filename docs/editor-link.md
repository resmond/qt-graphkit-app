# The editor link

A running qt-graphkit-app can let an editor (the planned `qt-graphkit-vscode` extension), a
script or an agent use the window's tools: work items, materials, parts, the job draft and the
graph. Decision: qt-graphkit `docs/decisions.md` D18.

The link is off by default. Turn it on with **Work items > Editor link**, `--editor-link` at
start, or `editor_link = true` in the settings file. Only your user can reach it: the socket
and its discovery file are in your runtime directory.

## Finding a running app

Each app with the link open writes `$XDG_RUNTIME_DIR/qt-graphkit-app/<pid>.json` (mode 0600, in
a 0700 directory):

```json
{"pid": 4242, "socket": "/run/user/1000/qt-graphkit-app/4242.sock",
 "token": "...", "protocol": 1, "work_items_dir": "/home/ada/src/FreeCAD/.work-items"}
```

A client:
1. lists these files;
2. drops those whose process is gone;
3. picks the one whose `work_items_dir` is inside the repository it has open.

The app removes its file when the link closes, and clears out files of apps that were killed
when it starts.

## Messages

JSON-RPC 2.0 over the socket, one JSON message per line (UTF-8, `\n` after each). Requests
carry an `id`; notifications do not.

**1. `rpc.hello` first, with the token.**
- Request: `{token, client, protocol: 1}`.
- Reply: `{protocol, app, pid, work_items_dir, work_item, source, methods}`.
- Every other call before it fails with error `-32001`. A different protocol version fails
  with `-32002`, whose `data.protocol` gives the app's version.

**2. The tools: the same ones the app's chats use.**
- `tools.list {initiator}` returns `[{name, description, schema, needs_approval, group}]`.
  `schema` is the JSON Schema of the arguments.
- `tools.call {name, args, initiator}` returns `{content, is_error}`. `content` is the result
  as text, usually JSON, exactly as a chat sees it. A refused or failed call is a result with
  `is_error: true`, not a protocol error.

**3. The initiator says who asked.**
- `user`: the person acted in the editor. They get every tool, and no approval is asked.
- `agent`: a model asked. It gets Claude's tool profile, and tools that change something open
  the app's approval dialog.
- `host-agent`: a model asked through a host that has already asked the person before the
  call: Claude Code, through the MCP bridge below. Claude's tool profile, approved once, in
  Claude Code. This adds no trust: whoever holds the token can already call as `user`.
- If `initiator` is missing, `agent` is assumed.
- Some tools are offered **only to the user**: `import_material` reads a file from disk, so no
  model gets it, in the app's chats or over the link.

**Capture with provenance.** `add_material` and `import_material` take `origin_file` (a path
relative to the repository root), `lines`, `commit` and `origin_note` (for example
"uncommitted changes"). The app runs no git, so the editor supplies the commit. A path that is
absolute or leaves the repository is refused. `list_work_items` and `list_materials` return
file paths (`charter_path` and `iteration_paths`; `path` and `provenance_path`), so a client
opens files without knowing the directory layout.

**Labels and types.** A material may carry a short `label` (at most 40 characters) for trees
and lists; the title stays complete. Test cases (.scad, .csg, .FCStd files that reproduce a
behaviour) have their own type, `test-case`. `annotate_materials` changes the label, summary,
why, type, tags or anchors of several materials in one call (one approval for an agent); each
change is a new provenance version and the content never changes.

**Who is driving.** `claim_work_item {id, intent, session}` marks a work item as being worked
on, by the caller's backend and session, for a while (`minutes`, default 120; claiming again
renews it); `release_work_item` ends it. `list_work_items` and `read_work_item` give the live
claim as `driving`, and the app's work items window shows it. The claim is advisory: another
caller's claim is refused unless `take_over` (only when the person says so), and nothing else
is blocked. It is one file, `<work item>/driving.yaml`, kept out of git.

**4. Host methods.**
- `view.show {nodes: [id...]}` shows and selects graph nodes; returns `{shown}`.
- `window.raise {}` brings the window to the front.
- `editor.focus {work_item, material, target, file, kind, title, path}` says what the person
  has selected in the editor. The tool `editor_focus` (offered over the link only) gives it to
  a model, so "look at the selected material" works without pushing anything into a chat.

**5. Notifications from the app.**
- `workItems.changed {tool}`: a work item or material was written, by any chat or client.
  Read again what you show.

**Events the app sends graphkit-core** (B5: the core presents here, connected to the link as
client `graphkit-core`; the app sends events of note, the core keeps the rules):
- `events.selection {ids, source}`: the person's own selection, the last of a burst.
- `events.input {node, key, ids}`: Done on a `present.input` prompt.
- `events.perspective {perspective, steps, source}`: the perspective shown after a trail step.
- `events.query {query, ok, error}`: how a `present.query` went.
- `events.open {id, source}`: **Open in editor** on a graph node's right-click menu (or
  Work items > Open selected node in editor, Ctrl+Shift+E), offered while the core is on the
  link. The core finds the node's place (`graphkit_core.locate`) and sends every editor
  `editor.open`.
- `events.closing {}`: the link is about to close.

**6. Replies that come later.** A tool that waits for the person answers when they do, up to its
`wait` (seconds). Other requests are answered meanwhile, so match replies by `id`.

**Errors** use the JSON-RPC codes: `-32700` not JSON, `-32600` not a request, `-32601` no such
method, `-32602` bad parameters, `-32603` internal error.

## Guided display: showing the person something

The `guide_*` tools (decision D39; offered over the link only, for now) let an agent point at
things in the window, explain them and ask. The rules are graphkit-core's `guide`, the drawing
qt-graphkit's `GuideDisplay`, and the names of what can be pointed at `guide_targets.py` here.

| Tool | What it does |
|---|---|
| `guide_start {title, why, spoken, spoken_more}` | asks the person, in the window, whether to start |
| `guide_targets {within}` | the names of what can be pointed at now; a list's name gives its rows, `node:` the shown nodes; and `talk`, the person's choices for Speaking, Listening and Selecting; `review`, the order and the step the person is on (with `finding`, the member, if it is a finding: D50); `path.<n>`, the stages opened so far. A target that is off the stage says so in its note, and pointing at it goes there |
| `guide_point {target, text, spoken, spoken_more, cues}` | moves the pointer, lights the target and explains it. `cues`: nodes that light up when the voice comes to the words `say` (D53) |
| `guide_press {target, want}` | presses a target that only changes the view |
| `guide_ask {text, question, target, choices, reply, until_pressed, spoken, spoken_more, cues, wait}` | explains (`text`), asks (`question`, shown apart), and waits for a button, typed words, or the person's own press |
| `guide_answer {wait}` | waits on: the answer, or **Carry on** after a pause. If the question waited for a press in the review and the person went on another way: `{"moved": {"order", "step", ...}}` |
| `guide_heard {wait}` | listens: the next sentence the person sends with **Go** from the capture window (D51), unless it answers an open question: `said`, `time`, `marks` (number, target, title), `view` (what is shown) and `more` (how many are left). Works without a start and allows nothing more |
| `guide_marks {}` | what the person numbered with Ctrl+Alt+click or Selecting: title, text, size, the panel it is in; works without a start |
| `guide_mark {target, title}` | puts a number on a target, to ask about it |
| `guide_look {max_side}` | a picture of the whole window |
| `guide_stop {}` | ends it |

- **What saves is the person's.** A target is theirs alone to press unless it is registered as
  safe, so a new button starts out protected. `guide_targets` marks those `person_only`.
- **Pause and stop.** The person's click or key press pauses the guide, except while a question
  is open. While it is paused or stopped, every agent call that changes the view is refused, in
  the other tools too; the person's own (`user`) calls are not.
- **A guide script the person started** (D49) leads by itself: `guide_targets` says so in `script` (its title, its
  step, whether it leads), and every `guide_*` call but the reading ones is refused, as are other tools that
  change the view. Once they have left it, `guide_start` asks whether you may go on from there.
- **Steps of a review** (D45, D50). A proposed change has `review.step:Change`, `review.order.reasons`,
  `review.next`; a finding the same under `lenses.`: `lenses.step:Evidence`, `lenses.order.evidence`,
  `lenses.first`, `lenses.previous`, `lenses.next`, `lenses.final`. An agent may press those. The
  verdicts (`review.approve`..., `lenses.accept`, `lenses.reject`, `lenses.correct`) are the person's, and
  are shown at the step Verdict only. `lenses.member_next` goes to the next member of the list.
- **Listening** (D51). The window tells the person that an agent listens while `guide_heard` waits and for a
  minute after, so call it again after each sentence. Otherwise their sentences are copied to
  the clipboard, and no agent gets them later. After a sentence the line says that it waits for an answer, until
  a callout or the question of `guide_start` comes. The name shown is the one the MCP client gives itself.
- **Text.** Callouts show Markdown: bold, italics, code, paragraphs, simple lists. HTML is shown as
  written; pictures and links become their words.
- **Read aloud.** With Speaking on (D40), callouts are read without their marks, unless the agent
  wrote words for the ear, in two tiers (D42). `spoken` is the summary: one sentence that is
  enough by itself. `spoken_more` is the rest: two to four sentences that go on from it. The person
  hears the summary, and the rest on request (Space, or **More**), or both if they chose that. A
  `question` is read only if they turned that on; choices never are.
- **What may leave the computer.** `spoken` and `spoken_more` may be sent to a speech service, if
  the person has set one up. Nothing else is, so anything private belongs in `text` only.
- **The talk panel is the person's.** Its buttons (`talk.<row>.<choice>`, `talk.how`,
  `talk.pace`, `talk.detail.<summary or all>`, `talk.questions`, `talk.voice`, `talk.trigger`, `talk.answers`...) can be pointed at, and
  `until_pressed` can wait for one. No tool turns Speaking, Listening or Selecting on or off.
  So are the capture window's (D51): `capture.line`, `capture.microphone`, `capture.discard`,
  `capture.go`. Words the person sends from it answer a `guide_ask` with `reply`.
- **Folded panels** (D43, if the person turned that on). A target in a folded panel is not `visible`,
  and its `note` names the button that shows the panel again, `strip.lenses` or `strip.code`. An agent
  may press those. `exhibit_show` unfolds the code window too. The pointer arriving in a panel gives
  it the focus, and so the room.
- **Limits.** Panels detached into windows of their own, menus and dialogs cannot be pointed at.
  There is one guide per window.

## Exhibits: the code both of you look at

The `exhibit_*` tools (decision D41; offered over the link only, for now) open code in a window in
the app, say what the person sees there, and read and write comments. The rules are
graphkit-core's `exhibit`, the window qt-graphkit's `EvidenceWindows`, and what can be opened is
`evidence.py` here: the members of the picked lens and the nodes in the view that have source text.

| Tool | Effect | What it does |
|---|---|---|
| `exhibit_show {node, place, exhibit}` | view | opens a node's code by id, uid or name; or takes an open exhibit to a place |
| `exhibit_look {}` | read | what the person has in front of them now: exhibit, file, revision, lines in view, the clicked line, the selection, and where the mouse rests if they share it |
| `exhibit_read {place, exhibit}` | read | the code at a place, numbered, at most 200 lines a call |
| `exhibit_shade {place, role, why, clear, exhibit}` | view | shades a place as evidence, doubt or focus; `clear` takes the agent's own shades away |
| `exhibit_comments {state, exhibit}` | read | the saved comments on the file |
| `exhibit_comment {text, place, purpose, answer_to, exhibit}` | write | a comment at a place, or an answer to one, under the agent's name |
| `exhibit_close {exhibit}` | view | puts it away |

- **Places** are `lines=12`, `lines=12-15` and `lines=12;text=word`. Lines count from 1.
- **Pointing** is `guide_point` (or `guide_ask`) with `code:` before the place: `code:lines=12` in
  the exhibit shown last, `code:2:lines=12` in number 2. The page scrolls there. If the person
  scrolls meanwhile, the page is theirs and the answer says `in_view: false`.
- **Marks** on a line are named after it (`guide_marks`: "line 12 of ...", with the code).
- **The person's alone:** resolving, editing and dropping comments, sharing where the mouse rests,
  opening VS Code and the verdicts.
- **Comments are written without a question in the app.** They are marked as the agent's, kept on
  this computer, and never change the code. A bridge started with `--read-only` does not offer
  `exhibit_comment`.
- While a guide is paused or stopped, the tools that change the view are refused, as all others.

## The repositories in the Explorer

The Explorer panel lists the person's repositories and plain folders. Its tools (group `explorer`)
are offered to the app's chat and over the link. `repo` is a repository's name, as `explorer_repos`
gives it.

| Tool | Does | Approval |
|---|---|---|
| `explorer_repos` | the list, with branch, number of changes and which one is active | no |
| `repo_status` | changed files, staged and not staged | no |
| `repo_files` | files, by folder or part of a name | no |
| `repo_file` | lines of a file, on disk or at a commit | no |
| `repo_diff` | what changed in a file: not staged, staged, or in a commit | no |
| `repo_commits`, `repo_branches` | the latest commits; the local branches | no |
| `repo_stage`, `repo_unstage` | the files named | yes |
| `repo_commit` | commits the staged files, which must be exactly the ones listed | yes |
| `repo_switch` | switches to a branch, or creates one | yes |

- The reading tools may leave `repo` out. A call over the link then means the active repository; the
  chat's calls mean the one its conversation is about. The writing tools must name it.
- The answer comes when git is done, so match replies by `id`.
- There is no tool to push, fetch or pull, or to change the list: those are the person's.
- Not read: anything outside the repository, files git ignores, and files whose names say they hold
  secrets (`.env`, `*.pem`, `*.key` and the like). Their names may be listed.
- A write by Claude Code is approved in its own prompt. The app's list of agent writes notes it when
  git starts; if git refuses, the status bar says so.

## From Claude Code: the MCP bridge

`qt-graphkit-mcp` is a stdio MCP server that passes Claude Code's tool calls on, as
`host-agent`, to two places (B2, D21):

- **graphkit-core**, the repository's sidecar: the bridge starts it if none is running. Work
  items, materials, parts and the editor focus always go there, so their files have one writer.
  The VS Code extension talks to the core as well.
- **This app**, while its editor link is open on the repository: the graph, sources, the job
  draft, the viewer and the Explorer's repositories.

Register it once per repository (local scope: nothing is written into the repository):

```sh
cd ~/src/FreeCAD
claude mcp add -s local graphkit -- ~/src/qt-graphkit-app/.venv/bin/qt-graphkit-mcp --directory ~/src/FreeCAD
```

The app may start after Claude Code or restart. `graphkit_status` says what is running, and the
bridge tells Claude Code when tools appear or go. Work item and
material files are written only through the tools; a deny rule in the repository's
`.claude/settings.local.json` keeps Claude Code from editing them directly:

```json
{"permissions": {"deny": ["Edit(//home/you/src/FreeCAD/.work-items/**)"]}}
```

An `Edit(...)` rule covers every tool that writes files; `Write(...)` rules are never matched.

### Read-only

With `--read-only` the bridge offers only the tools that read, or change what the person sees:
describe, show, expand, select, query, text viewers, perspectives and `look_at_view`, and the
list and read tools of work items, materials and parts. Tools that write (saving a perspective,
creating or saving work items, adding materials, saving parts, publishing pages) are neither
listed nor run; a call to one is refused with the reason. Register it beside the full bridge,
under another name, for sessions that should only look:

```sh
claude mcp add -s local graphkit-read -- ~/src/qt-graphkit-app/.venv/bin/qt-graphkit-mcp --read-only --directory ~/src/FreeCAD
```

Each tool also tells Claude Code what it changes (`readOnlyHint` for the reading ones).

### Claude Code's writes, shown in the app

A write from Claude Code is approved in Claude Code's own prompt; the app does not ask again,
but shows it. Each `host-agent` call to a tool whose effect is `write` or `run` is kept in
graphkit-core's log (`graphkit_core.agent_writes`, in the user's state directory) and shown as a
notice in the status bar: graphkit-core sends its own tools' writes as `present.write`
{at, tool, who, work_item?, driver?, args?, error?}, and the app records the writes made through
its own link (graph, viewer and exhibit tools) the same way. **Work items > Agent writes...**
lists the log, newest first, writes made while the app was closed included; a row with a work
item opens it.

## From Python

```python
from pathlib import Path
from graphkit_core.rpc.client import Client

with Client.for_directory(Path.cwd()) as c:  # the app open on this repository
    print(c.hello["work_items_dir"])
    print(c.tool("list_work_items", {}, initiator="user")["content"])
```

The protocol, discovery, client, focus and bridge are in graphkit-core (`graphkit_core.rpc`), with
no Qt. The same client talks to the sidecar: its discovery files are under
`$XDG_RUNTIME_DIR/graphkit-core/` (`discovery.CORE_DIR`).
