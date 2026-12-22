---
id: brief-2026-12-22-show-agent-writes
kind: brief
track: T2
status: done
closed_by: qt-graphkit-app@b5ac32a
read_first:
  - ../graphkit-core/src/graphkit_core/agent_writes.py
  - ../graphkit-core/docs/briefs/2026-12-22-approved-writes-milestone.md
  - src/qt_graphkit_app/presenter.py
  - src/qt_graphkit_app/main.py
---
# Brief: show Claude Code's writes in the app (milestone Approved writes)

**Asked by:** graphkit-core brief `brief-2026-12-22-approved-writes-milestone` (core side done:
graphkit-core@969ef11). **Acting repository:** qt-graphkit-app.

## Why

The owner, 2026-12-22: a write from Claude Code (`host-agent`, through the MCP bridge) is approved in Claude
Code's own prompt, and **the app also shows each such write as it happens and keeps a log, without asking
again.** Claude Code's prompt can be skipped on its side (allow rules, auto mode), so this is how the person still
sees every write. The write journal (batch approval, lanes per driver) is later, not this brief.

## What the core does now

- Each `host-agent` write to a core tool (effect `write` or `run`) is kept by `graphkit_core.agent_writes`
  (`AgentWrites(work_items_dir).recent()`, newest first, in the user's state directory) and sent to the app as
  `present.write` {at, tool, who, work_item?, driver?, args?, error?}. Until the app offers that method the core's
  presenter drops it.
- `agent_writes.line(entry)` gives the one line to show
  (`Claude Code (MCP bridge) wrote create_work_item "Pad" in w1`); the app does not phrase it itself.

## The task

1. **Offer `present.write`** (`presenter.methods()`): show the entry's `line()` as a notice that stays a few
   seconds and does not take focus (the status bar, or the talk chip's area); an `error` shows as a failed write.
2. **A list of agent writes**, e.g. Work items > Agent writes...: `AgentWrites(work_items_dir).recent()`, so writes
   made while the app was closed are there too; a row per write (time, line, work item), newest first; selecting a
   row with a work item opens it in the work items widget.
3. **Writes Claude Code makes through the app's own link** (the bridge routes graph, viewer and exhibit tools to
   the app: e.g. `open_source`, `save_walk_template`, `review_near_miss`, `keep_view`, `exhibit_comment`): in
   `_link_called`, when the initiator is `host-agent` and the tool's `side_effect` is `write` or `run`, make the
   entry with `AgentWrites.entry(...)` (who: `Claude Code (MCP bridge)`), `record` it and show it as in 1. No rule
   is re-implemented here (ADR 0006): the entry, the line and the log are the core's.
4. Tests (offscreen): `present.write` shows the line; the list reads the log; a `host-agent` write over the app's
   link is recorded and a `user` or read call is not.

## Done when

- The tests pass, and the owner has seen one Claude Code write appear in the app (the milestone's last step, in
  graphkit-core's brief: one write from Claude Code and one from the app's chat, each approved, the marker
  showing).
- Report the commit to graphkit-core's Approved writes brief.

## Not in this brief

The write journal (later, by the owner's answer). Approving Claude Code's writes again in the app (the owner chose
not to).
