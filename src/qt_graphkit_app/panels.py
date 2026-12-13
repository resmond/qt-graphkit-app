"""Panel chrome (app glue): title bar buttons you can hit, and a console that takes typing.

Qt draws the boundaries between docked panels (and splitter handles inside them) in the window's
own colour, so they are found only by hovering; ``appearance.PANEL_STYLE`` gives them a visible
band that lights up under the mouse. The platform's dock title buttons are tiny; each dock gets
a title bar of its own with detach and close buttons about three times their size. The bar
ignores clicks on its empty part, so dragging it moves the panel and double-clicking detaches
or re-attaches it, as before.
"""

from __future__ import annotations

from qt_graphkit._qt import QtCore, QtGui, QtWidgets, Signal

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

    def add_button(self, icon, tip: str) -> QtWidgets.QToolButton:
        """Another title button, before the detach and close buttons."""
        b = self._button(icon, tip)
        self.row.insertWidget(self.row.indexOf(self.float_button), b)
        return b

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


def theme_icon(names: tuple[str, ...], fallback: QtWidgets.QStyle.StandardPixmap) -> QtGui.QIcon:
    """The first of ``names`` the desktop's icon theme has, else a Qt standard icon."""
    for name in names:
        if QtGui.QIcon.hasThemeIcon(name):
            return QtGui.QIcon.fromTheme(name)
    return QtWidgets.QApplication.style().standardIcon(fallback)


class PanelSwitch(QtCore.QObject):
    """A panel shown and hidden by its button over the graph (D28): floating, as a card over the
    graph (the default), or docked, in its dock. The card's arrow docks it and the dock's arrow
    floats it again; either place has the panel's own controls in its title row."""

    shown_changed = Signal(bool)
    placement_changed = Signal(str)  # "floating" or "docked"

    def __init__(
        self,
        name: str,
        dock: QtWidgets.QDockWidget,
        card,
        button: QtWidgets.QToolButton,
        controls: QtWidgets.QWidget | None = None,
        show_title: bool = True,
        placement: str = "floating",
    ) -> None:
        super().__init__(dock)
        self.name, self.dock, self.card, self.button = name, dock, card, button
        self.content = dock.widget()
        self.controls, self.show_title = controls, show_title
        self.folded = False  # open, but a strip now (qt_graphkit_app.room)
        self.placement = "docked"  # where the content is now (made in its dock)
        bar = dock.titleBarWidget()
        if not isinstance(bar, DockTitleBar):
            bar = DockTitleBar(dock)
            dock.setTitleBarWidget(bar)
        if controls is not None and not bar.isAncestorOf(controls):
            bar.add_controls(controls, show_title)
        self.float_here = bar.add_button(
            QtWidgets.QApplication.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_ArrowUp),
            "Float it over the graph",
        )
        self.float_here.setObjectName("dock-over-graph")
        self.float_here.clicked.connect(lambda: self.set_placement("floating"))
        card.title.setText(dock.windowTitle())
        dock.windowTitleChanged.connect(card.title.setText)
        card.dock_requested.connect(lambda: self.set_placement("docked"))
        card.closed.connect(lambda: self.set_shown(False))
        button.clicked.connect(self.set_shown)
        dock.visibilityChanged.connect(lambda _: self._sync())
        dock.hide()
        if placement == "floating":
            self._move("floating")
        self._sync()

    def shown(self) -> bool:
        if self.placement == "floating":
            return self.folded or not self.card.isHidden()
        return not self.dock.isHidden()

    def toggle(self) -> None:
        self.set_shown(not self.shown())

    def set_folded(self, folded: bool) -> None:
        self.folded = folded

    def set_shown(self, shown: bool) -> None:
        self.folded = False
        if self.placement == "floating":
            self.card.setVisible(shown)
            if shown:
                self.card.place()
                self.card.raise_()
        else:
            self.dock.setVisible(shown)
            if shown:
                self.dock.raise_()
        self._sync()

    def set_placement(self, placement: str) -> None:
        """Move the panel to ``placement`` and show it there."""
        if placement not in ("floating", "docked"):
            raise ValueError(f"placement: floating or docked, not {placement!r}")
        if placement != self.placement:
            self._move(placement)
            self.placement_changed.emit(placement)
        self.set_shown(True)

    def _move(self, placement: str) -> None:
        self.folded = False
        if placement == "floating":
            self.dock.hide()
            self.card.set_content(self.content)
            if self.controls is not None:
                self.card.add_controls(self.controls, self.show_title)
        else:
            self.card.hide()
            self.dock.setWidget(self.content)
            self.content.show()
            if self.controls is not None:
                self.dock.titleBarWidget().add_controls(self.controls, self.show_title)
                self.controls.show()
        self.placement = placement

    def _sync(self) -> None:
        shown = self.shown()
        if self.button.isChecked() != shown:
            self.button.setChecked(shown)
        self.shown_changed.emit(shown)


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
