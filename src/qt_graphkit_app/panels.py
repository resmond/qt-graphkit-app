"""Panel chrome (app glue): title bar buttons you can hit, and a console that takes typing.

Qt draws the boundaries between docked panels (and splitter handles inside them) in the window's
own colour, so they are found only by hovering; ``appearance.PANEL_STYLE`` gives them a visible
band that lights up under the mouse. The platform's dock title buttons are tiny; each dock gets
a title bar of its own with detach and close buttons about three times their size. The bar
ignores clicks on its empty part, so dragging it moves the panel and double-clicking detaches
or re-attaches it, as before.
"""

from __future__ import annotations

from qt_graphkit._qt import QtCore, QtGui, QtWidgets

MARGIN = 2  # px above and below the title row's controls


def control_height() -> int:
    """The height of the title rows' controls (a push button's, in the current style): the
    detach and close buttons match it, and every title row is as tall."""
    return max(QtWidgets.QPushButton("Xg").sizeHint().height(), 24)


class DockTitleBar(QtWidgets.QWidget):
    """A dock's title, with large detach (float) and close buttons, shown as its features
    allow."""

    def __init__(self, dock: QtWidgets.QDockWidget) -> None:
        super().__init__(dock)
        self.dock = dock
        self.setObjectName("dock-title")
        self.label = QtWidgets.QLabel(dock.windowTitle())
        font = self.label.font()
        font.setBold(True)
        self.label.setFont(font)
        style = self.style()
        sp = QtWidgets.QStyle.StandardPixmap
        self.float_button = self._button(
            style.standardIcon(sp.SP_TitleBarNormalButton),
            "Detach the panel (again: put it back)",
        )
        self.close_button = self._button(
            style.standardIcon(sp.SP_TitleBarCloseButton),
            "Close the panel (the View menu brings it back)",
        )
        self.float_button.setObjectName("dock-float")
        self.close_button.setObjectName("dock-close")
        self.row = QtWidgets.QHBoxLayout(self)
        self.row.setContentsMargins(6, MARGIN, 2, MARGIN)
        self.row.setSpacing(4)
        self.row.setAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.setFixedHeight(control_height() + 2 * MARGIN)  # every title row the same height
        self.row.addWidget(self.label)
        self.row.addStretch(1)
        self.row.addWidget(self.float_button)
        self.row.addWidget(self.close_button)
        self.float_button.clicked.connect(lambda: dock.setFloating(not dock.isFloating()))
        self.close_button.clicked.connect(dock.close)
        dock.windowTitleChanged.connect(self.label.setText)
        dock.featuresChanged.connect(lambda _: self._features())
        dock.topLevelChanged.connect(self._floating)
        self._features()
        self._floating(dock.isFloating())

    def add_controls(self, controls: QtWidgets.QWidget, show_title: bool = True) -> None:
        """Put a panel's own controls in its title row (one row instead of two); without
        ``show_title`` the controls name the panel (the title stays the window's)."""
        self.row.insertWidget(1, controls, 1)
        self.label.setVisible(show_title)

    def _button(self, icon, tip: str) -> QtWidgets.QToolButton:
        b = QtWidgets.QToolButton(self)
        b.setIcon(icon)
        h = control_height()
        icon = h * 2 // 3
        b.setIconSize(QtCore.QSize(icon, icon))
        b.setFixedSize(h, h)
        b.setAutoRaise(True)
        b.setToolTip(tip)
        b.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        return b

    def _features(self) -> None:
        f = self.dock.features()
        feature = QtWidgets.QDockWidget.DockWidgetFeature
        self.float_button.setVisible(bool(f & feature.DockWidgetFloatable))
        self.close_button.setVisible(bool(f & feature.DockWidgetClosable))

    def _floating(self, floating: bool) -> None:
        self.float_button.setToolTip(
            "Put the panel back in the window" if floating else "Detach the panel"
        )


def title_controls(
    dock: QtWidgets.QDockWidget, controls: QtWidgets.QWidget, show_title: bool = True
) -> None:
    """``controls`` in ``dock``'s title row (its title bar made first if need be)."""
    bar = dock.titleBarWidget()
    if not isinstance(bar, DockTitleBar):
        bar = DockTitleBar(dock)
        dock.setTitleBarWidget(bar)
    bar.add_controls(controls, show_title)


def dress(window: QtWidgets.QMainWindow) -> None:
    """Big title buttons for every dock of ``window`` (the separators: ``appearance``)."""
    for dock in window.findChildren(QtWidgets.QDockWidget):
        if not isinstance(dock.titleBarWidget(), DockTitleBar):
            dock.setTitleBarWidget(DockTitleBar(dock))


class TypeIntoInput(QtCore.QObject):
    """A console's output is read-only; what is typed or pasted there goes to its input line,
    and a click that selects nothing puts the cursor in the input. Copying a selection from
    the output still works."""

    def __init__(self, output: QtWidgets.QWidget, line: QtWidgets.QLineEdit) -> None:
        super().__init__(output)
        self.output = output
        self.line = line
        output.installEventFilter(self)
        output.viewport().installEventFilter(self)

    def _selected(self) -> bool:
        return self.output.textCursor().hasSelection()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        t = event.type()
        if t == QtCore.QEvent.Type.KeyPress:
            seq = QtGui.QKeySequence.StandardKey
            if event.matches(seq.Copy) or event.matches(seq.SelectAll):
                return False
            if (
                event.matches(seq.Paste)
                or event.text().strip()
                or event.key()
                in (
                    QtCore.Qt.Key.Key_Return,
                    QtCore.Qt.Key.Key_Enter,
                    QtCore.Qt.Key.Key_Backspace,
                    QtCore.Qt.Key.Key_Space,
                )
            ):
                self.line.setFocus()
                if event.matches(seq.Paste):
                    self.line.paste()
                else:
                    QtWidgets.QApplication.sendEvent(self.line, event)
                return True
        elif (
            t == QtCore.QEvent.Type.MouseButtonRelease
            and obj is self.output.viewport()
            and event.button() == QtCore.Qt.MouseButton.LeftButton
            and not self._selected()
        ):
            self.line.setFocus()
        return False
