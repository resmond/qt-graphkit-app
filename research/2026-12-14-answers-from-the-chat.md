# The codegraph walkthrough: answers from the chat, and what follows from them

2026-12-14. Nothing here is built. The list of what to do is at the end, in order.

## Step 3, "A surprise: AppPart, in sixth place": answered in the chat

None of the three answers fitted. In the walkthrough's own list the step counts as passed by; this is the answer.

The owner's words: "Exceptions, this one include, which are broadly thrown have important, but not from the perspective of {Centrality}
but instead from the bredth of their {Prevelence}, Also the aspect of their {Containment} - referring to [a] contains [b], Exceptions
are amount the farthest way down the (parent-child) {Containment} meaning."

Agreed in the chat ("I love everything you just said, so lets go forward with that"):

| Word | The question it answers | `PartExceptionOCCError` |
|---|---|---|
| Prevalence | How widely is it used? | high: 66 files |
| Centrality | How much does the design hang on it? | low |
| Containment | How far down "[a] contains [b]" is it? | at the bottom |
| Role (Claude's addition) | What is it for: error, helper, base class, data? | error |

- codegraph's present number, "users", is Prevalence. It keeps its count and gets that name.
- Centrality is worked out apart, without uses that only report an error, and both are shown. It needs a trial of its own: PageRank was
  tried on 2026-12-11 and put a file with one user fourth.
- The words go to the glossary after the walkthrough, once the owner has confirmed their meaning.

## Chat is an answer of full standing (the owner)

When the answers offered do not fit, the person types in the chat instead of in the panel's box. The two talk, and Claude writes the
exact answer, which may answer several questions and put changes in the queue. This is **not** falling back to chat. Over time more and more answers will come
by the quick buttons; some questions will always need talk, so the way through the chat stays.

What it asks of the walkthrough: a step **answered in the chat** is marked so, not "skipped"; the agreed words are kept as its answer,
confirmed by the person; and the walkthrough then goes on.

## To do, in this order, after the walkthrough

1. **Priority, to discuss: an in-line notation of our own.** Punctuation and marker words with an agreed meaning, to say things exactly
   with little effort. The owner's examples: `{Centrality}`, `(parent-child)`, `[a]` `[b]`, "loosely".
   What has been used so far, read from the owner's text and not agreed: `{...}` a term with a defined meaning; `(...)` the kind of
   relation; `[...]` a placeholder for a thing, and in other messages a button's label; "loosely" a word not settled yet.
2. "Answered in the chat" as a state of a step.
3. A button **Talk about it** in the panel: what is typed so far and the step go to the chat, and the step stays open.
4. Prevalence and Centrality in codegraph, and the words in the glossary.
5. The panel's two faults in [panels/places-and-folding.md](panels/places-and-folding.md).
6. The menus and the sample buttons, in [2026-12-14-tooling-out-of-the-way.md](2026-12-14-tooling-out-of-the-way.md).
