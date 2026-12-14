# Our tooling out of the way: where design-time controls stand

2026-12-14. The owner's points, logged with first thoughts. Nothing here is built.

## The bias (the owner's)

The tooling serves developers whose own work product is, in the end, separated from it and deployed. So:

1. **Our tooling stays where it obstructs the application as little as possible.**
2. **What is ours comes from the bottom.** The application will likely have its menus and more at the top; the bottom is less
   common, and that is the point.
3. **Much of the design-time interface, though likely not all, moves off the work surface** into the mod and the extension.
4. "Near the mouse" is a good way to open some key things. It is used with care, only where it really fits.

## The points, and what is there now

Seen in pictures of the window, taken from a hidden copy on the same day.

| The owner's point | Now | Proposed |
|---|---|---|
| "56 nodes shown" into the bottom bar, far left | a bubble over the graph, bottom left | as asked |
| The floating buttons to the bottom left, still floating and vertical: their presence says what is possible here | four icons, top right | as asked, growing upward from the bottom bar |
| The talk status into the bottom bar, with a speed slider, a switch for selecting and **Open** for the full panel; no more opening by the mouse being near | a floating label "Speaking on · Listening off", just above the bar at the right, not in it | as asked; Alt+T keeps opening it too |
| The play-pen sign is a keeper, a bit more pronounced | a yellow label at the right of the menu row; no frame of its own | a frame and the label, see below |
| Skip / Pause / Stop over the top is vestigial | shown while a walkthrough or an agent leads | Skip is in the pane already; Pause and Stop are not, see below |

## Two things to know before building

1. **There are two signs, not one.** The yellow label means *play-pen*. The orange frame means *a guide is leading*, and it is there
   in real work too. If the play-pen gets the frame, "a guide leads" needs another sign. Proposed: the frame belongs to the
   play-pen; a leading guide is told in the bottom bar.
2. **Stop must stay within reach in the app.** It is how a person takes the window back from an agent, also when no Claude pane
   is open. Proposed: Pause and Stop in the pane, and a small "Guided · Pause · Stop" in the bottom bar while a guide leads.

## Where the play-pen frame and label can go

The title bar, with the window's icon, title and buttons, is drawn by the desktop and not by the app. A frame around it, or a
label in it, would need the app to draw its own title bar, or a change to the desktop. Both cost much and break easily.

- **Frame:** on the inner edge of the whole window, around the menus, the work surface and the bottom bar. Little code.
- **Label:** in the menu row, directly under the title bar, joined to the frame and a little in from the right. The title
  already says "(PLAY-PEN)" as plain text.

## A sketch

    | icon            window title (PLAY-PEN)                       _ [] x |   drawn by the desktop
    +==================================================[ PLAY-PEN ]=======+
    ‖ Menus of the application                                            ‖
    ‖                                                                     ‖
    ‖                 the work surface, with nothing of ours at the top   ‖
    ‖ (o)                                                                 ‖
    ‖ (o)  floating buttons                                               ‖
    ‖ (o)                                                                 ‖
    ‖ 56 nodes | Guided: Pause Stop |  Speaking on, Listening off  --o--  Select  Open | Console ‖
    +=====================================================================+

The bottom bar gets full in a narrow window. The order in which things give way: the slider first, then words become icons.

## One rule behind it, proposed

**The core says what a control is; each place draws it.** A control that moves to the mod or the extension keeps a plain form in
the app for when neither is open, as the rating question does. FreeCAD and LinuxCNC have no Claude pane beside them.

## Do next (the owner marked these, to review together)

1. **The menus, in two buckets:** the work product, and the tools to build it. A first guess to correct:
   - *work product:* Source, Query, Perspective, and from View: Fit all, Layout, Expand, Hide, the text of a node
   - *development tools:* Journey, Chat, Work items, and from View: Console, Review, Preview, Backstage, Presenter, Lenses, talk
   - Chat and Work items have a counterpart in VS Code today, so they are the first that could leave.
2. **The row of buttons at the bottom** ("Overview", "Qt in its parts", "The render loop", ...). Some are vestigial, some are work to
   come. Go through them one by one: drop, move to the work queue, or keep and offer only where the focus makes it fit. This fits
   a walkthrough, with one question per button.

## Order

1. Bottom bar: nodes shown, talk status with slider, Select and Open; floating buttons to the bottom left.
2. Pause and Stop in the pane and the bottom bar; the bar at the top goes; the play-pen frame and label.
3. The two reviews above.
