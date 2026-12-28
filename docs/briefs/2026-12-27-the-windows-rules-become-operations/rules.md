# The window's 73 rules: a first reading

For `docs/briefs/2026-12-27-the-windows-rules-become-operations.md`, "Before writing", point 2. The first reading was written
2026-12-27 while qt-graphkit's brief was still in progress, on D88 alone. The rules are the rows A0001 to A0073 of the gathered
list (`~/src/drafts/requirements-shaping-tools/next-step/gathered/qt-graphkit-app.md`, the section on `main.py`), read against
the code at `972774c`. **What has been built since is under "Where each rule stands after D90"**; the table of the first
reading is left as it was written.

**All 73 are kept** (the owner, 2026-12-27: all are still wanted unless a reason is found). Two were brought to the owner
with a reason to change, and both are changed on purpose; the answers are under "Asked of the owner, and answered".

## What each reading means
| Reading | Count | Means |
|---|---|---|
| given | 6 | An operation graphkit-core already has gives it, with what the panels declare |
| door | 2 | D88's order of who set what, and asks that say who they are by, give it; no operation |
| new operation | 9 | It needs a new operation in graphkit-core, named here in bold with the recurring rule it carries out |
| declared | 7 | A line in a panel's spec is enough |
| later cut | 5 | It arranges, but inside the graph view, a code window or what lies over the window: after qt-graphkit's later cuts |
| its own | 6 | One component's own business; it stays with that component |
| wiring | 38 | Not arranging attention and room (content, look, remembering, lifetime, the link), or the rule is in graphkit-core already. It stays what the window wires |
| | **73** | |

The brief's "Done when" names four outcomes: an operation, a declaration, changed on purpose, dropped. *Later cut*, *its own*
and *wiring* stand as outcomes too (the owner, 2026-12-27).

## The rules
| Id | Rule | Reading | How |
|---|---|---|---|
| A0001 | Last source reopened | wiring | Remembering content (state.last_source). Not arranging. |
| A0002 | Empty hint | its own | The graph view's own hint; it reads only whether a source is open. |
| A0003 | A source's own start | wiring | Content, from `sources.toml`. |
| A0004 | Rule set shown once loaded | wiring | Content of the graph; waits for nodes. |
| A0005 | Schema fetched behind the scenes | wiring | Getting ready ahead; nothing shows. |
| A0006 | Work items follow the open source | wiring | What several panels hold follows the source: content, not how much of them shows. |
| A0007 | Palette of the folder | wiring | A file's colour names. |
| A0008 | Query menu per source | wiring | A menu's content. |
| A0009 | Source warnings land in the console | wiring | Routing text; the mark on the hidden console's button is A0022. |
| A0010 | Graph stays centred | new operation | **shares the room** (rule 11): when what stands docked on one side is shown, hidden or resized, the panel on the other side takes its width. Needs `resized`, `opened`, `closed` told and `size` through the door. **Changed on purpose** (the owner, 2026-12-27): it balances against whatever stands docked on the left, the Explorer included; today it reads Work items by name. |
| A0011 | Property panel keeps its width | declared | The graph `wants_room`, so a change of the window goes to it; the side panels keep their size. With A0010's operation. |
| A0012 | Property panel mode remembered | declared | `stands` on its spec; kept with the other placements (task 7). Docking it starts A0010's operation by `moved`. |
| A0013 | Property card width follows text size | declared | Sizes are in characters, so they follow the text (D88, 3); moved by hand it is a value set by hand until asked again (D88, 6). |
| A0014 | Explorer wide enough at first show | new operation | **starts well, shares the room** (rules 7, 11): at the start a docked side is given what the panel in it needs at the least, up to a most share. Its least width is measured, not declared, and a share has no word (gaps 3, 4). |
| A0015 | Desk layout kept between runs | wiring | Remembering; the desk's own JSON. The 400 ms 'last of a burst' goes when the engine answers once per event. |
| A0016 | Scheme follows the theme | wiring | Look, not room or attention. |
| A0017 | Bars and menus follow the desk's look | wiring | Look. |
| A0018 | All text follows one size | wiring | Look; what is sized in characters follows by itself. |
| A0019 | Panel placement remembered | declared | `stands`, its first way first. Kept once, in the desk's layout (task 7): `state.panel_placement` is a second copy of the same fact. |
| A0020 | Chat and Explorer dock first | declared | The order of `stands` on each spec (gap 5: D88 does not say that the first named is the first taken). |
| A0021 | Classic panels at start | declared | `starts`, and the host's word at registering wins (`register_spec(shown=...)`), read from the setting. |
| A0022 | Console button says output waits | new operation | **says what waits** (rule 1): when something arrives in a component that is not open and does not open for it, the control that shows it carries a sign, until it is opened. Needs which button shows which panel (gap 6). |
| A0023 | Console row follows its mode | its own | One panel's two faces; a mode is not a level of showing. |
| A0024 | Preview follows what it shows | new operation | **stays fresh** (rule 15): what says more about a thing is read again when what is picked there changes, while it shows; gives `refresh`. The engine's one answer per event replaces the 150 ms timer. Needs a relation that does not also open it (gap 7). |
| A0025 | Materials as text by default | its own | A policy of the preview's content. |
| A0026 | Chat button says what waits | new operation | **says what waits**, as A0022, with a count. |
| A0027 | Taskbar alert for a question | new operation | **says what waits**, on the window itself while it is not the active one. 'The window is active' is not in the situation yet. |
| A0028 | A question's outcome noted | wiring | A line of record in the transcript or the bar: content. |
| A0029 | Questions wait in a card and in the bar | given | `opens_what_is_needed`, on `arrived` by an agent: the card opens, or says that it waits where the person holds its place. The queue is core's (`approvals`). |
| A0030 | Messages by kind | its own | The message line's own; the kinds are core's (`messages`). |
| A0031 | Viewer opens on publish | given | `opens_what_is_needed`, on `arrived` by an agent. **Differs by the agreed order:** where the person holds the viewer's place, it says that it waits instead of opening. |
| A0032 | Work items show what was written | wiring | A table from tool names to panes that read again. It is content: it leaves the window when the stores tell of a change and each pane listens, not through an arranging operation. |
| A0033 | Other panes refresh after a write | wiring | As A0032. |
| A0034 | Editors told of changes | wiring | The editor link. |
| A0035 | An agent's calls show as the chat's do | wiring | The transcript's content; who called goes with each call (task 3). |
| A0036 | Who made each step | door | Every ask says who it is by (D88, 7 and 8; D89, 3), so the one global goes (task 3). **Changed on purpose, by the brief:** a script's press is recorded as a script's, not as an agent's (`guide_targets.as_agent`). |
| A0037 | Agent write notice | wiring | A message and a log; core's `agent_writes`. |
| A0038 | Tools offered by situation | wiring | Core's `tool_profiles` already. |
| A0039 | Open in editor only while possible | wiring | One menu's content, by the link's state. |
| A0040 | New iteration appears when the core saves | wiring | As A0032. |
| A0041 | Prompt prepared, not sent | given | `the_work_moves` and `opens_what_is_needed`, on `asked` by the hand; then `send` and `set focus`, which the chat declares it takes. |
| A0042 | Opening a work item clears what hides it | given | `opens_what_is_needed` opens what holds the thing asked for, once the tabs are declared as held (`owns`). Clearing its filter is the panel's own. |
| A0043 | Anchors shown, selected and framed | later cut | Inside the graph view. |
| A0044 | Lens members alone, fitted | later cut | Inside the graph view. |
| A0045 | Picked lenses light up the graph | later cut | `mark` inside the graph view, which goes by core's own rules (`live/rules.py`). |
| A0046 | Order of steps remembered | its own | One component's remembered choice. |
| A0047 | One review at a time | given | `one_at_a_time`, with both at one spot and `lets_go`. **Only while both float** (gap 2: a description has one place, so docked they would displace each other too). Its second half, the change windows resting with Review, is a new operation, **goes with what it is about** (rule 6), in the code windows' cut. |
| A0048 | Property panel leaves room for code | given | `gives_way`: code `wants_room`, Properties can be `away`. **A finer point:** the operation acts when the person works in the code, today's rule when code is on the screen; at task 5 either an operation on `opened`, or this difference accepted. Code windows are a later cut. |
| A0049 | Play-pen sign | wiring | A sign of a setting. |
| A0050 | Settings applied where they changed | wiring | Applying settings. |
| A0051 | Last journey reopened | wiring | Remembering content. |
| A0052 | Talk panel as it was left | wiring | Remembering; the card's values are the MWidget store's. |
| A0053 | Capture bar stands clear | later cut | **stands clear** (rule 13): what lies over the window, a later cut in qt-graphkit. |
| A0054 | Clicks that do not pause a guide | new operation | **the person takes the lead by working** (rule 23): a press where one does not work (`holds_work: false`) does not take the lead from a script. Declared on the capture bar and the presenter's window. |
| A0055 | Spoken words take the view along | wiring | Core's `heard`; it could read the engine's situation (task 4). |
| A0056 | Heard words go where they are expected | wiring | Core's `heard` already; the window only connects it. |
| A0057 | Listening off on a new server | wiring | A setting's consequence. |
| A0058 | The guide follows the review | declared | Lenses and Review tell `picked` by the hand (`tells`); core's guide listens. No operation; it waits for the one channel of events. |
| A0059 | Hands off when paused | door | D88's order: while the person has paused a script, an agent changes nothing. |
| A0060 | Link closing ends what hangs on it | wiring | Lifetime. |
| A0061 | Editor link at start | wiring | A setting. |
| A0062 | Error offers a note | wiring | Core's `notes.Failure` already. |
| A0063 | Guide at start waits for the picture | new operation | **waits for** (rule 21). **Changed on purpose** (the owner, 2026-12-27): it waits for the window shown and the first picture arrived, with a longest wait; today a fixed 2.5 s. |
| A0064 | Backstage window's place remembered | wiring | Remembering; a window of its own. |
| A0065 | Counts on the View card | wiring | A card filling itself from the graph. |
| A0066 | Layout card in step with the desk | wiring | A card reading the desk. |
| A0067 | Guide stands clear of note and question | later cut | **stands clear**, as A0053. |
| A0068 | Note button in three presses | its own | One button's own steps; the note's rules are core's. |
| A0069 | Step back means two things | wiring | A key sent to a stage or to the graph; the trail that would carry it is not built (D88: rule 9). |
| A0070 | Delete hides nothing unseen | new operation | **acts only where it shows** (rule 20): a verb for a component that is away is refused and said. Possibly the door's own check, not an operation. |
| A0071 | Selections recorded for the model | wiring | Core's `viewer.model`. |
| A0072 | Closing ends what the window started | wiring | Lifetime. |
| A0073 | Window opens maximised | wiring | One line at the start; a declaration once the window itself has a spec. |

## Where each rule stands after D90 (2026-12-27)
The 38 rules read as *wiring* stay what the window wires, and the 6 read as *its own* stay with their component. Of the other
29:

| Id | Rule | Outcome | Where |
|---|---|---|---|
| A0010 | Graph stays centred | **changed on purpose, built** | logic: graphkit-core `sharing.balanced`; the property panel takes the width of whatever is docked on the left |
| A0011 | Property panel keeps its width | wiring, as before | one line on the graph's splitter; with A0010's logic |
| A0012 | Property panel mode remembered | its own, as before | the property panel stands in the graph widget, not on the desk |
| A0013 | Property card width follows text size | **declared, built** | `properties.yaml`: `size.wished`, in characters |
| A0014 | Explorer wide enough at first show | **built** | logic: `sharing.first_share`; the most share is `explorer.yaml`'s; set by the rule |
| A0019 | Panel placement remembered | **declared, built** | the desk's kept layout, once; `state.panel_placement` is gone |
| A0020 | Chat and Explorer dock first | **declared, built** | the order of `stands` |
| A0021 | Classic panels at start | **declared, built** | `starts`, and the setting's word at registering |
| A0022 | Console button says output waits | **operation, built** | `says_what_waits`: the console does not name `arrival` in what it opens on. The sign also goes when the console is opened. That Preview stands in front of the output is the panel's own |
| A0024 | Preview follows what it shows | waits | *stays fresh* needs a word |
| A0026 | Chat button says what waits | **operation, built** | as A0022, for a reply; the count of questions is content |
| A0027 | Taskbar alert for a question | wiring, as before | whether the window is the active one is not in the situation |
| A0029 | Questions wait in a card and in the bar | as before | the question card is qt-graphkit's; not through the engine yet |
| A0031 | Viewer opens on publish | **built, differs by the agreed order** | one route, asked as an agent: where the person closed the viewer, a line offers to allow it |
| A0036 | Who made each step | **built, changed on purpose** | every ask at the desk's door says who it is by; a script's press is a script's in the trail. The graph view's trail still learns it from a value set round each call |
| A0041 | Prompt prepared, not sent | **built in part** | the chat is asked for by the one route, so the work moves there; filling the box is wiring |
| A0042 | Opening a work item clears what hides it | as before | the panel is asked for by the one route; the tabs are not declared as held |
| A0043, A0044, A0045 | Inside the graph view | later cut | qt-graphkit's graph view |
| A0047 | One review at a time | **operation, built** | `one_at_a_time`, by where the two stand now; on every route. Its second half (the change windows rest) is wiring until the code windows' cut |
| A0048 | Property panel leaves room for code | as before | `gives_way` does not run on the app's panels yet |
| A0053, A0067 | Stands clear | later cut | what lies over the window |
| A0054 | Clicks that do not pause a guide | waits | *the person takes the lead by working* |
| A0058 | The guide follows the review | as before | it waits for the panels to tell `picked` through the channel |
| A0059 | Hands off when paused | as before | the engine's order knows it; the host does not tell it of scripts yet |
| A0063 | Guide at start waits for the picture | **changed on purpose, built** | `components.waiting.Waits`; a longest wait of 20 s |
| A0070 | Delete hides nothing unseen | waits | *acts only where it shows*: the graph set aside is no level the desk knows |

## New operations this would ask of graphkit-core
As read at the start. Since then: *shares the room* is logic in `mwidget.sharing` (numbers, not an operation: the engine's
events carry none), *waits for* is `components.waiting`, and *says what waits* is written (`operations.says_what_waits`,
with `arrival` as a word of what a component opens on: the owner, 2026-12-27). The other three wait. Each names no
component, as the first six do.

| Operation | Recurring rule | For |
|---|---|---|
| shares the room | 11, 7 | A0010, A0011, A0012, A0014 |
| says what waits | 1 | A0022, A0026, A0027 |
| stays fresh | 15 | A0024 |
| the person takes the lead by working | 23 | A0054 |
| waits for | 21 | A0063 |
| acts only where it shows | 20 | A0070 |
| goes with what it is about | 6 | A0047, its second half (the code windows' cut) |
| stands clear | 13 | A0053, A0067 (the cut of what lies over the window) |

## Asked of the owner, and answered (2026-12-27)
1. **A0010, Graph stays centred: changed on purpose.** The rule gave the property panel the width of **Work items**, by name.
   Since the Explorer came, the left side usually holds the Explorer, and Work items comes only on demand, so the rule seldom
   acted and ignored the Explorer. **Answer:** the docked panel on the right takes the width of whatever stands docked on the
   left, the Explorer included.
2. **A0063, Guide at start waits for the picture: changed on purpose.** It waited a fixed 2.5 s: too short for a slow source, a
   needless pause for a fast one. **Answer:** it waits for the event (the window shown and the first picture arrived), with a
   longest wait so that it never hangs.
3. **"Safe to press" is declared by the component.** Each control it offers says its effect in the words the tools already use
   (read, view, write, run); a script or an agent may press those whose effect is "view". The app's hand-written list shrinks to
   what cannot be declared. The word is not on the term sheet or in a description yet (gap 11 below).
4. ***Later cut*, *its own* and *wiring* stand as outcomes** on the list the brief's "Done when" asks for, each with its id and
   a line of why.

**Not asked, but different by what is already agreed:** A0031 (an agent's page does not open over a place the person holds; it
says that it waits) and A0036 (a script's press is a script's, by the brief's task 3).

## What a description cannot say yet
Found while writing the panels' specs (`src/qt_graphkit_app/mwidgets/panels/`). For graphkit-core and qt-graphkit; nothing was
changed there.

1. ~~A panel cannot say that it stays open.~~ **Settled** (graphkit-core `2d5d2b5`): there is a kind `panel`, and each of
   these specs says `as: panel`. It stays until closed, stands docked or floating and takes the desk's ops.
2. ~~One place per component.~~ **Settled in the engine** (graphkit-core `f2610e6`): it goes by where a component stands now,
   which the host says; what is docked shares its side, and a place for one is where something floats. The description still
   has one `at`, its home side; the corner it floats at is under `register:`.
3. **Where a panel floats:** a corner and its shares of the desk (`float_at`). The files carry it under `register:`, which
   nothing reads.
4. **A share of the window** as a size or a most (the Explorer's 0.4). Sizes are characters by lines only. And a least size that
   is **measured from what the panel holds** (the Explorer's titles and rows), not declared.
5. ~~Which way of standing comes first.~~ **Settled** (graphkit-core `2d5d2b5`): the way named first in `stands` is how
   it starts, and what "Standard layout" goes back to.
6. **Which control shows which panel** (the buttons over the graph). The term sheet has *controls*; a description has `details`
   and `owns` only. Still open: the window says by name which button carries a panel's sign.
7. **"Says more about, while it shows".** `details` also opens the component when one thing is picked. The console's Preview
   follows what is picked elsewhere only while it is showing.
8. **A middle size.** A code window has three (60 by 12, 100 by 25, 120 by 60); a description has a least and a wished. D88 left
   this to qt-graphkit's brief.
9. **A panel's family** (its accent), and that its controls stand in its title row: `Desk.register` and the desk view take them;
   they are under `register:` too.
10. **Two faces in one panel** (Console and Preview): a mode is not a level.
11. ~~What pressing a control does.~~ **Settled** (graphkit-core `Item.effect`): an item of a spec says its effect in the
    tools' words, and a script or an agent may press what says "view". Lenses and Review declare their controls so.

## Constants that left the code in task 1, and where they went
Done 2026-12-27 (D90, part 1): the window registers its panels from `mwidgets/panels/*.yaml`.

| Constant | Was in | Is now |
|---|---|---|
| `room.LENSES` (46 by 22) | `room.py` | `lenses.yaml`, `review.yaml`: `size.least` |
| `room.PART`, `FULL`, `WISH` | `room.py` | `code.yaml`: least and wished; the middle under `register: middle` (gap 8) |
| `EXPLORER_MOST` (0.4) | `main.py` | `explorer.yaml`, `register: most_share` (gap 4) |
| `MIN_PROPERTIES_WIDTH` (200 px), the card's 320 px | `main.py` | `properties.yaml`: `size`, at 10 px a character |
| `DOCKED_FIRST` | `main.py` | the order of `stands` on each spec: the first way named is how it starts (gap 5, settled in graphkit-core) |
| the four `float_at` | `main.py` | each spec, under `register:` (gap 3) |
| each panel's area, family and whether it starts shown | `main.py`, `explorer_host.py`, `presentation.py` | `at`, `starts`; family under `register:`. The setting `classic_panels` still says whether Chat and Work items show at the start |
| `state.panel_placement` | `state.py` | gone: the desk's kept layout is the one place (task 7) |
| the quick note's widths (1100, 560, 1100 by 700 px) | `quick_notes.py` | `mwidgets/quick-note.yaml`, under `register:`, in characters and lines; its placing is `sharing.narrowed` and `centred` |

**Found on the way.** Lenses and Review take their first floating place by the sides as they are when the window is built
(`Desk.first_places`), as before. When the Explorer's side grows at the first show, that place lies partly over the
Explorer. Kept as it is: the code window's room beside Lenses is measured against it.

**Changed on purpose.** "Standard layout" puts each panel back as its spec says it starts: the Cypher viewer, the console,
Lenses and Review float. Before, it docked every panel, which no first start ever showed.
