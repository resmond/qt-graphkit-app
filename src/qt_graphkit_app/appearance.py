"""Light or dark: the one appearance choice in Settings (app glue).

Light leaves the app as Qt starts it (the platform's style and palette). Dark switches to Qt's
Fusion style with a fixed dark palette, which looks the same on every platform. Going back to
light restores what the app started with. Not a theme system: following the desktop's own
scheme can come later.
"""

from __future__ import annotations

from qt_graphkit._qt import QtGui, QtWidgets

THEMES = ("light", "dark")

_original: tuple[str, QtGui.QPalette] | None = None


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
    if _original is None:
        _original = (app.style().name(), QtGui.QPalette(app.palette()))
    if theme == "dark":
        app.setStyle("Fusion")
        app.setPalette(dark_palette())
    else:
        style, palette = _original
        app.setStyle(style)
        app.setPalette(palette)
