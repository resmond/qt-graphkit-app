"""The authoring window (qt-graphkit D67, D68): glue only. A query authored on the open source's
probed schema in qt-graphkit's ``AuthoringView``, with three MWidget cards (D63) over it, drawn the
unfolding way (D68): Options (bottom right), Tuning (bottom left, with a row cursor; its next
level holds the focus change's steps and fine tuning, and Back / Try a move) and the Overview
(top left).

The rules, the cards' specs and the owner's defaults (a-d) are graphkit-core's
(``graphkit_core.authoring``). Each person's values and card states are kept in their MWidget
store (the same one as the main window's bars), so a card left shrunk stays shrunk, and a card
turned off in Options stays off.
"""

from __future__ import annotations

from collections.abc import Sequence

from graphkit_core.authoring import Preferences, Query, Terrain, build
from graphkit_core.authoring.preferences import OPTIONS, OVERVIEW, TUNING, specs
from graphkit_core.mwidget import Defaults, Store
from graphkit_core.schema import Schema
from qt_graphkit._qt import QtGui, QtWidgets
from qt_graphkit.widgets import AuthoringView, CursorBody, FocusSteps, MWidgets, UnfoldingBody

from qt_graphkit_app.bars import allowed, rules_path, store_path

CARDS = {"overview": OVERVIEW, "tuning": TUNING}
START = ("Class", "Function", "File")  # the first label offered as the start, in order


def start_label(terrain: Terrain) -> str:
    """Where a query starts: a Class if the schema has one, else the label with most steps."""
    for label in START:
        if label in terrain.counts:
            return label
    labels = terrain.labels()
    if not labels:
        raise ValueError("the schema has no labels to start from")
    return max(labels, key=lambda x: (len(terrain.steps_from(x)), x))


class AuthoringWindow(QtWidgets.QMainWindow):
    """A query on ``schema``, from ``label`` (default: ``start_label``), with ``moves`` made
    first (a recipe: ``graphkit_core.authoring.build``)."""

    def __init__(
        self,
        schema: Schema,
        label: str | None = None,
        moves: Sequence[tuple] = (),
        store: Store | None = None,
        rules: Defaults | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Author a query: {schema.source} / {schema.project}".rstrip(" /"))
        self.terrain = Terrain(schema)
        query = build(Query.start(self.terrain, label or start_label(self.terrain)), moves)
        query.history.clear()  # the recipe is where the person starts, not something to undo
        self.mwidgets = MWidgets(
            specs(), store or Store(store_path()), rules or Defaults(rules_path()), allowed, self
        )
        self.view = AuthoringView(query, self.preferences(), self)
        self.setCentralWidget(self.view)
        self.status = self.statusBar()
        self.view.said.connect(lambda text: self.status.showMessage(text, 8000))
        self.view.changed.connect(self._say_query)
        for mw, key, text, keys, do in (
            (OPTIONS, "undo", "Undo", "Ctrl+Z", self.view.undo),
            (OPTIONS, "again", "Start again", "Ctrl+R", self.view.start_again),
            (TUNING, "back", "◀ Back", "Alt+Left", self.view.back),
            (TUNING, "try", "Try a move ▶", "Alt+Right", self.view.try_move),
        ):
            act = QtGui.QAction(text, self)
            act.setShortcut(QtGui.QKeySequence(keys))
            act.triggered.connect(lambda _=False, do=do: do())
            self.addAction(act)
            self.mwidgets.offer(f"{mw}/{key}", act)
        self.overview = self.view.overview()
        self.steps = FocusSteps(self.view)
        self.here = QtWidgets.QLabel()
        self.mwidgets.offer(f"{OVERVIEW}/map", self.overview)
        self.mwidgets.offer(f"{TUNING}/steps", self.steps)
        self.mwidgets.offer(f"{TUNING}/here", self.here)
        self.cards = {
            mw: self.mwidgets.make_card(mw, self, CursorBody if mw == TUNING else UnfoldingBody)
            for mw in self.mwidgets.specs
        }
        self.mwidgets.value_changed.connect(self._changed)
        self.view.changed.connect(self._say_here)
        self._apply()
        self._say_query()
        self._say_here()

    def preferences(self) -> Preferences:
        return Preferences.read(self.mwidgets.value)

    def _changed(self, mwidget: str, _key: str, _value) -> None:
        if mwidget in (OPTIONS, TUNING):
            self._apply()

    def _apply(self) -> None:
        """The person's preferences into the view and the cards (point d: a card turned off is
        not shown at all; on, it is as the person last left it)."""
        prefs = self.preferences()
        self.view.set_preferences(prefs)
        self.overview.set_size(prefs.overview_size)
        self.steps.refresh()
        for key, mw in CARDS.items():
            self.cards[mw].show(bool(getattr(prefs, key)))

    def _say_here(self) -> None:
        q = self.view.query
        self.here.setText(f"{q.cursor} ({q.label_of(q.cursor)})")

    def _say_query(self) -> None:
        q = self.view.query
        self.status.showMessage(
            f"cursor {q.cursor} ({q.label_of(q.cursor)}): {len(q.vars)} variables, "
            f"{len(q.clauses)} clauses, {len(q.filters)} filters"
        )

    def cypher(self) -> str:
        """The query's Cypher as it stands (written by the core; not shown in the window)."""
        return self.view.query.cypher()
