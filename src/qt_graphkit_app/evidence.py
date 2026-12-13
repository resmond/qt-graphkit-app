"""The code window in this app (D41): what it opens, where its comments are kept, who is writing
(app glue). The exhibits, places, comments and the agent's tools are ``graphkit_core.exhibit``,
the window is qt-graphkit's ``EvidenceWindows``.

A member of the picked lens opens at the revision it was judged at, with its evidence lines
shaded; any other node of the view with source text, at the graph's revision. Comments are files
in the app's data folder (``state.data_dir``), never in a checkout.
"""

from __future__ import annotations

from graphkit_core.exhibit import (
    Author,
    Checkouts,
    CommentStore,
    Desk,
    Exhibit,
    ExhibitError,
    Lines,
    exhibit_tools,
)
from graphkit_core.exhibit.comments import AGENT, PERSON
from graphkit_core.exhibit.sources import node_named, node_origin
from graphkit_core.lens import Results, first_evidence, result_exhibit
from graphkit_core.node_text import SourceRange
from qt_graphkit._qt import QtCore, QtWidgets
from qt_graphkit.widgets import EvidenceWindows

from qt_graphkit_app import state as app_state


class CodeExhibits:
    """The main window's desk, its windows, and the ways in: the Lenses panel, a node's menu,
    and an agent's ``exhibit_show``."""

    def __init__(self, window) -> None:
        self.window = window
        self._checkouts: tuple[str | None, Checkouts] = (None, Checkouts({}))
        self._claims: set[int] = set()  # exhibits opened for a member of the picked lens
        self.desk = Desk(
            CommentStore(app_state.data_dir() / "comments"),
            self.open_node,
            lambda exhibit: self.checkouts().standing(exhibit),
        )
        self.windows = EvidenceWindows(window, self.desk, self.checkouts, self.person)
        self.windows.restore(**app_state.code_window())
        self.windows.beside = self._lenses_rect
        self.windows.remembered.connect(app_state.remember_code_window)
        window.guide_display.add_places(self.windows)
        self.windows.shown.connect(lambda ex: window.lenses.code_shown(ex.origin))
        window.lenses.member_changed.connect(self._member_changed)
        window.graph_widget.on_node_menu(self.fill_node_menu)

    def _lenses_rect(self) -> QtCore.QRect | None:
        """The Lenses panel, when it is in the main window: the code stands beside the claim."""
        pane = self.window.lenses
        if not pane.isVisible() or pane.window() is not self.window:
            return None
        return QtCore.QRect(pane.mapTo(self.window, QtCore.QPoint(0, 0)), pane.size())

    # ---- who -----------------------------------------------------------------------------------
    def person(self) -> Author:
        return Author(self.window.author(), PERSON)

    def caller(self) -> Author:
        """Who calls a tool now: an agent by its name, or the person acting in their editor."""
        name = self.window.made_with()
        return Author(name, AGENT) if name else self.person()

    def tools(self) -> list:
        return exhibit_tools(self.desk, self.caller)

    # ---- what ----------------------------------------------------------------------------------
    def checkouts(self) -> Checkouts:
        """The open source's checkouts (kept while it is open: files read are remembered)."""
        w = self.window
        if self._checkouts[0] != w.source_name:
            entry = w._source_entry()
            roots = entry.checkouts if entry else {}
            self._checkouts = (w.source_name, Checkouts(roots, w.graph_revision))
        return self._checkouts[1]

    def _member(self, node_id: str) -> tuple[Results, str] | None:
        """The picked lens's result for a node id or a bare uid."""
        w = self.window
        node = w.gk.graph.nodes.get(node_id)
        uid = w.lenses.member_for(node_id, node.type if node is not None else "")
        return (w.lenses.results, uid) if uid is not None else None

    def _source(self, node) -> SourceRange | None:
        find = getattr(self.window.graph_widget.text, "source", None)
        return find(node) if find is not None else None

    def open_node(self, name: str) -> Exhibit:
        """The code of a lens member or of a node in the view, by id, uid or name."""
        member = self._member(name)
        if member is None:
            node = node_named(self.window.gk.graph.nodes.values(), name)
            member = self._member(node.id)
            if member is None:
                where = self._source(node)
                if where is None:
                    raise ExhibitError(f"{node.label} has no source text")
                return self.checkouts().open(node_origin(node, where))
        return result_exhibit(*member, self.checkouts())

    def show(self, name: str, place: Lines | None = None) -> None:
        ex = self.open_node(name)
        ex = self.desk.show(
            ex, place or first_evidence(ex) or Lines(ex.origin.first, ex.origin.first)
        )
        self._claims.discard(ex.number)

    def show_member(self, uid: str, place: Lines | None = None) -> None:
        """The Lenses panel's Show code."""
        self.show(uid, place)
        self._claims.add(self.desk.current)

    def no_code(self, results: Results | None, uid: str) -> str:
        """Why a lens member's code cannot be shown ("": it can, or only trying will tell: a
        query's member comes into the view when it is picked)."""
        if results is None or uid not in results.records:
            return ""
        try:
            result_exhibit(results, uid, self.checkouts())
        except ExhibitError as exc:
            return str(exc)
        return ""

    def _member_changed(self, uid: str) -> None:
        """Another member's claim is read now: the last one's code goes, unless it is pinned or
        a comment is being written there."""
        for w in self.windows.windows:
            ex = self.desk.exhibits.get(w.number)
            if ex is None or w.number not in self._claims or ex.origin.uid == uid:
                continue
            if not w.pin.isChecked() and not w.has_draft:
                self._claims.discard(w.number)
                self.desk.close(w.number)

    def fill_node_menu(self, menu: QtWidgets.QMenu, node_id: str) -> None:
        node = self.window.gk.graph.nodes.get(node_id)
        if node is None or (self._member(node_id) is None and self._source(node) is None):
            return
        act = menu.addAction("Show code in a window")
        act.triggered.connect(lambda _=False: self._from_menu(node_id))

    def _from_menu(self, node_id: str) -> None:
        try:
            self.show(node_id)
        except ExhibitError as exc:
            self.window.graph_widget.status.setText(f"No code: {exc}")
