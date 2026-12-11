# Ideas from the survey, for discussion (2026-12-11)

Picked from [the survey](2026-12-11-graph-ui-survey.md), mostly Gaffer's Graph Editor, as
candidates for NodeGraphQt or for how we use it in qt-graphkit and the app. Nothing here is
adopted. "What we have" was checked against the code on 2026-12-11. Status per idea: *open* until
we decide; then *lift*, *adapt*, *later* or *drop*, with where the decision went.

ADR 0007 applies to anything that would change NodeGraphQt itself: find what upstream already
does or wants before proposing, otherwise build on its public extension points.

## A. Ways of working (cheap; no new drawing)

**A1. Forward as well as back.** Gaffer: `[` and `]` step through view history.
We have: the trail and `gk.back(steps)` (graphkit-core `perspective/trail.py`); no forward.
Idea: a forward step (redo of the trail), and back / forward keys in the view.
Status: **lift** (agreed 2026-12-11). `Trail.back()` deletes steps today; keep the dropped steps
for a forward step, emptied when a new step is recorded (browser rule), keeping each step's
driver mark (`gk.driver`). Keys: `[` `]` or Alt+Left / Alt+Right, to choose. First of the A items.

**A2. Bookmarks.** Gaffer: bookmark nodes, number them 1..9, jump with a key, list with Ctrl+B.
We have: saved perspectives and walk templates (whole views), nothing for single nodes.
Idea: numbered node bookmarks per source, a jump key, and "use bookmark as focus" for a walk.
Status: **adapt** (agreed 2026-12-11), as part of A3: numbered (1..9), personal, per source, not
reviewed (so not a lens); a panel can be anchored to one; jump key; use as a walk's focus.
Stored by graphkit-core beside the walk templates.

**A3. Focus apart from selection, and panels that follow or pin.** Gaffer: the focus drives the
viewer, the selection drives the editor; each panel can follow the focus, follow the selection,
or be pinned to a node or bookmark.
We have: focus is a perspective/walk concept (D25, D35); panels follow the selection.
Idea: show the focus in the view (Gaffer's ring), and let a panel (details, text viewer, overlay
panels) choose follow focus / follow selection / pinned. Panels pinned side by side give a
compare view.
Status: **lift** (agreed 2026-12-11). Placement agreed, not yet recorded as a decision (waits on
one more conversation, see "Words" below):
- Rules and state in graphkit-core (ADR 0006): each panel's binding (follow selection, follow
  focus, anchored to given nodes), what a panel shows given the selection and the focus, setting the
  focus from the selection as a trail step, and read-only MCP tools for both.
- Drawing in qt-graphkit: the focus marked in the view (a ring, as Gaffer's); a small binding
  menu any panel title bar can carry; `PropertyPanel` and the cards use it.
- Glue in the app: the dock title bars (`panels.py`) carry the menu; key bindings.
- Record: a new decision (D38) in `../qt-graphkit/docs/decisions.md`; no brief (one repository
  family, no programme change).
Words: see "Words agreed for A" below.

**A4. Select upstream / downstream.** Gaffer: Shift+Alt+click and Ctrl+Alt+click.
We have: walks and rings (D34/D35) cover the deliberate version.
Idea: a quick, unsaved version on a node: select ring 1..n in or out, as a key or menu.
Status: **adapt** (agreed 2026-12-11): a one-step walk that changes only the selection;
modifier-click selects ring 1 in (edges inward) or out (edges outward), repeating grows to ring
2, 3...; through the same core function as a walk step. Order: A1, A3 with A2, then A4.

### Words agreed for A (2026-12-11)

- **focus** keeps its walk sense (D25/D35: the nodes a walk or perspective centres on, may be
  many). "Set focus from the selection" fills the walk's focus with the selected nodes; a panel
  that follows the focus shows those nodes. "Editor focus" (VS Code, sidecar) stays as is.
  **Marked for reconsideration**: candidates **cursor node** / **node cursor** for a single
  current node, Gaffer's sense. Nothing renamed until a further conversation the owner wants to
  have first.
- **pin** is not used (it is a HAL pin in the LinuxCNC host). Instead:
  - **anchored**: attached in some way to a node (a panel anchored to a node or a bookmark);
  - **docked**: attached to some part of the outer interface, its points or concepts (a panel
    docked in the window, following the selection or the focus).
- Not yet in the glossary (`../qt-graphkit/docs/glossary.md`) or a decision; both wait on the
  same conversation.

## B. Drawing and organising

**B1. Box with promoted plugs as the collapsed form of a container.** Gaffer: a Box shows only
the plugs promoted from inside; step in (Down) and out (Up), or open its inside in a new tab.
We have: nests and containers drawn as boxes behind members (D30); the perspective notes list
"group nodes (sub-graph in a tab)" for the aggregate form.
Idea: collapse a container to one node whose ports are its edges that cross the boundary; step
in / out with keys; open a container in its own tab. NodeGraphQt has `GroupNode` and sub-graph
sessions, so check those first (ADR 0007).
Status: **adapt** (agreed 2026-12-11). The core turns a collapsed container into a derived node
(D29) whose ports are the edge types crossing its boundary, with counts ("calls ×12 out"); the
view draws it as an ordinary card; a key or menu collapses / expands it; stepping in reuses A3
(the container as focus, shown as a nest). Not NodeGraphQt's `GroupNode` session (it owns and
saves its own graph, which fights our sync); its tab code is read for ideas only (ADR 0007).
Opening a container in its own tab: *later*.

**B2. Auxiliary connections.** Gaffer draws non-data links (expressions, references) in their
own thin style.
We have: `style_pipe` (colour, solid / dashed, opacity) per connection.
Idea: a named edge class "auxiliary" in perspectives (containment, "mentions", inferred edges)
drawn thin and quiet, toggled as a group.
Status: **adapt, small** (agreed 2026-12-11). Edge rules already match by edge type and set
colour, style and opacity (`EDGE_CHANNELS`). Add a **width** channel, and a named edge group
(e.g. "auxiliary") that a perspective defines and the view toggles on / off as one.

**B3. Dots (reroute points) and backdrops with titles.** Gaffer's production graphs depend on
them (see the header screenshot).
We have: container boxes drawn by us (`view/sync.py`, D30), virtual ones already titled;
NodeGraphQt has `BackdropNode` and no reroute point. Word clash: "dot" is already a node form
(`FORMS`), so Gaffer's Dot would be a "reroute point" here.
Idea: probably *later*: we lay out by rule, not by hand, so reroutes matter less. Titled
backdrops for bands (already in the perspective notes) are the useful half.
Status: **drop** reroute points (layout by rule would undo them); titled backdrops count as
**done** (virtual containers carry titles). A colour per container, as a perspective channel,
only if wanted (agreed 2026-12-11).

**B4. Annotations on nodes.** Gaffer: short notes drawn next to a node.
We have: none. (Corrected 2026-12-11: the earlier hit was `from __future__ import annotations`.)
Idea: compare with Gaffer's look; possibly a lens/tag review note shown as an annotation.
Status: **later**, tied to the **Lenses in the view** milestone (agreed 2026-12-11). Who writes
them is the point: the owner reviewing, an agent saying why it showed something (with its
`gk.driver` mark), a lens / tag review. Stored by the core per source; drawn as a small marker
beside the node that opens into a card. Designed with lens review, not on its own.

## C. Agents and MCP (relevant to the Read-only MCP and Approved writes milestones)

**C1. Screenshot as a tool.** Gaffer's MCP lets an assistant screenshot the UI for feedback.
Idea: a read-only "show me the view" tool (image of the graph view) for an agent checking that a
perspective did what it meant.
Status: **done** (agreed 2026-12-11): graphkit-core's `look_at_view` returns a picture of the
graph view (`effect` read, so a read-only bridge offers it). *Later, optional*: a picture of one
panel or the whole window, once panels can be anchored (A3).

**C2. Gaffer as a contrast, not a model, for writes.** Gaffer gives an agent full Python control
with no permission model. Our planned path is per-write approval with a driver marker (`gk.driver`
exists). Nothing to lift; useful as the "why" when we write about Approved writes.
Status: **nothing to lift; cite** Gaffer as the contrast when Approved writes is designed
(agreed 2026-12-11). Our side already has effects per tool, a read-only bridge, `needs_approval`
and `gk.driver`.
Follow-ons the owner added (2026-12-11), now **planning items** in cadcam-kg (roadmap item 23):
1. **write journal**, an optional approval state: writes serialised into a journal, scrolled,
   filtered and approved in batches while the agent keeps going (headless-core plan, H3);
2. **hidden view operation**: core and view run without a visible window, started by an agent
   (headless-core plan, H2);
3. **driven displays in scripted decks**: MCP display operations as cues in a deck script,
   recorded through the hidden view (presentation series plan, render variant 8);
4. **animated help** from **help scripts** (name agreed 2026-12-11; 2-4 steps in the deck script
   format, parameterised by context), sharing 3's cue engine.

## D. Beyond the thick client (bigger, later)

**D1. Arrays out, not items.** Keep Python deciding what is shown; hand a GPU renderer (sigma.js,
cosmos.gl, or a VR scene) flat arrays of positions, colours and edges. The resolved perspective
(D25: "plain data a renderer draws") already points this way.
Status: **done as direction** (agreed 2026-12-11): the core already resolves looks
(`resolve()`) and lays out in pure Python; the VS Code graph view (H6) keeps both in the core.
Note added to the headless-core plan, H6: choose node editor vs large-graph viewer then.

**D2. A VR afternoon.** Export a perspective's resolved data as JSON for `3d-force-graph-vr` once
the glasses arrive, to learn whether 3D helps before any engine work.
Status: **later**, when the glasses arrive (agreed 2026-12-11): cadcam-kg roadmap item 23.5.

**D3. Scale inside Qt.** NodeGraphQt already switches nodes to a plain "proxy" drawing when they
are small on screen (`auto_switch_mode` in `qgraphics/node_base.py`). Gaffer goes further by
drawing everything in OpenGL. Idea: measure where our view slows down before considering either.
Status: **done** (agreed 2026-12-11): the size test exists (qt-graphkit `scripts/size_test.py`;
plan 2026-11-30: layout 58 ms at 5,000 nodes, placing them in the Qt scene 0.56 s at 1,000 and
7.2 s at 5,000); answered by node limits, expand on demand and collapsed groups. Follow-up:
re-run the size test once B1 lands; reconsider the renderer only if real graphs still hit it.
