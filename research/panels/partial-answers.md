# Partial answers and the question that follows: a topic to refine

2026-12-14, noted during the first walkthrough rated from the Claude pane. The owner: "let's refine the partial answers". The
refinements below are built (mod 0.6.0, branch `step-question`), not tried with the owner yet.

## What the owner said

- They like the model: an answer tagged as partial (Nearly, Miss) leads to one question more.
- The second question asked for what they had just written in the comment box, so they had to type it again.
- The concept "partial, with notes, and delving deeper" is a topic of its own to refine. "Bottom line: I like it, just needs
  some tweaks."
- The answers themselves are unclear. At a view that the check fails, "Good" can mean "the view is good" or "yes, the check is
  right". Longer answers would say more and mix things up less, for example "Correct, the view fails our criteria".

## What was seen

- With the second question open, it looked to the owner as if the walkthrough had paused. Nothing said that one more answer was
  wanted, or that the first had been taken.
- **A fault:** leaving with Forward, Back, a step in the list or the app's Skip while the second question is open loses the
  first answer and its comment. They are written down only after the second.

## As built

1. **The first answer is kept at once.** The second question only adds to it. Going on without it loses nothing.
2. **What was said stays in view:** "You said: … (kept)" and the comment stand above "One question more".
3. **A comment is not asked for twice.** Where one was written, the second question has only its buttons. Where none was, there
   is room for one. **Go on without** passes it over.
4. **Answers may be whole sentences,** up to 100 characters, one below the other. Each is tagged in the script as `yes`, `partly`
   or `no`. After `partly` and `no` comes the question more: the answer's own, or the one of the rating.
5. **A step may have a question and answers of its own,** so that one question asks about one thing.
6. **The report** comes after the last rated step, and no longer waits for the "Thank you" step to be finished.

An example, as the twelve views use it from now on:

    [rating]
    question = "Can you answer the question in bold by looking at this view?"
    then_question = "What stands in the way most?"
    then_choices = ["Cannot tell what it shows", "Hard to read", "Cannot act on it", "Looks broken"]

    [[rating.answer]]
    says = "Yes, the view answers it"
    means = "yes"

    [[rating.answer]]
    says = "Partly: I can answer some of it"
    means = "partly"

    [[rating.answer]]
    says = "No, the view does not answer it"
    means = "no"

Our extension shows these questions too, but not yet "You said".
