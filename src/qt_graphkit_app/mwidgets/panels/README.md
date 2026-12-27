# The app's panels, described

One spec file per panel of the window, with its `describes` block (qt-graphkit D88:
`graphkit_core.components.describe`), beside the cards' and bars' specs one folder up. Written for
`docs/briefs/2026-12-27-the-windows-rules-become-operations.md`, task 1.

**Not wired in yet.** `bars.make_mwidgets` reads `mwidgets/*.yaml` only, so nothing reads this
folder; the panels are still registered in Python (`main.py`, `explorer_host.py`,
`presentation.py`). Wiring waits for qt-graphkit's `brief-2026-12-27-panels-and-cards-follow-the-patterns`.

- **The words are D88's,** and say what each panel does today: where a line is a first reading
  and not a fact of today's code, a comment says so.
- **`tells` lists only what the panel already says by a signal** the window listens to.
- **`register:`** holds the options `Desk.register` takes that the description has no word for
  (its family, and the corner and shares it floats at). `load_spec` does not read it; they are
  here so that the constants have one place to go when the panels are wired.
- **What these files cannot say yet** is listed in
  `docs/briefs/2026-12-27-the-windows-rules-become-operations/rules.md`.
