# A list of steps with Back and Forward

2026-12-14. The owner's thought, and their yes to a first version. Built in the Claude pane (mod 0.5.0, branch
`step-question`), not tried with the owner yet; our extension and "Compare" are not built. It continues
[the walkthrough's controls beside the app](../2026-12-14-walkthrough-beside-the-app.md).

## The owner's idea

A walkthrough or a review is a row of steps, and each step asks for feedback. The panel, or a panel of its own, could list
those steps and outline the present one, so that one sees how far one is. **Back** and **Forward** move through it. That is
most useful when the *change from one milestone to the next* is what is being judged.

## What is there already

The core already describes such a list for walkthroughs and reviews: each step's title, whether it is done, now or ahead,
and whether one can go back or on. The app's presenter window draws it. Whatever shows the list can move it, and the others
follow (D49). So the panel needs a new way to draw and to pass on two presses, not new rules.

## Proposed

1. **In the same panel, above the question.** The question belongs to the outlined step, so the two should be seen together.
   It is a feature, "Steps", that can be hidden, and it is there only while something runs. A panel of its own makes sense
   later, for keeping the overview of several reviews.
2. **Folded to one line when long:** "Step 4 of 12 · Containers", with Back and Forward. Unfolded: all steps, each with your
   answer beside it (Good, Nearly, Miss, skipped, not yet).
3. **Back looks; it does not ask again.** Today, going back to a rated step asks for the rating anew. With a list, going back
   would show the step with the answer you gave, and a button "Answer again".
4. **Judging the change between two steps** needs a third control, "Compare with the step before". The live view takes 2.5 to
   3.5 seconds to stand still, which is too slow to see a difference by going back and forth. Pictures of both steps can be
   swapped at once. The question then belongs to the pair, not to one step: "Is this step an improvement?"

## Order of work

1. The list and Back / Forward for walkthroughs in the Claude pane, where the question already is.
2. The same in our extension, and for reviews.
3. Compare, with a question about the pair.

## What the owner decided (2026-12-14)

1. Back only looks; "Answer again" is a press of its own. Try it, and learn from using it.
2. "Milestones" was said loosely: the steps of one walkthrough are meant, not the same view at different times.

## As built

- Above the question: the walkthrough's name, **Back**, **Forward** (on the last step: **Finish**) and "Step 4 of 12".
- Under the question: the list of steps, which folds. The present one is outlined; each shows what you said, or "skipped".
  A press on a step goes there.
- Going forward without an answer counts as skipped. Coming back to a skipped step asks its question again.
- Answering again replaces the first rating; the file keeps both, and only the last one counts.
