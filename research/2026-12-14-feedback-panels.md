# Feedback panels: one accordion, built twice

Started 2026-12-14 from the talk on [review lanes](2026-12-14-review-lanes.md). Two first tries, to feel out what each
place can do; neither is merged.

## Words

*Agreed 2026-12-14:* feedback is kept in **folders and files**, not lanes. The first try has one feedback folder and one
file per **topic** ("Layout", "Speak & Listen panel"). A topic's name is kept **loose on purpose**: it is not matched to
anything in the code. "Lane" is free again for the rows of a sequence strip.

## The ultimate intent (the owner's; to be designed shortly, not yet)

An interface and a tracking mechanism in which **questions for feedback are generated while we design and build**,
loosely like unit tests, but answered by a person instead of by code.

- Claude's planning steps include matching a question to a step of a walkthrough, which highlights the objects it is about.
- The panel comes up in the context of that question and takes the feedback.
- Structured feedback opens the way to a **hierarchy** of specific questions and answers.
- The answers grow over time: first a text box under a title; later Y / n / comment, or A, B, C, D, comment. Speaking
  works well already; voice recognition is under way.
- The aim: to go through complex code changes with fluid, precise feedback and without wearing anyone out.

## What was built

| | In our VS Code extension (0.0.13) | As a Claude Code mod (`feedback-panel`) |
|---|---|---|
| Where | Its own icon in the activity bar; can be dragged beside the chat | A pane beside the chat, in that conversation |
| Folding sections | Buttons and boxes of a web page | Put together from Claude Code's own buttons, boxes and state |
| Text box | Grows; Ctrl+Enter or **Keep**; unfinished words stay | Three lines; Enter keeps it |
| **+**, **−**, bring back | Yes | Yes |
| To Claude | Not yet | A button gives Claude what is new |

Both run graphkit-core's `graphkit-feedback`, which holds the rules and the files (ADR 0006), so a remark written in one
shows in the other.

## To find out together

1. Which of the two the hand goes to by itself, and for what.
2. What each should do alone. A first guess: the extension for anything rich that stays; the mod for whatever belongs to
   this conversation, such as a question with its answer buttons just when it comes up.
3. How Enter should behave, since the two differ now.
