<!-- Made by render.py from facts.yaml: edit that file, not this one. -->
# Rules engine: ground truths

2026-12-13. Facts for discussion. Nothing here is adopted, and nothing has been installed or run.

Each fact ends with how we know it: *manual* (stated in the CLIPS manual), *docs*
(stated by the project), *source* (read in the code) or *inferred* (follows from what
was read, not tried). The numbers, such as A17, are for referring to a fact.

## A. Syntax, and what it can do

### Facts

- **A1** A **template** names a kind of fact and its slots. A slot holds one value, a multislot holds a list.
  - CLIPS: `(deftemplate node (slot id) (slot kind) (multislot tags))`
  - Python (fork): `class Node(Template): id: str; kind: Symbol; tags: Multi[Symbol]`
  - *manual: bpg 3*
- **A2** Slots can be limited by type, allowed values, number range and list length, and can have defaults.
  - CLIPS: `(slot scale (type FLOAT) (range 0.25 2.0) (default 1.0))`
  - *manual: bpg 3.1, 11*
- **A3** A fact without a template is just an ordered list.
  - CLIPS: `(target n42)`
  - *manual: bpg 3.4*
- **A4** Asserting a fact that already exists adds nothing. This can be switched off.
  - *manual: bpg 13.4.7*
- **A5** A template cannot be redefined while a fact or a rule uses it.
  - *manual: bpg 3*

### Matching one fact

- **A6** A literal must match exactly; a wildcard matches anything.
  - CLIPS: `(node (kind module) (id ?))`
  - Python (fork): `Node(kind=Symbol("module"), id=_)`
  - *manual: bpg 5.4.1.1, 5.4.1.2*
- **A7** A variable captures a value. Used again, in the same or another pattern, it must match the same value. This is how facts are joined.
  - CLIPS: `(target ?t) (uses (user ?n) (used ?t))`
  - Python (fork): `Target(id=t); Uses(user=n, used=t)`
  - *manual: bpg 5.4.1.3*
- **A8** Values combine with not, and, or.
  - CLIPS: `(kind ~library)   (kind module|workbench)`
  - Python (fork): `kind=not Symbol("library")   kind=Symbol("module") or Symbol("workbench")`
  - *manual: bpg 5.4.1.4*
- **A9** A value can be tested by a function, or compared with a computed one.
  - CLIPS: `(files ?f&:(>= ?f 300))   (width =(* ?w 2))`
  - Python (fork): `files=f and f >= 300   width=w * 2`
  - *manual: bpg 5.4.1.5, 5.4.1.6*
- **A10** List patterns pick items out of a multislot at any position.
  - CLIPS: `(tags $?before key $?after)`
  - Python (fork): `tags=(*before, Symbol("key"), *after)`
  - *manual: bpg 5.4.1.2*
- **A11** The matched fact itself can be captured, to change or remove it later.
  - CLIPS: `?n <- (node (id ?id))`
  - Python (fork): `n = Node(id=id)`
  - *manual: bpg 5.4.1.8*

### Combining conditions

- **A12** All conditions of a rule must hold. Groups can be combined with and, or.
  - CLIPS: `(or (selected ?n) (pinned ?n))`
  - Python (fork): `Selected(id=n) | Pinned(id=n)`
  - *manual: bpg 5.4.3, 5.4.4*
- **A13** **not**: no such fact exists.
  - CLIPS: `(not (pinned ?n))`
  - Python (fork): `~Pinned(id=n)`
  - *manual: bpg 5.4.5*
- **A14** **exists**: at least one does. The rule fires once, however many there are.
  - CLIPS: `(exists (target ?))`
  - Python (fork): `exists(Target(id=_))`
  - *manual: bpg 5.4.6*
- **A15** **forall**: everything that matches the first condition also meets the rest.
  - CLIPS: `(forall (node (id ?n)) (placed ?n))`
  - Python (fork): `forall(Node(id=n), Placed(id=n))`
  - *manual: bpg 5.4.7*
- **A16** **test**: any expression over the captured values.
  - CLIPS: `(test (> ?used ?room))`
  - Python (fork): `used > room`
  - *manual: bpg 5.4.2*
- **A17** **logical**: what the rule concludes is withdrawn when its reason goes away, unless another reason still supports it.
  - CLIPS: `(logical (target ?t) (uses (user ?n) (used ?t)))`
  - Python (fork): `logical(Target(id=t), Uses(user=n, used=t))`
  - Only the first conditions of a rule can be logical.
  - Modifying a supported fact makes it lose its support (bpg 12.9.3), so it is no longer withdrawn.
  - *manual: bpg 5.4.8*

### What a rule does

- **A18** Add, remove or change facts.
  - CLIPS: `(assert (wish ?n fold))   (retract ?f)   (modify ?f (form card))`
  - Python (fork): `asserts(Wish(...))   retracts(f)   modifies(f, form=Symbol("card"))`
  - *manual: bpg 12.9*
- **A19** Ordinary programming is available too: if, while, loops, local and global variables, own functions.
  - CLIPS: `(deffunction …)   (defglobal …)   (if … then … else …)`
  - Python (fork): `an __action__ method in plain Python, instead of asserts / retracts / modifies, never both`
  - *manual: bpg 6, 7, 12.6*
- **A20** One rule can query or act on a whole set of facts, which is how totals are made without a loop of firings.
  - CLIPS: `(do-for-all-facts ((?w wish)) (eq ?w:form card) …)`
  - *manual: bpg 12.9.12*
- **A21** A rule can call a Python function.
  - CLIPS: `(my_function ?n)`
  - *docs: clipspy, define_function*

### Order and grouping

- **A22** **Salience** is a rule's priority, from -10000 to 10000, 0 if not said. The manual advises five to ten values at most.
  - CLIPS: `(declare (salience 10))`
  - Python (fork): `__salience__ = 10`
  - *manual: bpg 5.4.10.1*
- **A23** The fork can order rules by name and work out the salience itself.
  - Python (fork): `before(OtherRule)   after(OtherRule)   concurrent(OtherRule)`
  - *docs: clipspyx docs/dsl.md*
- **A24** Among equal priorities, seven strategies choose. The usual one, depth, takes the newest first. Random is meant for testing that order does not matter.
  - *manual: bpg 5.3*
- **A25** **Modules** group rules. Each has its own agenda, and a stack says whose turn it is. Templates are shared by export and import.
  - CLIPS: `(defmodule ROOM (import MAIN ?ALL))   (focus WISHES ROOM PLACE)`
  - A module cannot be deleted or redefined once made, except by clearing everything (bpg 10.1).
  - *manual: bpg 10*

### Only in CLIPS 7, through the fork

- **A26** **Goals** (backward chaining): when a rule lacks a fact, the engine says which fact it needs, and another rule or Python can supply it.
  - CLIPS: `(goal (source-text (node ?n)))`
  - Python (fork): `goal(SourceText(node=n))`
  - *docs: clipspyx docs/async-goals.md*
- **A27** Also certainty factors, templates that inherit, and lookup tables.
  - *docs: clipspyx README*
- **A28** The official site offers 6.4.2. I found no release announcement for CLIPS 7.
  - *inferred: clipsrules.net, 2026-12-13*

### Next conversations

1. Which subset of their language is valuable to our immediate needs?
2. Could we have a pseudo-lingo, less awkward to read and write, which might or might not map to theirs by a direct transform?

## B. How it runs in Python

This follows the fork, clipspyx. Where clipspy does the same, it says so.

### From Python to a running rule

- **B1** CLIPS's C code is compiled into a Python extension. An `Environment` is one complete, separate engine.
  - *source: clipspy and clipspyx*
- **B2** The fork reads a rule class's **source code**, turns it into a small data model (`RuleDef`), writes that out as CLIPS text, and hands the text to the engine.
  1. Python class
  2. RuleDef
  3. CLIPS text
  4. env.build(text)
  5. matching network
  - *source: clipspyx dsl/parser.py, ir.py, codegen.py, define.py*
- **B3** A class made while running has no source file, so it cannot take that road as it is. `RuleDef` is plain data, so metadata could enter there, or write the CLIPS text directly.
  - *inferred: clipspyx dsl/parser.py, ir.py*
- **B4** `asserts`, `retracts` and `modifies` run inside the engine. An `__action__` method is called back in Python each time the rule fires.
  - *docs: clipspyx docs/dsl.md*

### The cycle

- **B5** Facts are matched as they arrive, not when `run()` is called. Matching is incremental (Rete): a change costs about what it touches.
  - *manual: bpg 5.1, D.1*
- **B6** `run()` repeats: take the top rule of the current module's agenda, fire it, update the agenda. It ends when there is nothing left, or at a given limit.
  - CLIPS: `env.run()   env.run(limit=100)`
  - *manual: bpg 5.2*
- **B7** `run()` holds the calling thread until it ends. The fork can also run in batches (10 rules, unless told otherwise) inside Python's async loop.
  - *source: clipspyx async_goals.py*
- **B8** One environment must never be used by two threads at once. Different environments may run in different threads.
  - *manual: apg 1.2*
- **B9** A periodic callback can look on between firings, for a time limit or progress. It must not change anything.
  - *docs: clipspyx docs/extensions.md*

### Changing rules while it lives

- **B10** A rule can be added at any time, and is matched at once against the facts already there.
  - *manual: bpg 5.1*
- **B11** Defining a rule under an existing name replaces it. **The old rule is gone even if the new one has an error.**
  - *manual: bpg 5.1*
- **B12** A rule can be removed. What it concluded with `logical` stays, without that support.
  - *manual: bpg 5.4.8, 13.6.3*
- **B13** Rules can be saved to a file and loaded. Neither project keeps versions, history or undo.
  - *source: clipspy environment.py; clipspyx environment.py*

### Seeing why

- **B14** CLIPS can list what a rule matches, fully and in part, and what a fact's support rests on.
  - CLIPS: `(matches my-rule)   (dependencies ?f)`
  - *manual: bpg 13.6.4, 13.6.9*
- **B15** With tracing on, the fork adds a fact for every firing: the rule, the facts it used, the facts it made. It must be on before the rules are defined.
  - Python (fork): `RuleFiring(rule, inputs, outputs)`
  - *source: clipspyx tracing.py*
- **B16** The fork describes every template as facts, so rules can reason about the shape of the data.
  - *source: clipspyx meta.py*

### The two projects

- **B17** clipspy: BSD licence, last change October 2025, ready-made builds for Linux, macOS and Windows, Python 3.9 to 3.14.
  - *source: clipspy; pypi.org*
- **B18** clipspyx: BSD licence, 20 releases in two weeks of March 2026 and none since, one author.
  - *source: clipspyx; pypi.org*

## C. Loops, and who is to blame

### Loops in short

- **C1** A rule fires once for the same set of facts, which is what lets a run end.
  - *manual: bpg 5.3*
- **C2** A removed and re-added fact, or a modified one, counts as new. That is where endless loops come from.
  - *manual: bpg 6, 12.9.3*
- **C3** The engine does not look for loops by itself. `run(limit)` stops one without explaining it.
  - *manual: bpg 5.2, 6*

### Blame, as the fork does it

- **C4** It works on the firing records of B15, with three CLIPS rules of its own:
  1. A made a fact that B used, so A triggers B
  2. A triggers B and B triggers C, so A triggers C
  3. A triggers A, so A is in a loop
  - *source: clipspyx loops.py*
- **C5** Between firings it counts how often each looping rule has fired. Over the threshold (3, unless told otherwise) it halts the run and raises `RuleLoopError`, with the rule's name and the count.
  - *source: clipspyx loops.py*
- **C6** It names **one** rule, not the whole chain. The chain is there to be read, in the `RuleTriggered` facts.
  - *source: clipspyx loops.py*
- **C7** It sees modified facts too, because CLIPS reports a modify as a retract and an assert.
  - *source: core tmpltfun.c ReplaceFact, factmngr.c AssertDriver*
- **C8** **Likely false alarms.** A modified fact keeps its identity, so a rule that modifies what it matched looks like A triggers A. The count covers all its firings, so modifying four different nodes once each could be reported as a loop.
  - *inferred: clipspyx tracing.py, loops.py; core tmpltfun.c*
- **C9** The cost: a record per firing, kept until removed, and all of them searched by the rules of C4. The seven tests use small cases and none of them modifies a fact.
  - *source: clipspyx loops.py, tests/test_loops.py*

## Corrections

- In conversation on 2026-12-13 it was said that the fork's loop check seems to miss modified facts. The source says otherwise: see C7 and C8.

## Sources

- **bpg**: [CLIPS 6.4.2 Basic Programming Guide](https://www.clipsrules.net/documentation/v642/bpg642.pdf)
- **apg**: [CLIPS 6.4.2 Advanced Programming Guide](https://www.clipsrules.net/documentation/v642/apg642.pdf)
- **core**: [CLIPS 6.4.2 core source](https://sourceforge.net/projects/clipsrules/files/CLIPS/6.4.2/)
- **clipspy**: [clipspy 1.0.6, commit 3253c27](https://github.com/noxdafox/clipspy)
- **clipspyx**: [clipspyx 0.10.7, commit 400ee3a (the fork)](https://github.com/inferal-oss/clipspyx)
