"""Light or dark: the one appearance choice in Settings (app glue).

Light leaves the app as Qt starts it (the platform's style and palette). Dark switches to Qt's
Fusion style with a fixed dark palette, which looks the same on every platform. Going back to
light restores what the app started with. Not a theme system: following the desktop's own
scheme can come later.

Either way the boundaries between panels are drawn as a visible band (``PANEL_STYLE``, set on
the application once, and again when the palette changes so its colours follow).
"""

from __future__ import annotations

from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets

THEMES = ("light", "dark")
# the desk's scheme for each theme (qt-graphkit D69: the panels draw in dark, medium or light;
# their tones follow attention from there)
SCHEMES = {"light": "light", "dark": "dark"}
SEPARATOR = 6  # px: the band between docked panels
HANDLE = 5  # px: a splitter handle inside a panel
PANEL_STYLE = f"""
QMainWindow::separator {{ background: palette(mid); width: {SEPARATOR}px; height: {SEPARATOR}px; }}
QMainWindow::separator:hover {{ background: palette(highlight); }}
QSplitter::handle {{ background: palette(mid); }}
QSplitter::handle:horizontal {{ width: {HANDLE}px; }}
QSplitter::handle:vertical {{ height: {HANDLE}px; }}
QSplitter::handle:hover {{ background: palette(highlight); }}
"""

_original: tuple[str, QtGui.QPalette] | None = None
_styled: str | None = None  # the theme the panel style's colours were taken from
_style_name = ""  # the style set (under the panel style, app.style().name() is empty)


def scheme_of_theme(theme: str) -> str:
    """The desk's scheme for a theme (light or dark)."""
    return SCHEMES.get(theme, "dark")


def style_name() -> str:
    """The Qt style the theme set ("fusion" in dark, else the platform's)."""
    return _style_name


def dark_palette() -> QtGui.QPalette:
    c = QtGui.QColor
    role = QtGui.QPalette.ColorRole
    p = QtGui.QPalette()
    for r, colour in [
        (role.Window, c(53, 53, 53)),
        (role.WindowText, c(230, 230, 230)),
        (role.Base, c(36, 36, 36)),
        (role.AlternateBase, c(48, 48, 48)),
        (role.ToolTipBase, c(53, 53, 53)),
        (role.ToolTipText, c(230, 230, 230)),
        (role.Text, c(230, 230, 230)),
        (role.Button, c(58, 58, 58)),
        (role.ButtonText, c(230, 230, 230)),
        (role.BrightText, c(255, 90, 90)),
        (role.Link, c(90, 160, 230)),
        (role.Highlight, c(42, 110, 180)),
        (role.HighlightedText, c(255, 255, 255)),
        (role.PlaceholderText, c(140, 140, 140)),
    ]:
        p.setColor(r, colour)
    disabled = QtGui.QPalette.ColorGroup.Disabled
    for r in (role.WindowText, role.Text, role.ButtonText):
        p.setColor(disabled, r, c(120, 120, 120))
    return p


def apply_theme(theme: str, app: QtWidgets.QApplication | None = None) -> None:
    global _original
    app = app or QtWidgets.QApplication.instance()
    if app is None:
        return
    # with a style sheet in use, a panel's font reaches what is in it only if Qt is told so
    app.setAttribute(Qt.ApplicationAttribute.AA_UseStyleSheetPropagationInWidgetStyles)
    if _original is None:
        _original = (app.style().name(), QtGui.QPalette(app.palette()))
    global _style_name
    if theme == "dark":
        _style_name = "fusion"
        app.setStyle("Fusion")
        app.setPalette(dark_palette())
    else:
        style, palette = _original
        _style_name = style
        app.setStyle(style)
        app.setPalette(palette)
    global _styled
    if _styled != theme or app.styleSheet() != PANEL_STYLE:  # set once: it costs every widget
        app.setStyleSheet("")
        app.setStyleSheet(PANEL_STYLE)
        _styled = theme


# The status bar along the window's bottom (the owner, 2026-12-22): larger, higher contrast, and
# clear of the screen's edge so reaching for it does not bring up the taskbar. Its passing
# messages (bottom left) at twice the text size, until they move into message bubbles.
STATUS_SCALE = 1.3  # the bar's own controls, against the panels' text size
MESSAGE_SCALE = 2.0  # its messages, likewise
MESSAGE_LEAST = 14  # letters of a message that have room before the talk panel's words shorten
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


def bar_palette(colours: dict[str, str]) -> QtGui.QPalette:
    """What sits in the status bar, in the bar's own colours (``design.COLOURS[scheme]``). The
    desktop's palette may be dark while the bar is light: its text would be white on white."""
    c, role = {k: QtGui.QColor(v) for k, v in colours.items()}, QtGui.QPalette.ColorRole
    p = QtGui.QPalette(c["surface-raised"], c["window"])  # the shades of the edges from these
    for r in (role.WindowText, role.ButtonText, role.Text):
        p.setColor(r, c["title"])
        p.setColor(QtGui.QPalette.ColorGroup.Disabled, r, c["text-dim"])
    p.setColor(role.Base, c["surface"])
    return p


def status_bar_qss(colours: dict[str, str], base_px: int) -> str:
    """The status bar's sheet, in the desk's colours (``design.COLOURS[scheme]``): the brightest
    text on the window colour, a strong line above. Its messages are drawn in its own font;
    what sits in it (``QStatusBar > QWidget``) gets the bar's size, which reaches inside them."""
    c = colours
    bar, message = round(base_px * STATUS_SCALE), round(base_px * MESSAGE_SCALE)
    return f"""
QStatusBar {{ background: {c["window"]}; color: {c["title"]}; border-top: 2px solid
  {c["border-strong"]}; font-size: {message}px; font-weight: 600; }}
QStatusBar::item {{ border: none; }}
QStatusBar > QWidget {{ font-size: {bar}px; font-weight: normal; color: {c["title"]}; }}
"""
