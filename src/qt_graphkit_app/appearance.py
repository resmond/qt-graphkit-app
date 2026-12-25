"""Light or dark: the one appearance choice in Settings (app glue).

Either way the whole app takes its colours from the design table (qt-graphkit D79 and its
``docs/style-guide.md``): one palette and one sheet, the same on a light and on a dark desktop. The
Layout card may change the scheme for the window as it is; the app wears what the desk says.

Either way the boundaries between panels are drawn as a visible band (``PANEL_STYLE``, set on
the application once, and again when the palette changes so its colours follow).
"""

from __future__ import annotations

from qt_graphkit._qt import Qt, QtCore, QtWidgets
from qt_graphkit.widgets.look import wear

THEMES = ("dark", "light")
# the desk's scheme for each theme (qt-graphkit D69: the panels draw in dark, medium or light;
# their tones follow attention from there)
SCHEMES = {"light": "light", "dark": "dark"}
SEPARATOR = 6  # px: the band between docked panels
HANDLE = 5  # px: a splitter handle inside a panel
PANEL_STYLE = f"""
QMainWindow::separator {{ background: palette(dark); width: {SEPARATOR}px; height: {SEPARATOR}px; }}
QMainWindow::separator:hover {{ background: palette(link); }}
QSplitter::handle {{ background: palette(dark); }}
QSplitter::handle:horizontal {{ width: {HANDLE}px; }}
QSplitter::handle:vertical {{ height: {HANDLE}px; }}
QSplitter::handle:hover {{ background: palette(link); }}
"""


def scheme_of_theme(theme: str) -> str:
    """The desk's scheme for a theme (light or dark)."""
    return SCHEMES.get(theme, "dark")


def wear_scheme(scheme: str, app: QtWidgets.QApplication | None = None) -> None:
    """The application in a scheme of the table; nothing happens when it wears it already."""
    app = app or QtWidgets.QApplication.instance()
    if app is None:
        return
    # with a style sheet in use, a panel's font reaches what is in it only if Qt is told so
    app.setAttribute(Qt.ApplicationAttribute.AA_UseStyleSheetPropagationInWidgetStyles)
    wear(app, scheme, PANEL_STYLE)


def apply_theme(theme: str, app: QtWidgets.QApplication | None = None) -> None:
    wear_scheme(scheme_of_theme(theme), app)


# The status bar along the window's bottom (the owner, 2026-12-22): larger, higher contrast, and
# clear of the screen's edge so reaching for it does not bring up the taskbar. Its passing
# messages (bottom left) at twice the text size, until they move into message bubbles.
STATUS_SCALE = 1.3  # the bar's own controls, against the panels' text size
MESSAGE_SCALE = 2.0  # its messages, likewise
MESSAGE_LEAST = 14  # letters of a message that have room before the talk panel's words shorten
CORNER_MARGINS = (8, 2, 8, 2)  # px: around what stands at the right end of the menu bar
STATUS_MARGINS = (8, 4, 8, 14)  # px: left, top, right, bottom (the bottom kept off the edge)


def status_line_height(base_px: int) -> int:
    """The height of a message line at its size: Qt sizes the bar by what sits in it, not by
    its message font, so a strut of this height holds it open."""
    return round(base_px * MESSAGE_SCALE * 1.5)


class StatusStrut(QtWidgets.QWidget):
    """An empty item that holds the status bar open: the bar takes its height from its items'
    size hints (``QStatusBar.reformat``), and a fixed size alone gives none."""

    def __init__(self) -> None:
        super().__init__()
        self._height = 0

    def set_height(self, height: int) -> None:
        self._height = height
        self.setFixedSize(0, height)
        self.updateGeometry()

    def sizeHint(self):  # noqa: N802 - Qt override
        return QtCore.QSize(0, self._height)

    def minimumSizeHint(self):  # noqa: N802 - Qt override
        return self.sizeHint()


class BarFit(QtCore.QObject):
    """Shortens the talk panel's words in the status bar while the window is too narrow for them
    in full and ``MESSAGE_LEAST`` letters of a message; no button is dropped. ``items`` are what
    stands in the bar; ``talk`` is its card (``chip.short``, ``chip.saved()``, ``shorten``)."""

    def __init__(self, bar: QtWidgets.QStatusBar, items: list, talk) -> None:
        super().__init__(bar)
        self.bar, self.items, self.talk = bar, items, talk
        self._soon = QtCore.QTimer(self)
        self._soon.setSingleShot(True)
        self._soon.setInterval(0)
        self._soon.timeout.connect(self.fit)
        bar.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        kinds = QtCore.QEvent.Type
        if event.type() in (kinds.Resize, kinds.LayoutRequest, kinds.Show):
            self._soon.start()
        return False

    def fit(self) -> None:
        chip = self.talk.chip
        if not chip.isVisible():
            return
        need = sum(w.minimumSizeHint().width() for w in self.items)
        need += chip.saved() if chip.short else 0
        least = MESSAGE_LEAST * self.items[0].fontMetrics().averageCharWidth()
        self.talk.shorten(need + least > self.bar.contentsRect().width())


def status_bar_qss(colours: dict[str, str], base_px: int) -> str:
    """The status bar's sheet, in the desk's colours (``design.COLOURS[scheme]``): the brightest
    text on the window colour, a faint line above. Its messages are drawn in its own font;
    what sits in it (``QStatusBar > QWidget``) gets the bar's size, which reaches inside them."""
    c = colours
    bar, message = round(base_px * STATUS_SCALE), round(base_px * MESSAGE_SCALE)
    return f"""
QStatusBar {{ background: {c["window"]}; color: {c["title"]}; border-top: 1px solid
  {c["border"]}; font-size: {message}px; font-weight: 600; }}
QStatusBar::item {{ border: none; }}
QStatusBar > QWidget {{ font-size: {bar}px; font-weight: normal; color: {c["title"]}; }}
"""
