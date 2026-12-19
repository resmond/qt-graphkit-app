"""Light or dark: the one appearance choice in Settings (app glue).

Light leaves the app as Qt starts it (the platform's style and palette). Dark switches to Qt's
Fusion style with a fixed dark palette, which looks the same on every platform. Going back to
light restores what the app started with. Not a theme system: following the desktop's own
scheme can come later.

Either way the boundaries between panels are drawn as a visible band (``PANEL_STYLE``, set on
the application once, and again when the palette changes so its colours follow).
"""

from __future__ import annotations

from qt_graphkit._qt import Qt, QtGui, QtWidgets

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
