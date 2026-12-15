# research/

Scouting notes: what other tools do, kept apart from the plan, the decisions and the briefs.
Nothing here is adopted. An idea leaves this folder only when we pick it out together and decide
what to do with it; the decision then goes where decisions go (`../qt-graphkit/docs/decisions.md`
or a brief), and the note here records where it went.

Third-party screenshots are linked, not copied in.

| Note | Date | About |
|---|---|---|
| [2026-12-11-graph-ui-survey.md](2026-12-11-graph-ui-survey.md) | 2026-12-11 | Graph UI kits beyond NodeGraphQt: Nuke, Gaffer, Rust, web, large graphs, VR |
| [2026-12-11-ideas-from-the-survey.md](2026-12-11-ideas-from-the-survey.md) | 2026-12-11 | Candidate ideas for our view and workflow, for discussion |
| [2026-12-11-temporal-graphs.md](2026-12-11-temporal-graphs.md) | 2026-12-11 | Temporal graphs (kinds of time, anchors, UI) and order time: code-paths, trace-points, the chop query |
| [2026-12-11-knowledge-graph-community.md](2026-12-11-knowledge-graph-community.md) | 2026-12-11 | TrustGraph, context graphs, OntoGPT, small models on Hugging Face; X1-X10 ranked and elevated |
| [2026-12-12-quest-3s-integration.md](2026-12-12-quest-3s-integration.md) | 2026-12-12 | A Quest 3S with the app, VS Code, FreeCAD and LinuxCNC: viewing, input, limits, order to try (waits for the headset); aside: FPV drone video |
| [2026-12-14-review-lanes.md](2026-12-14-review-lanes.md) | 2026-12-13 | How questions and feedback are kept apart when many things change at once; first on 2026-12-14 |
| [2026-12-14-walkthrough-beside-the-app.md](2026-12-14-walkthrough-beside-the-app.md) | 2026-12-13 | A walkthrough's controls out of the app's picture and into our VS Code extension, as a lane beside Claude Code; first on 2026-12-14 |
| [2026-12-14-foreground-and-background.md](2026-12-14-foreground-and-background.md) | 2026-12-13 | Every emphasis coupled with what steps back; how many lines a view can carry; for discussion |
| [2026-12-14-standing-permissions.md](2026-12-14-standing-permissions.md) | 2026-12-13 | Small steps, such as closing the practice app, permitted once instead of asked each time; for discussion |
| [2026-12-14-feedback-panels.md](2026-12-14-feedback-panels.md) | 2026-12-14 | Feedback by topic: an accordion in our VS Code extension and as a Claude Code mod, and the intent behind both (questions a person answers, like unit tests) |
| [2026-12-14-tooling-out-of-the-way.md](2026-12-14-tooling-out-of-the-way.md) | 2026-12-14 | Our design-time controls away from the work surface: from the bottom, or into the mod and extension; the menus and the bottom buttons as do-next |
| [2026-12-14-answers-from-the-chat.md](2026-12-14-answers-from-the-chat.md) | 2026-12-14 | Answers the owner gave in the chat during the codegraph walkthrough: Prevalence apart from Centrality; chat as an answer of full standing; the in-line notation as priority |
| [2026-12-14-view-ratings.md](2026-12-14-view-ratings.md) | 2026-12-14 | Twelve views rated by the owner, beside what the glitch check said of them |
| [panels/mod-and-extension.md](panels/mod-and-extension.md) | 2026-12-14 | The Claude Code mod and our VS Code extension: words, what each belongs to, how far and how fast each can change, where they are kept; design document and user's guide (made from `mod-and-extension.yaml`) |
| [panels/question-at-a-step.md](panels/question-at-a-step.md) | 2026-12-14 | One-page design, agreed and built: a walkthrough step shows a view in the app, and its question waits in the Claude pane; first with the 11 views not rated yet |
| [panels/places-and-folding.md](panels/places-and-folding.md) | 2026-12-14 | The panel at any side of the chat, folded to one line when nothing waits, and Markdown pages beside the chat; review by a second person, and tags on answers, as later ideas |
| [panels/step-list.md](panels/step-list.md) | 2026-12-14 | A list of the steps of a walkthrough or review in the panel, the present one outlined, with Back and Forward, and comparing two steps; the first version is built |
| [panels/partial-answers.md](panels/partial-answers.md) | 2026-12-14 | Partial answers and the question that follows, from the first walkthrough rated in the pane; refined and built |
| [layer-stack/layer-stack.md](layer-stack/layer-stack.md) | 2026-12-14 | The layer stack under a view (schema, query, return type, presentation rules): what it is, criticisms, alternatives, and critical design work items W1-W9 with steps (made from `layer-stack.yaml`) |
| [rules-engine/facts.md](rules-engine/facts.md) | 2026-12-13 | CLIPS from Python: syntax, how it runs, loops and blame; facts to choose from (made from `facts.yaml`) |
| [rules-engine/our-graph.md](rules-engine/our-graph.md) | 2026-12-13 | Our own graph in memory, from Cypher record to screen: classes, context, costs, then choices and work items (made from `our-graph.yaml`) |
| [rules-engine/linq.md](rules-engine/linq.md) | 2026-12-13 | LINQ's vocabulary beside our chain's needs, its relatives that follow changes, and what exists for Python (made from `linq.yaml`) |
| [rules-engine/nodegraphqt.md](rules-engine/nodegraphqt.md) | 2026-12-13 | NodeGraphQt as the last stage: steps from our node to pixels, what each property becomes, what is lost and added, costs of painting (made from `nodegraphqt.yaml`) |
| [rules-engine/one-chain.md](rules-engine/one-chain.md) | 2026-12-13 | Version 2: the Neo4j driver, our graph and NodeGraphQt as one chain, where the time goes, and a proposal for one live object that all of them read (made from `one-chain.yaml`) |
