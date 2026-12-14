# A graph of our own grammar, built while we talk

Started 2026-12-14. The owner is still describing it, over several messages. Nothing is agreed or built.

## In the owner's words

**Message 1** (it broke off in the middle of the last sentence): "I am inspired to attempt something that will involve discussion and
iterative development and use - which I believe will require a number of tangent efforts to flesh out different areas of our graph-ui to
achieve our final target, which is a synergics integration of many things - none of which are fully mature now, and some many be simply
todo items and not even started - so iterations within iterations, but worth it, so to start I would propse (might take several prompts
and replies to build up a final hierarchy of intents. First the target: I would like to present a graph that is near-empty maybe just a
single virtual node this first time - likely after our effort it would alsways start with a template which we will design later informed
by our prototype-effort now. The rendered graph is going to show our current progress using chat - in this windows - to describe a
grammer with its structure and how parameters attached to nodes in the grammer are mapped to meanings which map to purposes such as:
Cypher query building, Graph results interpretation into meaning used to inform"

**Message 2** (the sentence finished, and an answer to what Claude had said about its notes): "I hit enter accidentally, so continueing
just a bit and then I'll comment on what you just said which is facinating:  used to inform Cyper queries and Presentaion patterns
pulled from matches based on context which pull parameters to fill the patterns, etc - It's a highly recursive concept case.  Now you
stated something facinataing - that you have something kinda-similiar-ish already in your context-memory (my term, correct me and
expand) which I would absolutely like to use whatever 'that' is as our first graph-data to render using invented pseudo-relationships
and pseudo-node-types to express to me - with iterative discussion and re-presentation of the graph - which can eventually become our
world-view of relationships, associations and pathways to expressing and executing Lenses and Perspectives that are tunable and
attached to tasks in use-cases and steps in workflows (it will also be used internally to refine and flesh out all of our own internal
graphing and presenting needs)"

## The first graph

A prototype outside the repositories: `~/src/grammar-try/`. `grammar.yaml` is the graph, written by Claude from this conversation and
its saved notes; the window draws it again each time the file changes. It is an interpretation, not a record that existed before. Every
node says where it stands: agreed, the owner's words, suggested by Claude, or open. All types of node and link in it are invented.

## What was said about the graph

- {Centrality} was added as an open node, then given a meaning: "how much the design hangs on it". The owner: "that wording is right
  enough for now". So agreed, and open to a better wording.
- Its measure, "what stops working without it" (everything that depends on it, directly or through other files), was added at the
  owner's word as Claude's suggestion. It has not been tried on Part's files; helpers may score high on it too.
- Does a meaning serve a purpose directly? Claude suggested not: a **context** sits between, "what you are doing". It picks the meaning
  and fills in the values. Added at the owner's word, as a suggestion, with two tasks: "about to change a file" (how widely it is used,
  helpers kept in) and "first look around Part" (how much the design hangs on it, helpers left out). The direct link is gone.
- The owner agreed that the context picks and fills a presentation the same way it does the query. Drawn with one example, for the first
  look around Part: it picks the pattern "boxes inside boxes", which takes the value [central files stand out]; that and the reading of
  the result fill the presentation. The example itself is Claude's suggestion.
- Seen in the picture: the query side has no pattern of its own (a query template would be its twin), and "about to change a file" has
  no presentation pattern yet.

## Held, and three tangents (2026-12-14)

**Held, to return to:** the query pattern with its blanks, filled in for "about to change a file", as the first real run.

**The owner:** "Whe we (mostly you) just did was nearly perfect for what I had hoped but - Hold that next step (we will quite possibly want
to return to it) and now I want to pivot to explorering some associated tangents that feel back into the process we just went through.
First I want to list them, so we can talk about where they fit and iterate back and forth and sometimes go back to earlier state and
recurse with a more elaboratead process or tool.  The list at a high-level a) Gui enhancements of the nodes c) Some way of revealing
different (loosely) presence of related axis for pivots (needs work and definitions c) Should have put this at the start because it
should be done first developmentally - Discuss how we want to structure the code and metadata and expose that for prevolent reuse once we
refine it suffficiency - so, consider that and let's discuss it because this is top-notch value here"

Claude's proposal, for discussion, nothing agreed:

1. **Structure of code and metadata** (first). Three kinds of file: words (term, meaning, measures, standing), patterns (what exists:
   walk templates for queries, perspectives for presentations), contexts (a task, the meaning and patterns it picks, the values).
   The meaning is shared by all graphs; the measure belongs to one kind of graph. Places and colours move out of the data.
   `stands` mixes two things: who said it, and how settled it is. Links have no standing at all.
2. **The look of the nodes.** Needs 1: what a node can show is what the data says.
3. **Related axes to pivot between** (loosely; "pivot" in the glossary is only orbiting the camera). Needs 1: every term with a measure
   could be an axis.

## A place for thought experiments

**The owner** proposes not deciding up front where code goes ("[x] goes into the core"), but "a drafts folder where quickly put together
iterations of though-experiments that: Generate nodes, do presentations and renderings in speculative ways, rearrange stuff for show and
tell - basically a parts-bin or junk-drawer for experiments that once refined a bit we could then being better informed of the nature of
the 'nugget of value' pick both the location of the feature-ish thing and you do the final implementation". Reasons: a) less refactoring
of code in the wrong place or at the wrong level; b) early decisions "can often be conflated into what is perceived to be intional design
but what was actually happenstance that crept in".

**Claude's answer:** yes. It is the Backstage stage of ADR 0008 given a place of its own, which changes that ADR's point 4 ("mark, don't
move"). Rules suggested: nothing of ours may depend on a draft; a card per draft with its question, its nuggets, and what was meant
against what just happened; a nugget is written afresh where it belongs, never copied; a draft nobody needs is dropped with one line.

**Set up** the same day at the owner's word ("You nailed it"): `~/src/drafts`, with the grammar graph as its first draft, moved there with
its history (`~/src/grammar-try` only points to it now). The change to ADR 0008 is written there and waits for the owner's review.
