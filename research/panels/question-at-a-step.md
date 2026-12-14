# A question at a walkthrough step: one-page design

2026-12-14, a draft to correct; nothing of it is built. Test case: the 11 views not rated yet.

**The idea.** The walkthrough shows something in the app, and the question about it waits in the Claude pane. The picture
stays free of the rating box, and the answer is kept with the picture it was about.

## What you see

1. The walkthrough opens a view. In the app: the view, the highlight, the one line that says what the view should answer,
   and Pause and Skip.
2. When the view has stopped moving, the question appears in the Claude pane: the view's title, "Does this view answer
   it?", a comment box, and **Good**, **Nearly**, **Miss**. Today the box can come up to 2.5 seconds too early.
3. After Nearly or Miss, a second question takes its place: "What stands in the way most?", with its four choices and Skip.
4. Your press saves the rating, your comment and the picture. The walkthrough then goes on, step by step or continuous, as
   you have set it.
5. After the last view, Claude gets one message with all the ratings, not one message for each.

## How it works

- **The question is an MWidget.** It is made from the words already in the walkthrough's script, so nothing is written
  twice. Its record names the walkthrough, the step and the highlighted object.
- **The app asks, the pane draws, the app saves.** The app puts the question in the feedback store and watches for the
  answer. It saves to the same ratings file as today, with the glitch check.
- **One question at a time.** Pause, Skip or leaving the walkthrough takes the question away, so an old question can never
  rate a new view.
- **No new waiting.** The pane looks for questions every two seconds now. While a walkthrough runs it has to look more
  often, so that the question comes as soon as the view is still.
- **If no pane is open,** the question appears in the app, as today.
- **Building it** is MPackage work: code in graphkit-core, the app and the mod. After that, a new walkthrough with
  questions is only text.

## The rule you decide: whose press counts

Today only a press in the app's own window counts as a rating.

- **Proposed:** your press in the Claude pane counts too. Each rating records where it was pressed. Claude may put a
  question, never answer one, and a rating is still never given by voice.
- **The weak spot:** the pane passes your press on through a command on this computer, and Claude can run commands too.
  Claude is told not to, but nothing prevents it yet. The app's own window does not have this gap.
- **To narrow it:** a rating from the pane shows in the app for a moment ("Rated Good in the pane", with Undo), and the
  message at the end lists every one. You would see a rating that you did not give.

## Not in this step

Questions that Claude generates while we build, the tree of questions and answers, and the same in our VS Code extension.
The record in "How it works" is meant to carry all three later.

## Done when

You have rated the 11 views from the pane. Each rating has the right, finished picture; no question came before its view was
still; and the ratings file holds exactly what you pressed.

## Questions for you

1. Does your press in the Claude pane count as a rating, with the notice and Undo? *Proposed: yes.*
2. Does the one line about the view stay in the app, or move to the pane with the question? *Proposed: it stays, so your
   eyes are on the view while you read it.*
3. Do the ratings reach Claude in one message at the end? *Proposed: yes.*
