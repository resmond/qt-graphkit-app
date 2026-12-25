"""Journeys in the window (experimental; docs/journeys.md, qt-graphkit D29): a journey's guesses
in the Explorer's Journey section (the row of buttons along the bottom of the graph was dropped
on 2026-12-16; the bars become malleable). Choosing one shows its view (perspective, parameters,
selection,
panels) and a card that says what the guess is. The format and the text are
graphkit-core's (``graphkit_core.journey``); this is the glue.

While a journey is open, the buttons around a selected node offer its mutations (D30): the
examples' ``mutations.toml``. Choosing one shows the node's neighbourhood another way (a pose
or a nest) and keeps the node selected.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from graphkit_core.journey import (
    Journey,
    JourneyError,
    MutationError,
    Mutations,
    bind,
    guess_text,
    load_journey,
    load_mutations,
)
from graphkit_core.messages import PROBLEM, REPORT
from graphkit_core.perspective import PerspectiveError
from qt_graphkit._qt import QtWidgets

if TYPE_CHECKING:
    from qt_graphkit_app.main import MainWindow

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "journeys"
MUTATIONS = EXAMPLES / "mutations.toml"


def journey_files(folder: Path = EXAMPLES) -> list[Path]:
    """The journey files in ``folder`` (the app's examples), by name; not the mutations."""
    if not folder.is_dir():
        return []
    return sorted(f for f in folder.glob("*.toml") if f.name != MUTATIONS.name)


def own_copy(path: Path) -> Path:
    """This app's own file for one of its examples opened from another copy of the app, so that it
    is not listed twice; any other file as it is."""
    own = EXAMPLES / path.name
    try:
        same = own.is_file() and own.read_bytes() == path.read_bytes()
    except OSError:
        same = False
    return own if same else path


class JourneyHost:
    def __init__(self, window: MainWindow) -> None:
        self.window = window
        self.journey: Journey | None = None
        self.current: str | None = None
        graph = window.graph_widget
        self.card = graph.add_card("Guess", anchor="bottom-right", size=(0.24, 0.45), closable=True)
        self.card.dock_button.hide()  # nothing to dock it into
        graph.own.append(self.card)  # a guess is about the graph: it leaves with it (D47)
        self.text = QtWidgets.QTextBrowser()
        self.text.setOpenExternalLinks(False)
        self.text.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.card.set_content(self.text)
        self.card.closed.connect(self.card.hide)
        graph.choices.chosen.connect(self.show_guess)
        self.mutations: Mutations | None = None
        graph.action_chosen.connect(self.mutate)

    # ---- mutations (D30) ---------------------------------------------------------------
    def load_mutations(self, path: Path = MUTATIONS) -> None:
        """Offer ``path``'s mutations around selected nodes (none when it is missing)."""
        try:
            self.mutations = load_mutations(path) if path.is_file() else None
        except (MutationError, OSError) as exc:
            self.mutations = None
            self.window.say(PROBLEM, f"Mutations: {exc}", "mutations")
        self.window.graph_widget.set_action_provider(self.offers if self.mutations else None)

    def offers(self, node_id: str) -> list[tuple[str, str, str, bool]]:
        gk = self.window.gk
        if self.mutations is None or node_id not in gk.graph:
            return []
        return [
            (o.mutation.name, o.mutation.label, o.why or o.mutation.tip, o.available)
            for o in self.mutations.offered(gk.node(node_id))
        ]

    def mutate(self, node_id: str, name: str) -> None:
        """Show the node another way: the mutation's perspective, bound to the node."""
        window, gk = self.window, self.window.gk
        if self.mutations is None or node_id not in gk.graph:
            return
        mutation = self.mutations.get(name)
        node = gk.node(node_id)
        try:
            gk.use(mutation.perspective, **bind(mutation, node))
        except (PerspectiveError, OSError, RuntimeError, ValueError, KeyError) as exc:
            window.say(PROBLEM, f"{mutation.label}: {exc}", "mutation")
            return
        window.graph_widget.choices.check(None)  # the view is no longer the guess's
        self.card.hide()
        if node_id in gk.graph:
            gk.select(node_id)
        window.say(REPORT, f"{node.label}: {mutation.label}", "mutation")

    def open(self, path: str | Path) -> Journey:
        """Open ``path``; its guesses are offered in the Explorer. Raises JourneyError for a
        bad file."""
        journey = load_journey(path)
        self.journey, self.current = journey, None
        self.card.hide()
        self.load_mutations()
        return journey

    def close(self) -> None:
        self.journey, self.current = None, None
        self.card.hide()
        self.mutations = None
        self.window.graph_widget.set_action_provider(None)

    def show_guess(self, name: str) -> None:
        """Show a guess: its perspective with its parameters, then its selection and panels,
        and the card with what it is."""
        if self.journey is None:
            return
        guess = self.journey.guess(name)
        window, gk = self.window, self.window.gk
        self.current = name
        try:
            if guess.perspective is not None:
                gk.use(guess.perspective, **dict(guess.params))
        except (PerspectiveError, OSError, RuntimeError, ValueError, KeyError) as exc:
            window.say(PROBLEM, f"Guess {guess.label}: {exc}", "guess")
            return
        for panel in guess.hide_panels:
            switch = window.panel_switches.get(panel)
            if switch is not None:
                switch.set_shown(False)
        for panel in guess.show_panels:
            switch = window.panel_switches.get(panel)
            if switch is not None:
                switch.set_shown(True)
        gk.select(*guess.select)
        window.explorer_foot.draw()
        self.card.title.setText(f"Guess: {guess.label}")
        self.text.setMarkdown(guess_text(guess))
        self.card.show()
        self.card.place()
        doc = self.text.document()
        doc.setTextWidth(self.text.viewport().width())
        chrome = self.card.title_bar.sizeHint().height() + 2 * self.text.frameWidth() + 28
        self.card.place(int(doc.size().height()) + chrome)  # as tall as the text needs
        self.card.raise_()


__all__ = ["EXAMPLES", "MUTATIONS", "JourneyError", "JourneyHost", "journey_files", "own_copy"]
