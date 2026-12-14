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

## Step 4, small helpers: answered in the chat

**The answer, confirmed by the owner:** "Keep the helpers, marked as helpers, as broad in Prevalence, with no claim about Centrality."

The owner, first: "Keep the helpers, but consider them as {Prevalence -is- [broad] } as opposed to the incorrect {Centrality -based_on-
{ Centrality -is- [inner-most] }".

Then, on what inner-most means: boxes inside boxes. A module holds responsibilities (Thread-Manager, Resource-Allocation,
Authentication), each holds objects, each object its methods, each method boxes for resources used, methods called and exceptions
thrown, and in that last box stands `AllocationExceptionFoo(unrecoverable)`. So "**{Containment -is- [inner_most]}**". Inner-most
belongs to Containment, not to Centrality; both of Claude's guesses about it were wrong.

The larger idea, in the owner's words: "How can we represent a world-view of associations in two forms: 1) something that can be
operated against to: a) shape queries b) inform graph presentation rules and triggers c) likely other tasks as well we haven't though
of - I think this graph of applyable pseudo relationship / interpretations of ground-truth we get from the code-graph which is at the
heart of Lenses and Perspectives". They have no name for it yet. The second form, confirmed
when asked: what people read and write, the notation and the picture.

Claude's suggestion, not agreed: call such a definition a **Reading**, a named way to read the facts, marked as calculated or judged. It
would stand between the facts and the lenses and perspectives. The owner's notation is how we write one; the stored form is what the
tools run. Try it on three words first: Prevalence, Containment, Centrality. The owner's own definition of Centrality is still open.

## The other answers, pressed in the panel

| Step | Answer |
|---|---|
| The first ten | Yes, about these ten |
| Who leans on the first four | Yes, this is how they hang together |
| Features created by their name | Yes, count it like any other use |
| Python's use of Part | Yes, count it in the same order |
| Which files belong together | Yes, nearly all of them |
| The whole list | Yes, build on it as it is |

How often they would want each kind of answer, and the order that follows:

1. Which lines force a recompute: often, and named as the one that counts most
2. Who can drive the machine: often, and named second
3. What always happens, on every path: often
4. Which lines call a function, and where two programs do not fit: both now and then, not ordered between them

Read together with steps 3 and 4: all of it belongs to one order, **Prevalence**. Creating by name and Python's calls are added to it; the
exception's name stays in it; helpers stay, marked. None of it says anything about Centrality.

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
   relation; `-is-`, `-based_on-` a named relation between two terms; `[...]` a value (`[broad]`) or a placeholder for a thing, and in other messages a button's label; "loosely" a word not settled yet.
   Together with it, as two sides of one topic: the graph of interpretations from step 4.
2. "Answered in the chat" as a state of a step.
3. A button **Talk about it** in the panel: what is typed so far and the step go to the chat, and the step stays open.
4. codegraph: today's order becomes Prevalence, with features created by name and Python's calls counted, and helpers marked; the words
   in the glossary; then a trial of Centrality, once it is defined.
5. The panel's two faults in [panels/places-and-folding.md](panels/places-and-folding.md).
6. The menus and the sample buttons, in [2026-12-14-tooling-out-of-the-way.md](2026-12-14-tooling-out-of-the-way.md).
