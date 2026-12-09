"""Journeys in the window (experimental; docs/journeys.md, qt-graphkit D29): a journey's guesses
as buttons along the bottom of the graph. Pressing one shows its view (perspective, parameters,
selection, panels) and a card that says what the guess is. The format and the text are
graphkit-core's (``graphkit_core.journey``); this is the glue.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from graphkit_core.journey import Journey, JourneyError, guess_text, load_journey
from graphkit_core.perspective import PerspectiveError
from qt_graphkit._qt import QtCore, QtWidgets

if TYPE_CHECKING:
    from qt_graphkit_app.main import MainWindow

FRAME_AFTER_MS = 450  # the glide to new places takes a little less (qt-graphkit GLIDE_MS)
EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "journeys"


def journey_files(folder: Path = EXAMPLES) -> list[Path]:
    """The journey files in ``folder`` (the app's examples), by name."""
    return sorted(folder.glob("*.toml")) if folder.is_dir() else []


class JourneyHost:
    def __init__(self, window: MainWindow) -> None:
        self.window = window
        self.journey: Journey | None = None
        self.current: str | None = None
        graph = window.graph_widget
        self.card = graph.add_card("Guess", anchor="bottom-right", size=(0.24, 0.45), closable=True)
        self.card.dock_button.hide()  # nothing to dock it into
        self.text = QtWidgets.QTextBrowser()
        self.text.setOpenExternalLinks(False)
        self.text.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.card.set_content(self.text)
        self.card.closed.connect(self.card.hide)
        graph.choices.chosen.connect(self.show_guess)

    def open(self, path: str | Path) -> Journey:
        """Show ``path``'s guesses as buttons; raises JourneyError for a bad file."""
        journey = load_journey(path)
        self.journey, self.current = journey, None
        self.window.graph_widget.set_choices(
            (g.name, g.label, g.question or g.answer) for g in journey.guesses
        )
        self.card.hide()
        return journey

    def close(self) -> None:
        self.journey, self.current = None, None
        self.window.graph_widget.set_choices(())
        self.card.hide()

    def show_guess(self, name: str) -> None:
        """Show a guess: its perspective with its parameters, then its selection and panels,
        and the card with what it is."""
        if self.journey is None:
            return
        guess = self.journey.guess(name)
        window, gk = self.window, self.window.gk
        self.current = name
        window.graph_widget.choices.check(name)
        try:
            if guess.perspective is not None:
                gk.use(guess.perspective, **dict(guess.params))
        except (PerspectiveError, OSError, RuntimeError, ValueError, KeyError) as exc:
            window.statusBar().showMessage(f"Guess {guess.label}: {exc}", 10000)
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
        # the whole view, once the nodes have glided to their places
        QtCore.QTimer.singleShot(FRAME_AFTER_MS, window, lambda: gk.frame())
        self.card.title.setText(f"Guess: {guess.label}")
        self.text.setMarkdown(guess_text(guess))
        self.card.show()
        self.card.place()
        doc = self.text.document()
        doc.setTextWidth(self.text.viewport().width())
        chrome = self.card.title_bar.sizeHint().height() + 2 * self.text.frameWidth() + 28
        self.card.place(int(doc.size().height()) + chrome)  # as tall as the text needs
        self.card.raise_()


__all__ = ["EXAMPLES", "JourneyError", "JourneyHost", "journey_files"]
