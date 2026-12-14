# The walkthrough's controls beside the app, in VS Code

For discussion, first thing on 2026-12-14, with the review lanes. Nothing here is adopted or built.

## The owner's idea (2026-12-13)

It may seem tangential, but may well help parts that now lie side by side to converge:

- There is a VS Code extension of ours, with a small part that was built and tried.
- There is the idea of a panel at the side that is in step with the main app.
- Claude Code in VS Code is already a useful, if awkward, part of how we design, decide and build.

Could the controls of a walkthrough move **out of the app's picture**, where they now lie over the main view, into a part
we control: our own extension? We cannot change Claude Code's extension. We can extend ours, as **a parallel lane of
options** beside it.

## What is there already

- **One cursor, many windows.** A walkthrough is a *track* (D49): whatever shows it can move it, and the others follow.
  The presenter's window is such a second window today, drawn by the app. A panel in VS Code would be a third.
- **The extension draws what the core describes.** Rows, actions and forms come from graphkit-core; the extension holds
  no rules (ADR 0006). Steps, the present step's words and its answers fit that shape.
- **The way there exists.** The extension talks to graphkit-core, which already passes a focus on to the open app
  (Job Builder, 0.0.11).

## What would have to be settled

1. **What moves and what stays.** Pointing at something has to stay where that thing is. The words, the answers, Pause,
   Skip and the list of steps could move. A callout would then be a pointer and a short line.
2. **Whose press it is.** Today only the person's hand in the app's window answers, and no tool can. A press in our panel
   is the person's too, but it comes over the link an agent also uses. The two must stay apart, above all for verdicts.
3. **Two places to look.** Controls beside the chat are near where the talk happens; the picture may be on another screen.
   Does the eye travel more, or less? The owner's way of working decides that, so it needs a try.
4. **Which lane is which.** Claude's dialog asks one thing at a time and blocks. Our panel could stand, keep the state, take a
   rating, a lane and a remark, and hand all of it to Claude at once. That joins this to the review lanes.
5. **Not only VS Code.** If the core describes it, FreeCAD and the app's own side panel can draw the same.

## To check before the talk

- Whether Claude Code itself can be given a panel by a plugin, in VS Code as in the terminal. If so, there is a third
  place for these controls, and "we cannot change it" holds only in part.
- What VS Code offers for a panel beside the chat: a tree, a web page inside it, notices, the status bar.

## A first small try, if the talk goes that way

The list of steps and the present step's answers in one panel, for a walkthrough that runs in the app; the callout in the app
stays as it is. One evening shows whether the hand goes there by itself.
