# qt-graphkit-app

Standalone app that hosts and tests [qt-graphkit](https://github.com/resmond/qt-graphkit). It expects `qt-graphkit` and
[qt-graphkit-linuxcnc](https://github.com/resmond/qt-graphkit-linuxcnc) checked out next to it
(`../qt-graphkit`, `../qt-graphkit-linuxcnc`: editable uv path dependencies).

```
uv sync
uv run qt-graphkit-app      # main window: graph area + Python console
uv run pytest
```

Status: Phase 4 started. The window holds qt-graphkit's `GraphWidget` (scene, property panel,
messages), a **Source** menu (a built-in PartDesign demo, plus the Neo4j databases and LinuxCNC HAL
configurations in your local config, below), a **Query** menu (the open source's named queries, e.g. codegraph's "A class, its methods
and their callers"), a **View** card in the bottom bar (the perspective in use and Save, which keeps the look and the
nodes shown; Arrange graph `Ctrl+L`, Expand `Ctrl+E`, Hide `Del`) and a Python
console whose `gk` drives the same graph you see:

```
gk.show('PartDesign::Pad'); gk.expand('PartDesign::Pad'); gk.selected
gk.on_selection(print)
run('examples/type_hierarchy.py')
```

The app reopens the source that was open when it last ran (`--source` names another); with none
open, the empty graph says how to open one. Claude can open one too (`open_source`, which you
approve).

The window is one desk of panels (qt-graphkit D69, MPanels): the graph in the centre, with the
property panel over its top right and panel buttons down its right edge (below); work items on
the left; Lenses, Review and the Revelation-renderer on the right; the **Cypher viewer**, the
**Chat**, the job builder and the **Console** along the bottom. Each
panel has a bar: drag it to move the panel (a docked one comes loose). Near the left, right or bottom
edge, or over a docked panel, an outline shows where it docks when you let go. ◱ shrinks it, ⇱ floats
it and ⇲ docks it where it was docked last, × hides it, ⋯ has its text size, its own options and its attention;
right-click the bar to dock it at a side, or put it beside or below in another panel. Drag the gap
between areas, or between two panels in one area, to resize them. **Layout** in the bottom bar has the standard layout, Make room, a list of every panel and the
desk's looks (text size, density, motion, scheme, tone). The desk zooms and pans: Ctrl+wheel on the empty desk or
Ctrl+Shift+wheel anywhere, − 100% + Fit
all in the bottom bar, Ctrl+Shift+− / + / 0 / 9; zoom out to arrange panels beyond the window,
then back in. The layout is kept between runs. Work items and materials are kept in the editor
now (qt-graphkit-vscode), so the **Work items** and **Chat** panels are hidden at start:
**Work items > Show work items** brings the first back (the graph is then centred, the property
panel as wide as the work items), and the chat opens when something asks for it.
`classic_panels = true` in the settings shows both at start.

Over the graph (qt-graphkit D27):
- **Messages** ("28 nodes shown") come up in a small rounded box at the graph's bottom left and
  stay until you click them or the graph changes again.
- **Properties** are off until **Settings > General > Show the selected node's properties** is
  ticked (qt-graphkit D119: the panel waits to be worked on). Ticked, they
  float as a card over the graph's right side while a node is selected: drag its
  title bar to move it, its corner to resize it. The arrow in its title row puts it in a side
  panel beside the graph; that panel's button floats it again. The app remembers which you
  chose.
- **Panning:** drag with the left button on empty space, or hold Ctrl and drag anywhere (over
  small, dense nodes it never picks one up). Shift + drag on empty space draws a selection box.
  The right-button drag on empty space still pans, and the middle button as before.
- **Panel buttons** down the graph's top right edge show and hide the **Cypher viewer**, the
  **Console** and the **Lenses** panel; none is shown at start. Each comes up as a card over
  the graph (move it by its bar, resize it by its corner, close it with its ×); its ⇲ docks it
  in its area and ⇱ floats it again. The app remembers where you put each. A greyed button is a panel that cannot be used now (for now all can).
- **Outline**: **Source > Open a draft outline...** shows a draft of an axis (`<name>.draft.yaml`) as rows, in a panel docked on
  the right. Its ⋯ has **Design anchors**: an @ beside each fold mark opens the clause that builds the rows under it, which you
  change with the panel as the preview (qt-graphkit `docs/cascades.md`).
- **Journeys** (experimental; `docs/journeys.md`): **Journey** in the Explorer opens a journey file,
  such as `from-top-to-x` with the codegraph source. Its guesses are listed under it
  (the row of buttons along the bottom was dropped on 2026-12-16). Choosing one shows its view, and a card says what the guess is, what the view
  shows, what the chat would be told and what is not built yet. The last journey opened comes
  back at the next start; **Close journey** removes the buttons. While a journey is open, a
  selected node has buttons around it (its **mutations**: Dependencies, Inside, Called by, a
  pathway). They fade in while the cursor is near it. Pressing one moves the node to an edge of
  the view and brings in what the question needs.
- **Settings > General** sets the message size (compact, normal, large), whether properties
  are shown at all, whether they float at start, and the card's opacity (100% by default:
  nothing shows through).

The **Cypher viewer** shows a page Claude publishes as it works on a query (`publish_view`):
the question, the Cypher, its parameters, what it returns, the schema it relies on, what to try
next. **Cypher text** switches to the query alone, as plain text you can edit. Claude reads
back (`read_view`) your edits and what you did since: the nodes you selected in the graph, the
queries you ran, the mode you chose, and answers them in its next page. Each page is a new
version (in the work item's `views/` when Claude names one, else a cache directory); older ones
are in the drop-down, read only. Links in a page are not followed. **Ctrl+`** (or the Console button
over the graph) hides and shows the console; the row is shared again either way.
The console's **Console / Preview** buttons flip it to a read-only preview (Explorer > Workshop > Preview,
Ctrl+Shift+P) of the work item version, the selected material, the job draft as the YAML it would
save, what a Save would change (a diff against the job version reopened, or the last one
saved), or the selected catalog part. Markdown is rendered, other formats shown as text, links
are not followed, and the preview follows the selection and the draft as they change. Materials
are shown as written unless **Render Markdown** is ticked, as their text comes from outside.
Output that arrives while the console is hidden or flipped marks its button with a dot.

The console's input is on top and its output below, with a splitter between them (the input
has three quarters at first). Enter runs what you typed when it is a complete statement (an open
block or bracket gets a new, indented line, and an empty line ends the block); Shift+Enter adds
a line, Ctrl+Enter always runs, and Up and Down on the first and last line go through the
history. A block runs as a whole, with the value of its last expression shown. Typing or pasting
in the output goes to the input. **History** and **Exceptions** (in the panel's title row) open
the commands run so far (click one to edit it again, double-click to run it) and the
exceptions' stacks under the output. Each panel's controls share its title row with the detach
and close buttons.

The **Chat** panel talks to Claude about the graph you see, and Claude can act on it: describe
the view, run the source's named queries, show, expand and select nodes, and read a node's
properties. Every action appears in the transcript and in the graph. The panel's **⋯** switches
between Claude (`claude-opus-5-5`, via the Anthropic Messages API) and a model-free echo backend
(`/tools` lists the actions, `/call select {"node_ids": ["PartDesign::Pad"]}` calls one). **⋯ > Explore only** keeps the chat to the tools that read or
change the view: it saves and runs nothing (no approvals to answer), from its next request.

Each user supplies their own Claude API key (from platform.claude.com > API keys): enter it in
**⋯ > All settings...** (top right, Ctrl+,), which keeps it in that user's keyring (KDE Wallet or GNOME
Keyring via the Secret Service, the macOS Keychain, the Windows Credential Manager), never in a
file; **Test key** checks it with a free request. Without a stored key the app falls back to the
Anthropic SDK's own lookup (`ANTHROPIC_API_KEY`, or a profile from `ant auth login`). API use is
billed to the Console organization the key belongs to, separately from any claude.ai or Claude
Code subscription; don't export `ANTHROPIC_API_KEY` in your shell profile, as Claude Code would
then bill to it too.

Settings also chooses light or dark (dark is Qt's Fusion style with a dark palette), Claude's
model, effort and reply length, the chat open at start, and local
model servers (below; a server's bearer token, if it needs one, goes in the keyring too). The
choices are saved per user in `~/.config/qt-graphkit-app/settings.toml` (or
`$QT_GRAPHKIT_APP_SETTINGS`), which the app writes; it holds no keys.

Each message to Claude is a billed API request. A request Claude declines is retried on a fallback
model the API chooses (server-side fallback); one that is still declined is shown and taken out of
the conversation.

A local model server joins the choices in the Chat panel's **⋯** when added in **Settings > Local LLMs**, or with an
`[llm.<name>]` table in the hand-written local config (below; a name may be in only one of them). Any server with the OpenAI-compatible chat API works: llama.cpp's `llama-server` (run
with `--jinja` for tool calls), vLLM, LM Studio. The local model gets the same graph actions;
set `tools = false` for a server or model without tool calling.

```toml
[llm.local]
url = "http://127.0.0.1:8080/v1"
tools = true
timeout = 900          # seconds to wait for a token (a big prompt can take minutes)
```

For a server that listens only on its own machine, set **SSH tunnel** (`ssh_tunnel = "user@host"`) (keys or an
agent; no password prompt) and give `url` as seen from that machine (`http://127.0.0.1:8080/v1`):
the app opens the tunnel when the model is first used and closes it on exit.

Where the server tells (llama.cpp's `/slots` and `/props`), the chat waits while the server is
busy with another request (e.g. an analysis job on a one-slot server), and keeps the conversation
within about 3/4 of the model's context by dropping the oldest exchanges, saying so in the
transcript (`context_tokens = ...` sets the size for a server that does not report it). A thinking
model's reasoning is not shown, only "(thinking...)"; Stop works while the server is busy or still
reading the prompt.

**Work items** (the panel at the top left; also in the Explorer; Ctrl+Shift+W) are tasks people
write down and share. Each has a **charter** (title, intent, background, related work: the part
that rarely changes) and **iterations**, each a fresh picture of where things stand (plan, open
questions, notes). Pick a work item, then its latest iteration or a charter version; **Open in
chat** starts a Claude conversation that reads it, and Claude can save what was worked out as a
new iteration, or propose a revised charter (you approve each save). Each is a new Markdown file
with its record (a table, and YAML for programs) at the bottom, never rewritten:

```
.work-items/2026-12-02-pad-callers-sweep-7f3a/charter-v1-0c4e.md
.work-items/2026-12-02-pad-callers-sweep-7f3a/iterations/v1-5d20.md
.work-items/2026-12-02-pad-callers-sweep-7f3a/iterations/v2-a91b.md
```

The directory is `.work-items/` at the root of the repository the open source's files are in
(or the directory the app was started from), unless Settings names another one, along with the
author name written into each file. The app does no git: commit, branch, merge and push the
directory as you would any other files; iterations saved on separate branches merge side by side.
**Export** and **Import** move one work item as a single file, to send outside git.

Each work item collects **materials** in its **Materials** tab: documents and clips kept with
their provenance, such as an excerpt of a blog post about an error, a feature request, a clip
from literature, or a crash log. They are text (Markdown, plain text, logs, YAML, JSON,
source code, OpenSCAD `.scad` and `.csg`...), plus FreeCAD documents (`.FCStd`), kept as they
are for test scripts and FreeCAD itself while the chats read a text view of them. **Add file** (or drop files on the tab) and **Paste** keep a material,
**private** by default, under `materials/private/`, which the app keeps out of git with a
`.gitignore`. **Share** moves it out, once you have checked it holds nothing private. **Edit
notes** saves a new provenance version; the text never changes. **Open in chat** has the chat
read it, and **Show in view** shows the graph nodes it is anchored to. The chats list and read
materials in pages, and add one only with your approval. The app never fetches a URL: paste the
text and record the URL as its origin. The directory layout is in
[docs/work-item-layout.md](docs/work-item-layout.md).

The **Variants** tab shows the work item's **variant matrices**: variants of some code (each a
revision with a patch, or the change a commit made) run on a set of inputs, with repeats, to
compare candidate fixes (graphkit-core `variants`; the chat or Claude Code saves a matrix with
`save_variant_matrix`). Selecting a matrix shows its dry run: every run and an estimate.
**Run...** asks, with the estimate, then starts it in a process of its own; **Prepare for
later** makes a run and puts its command on the clipboard, for a night queue. The runs list
follows progress; a run shows its comparison (a table per measure, variants against inputs,
failures with their last output line), and **Keep comparison...** keeps it as a material.

The **backstage window** (**Explorer > Workshop > Backstage**, Ctrl+Shift+K; qt-graphkit decision D32)
shows how the graph view is made, as a graph of its own in a separate window that can sit on
another screen, where it reopens next time. It follows the view and shows each stage in the
order it acts, each as a card with the values in effect:
- the query and its arguments;
- interest;
- the perspective's rules, one card each;
- the shape (pose, nest, arrangement or the layered layout);
- camera;
- roll-out;
- change steps.

Select a card and its controls open inside the card, which grows to hold them; the chain is
laid out again and the view moves to the card (Escape closes it). Numbers are set by spin box
or slider, choices by buttons, colours from a **colour wheel**, and text as you would expect. A
rule's card lists the channels it sets, each with × to take it away, and offers the others
under *Add*. Each change is checked, applied to the view at once and recorded in the trail, so
**Back** undoes it. A value that is not allowed says why, in the card.

Colours come from a **palette**: a finite list of named colours (qt-graphkit decision D33).
Each colour may have **roles**, aliases that say what it is for ("1st level - key", "2nd level -
key", "context", "highlight"...). A rule can name a colour or a role. The wheel shows the
colours around a ring and the neutrals in the middle, with the roles as chips below it. A
`palette.toml` in the work items folder replaces the default palette:

```toml
[[colors]]
name = "teal"
hex = "#2a8c8c"
aliases = ["1st level - key"]

[[colors]]
name = "grey"
hex = "#8a8f98"
aliases = ["background"]
neutral = true
```

Besides colour, a node rule can set an **emphasis**: a strong border, a halo, a dashed border
or a bold name.

Around the selected card stand **guideposts**, floating buttons that offer either a way on or a
quick setting:
- the ways on go to the stage before and after, to the rules, and from a Why card to the rules
  and port it names;
- the quick settings are a rule's emphasis, the face of a pose, and a brisk or calm pace for
  the change steps.

A query can be built in the Backstage window as a **walk** (qt-graphkit decision D35): a
**focus** (nodes of a label with some property values, or the node selected in the view), then
**steps** out from it, each along one relationship in one direction. What step *n* reaches is
ring *n*. The main view shows the results as each change lands, in the plain view. The cards
are built on the source's **schema graph**: when a source opens, its labels and relationships
are counted (once per revision, off the GUI thread, cached in `~/.cache/qt-graphkit-app/`).
So a card offers only what exists, and each step says its **cardinality class**: none, one,
optional, few, many or huge, by how many edges a node has along it.
- On the query card, guideposts start a walk: from a **walk template** that fits the source,
  from the node selected in the view, or from one of the largest labels.
- On the last card, they offer the next steps, busiest first, each with its class.
- On a step, they reverse it, keep only one label, or take it away.
- On the focus, **End walk**.

Another query (a journey's guess, a named query) ends the walk.

**Walk templates** are walks kept for reuse, with a placeholder (such as a function's name) in
the focus. Four come with the app, for the codegraph source: callers, callees and overrides of
a function, and subclasses of a class. **Save walk as template...** keeps the walk in use in
the work items folder's `walk-templates/`; a saved one with the same name hides a bundled one.

The chat can build the same walk with you: it reads the schema and the walk, starts from a
template, and changes one step at a time, through the same checks as the cards. Every edit,
yours or the chat's, is in the one trail, the chat's marked as such, and the Backstage window's
status line says when the last change was the chat's. The chat asks before saving a template.
An agent working through the editor link or the MCP bridge (even with `--read-only`) can do the
same. Its edits are marked as an agent's, and it can read which card you have open in the
Backstage window.

Select a node in the view and the **trace strip** along the bottom of the Backstage window shows
how it came: back along the walk to its focus, each step named on its edge, then its look. The
cards it came by are emphasised. Choose a walk card and its ring lights up in the view; choose
a stop in the strip and its node does. A stop's guideposts walk from there, step on (from the
last ring), **Exclude this** (the walk never brings it in again), or go to the card that brought
it in. Click a connection in the view to select its edge: an **Edge** card offers a walk along
it, its type's rule, or hiding its type.

With a node selected in the view, a **Why** card says how that node got its look (the rules
that matched, the port it stands under, its form), with lines to those rules.

**Save tuning set...** keeps the changes made so far, and the state they reached, in the work
items folder's `tuning-sets/`:
- the tunings in order;
- the view settings;
- the perspective as it stood, beside them as `<name>.perspective.toml`.

The **Lenses** pane (its button over the graph, Ctrl+Shift+L) lists the saved **lenses**: named
selections of nodes (decision D26), from a model job's results collection with conditions on its
answers and a review filter, or from a named query of the source. They are TOML files in the
work items folder's `lenses/` (graphkit-core `lens`); **New lens...** writes one from a template,
or a chat proposes one with `save_lens`. Pick one lens, or several (Ctrl+click) to combine them
(in all, or in any). The members are listed with their review state (unreviewed, accepted,
corrected, rejected), which can filter the list, with the run's counts and precision; **Show in
view** shows them alone, in place of what was shown, and a member shows its record (the model's answer, corrections, the
latest verdict) and is selected in the view. **Right**, **Wrong** and **Partly
right...** (the fields that should have been different) record your verdict on its claim
(accepted, rejected, corrected), with an optional note, and move to
the next member, so a sample can be walked; a member's right-click menu in the view offers the
same verdicts. Verdicts are review records written beside the run
(or in the source's `reviews` folder), never edits to its records; a chat proposes one with
`review_result`, which you approve. The source names its results folders in `sources.toml`
(`results`, below).

A finding is judged in **steps**, like a proposed change (decision D50, provisional). The
**introduction** says what you judge and lets you choose an order: **Claim first** (Claim, Evidence,
Doubt, Verdict) or **Evidence first** (Evidence, Claim, Doubt, Verdict). It is remembered, and you can
switch at any step. **First**, **Previous**, **Next**, **Final** and the steps' names lead through it; no
step is closed.

- **Claim** is the model's answer. **Show the rule** unfolds the instructions the model was given
  (decision D44), when a file with that name and the same hash is found: in the results collection,
  in the folder the collection is in, or in one of `rule_folders = ["~/prompts"]` in the settings file.
- **Evidence** opens the function in a window beside the panel, at the revision it was judged at, with
  the evidence lines shaded; the lines named in the panel are links to it.
- **Doubt** begins with your **earlier verdicts on similar claims** in this collection: the same kind of
  function and the same kind of answer, by the rule stated there. Each is a link to that member, whose
  page leads back. Then it lists reasons, not a score: which other models (or a static analysis)
  answered differently, on which field and with what value, and evidence that is missing or outside
  the function. **Other opinions** names who is compared, one run a model, read from the collections
  in the same folder; untick any you don't want to count. That several agree is not proof.
- **Verdict** names the steps you have not seen and has the three buttons, the claim in one line just
  above them. You can judge again later: the later verdict counts, the earlier one stays in the file.
  The order you used and the steps you saw are saved with it.

The list can be ordered **most doubtful first**. Without other collections, or without a checkout to
show code from, the rest of the panel works the same.

The **code window** shows any node with source text (its menu: **Show code in a window**), from the
checkouts the source names. The line under its title says which file, lines and revision you see,
and whether the graph's revision is the same there.

- It opens large enough for 100 characters by 30 lines at your text size, if the window has the
  room. Move or resize it, and it opens that way from then on.
- It shows the function and a few lines around it; links above and below show more. **Find**
  searches the whole file; Ctrl+wheel or **A−**/**A+** changes the size.
- **Pin** keeps it open, and the next code gets a window of its own.
- **Copy code** copies without line numbers and notes. **Open in VS Code** opens your working copy
  at the line, and says when that is not the same text.
- **Comment**: click a line number or select lines, then **Comment...**. A numbered mark on a line
  becomes a comment in one click. Answer, edit, resolve or drop it under its line. When the file
  changes, a comment follows its text, and says so, or is shown as detached when the text is gone.
  Comments are files in `~/.local/share/qt-graphkit-app/comments` (`$XDG_DATA_HOME`), readable by you
  only and never in a checkout.
- **Share where my mouse rests** lets an agent ask which line your mouse is on. It is off at every
  start, shows a sign while on, and nothing is logged.

**The two lists fold** (decision D46). Pick a lens and its list becomes one line; pick a member and that
list does too, so that the page gets the height. The line keeps the name, the review state, which of how
many, and a filter that is on. Click a line to open its list again, Escape to fold it; the arrows beside
the members' line go to the previous and the next member. With Ctrl or Shift, or on the way through a
list with the arrow keys, it waits until you press Enter or go elsewhere.

### Review a proposed change

A provisional way of showing a review (decision D45). Name a folder of proposed changes for a source
(`changes = "~/changes"` in `sources.toml`), then open **Review** (its button over the graph,
Ctrl+Shift+R) and pick one. Nothing here merges or changes code: a verdict is a recommendation.

- The **introduction** says what you judge, how large it is and where, and what your verdict does.
- Choose an order: **Change first** (Change, Reason, Evidence, Doubt, Verdict) or **Reasons first**
  (Reason, Evidence, Change, Doubt, Verdict). It is remembered, and you can switch at any step.
- **First**, **Previous**, **Next** and **Final** lead through the steps, and so does a click on a
  step's name. **Final** goes straight to the verdict, which names the steps you have not seen.
- The **diff** is in a window beside the panel: both line numbers, `-` and `+`, the changed words
  stronger. Red and green mean removed and added, nothing else; **Settings > General > Changes** has
  orange and blue instead. **Viewed** folds a file; links show more lines around a change.
- Evidence and doubt are marked in the margin with their word, each from its own step on.
- Click a line number, then **Comment...**: the comment stands under its line, on its side.
- **Approve**, **Request changes** or **Comment**. The last two need a note. Verdicts are lines in
  `<folder>/reviews/<name>/`, with the order you used and the steps you saw.

A proposed change is a file `<folder>/<name>.toml`. `project` is a name from the source's checkouts:

```toml
title = "Say more in the greeting"
project = "demo"
base = "1111111"                  # the two commits to compare
head = "2222222"
summary = "One line in one file."
reason = "Why, in Markdown."
[[evidence]]
text = "What supports it."
file = "src/a.cpp"                # optional: a place in the change
side = "new"                      # or "old"
lines = "12-14"
[[doubt]]
text = "What speaks against it."
[[check]]
name = "Full build"
result = "passed"
```

An agent that guides you may change the order and the step and point at any line, but the three
verdicts are yours to press.

**Play-pen:** with `play_pen = true` in the settings file the window says PLAY-PEN, and every verdict
and log line written carries `play_pen: true`, so that trying things out is not mistaken for work.

### The presenter's window, and guide scripts

A prototype to try (decision D49, proposed). **Explorer > Workshop > Presenter's window** (Ctrl+Shift+N) opens a window for
your second screen. During a review it shows the steps as a line, the present step with what there is to say,
what comes next, the words of the voice, the time, and what was last pressed in the main window. Its buttons, a
click on a step and the keys (Left, Right, Page Up, Page Down, Home, End) move the review in the main window. So does the space
bar, as the large **Continue…** button does, except while you type an answer. One thing at a time is amber: the words while
they are read aloud, then what you are to do.
Verdicts are given there only, and nothing of this window is drawn there. **F11** fills the screen. A Wayland desktop
only lets the app name the screen of a window that fills it, so with two screens it opens that way there;
Escape ends it.

A **guide script** is a file of steps that a guide follows: what to press to get there, what to point at, the
words, what to wait for, and what should be true afterwards. Name a folder of them in the source's entry
(`scripts = "~/scripts"` in `sources.toml`), then pick one under **Journey** in the Explorer and press **Start**; or use
**Script** and **Begin** in the presenter's window, which need not be open otherwise. On its line under Journey you can also

- **leave the script** at any step, and go on by hand or with an agent (the guide's **Stop** leaves it too);
- **go on with the script**, at the step for what is in view now;
- **prepare the voice:** the recordings of all its lines are made now, so that none has to wait later.

Move the review by hand, and the script follows; if it has no step for that place, it says so and waits. An
agent on the editor link cannot move a script that you started.

`examples/scripts/proposed-change.toml` is one, over a made-up
change. It can be tried in a play-pen of its own, or run as a hidden test:

```sh
uv run python -m qt_graphkit_app.script_check --open    # two windows
uv run python -m qt_graphkit_app.script_check           # the test: passed or failed for each step
```

**Words that point** (provisional, decision D53). A step's `cues` tie words of what is spoken to nodes of the graph.
When the voice comes to them, the nodes light up, with their links if you like, and the rest steps back a little; what
was named before stays faintly lit until the callout ends. With Speaking off they come at reading pace. Your selection,
highlight and lenses are not touched, and the view moves only when none of the nodes is in it.
`examples/modules/scripts/part.toml` is an example, on a small made-up graph:

```sh
uv run python -m qt_graphkit_app.script_check examples/modules/scripts/part.toml \
    --graph examples/modules/graph.toml --open
```

**Asking somebody to look at something new** in the running app is done with a guide script too, rehearsed first in an
invisible desktop as large as their screen: [How a live review is made](docs/live-reviews.md).

### One thing at a time, and the way back

Also provisional (decision D47). When you open a review, or the code of a lens's member, the graph leaves
the view with everything that belongs to it, and the review or the code has the whole window. Nothing is
lost: the graph comes back exactly as it was, and no query runs again.

- A **line at the top** names where you are and how you got there, from the second piece on:
  *Start: PartDesign::Pad › Review: ...*. Click a piece to go there; **Alt+Left** and **Alt+Right** do
  the same. What you came back from stays to the right until you open something new.
- The panels' buttons are at the right end of that line while the graph is away.
- What needs the graph brings it back by itself: **Show in view**, a journey, a query, another source.

### Make room for what is in focus

An experiment (decision D43), off until you turn it on in **Settings > General** (`make_room = true`
in the settings file). It is about Lenses, the code window and the graph:

- Click in one of them, or open it, and it gets the room it needs. The guide's pointer arriving does
  the same; a mouse passing over does nothing.
- If the others no longer fit, they fold to **a strip at the left edge**. A click on it shows the
  panel again, and then that one has the focus.
- Close the panel in focus, or turn the setting off, and everything goes back to where you had it.
- What you move, resize or **Pin** stays as it is until you close it. A comment you are writing keeps
  its window in place.
- **Show the movement** (`make_room_movement`) can be turned off.

The properties and the other panels take no part yet, and can lie over the code.

With **Highlight** on, the picked lenses' members get a highlight border in the view, and their
results collections' answers are put on the nodes as an **overlay**: values named by job
(`dag-mutation.directness`, `dag-mutation.review`), shown in italics in the property panel and
never written to the source. They are greyed, and `dag-mutation.stale` is true, when the record
was judged at another revision than the graph was read at. Perspective rules see overlay values
like properties (quote the name: `where = { "dag-mutation.directness" = "direct" }`) and match
lens members with `match = { lens = "dag-mutators" }` (a results lens, by its file name).

An agent can **show you something in the window** (guided display, decision D39): over the editor
link, Claude Code asks to start, moves a pointer of its own to a button, a row or a node, explains
it in a callout, presses what only changes the view, and waits for your answer. It can also point at
a line or a word in the code window. The verdicts
on a claim and anything else that saves stay yours to press. Your own click or key press pauses
it (**Carry on** resumes), and **Stop** ends it. See `docs/editor-link.md`.

**Marks** let you say exactly what you mean: **Ctrl+Alt+click** numbers a button, a row, a node, a
text box or a menu, so you can write "#1 is too small" to an agent that reads the marks. The same
click takes a mark away, with **Shift** too it marks the whole list or panel around, and **Esc**
clears them all. Marking presses nothing. Windows of their own (a detached panel, a dialog) cannot
be marked.

The **talk panel** rests in the bottom bar, at the far left: **Speaking** and **Listening**, bold green while on; a
click on a word turns it on or off. **⋯**, or **Alt+T**, opens the panel above it; **Esc** or a second click closes it,
and **Pin** keeps it open. Right-click the bar to leave it out. It has three choices, each **Off**, **On** or **Once** (decision D40):

- **Speaking**: the app reads an agent's callouts aloud, in this computer's own voice
  (speech-dispatcher's `spd-say`, on Linux) or in voices you add (below). Without a voice the row
  says why, and everything else works. What was said is logged beside the app's state file
  (`spoken.jsonl`), on this computer only.
- **Listening**: the app hears you, once the settings name a speech server (below). The microphone is
  open only while this is on, and your words wait in the capture window.
- **Selecting**: a plain click marks, as Ctrl+Alt+click does, while the window has a coloured edge.
  **Esc** turns it off and keeps the marks; **Esc** again clears them.

**Voice** in the Speaking row unfolds how it speaks (decision D42):

- **Pace**, for every voice, from the next line on.
- **Detail**: *Summary* reads one sentence of each callout, and **Space** (or **More** in the
  callout) reads the rest; again stops it. *All* reads both. In a box for typing, Space is a space.
- **Speak questions**: a callout's question is only shown unless you turn this on.
- With voices of your own: who speaks **First**, **Say it again as** (the last line in another
  voice), and **I prefer this one** (noted in a small file on this computer).

### The capture window

**Ctrl+Shift+Space**, or a click on **Listening** in the bottom bar, opens a line low in the window (decision D51,
provisional). Speak: the words appear, fainter while they may still change. Click into the line to
edit it; what you change stays. Nothing leaves it until you press **Go** (Enter). Go answers the
guide's question if that expects words; else it goes to the agent that listens over the editor link
(`guide_heard`); else it copies the line, to paste anywhere. The line says which, before and after. **Esc** discards;
on an empty line it stops listening. If the app cannot hear, the line says why.

**Trigger word**, under Listening in the talk panel, lets you send the line by voice (decision D52,
provisional). It is off at first; the word is `go` until you write another, of up to three words. It
counts only by itself, after a pause: "Tell me about this part." (pause) "Go." A short pause will do
if the recogniser makes "Go." a sentence of its own. If you have just changed the line by hand, press
Go instead.

**Spoken answers**, beside it, lets you answer the callout on the screen by voice (decision D54,
provisional); it is off at first too. At an offer to show you something say "yes" or "no"; at a
question, one of its choices as it is written, such as "next"; "more" reads the rest. Say nothing
else with it, and pause after it. No trigger word is needed. With earlier words still in the line it
is dictation. A verdict is always given by hand. The app does not hear you while it speaks itself.

It needs a speech server that speaks the Wyoming protocol, written by hand in `settings.toml`:

```toml
[hearing]
server = "speech-box.local:10300"
# recorder = "arecord -q -t raw -f S16_LE -r 16000 -c 1"   # default: pw-record, else arecord
```

The recorder writes 16 kHz, mono, 16 bit sound without a header to its output, from the desktop's usual
microphone. What you say is sent to that server; silence is not, and nothing is heard while the app
itself speaks. No sound is kept. Each Go is noted in `heard.jsonl` in the app's data folder: what was
heard, what you sent, where and when, whether Go was pressed or spoken, and how long it waited.

### Voices of your own

Voices are written by hand in `settings.toml` (see Settings above), any number of them, each a
command or a server. The names here are made up:

```toml
voice_order = ["narrator", "workshop"]   # who is tried first; this computer's own voice is last
recordings_mb = 500                      # the size the recordings should stay under
speak_at_start = true                    # Speaking is on at every start; false: as last left

[voices.narrator]
title = "Narrator"                       # the name shown
kind = "command"
command = ["~/bin/narrate", "--voice", "warm"]
remote = true                            # the text leaves this computer (the default)
paid = true                              # its recordings are never deleted by the app
monthly_characters = 20000               # send no more than this in a month; 0: no limit
slow_after = 6                           # seconds until the next voice speaks instead
timeout = 60                             # seconds until it is ended

[voices.workshop]
title = "Workshop"
kind = "http"
url = "http://127.0.0.1:8880"            # POST <url>/v1/audio/speech
voice = "one"
remote = false
settings = { model = "small" }           # sent along; a change here makes new recordings
```

- **A command** is run without a shell. It gets the text on its standard input (UTF-8), writes one
  WAV or MP3 file to its standard output and ends with 0. If it cannot, it ends with another code,
  and the last line on its standard error is shown as the reason.
- **A server** is sent `input`, `voice`, `response_format` (`wav`) and the `settings`, as JSON. No
  key can be given; a service that needs one is reached by a command that keeps it.
- **A remote voice** is given only what an agent wrote to be spoken. Text made from a callout, a
  question, a comment or code is said by the next voice that is not remote.
- **Recordings** are made once and kept in the app's data folder (`speech/`). The app deletes none
  by itself. **Settings > Voices** shows them, with the characters sent to each voice by month (UTC).
- **Playing** needs `ffplay`, or `pw-play`, `paplay` or `aplay`. Without `ffplay` or `ffmpeg` the
  pace of recordings cannot be changed, and the panel says so.
- The file is read at the start, and again when you press OK in Settings, which also writes it
  anew: your voices stay, comments in the file do not. A key this version does not
  know changes nothing. Versions from before this one refuse a file with voices in it.

**Text − 100% + in the Layout card** sets the size of all text around the graph, apart from the zoom.
Ctrl+wheel over a panel, or Ctrl and + or − while working in it, changes that panel's text alone; over
the graph they zoom it. A drop-down, a number or a slider turns with the wheel only once clicked on. A
floating panel keeps the size you drag it to, as a share of the graph view.

The **local chat** is offered only the read-only tools (graph, work items, parts, materials: 12),
which keeps its prompt short; Claude is offered every tool, and the job draft tools while a job
is open in graphkit-core's Job Builder.

The **parts catalog** (the first piece of the job builder) holds reusable parts of job
definitions: named queries, parameter sets, context templates, traversal plans, context
policies, prompts, output schemas and whole job definitions. Each is a directory of immutable
version files with notes on what the part is for. They are found nearest first: a work item's own
(`.work-items/<id>/jobs/`), the project's (`jobs/` at the repository root), then a shared
directory set in Settings (read only). The chats list and read parts with tools, and save a new
part or version only with your approval.

The **job builder** (the middle third of the bottom row, with the chat on its left; **Open in job
builder** on a work item, or **Work items > Job builder**, Ctrl+Shift+J) shows the job
graphkit-core holds for the repository, read-only (proposal B5). The job is built in VS Code's
Job Builder, or by Claude with `read_job_draft` and `fill_job_step` (here in the chat, or in
Claude Code); the core checks every change and only the person saves (in VS Code). **Open in job
builder** opens the work item's job in the core (the job its latest version links, else a new
one), starting graphkit-core with this Python if none runs. The window lists the job's nodes with
their state (✓ filled, ○ empty, ⚠ problem) and what is set; selecting one tells the core, which
shows that part of the job in the graph. **Ask Claude about this node** fills the chat's prompt
box for you to edit and send. The parts catalog is beside it, with each part's notes. The
preview's **Job draft** shows the job as it would be saved.

With the editor link open, graphkit-core also presents to this window: VS Code's Job Builder
shows the job's selection, a pass's stops or the pilot's targets in the graph, and **Pick in
Graph** asks for nodes here (Done in the status bar sends the selection).

Double-click a node to bring in its next batch of neighbours. Example scripts run from the
console with `run(...)` or from the command line:

```
uv run qt-graphkit-app --source demo --script examples/expand_callers.py
```

**Editor link** (**Work items > Editor link**, `--editor-link`, or `editor_link = true` in the
settings): a local socket, reachable by your user only, where an editor (the planned VS Code
extension), a script or an agent calls this window's tools over JSON-RPC. What the person does
in the editor needs no approval; what a model asks for goes through the app's approval dialog.
Protocol and a Python client: `docs/editor-link.md`.

## Sources in your local config

Databases are listed in `~/.config/qt-graphkit-app/sources.toml` (or `$QT_GRAPHKIT_APP_CONFIG`,
or `--config`), which is yours and never in a repo. It holds no password: `auth_command` prints
the credentials when the source is opened (a `password =` entry is refused).

```toml
[sources.codegraph]
kind = "neo4j"
uri = "bolt://neo4j.example.lan:7687"
preset = "codegraph"                     # qt_graphkit.sources.presets
# mapping = "~/maps/movies.toml"         # or your own mapping file (any Neo4j database)
# write = true                           # allow the edits the mapping's [write] lists
# query_defaults = { project = "openscad" }   # codegraph holds several projects (default freecad)
auth_command = "ssh dbhost grep ^NEO4J_AUTH /srv/neo4j/.env"
start = { query = "class_callers", name = "PartDesign::FeatureExtrude" }
# start = { perspective = "~/views/overview.toml" }   # or a perspective's file, with its parameters
# results = "~/.cache/codegraph/llm-runs"  # model jobs' results collections, for lenses
# reviews = "~/reviews"                    # where verdicts go (default: beside each run)
# changes = "~/changes"                    # proposed changes to judge, one file each
# scripts = "~/scripts"                    # guide scripts, listed under Journey, one file each
```

```
uv run qt-graphkit-app --source codegraph
```

With `write = true` and a mapping whose `[write]` table lists a property, that property's cells
in the property panel are underlined: double-click, type, Enter, and the value is written back
(off the GUI thread; a refused edit shows the old value again). codegraph is always read-only.

A LinuxCNC HAL configuration (read from its files, read-only; no LinuxCNC needed):

```toml
[sources.mill]
kind = "hal"
ini = "~/linuxcnc/configs/mill/mill.ini"     # or: files = ["a.hal", "b.hal"]
hallib = "~/src/linuxcnc/lib/hallib"         # where LIB:name files are (optional)
linuxcnc_src = "~/src/linuxcnc"              # pin directions and types (optional)
start = { query = "thread", name = "servo-thread" }   # default: the overview
```

It opens with the overview (components and threads); the Query menu has Signal, Component,
Thread and Pin. With `linuxcnc_src` (a LinuxCNC source checkout), pins show their direction and
type and every `net` is drawn writer -> signal -> readers, arrows or not (HAL ignores them). What the reader could not read (a missing file, a Tcl HAL file) is listed in
the console.

Queries run off the GUI thread; the status line says what is loading, what came back, and
failures. From the console, `gk.query('callers', qname='Part::Feature::execute')` runs a named
query synchronously, so a script can use the result on the next line.

License: LGPL-2.1-or-later. See [LICENSE](LICENSE).
