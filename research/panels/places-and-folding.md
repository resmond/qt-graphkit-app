# The feedback panel: its places, its one line, and pages beside the chat

2026-12-14. Built: graphkit-core branch `step-question`, the mod 0.8.0, the extension 0.0.18.

## Places

| Place | Who draws it |
|---|---|
| Right (the usual one) | the Claude Code mod |
| Left, top, bottom | our VS Code extension, in an editor group of its own at that side of the chat |

Claude Code gives a mod no say in its pane's side, so the two panels take turns. A press asks for the place; the other panel opens
there and says so; only then does the first one close. If nobody opens it within 6 seconds, it stays where it is. What is typed and not
kept yet is not carried over between the two; it is there again when the panel comes back.

At the top or bottom its parts stand side by side: the question, the steps, the documents, the topics.

## One line

- Something waits (a question, or a walkthrough that is not over): the panel is **open**.
- The last of it is done: it **folds** to one line above the chat's prompt, such as "Which views? · finished, 10 answered".
- New work opens it again. Claude may open it to draw attention, and never folds away what waits.
- A person's own **Fold** or **Open** holds until the work changes.
- A finished walkthrough, opened again, is there to read: no buttons but **Close it**.

## Markdown from the chat

A page opened from the chat shows as its preview, in a group beside the chat, and the chat stays in front. A link to a line opens the
preview too, at its start: VS Code does not tell a link's line from the place it remembers.

## The owner's ideas for later, not designed

1. **Reviewing decisions already made,** by a second reviewer or a manager: the same steps opened as "review", read-only, with what
   was said at each. What it needs: the finished walkthrough kept as a record with its steps and pictures, not only as one remark; who
   answered and who reviews; and an "agree / look again" of the reviewer beside the first answer, never over it.
2. **Tagging what an answer is about.** The wide panel at the top or bottom has room for it: a column next to the text box where the
   node, view or step is picked that a remark belongs to.

## To fix, from the first use (2026-12-14)

1. **Moved back to the right, the panel looked emptied.** Each panel has its own choice of what it shows: at the right the topics were
   hidden, and the documents are not built there. What is shown must travel with the panel, and the documents must be in both.
2. **A walkthrough that waits for Start is not in the panel,** only in the app's window. The panel should show it, with **Start**.
