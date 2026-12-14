<!-- Made by render.py from mod-and-extension.yaml: edit that file, not this one. -->
# The mod and the extension: a design document and user's guide

2026-12-14. First version. The words in section A are proposals unless marked *agreed*. Both panels are first tries.

Written for the owner, to read and to use. Each item ends with how we know it: *tried* (seen working here), *docs* (stated by the maker, not tried by us), *source* (read in our own code), *inferred*, *proposal* or *agreed*. Checked against Claude Code 2.1.346 and our extension 0.0.14.

**In short**

1. For writing feedback the two panels are **equals**. They differ in what they belong to and in how fast they can change.
2. **The mod** belongs to a conversation. It can change its shape while we work, and react to what Claude is doing.
3. **The extension** belongs to VS Code. It is steadier and always there, but new code needs a refresh.
4. A refresh is needed only for **new code**. New content, and switching a finished feature on or off, takes one message in either.
5. So ideas are tried in the mod, and what proves itself is built into the extension if it should be there always.

## A. The words

One meaning each, so that a short sentence is enough. Say which ones fit; the agreed ones then go into our glossary.

| Word | Meaning | State |
| --- | --- | --- |
| **mod** | An add-on that runs inside Claude Code and can draw there. Claude Code's own word. | in use |
| **extension** | Our add-on to VS Code, qt-graphkit-vscode. | in use |
| **panel** | Either of the two as you see it. *Mod panel* and *extension panel* where it matters which. | proposed; Claude Code calls its own a *pane* |
| **MPanel** | The whole place beside the chat. An *MPanel change* shows or hides features that are already built. | agreed as a name; which change it stands for is proposed |
| **MWidget** | One piece inside it, such as a question with its buttons. An *MWidget change* is its content: a YAML file, no code. | agreed as a name; which change it stands for is proposed |
| **MPackage** | The folder or file a mod travels in. An *MPackage change* is new code. | agreed as a name; which change it stands for is proposed |
| **bound context** | What a panel belongs to, and so where it is there and when it goes: one conversation, or VS Code. | your words; meaning proposed |
| **malleability** | How far a panel can be changed while we work, and how soon you see it. | your word; meaning proposed |
| **dormant feature** | Built and delivered, but switched off. | proposed |
| **refresh** | What it takes before new code is running. | your word; meaning proposed |
| **design** | Here: the files a panel is made from, wherever they are kept. | your word; meaning proposed |
| **activation** | Here: what makes a design start running. | your word; meaning proposed |
| **topic** | One loosely named thing to give feedback on; one file in the feedback folder. | agreed: folders and files; the word *topic* proposed |

### Where a word could clash

- **A1** *Surface* is left out on purpose. Our glossary has **tool surface** (what a model may do), and Claude Code uses *surface* for the program that draws.
  - *proposal: our glossary; cc*
- **A3** The three levels of change have the names of the three things. They replace *fill*, *switch* and *reshape*, of the first version.
  - *agreed: your answer to the question `three-words`, 2026-12-14*
- **A2** Hiding a whole panel is *closing* it, and taking a topic out of the way is *archiving* it. Neither is an MPanel change.
  - *proposal: core*

## B. The bound context of each

What each belongs to decides almost everything else.

| Question | Mod | Extension |
| --- | --- | --- |
| Belongs to | one conversation in Claude Code | VS Code, whichever conversation or project is open |
| There when | that conversation is open, or every one if the mod is installed | VS Code is open |
| Knows what Claude is doing | yes, directly | only if something tells it |
| Can speak into the conversation | yes | not yet looked into |
| Can draw | text, boxes, buttons, drop-downs, text fields, drawings, images | a free web page, VS Code's own lists and menus, and marks in the editor |
| Can reach in VS Code | only its own place in Claude's window | files, editors, menus, the side bars |
| Keeps your feedback | no: our Python core does | no: our Python core does |

**Diagram 1. Who belongs to whom.** Both panels show the same files; only the mod sits inside the conversation.

```mermaid
flowchart LR
  subgraph VS["VS Code"]
    subgraph C["One Claude conversation"]
      K["Claude"] <--> M["Mod panel"]
    end
    E["Extension panel"]
  end
  M <--> P["Our Python core"]
  E <--> P
  K --> P
  P <--> F[("Feedback folder:<br/>one file per topic")]
```

### What follows

- **B1** **Nothing is lost when a panel goes away.** The remarks are in files, so either panel can be closed, rebuilt or thrown away.
  - *source: core*
- **B2** A remark written in one panel shows in the other.
  - *source: mod, ext*
- **B3** A half-written remark outlives a fold in both. The extension also keeps it when VS Code is closed; the mod does not when it loads new code.
  - *source: ext, mod*

## C. Malleability: three levels

The question is always: *which level is this change?* The level tells you how long it takes and whether you must do anything.

| Level | Example | Mod | Extension |
| --- | --- | --- | --- |
| **1. MWidget** | a new topic; a question with its choices | within seconds, also while Claude works | the same |
| **2. MPanel** | show the rating buttons now, hide them afterwards | one message, no refresh | one message, no refresh |
| **3. MPackage** | a control that does not exist yet | loads by itself, at the latest when Claude's reply ends | new package, your yes to install, close and open VS Code |

### How sure this is

- **C1** **An MWidget change works in both.** They read the feedback folder again when something in it changes: the mod looks every two seconds, the extension is told.
  - *source: mod, ext*
- **C2** **An MPanel change works in both.** One list in our core says which finished features each panel has and shows. Each panel has its own choice. Claude cannot hide a question that still waits for you.
  - *source: core, mod, ext*
- **C3** VS Code can also hide one of our whole sections by a condition that our extension sets.
  - *docs: when, contrib*
- **C4** **A mod loads by itself when Claude's reply ends.** That is how you got yours, without doing anything.
  - *tried: here*
- **C5** It can be sooner: if Claude uses a tool that belongs to the mod, the new code loads just before. So a panel could be changed and used within one reply. I told you earlier that it always waits for the end of the reply; that was too strict.
  - *docs: cc*
- **C6** If new code of a mod fails to load, the version before it stays.
  - *docs: cc*

### The mod only

- **C7** **It can react** to what happens in the conversation: a tool starting or ending, a reply ending, your message. The extension would need each of these passed to it.
  - *docs: cc*
- **C8** **It can give Claude tools of its own**, such as "show this question with these three buttons". Your press comes back as the answer. The question and your press are tried; the first one was put by a command, not yet by the tool itself.
  - *tried: here*

## D. Design and activation

Where the files are, and what makes them run.

| Question | Mod today | Mod once installed | Extension |
| --- | --- | --- | --- |
| Where the design is | a folder that belongs to this conversation, with its own local history | a repository of its own, for example on Gitea | the repository qt-graphkit-vscode |
| What runs | that folder itself | the folder itself, or a copy made when it was installed | a copy in VS Code, made when the package was installed |
| What starts it | this conversation opening | any conversation opening | VS Code opening a project with work items, or you opening its panel |
| What a change needs | nothing: it is watched and loads by itself | a command to reload; for a copy, an update first | new package, install, close and open VS Code |
| Where the choices are kept | in the conversation | in the conversation, and for all conversations if we ask for that | in VS Code |
| How to undo | go back in its history; it loads by itself | the same, then reload | install the package before it |

**Diagram 2. From a change to what you see.** Amber: you have to do something.

```mermaid
flowchart LR
  X["Claude changes the code"] --> MT["Mod: checked and tested"]
  MT --> ML["Loads by itself"]
  ML --> S["You see it"]
  X --> ET["Extension: checked and tested"]
  ET --> EP["Packaged"]
  EP --> EY["You say yes"]
  EY --> EI["Installed"]
  EI --> ER["You close and open VS Code"]
  ER --> S
  classDef you fill:#f6d58a,stroke:#a8761a,color:#222
  class EY,ER you
```

### Worth knowing

- **D1** **Today the mod exists for this conversation only.** To have it everywhere, it gets its own repository and is installed once.
  - *docs: cc*
- **D2** A middle way exists: a mod in Claude Code's personal skills folder loads in every conversation *and* is still watched for changes. That may suit us best while it is young.
  - *docs: cc*
- **D3** The dialog that asks to restart extensions can open **behind** VS Code and look like a freeze. Closing and opening VS Code avoids it.
  - *tried: here*
- **D4** The extension's panel and sections are declared in its package. A new *section* always needs a refresh; what is *inside* one need not.
  - *docs: contrib*

## E. For and against

|  | For | Against |
| --- | --- | --- |
| **Mod** | changes while we work; reacts to the conversation; your press can answer Claude directly; looks like Claude without effort | only inside Claude Code; only its building blocks; bound to the conversation until installed; a young part of Claude Code, so updates may change it |
| **Extension** | always there; a free page and all of VS Code; keeps half-written words; one version for all conversations; can open files beside you | new code needs a package, your yes and a restart; does not know what Claude is doing; we make the looks ourselves |

### The risk in each

- **E1** **The mod's risk is drift.** What is easy to change changes often, and what you learned yesterday may have moved. Section G is there to hold that back.
  - *inferred: C4, C5*
- **E2** **The extension's risk is friction.** If each small wish costs a restart, small wishes are not asked for. Dormant features and the mod take that away.
  - *inferred: D3*
- **E3** VS Code's makers advise using a free page "sparingly and only when VS Code's native API is inadequate", because it is heavy. An accordion with text boxes is a fair case; a plain list is not.
  - *docs: webview*

## F. User's guide

What you can do today, and what to say for the rest.

| You want to | Mod | Extension |
| --- | --- | --- |
| Open it | `/feedback-panel` in the chat | the speech-bubble icon at the far left, or Ctrl+Shift+P and *Focus on Feedback View* |
| Move or widen it | drag its edge | drag its edge; drag its icon to the other side bar |
| Write a remark | open a topic, write, Enter | the same; Shift+Enter starts a new line |
| Add a topic | **+** | **+** |
| Put a topic away, bring it back | **−**, then the list | **−**, then the list |
| See all of a topic | the newest three only | *Show all*, or *Open file* |
| Answer a question | a comment first, if you like; then press a button. *Not now* puts it off | the same, from 0.0.15 |
| Show or hide a part | **Show…**, then press it | **Show…**, then tick it |
| Give Claude what is new | **Give Claude N new**, from both panels | not yet |

### What to say to Claude

- **F1** "**MWidget:** ask me ..." changes content. Expect it within seconds.
  - *proposal: C*
- **F2** "**MPanel:** hide the topics" is for a feature that is built: questions, topics, or the *Give Claude* button. You can do it yourself with **Show…**.
  - *proposal: C*
- **F3** "**MPackage:** ..." is new code for the mod. Expect it when the reply ends.
  - *proposal: C*
- **F4** The same for the extension is collected with other wishes, so that one refresh brings them all.
  - *proposal: C, here*

### When something seems wrong

- **F5** **The change is not there:** for the mod, wait for the end of the reply; for the extension, close and open VS Code.
  - *tried: here*
- **F6** **The panel is gone:** use *Open it* above. Your remarks are in the files either way.
  - *source: core*

## G. Rules that keep it predictable

### Yours

- **G1** **Only your hand gives a rating or a verdict.** Claude Code tells your press apart from what a mod sends by itself, and our panels keep to that.
  - *agreed: our standing rule; cc*
- **G2** **A question never moves or changes its words while you are answering it.**
  - *proposal: here*
- **G3** **An MPackage change is announced** in the reply that makes it: what changed, where, and how to undo it.
  - *proposal: E1*

### Ours

- **G4** **Rules and files stay in our Python core.** A panel draws and passes on. So both can show the same thing, and FreeCAD or the app can join later.
  - *agreed: adr6*
- **G5** **A mod can run programs and read files as you can**, like any extension. So ours is checked and tested before it loads, and it stays small enough to read.
  - *proposal: cc*

### How a feature grows up

- **G6** Four steps, each with a reason to go on.
  1. **Tried** in the mod, in one conversation.
  2. **Kept**: you used it more than once without being asked. It gets a name and a row in section H.
  3. **Dormant**: built into the extension too, if it should be there always. It comes with the next refresh, switched off.
  4. **Standard**: switched on unless you say otherwise.
  - *proposal: C, E*

## H. The list of capabilities

One row for each, so that a name always means the same thing. This is the part that grows.

| Capability | Mod | Extension | Level |
| --- | --- | --- | --- |
| Topics that fold, with a text box | tried | tried | MPackage (done) |
| Add, archive, bring back | tried | tried | MWidget |
| Header bar with what is new | a title and **+** only | tried | MPackage (done) |
| Open a topic's file | no | tried | MPackage |
| Give Claude what is new | built and tested; not used by you yet | no | MPackage |
| Ask a question with buttons, get the answer back | tried (0.2.0) | installed (0.0.16), not tried yet | MWidget |
| Features shown and hidden from one list | built and tested (0.3.0) | installed (0.0.16), not tried yet | MPanel |
| Documents being worked on, one press away | no | installed (0.0.17), not tried yet | MPackage once, then MWidget |
| A list of steps with Back and Forward | built and tested (0.5.0), not tried with you yet | idea | MPackage once, then MWidget |
| A question tied to a walkthrough step | built and tested (0.4.0), not tried with you yet | shows the question too (0.0.17), not tried | MPackage once, then MWidget |

### Where it is going

- **H1** **The ultimate intent**, to be designed shortly and not yet: questions for feedback that come out of designing and building, like unit tests that a person answers, each tied to a step of a walkthrough.
  - *agreed: fb*
- **H2** "Ask a question with buttons" is the first piece of it.
  - *agreed: I3*

## I. Where an MPackage can live, and how it gets into a conversation

Read in cdocs, install and account (see Sources). An MPackage is a folder of files. The same folder can be packed into one `.zip`, and that is the mod *serialized*.

| Where it is kept | Who gets it | How it gets in | How sure |
| --- | --- | --- | --- |
| 1. This conversation's mods folder | this conversation | Claude writes it there; it loads when the reply ends | tried |
| 2. Your personal skills folder | every conversation on this computer | by itself when a conversation starts | docs |
| 3. A catalogue: a folder, or any Git repository such as Gitea | you everywhere, or one project | by name, with `/plugins` in the chat window | docs; Gitea by inference |
| 4. A `.zip`, as a file or at a web address | one conversation | named when Claude Code is started in a terminal | docs; not for the VS Code window, as far as we could read |
| 5. Your claude.ai account | every computer you sign in on | upload the `.zip` once; it comes down by itself | docs |
| 6. A store of our own | the conversation that asks | "load the rating package": Claude copies it from the store to place 1 | proposal |

### An MWidget, as it is kept

- **I6** One file in the feedback folder, `widgets/box-height.yaml`, and its name is the file's name:
  - `kind: question`
  - `topic: Layout`
  - `ask: Is the text box tall enough?`
  - `choices: ["Yes", "No"]`
  - `comment: true`
  - *source: core*
- **I7** Asked by name, it shows in both panels. Its words cannot change while it waits for you, also if the file is edited. Your answer becomes a remark on its topic. From the mod it goes to Claude at once; from the extension it counts as new, until you press *Give Claude N new* in the mod.
  - *source: core, mod, ext*

### What travels and what stays

- **I1** **In the package:** the code, its options, its tests. **Not in it:** the sections you have open, the conversation, and your feedback, which stays in our own folder.
  - *source: mod, core*
- **I2** **The design should not live only in a conversation's folder.** That is a workbench. A repository is where it is kept.
  - *proposal: D*

### The store, and our extension's part in it

- **I3** **Most MWidgets need not be code** (you said yes to building the first one this way, 2026-12-14). A question, its choices and where it belongs can be a small YAML file in our core. One MPackage, always loaded, draws whichever is asked for by name; our extension can draw the same one.
  - *proposal: C1, adr6*
- **I4** So "load by name" becomes an MWidget change, which takes seconds, and new code is only needed for a new *kind* of MWidget.
  - *inferred: I3, C*
- **I5** The extension can be the **window onto the store**: list what there is, show it, ask for it by name. It should not put *code* into a conversation unseen; that stays a step you say yes to.
  - *proposal: G5*

## Questions for you

1. **Bound context:** is it right for what a panel *belongs to*, or did you mean more by it?
2. **The mod's home:** a Gitea repository as the place it is kept, loaded into every conversation through the skills folder (I, places 2 and 3)?
3. **Growing up (G6):** is "you used it more than once without being asked" a good reason to keep a feature?

## Sources

- **cc**: Claude Code 2.1.346: the mod reference and type declarations that come with it
- **mod**: ours: the mod `feedback-panel` 0.1.0 (local repository, commit `2f24297`)
- **ext**: ours: qt-graphkit-vscode 0.0.14, branch `feedback`
- **core**: ours: graphkit-core, branch `feedback`, `graphkit_core/feedback.py`
- **here**: this morning's review, 2026-12-14
- **when**: [VS Code: when clause contexts](https://code.visualstudio.com/api/references/when-clause-contexts)
- **contrib**: [VS Code: contribution points](https://code.visualstudio.com/api/references/contribution-points)
- **webview**: [VS Code: webview guide](https://code.visualstudio.com/api/extension-guides/webview)
- **adr6**: programme decision ADR 0006: rules in Python without a UI toolkit
- **cdocs**: [Claude Code: loading plugins](https://code.claude.com/docs/en/plugins/loading.md)
- **install**: [Claude Code: installing plugins](https://code.claude.com/docs/en/plugins/install.md)
- **account**: [claude.ai: plugins](https://claude.com/docs/plugins/overview)
- **fb**: ours: research/2026-12-14-feedback-panels.md
