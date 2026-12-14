# Describing our world view to a reasoning process

2026-12-14. The owner asked; Claude's thoughts below. **Nothing here is agreed or built.**

## The owner's question
Many kinds of data (clang, Python syntax trees, ruff, structured documentation, bug reports) are woven together at anchor points such as
Function, and each has to be translated into the vocabulary of our world view: an ontology with mappings to and from the sources. Finding
and filling it must be low-friction and high-leverage. Routes named:

- **A person leads, in the view:** navigate, select, shape a structure whose geometry carries the meaning, and describe it in words the
  system can refer to. AI assists.
- **AI leads:** it lists truths the system needs, and a programmer helps.

"What are the most effective ways of offering an ai friendly MCP or TOML or YAML dictionary and capability description to a reasoning
process that ultimately we might be using to autonymouse draft proposals for elements of our world view or act in collaboration with a
subject matter exper to author wisdom"

## What we measured (text to Cypher, 2026-12-12)
Qwen 35B on our own machine, thinking off; exactly right of 32 answerable questions:

| What the model was given | Right |
|---|---:|
| the names in the schema | 3 |
| and a guide saying what they mean and where to start | 8 |
| and worked example queries | 10 |

One run each, so one or two questions is noise. The guide was improved after reading failures on these 32. On 14 held-out questions:
guide 10, with examples 11, and with thinking on as well 12.
**Reading:** a list of names is nearly useless. Meaning, where to start, and worked examples do the work.

## Thoughts
1. **One source, several outputs.** YAML files in git are the truth. Generated from them: the graph, a short guide to read, and what the
   MCP server answers. The format matters less than never keeping two copies by hand. YAML over TOML: entries are nested and hold prose.
   LinkML, which we use already, can check them.
2. **An entry is more than a definition.** Meaning in a sentence; what it is *not*; how each source shows it; examples and
   counterexamples; a check that can be run; what it is for; who said it; how settled it is.
3. **Counterexamples carry the most per line.** They show where the edge of a concept is, and a machine can check them.
4. **Few tools, shaped like the work.** *Look up* (index, then entry, then evidence), *try* (run a draft; show hits, misses and near
   misses), *propose* (in pencil). There is no tool to ink.
5. **Answers must teach.** Today an unknown property silently returns nothing. The tool should say "no such property; did you mean
   `qname`?"
6. **Each mapping says how strong it is:** fact (clang saw the call), derived (a rule of ours), claim (a manual or a bug report says so).
7. **Anchors need more than a name.** clang has its own identifier, Python a dotted name, ruff a file and line, a bug report only words.
   So identity and place are both anchors, and a match by words alone is a claim.
8. **The shape on screen and the meaning are stored apart:** which nodes and links, and why, in the entry; where they stand in a
   perspective. Otherwise moving a box changes a truth.
9. **A third route, suggested: disagreement.** Two sources contradict each other, or a question fails. LinuxCNC's guide documents
   `[JOINT_n]OUTPUT_OFFSET` and nothing in the tree reads it. Such places say where wisdom is missing.
10. **All routes end in the same file,** in pencil, which a person inks.
11. **Review is the scarce thing** once an agent drafts alone. Small batches, ranked by how many questions an entry helps to answer. An
    entry that improves no question waits.

## An entry, as a sketch (invented for this note; its rule has not been run)
```yaml
forces a recompute:
  meaning: code that makes the document recalculate now, instead of leaving it to the next ordinary recompute
  not: [marking an object as changed, which only asks for a later recompute]
  shown by:
    clang: {strength: fact, rule: "calls App::Document::recompute"}
    python: {strength: derived, rule: "calls recompute() on something that is a document"}
    bug reports: {strength: claim, rule: "text mentions an unexpected recompute"}
  examples: []          # real functions, picked by a person from the view
  counterexamples: []   # near misses, the same way
  for: [finding slow edits]
  said by: Claude
  stands: pencil
```

## First step, suggested
Take this one concept through the whole loop: select examples in the view, let the agent draft the rule, try it, look at near misses, ink
it. It is the owner's first north-star question, so whether the entry helps can be measured.
