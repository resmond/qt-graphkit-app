# The app's panels, described

One spec file per panel of the window, with its `describes` block (qt-graphkit D88:
`graphkit_core.components.describe`), beside the cards' and bars' specs one folder up. Each is the
kind `panel` (`graphkit_core.mwidget.kinds`), and says where it differs.

**The window registers its panels from these files** (`bars.panel_specs`, `MainWindow.add_panel`):
where a panel stands, how (the first way named is how it starts), whether it shows at the start,
its family and where it floats come from here, not from the code. `code.yaml` and
`properties.yaml` are not panels of the desk: they hold the sizes the room maker and the graph's
splitter go by.

- **The words are D88's,** and say what each panel does today: where a line is a first reading
  and not a fact of today's code, a comment says so.
- **`tells` lists only what the panel already says by a signal** the window listens to.
- **`register:`** holds what a description has no word for: `Desk.register`'s options (its
  `family`, and `float_at`: the corner and shares it floats at), `plain` and `fixed` for the
  desk's view, and the window's own (`most_share`, `middle`, `controls_in_title`).
- **What these files cannot say yet** is listed in
  `docs/briefs/2026-12-27-the-windows-rules-become-operations/rules.md`.
