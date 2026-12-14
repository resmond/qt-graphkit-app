# Review lanes: feedback that can be acted on when many things change at once

For discussion, first thing on 2026-12-14. Nothing here is adopted except the two points marked *agreed*.

**2026-12-14:** the owner chose folders and files as the words for feedback, not lanes; see
[feedback panels](2026-12-14-feedback-panels.md).

## The problem

Many parts change in parallel, and some paths hold others back or get mixed up with them. "That was awesome" or "that
sucked" is easy to say, but does not say which change earned it. The reviewer needs a lane for each remark, and whoever
asks needs a lane for each question, without more effort for either. Less friction and more precise feedback would be
an asset for the whole architecture.

## Words

| Word | State |
|---|---|
| **review point** | *Agreed 2026-12-13.* Something a view is rated by: one recognises what is on offer; text can be read and looks help; one can act from it by voice, mouse and AI. |
| **glitch check** | *Agreed as pass or fail; the name is a proposal.* A view that looks broken has failed, whatever else it does well. |
| **lane** | Proposed here for the thread a question or a remark belongs to. It clashes: a lane is now a row of a sequence strip, who acts (D49, provisional). One of the two needs another word. |
| **action surface** | Loose. Where a person and an agent act from. *Tool surface* is only what a model may do. |

## A first strategy, to pull apart

1. **Few lanes, always the same.** For example: the picture (layout, readability), behaviour (speed, response, faults),
   the walkthrough (words, voice, rhythm), the facts (is it true), the idea (is it worth having).
2. **Every question names its lane,** and what else changed on the screen that is *not* being asked about.
3. **One lane changes per step where that is possible.** Where it is not, the step says which lanes are mixed, and the
   answer counts for none of them alone.
4. **A remark is cheap first, precise second.** One press or word for good or bad; then one for the lane, with the likely
   one offered first; words only if the person wants. The step, the picture, the versions and the time are kept with it.
5. **Blocked is an answer.** "I cannot judge the colours while the text is unreadable" holds back one lane because of
   another. It is a result, not a missing one.
6. **What came of it is shown.** Each remark ends as done, planned or declined, and the next review starts there.

## Tried on the first case (2026-12-13)

One screen, three remarks by the same person in one go: the walkthrough a winner, the drawing crisp with no failures, the
layout a miss. Only the last one asks for a change. A single verdict on that screen would have hidden this.

## Questions

1. Which lanes, and how many before choosing one is work?
2. Who gives the lane: the reviewer, the question, or the program with the reviewer correcting it?
3. Does every remark need a lane, or may it wait in a tray and be sorted later together?
4. How is a remark about two lanes kept: twice, or once with both?
5. Which word: lane here and another for the strip, or the other way round?
