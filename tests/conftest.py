import os

import keyring
import keyring.backend
import keyring.errors
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def no_user_config(tmp_path, monkeypatch):
    """Tests never read or write the developer's own qt-graphkit-app config and state files."""
    monkeypatch.setenv("QT_GRAPHKIT_APP_CONFIG", str(tmp_path / "none.toml"))
    monkeypatch.setenv("QT_GRAPHKIT_APP_SETTINGS", str(tmp_path / "settings.toml"))
    monkeypatch.setenv("QT_GRAPHKIT_APP_STATE", str(tmp_path / "state.json"))
    # graphkit-core's discovery files, sockets and session state stay in the test's directory
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg-state"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg-data"))  # comments on code
    monkeypatch.setenv(
        "XDG_CONFIG_HOME", str(tmp_path / "xdg-config")
    )  # roles (publishing authority)
    monkeypatch.setenv("QT_GRAPHKIT_APP_MWIDGET_RULES", str(tmp_path / "mwidget-rules.json"))
    monkeypatch.delenv("GRAPHKIT_NOTES", raising=False)  # quick notes go under XDG_DATA_HOME


@pytest.fixture(scope="session", autouse=True)
def light_desktop(qapp):
    """The desktop's colours are light in every test: Qt takes them from the developer's own
    desktop, which may turn dark in the evening. A test of a dark one says so itself."""
    from qt_graphkit._qt import QtGui

    colour, role = QtGui.QColor, QtGui.QPalette.ColorRole
    light = QtGui.QPalette(colour("#efefef"))  # Fusion's own, and text and shades to go with it
    light.setColor(role.Base, colour("#ffffff"))
    light.setColor(role.Highlight, colour("#308cc6"))
    light.setColor(role.HighlightedText, colour("#ffffff"))
    qapp.setPalette(light)


@pytest.fixture(autouse=True)
def panels_at_once(monkeypatch):
    """The desk's panels go to their places at once (no animation to wait for, D69)."""
    from graphkit_core.mwidget import design

    monkeypatch.setitem(design.MOTION_MS, "on", 0)


@pytest.fixture(autouse=True)
def windows_gone(qtbot):
    """A test's windows are deleted when it ends, not left for later: every live widget makes
    the next window's style and style sheets slower to apply (D69's panels have their own)."""
    yield
    from qt_graphkit._qt import QtCore, QtWidgets

    for w in QtWidgets.QApplication.topLevelWidgets():
        w.close()
        w.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete.value)


@pytest.fixture(autouse=True)
def no_editor(monkeypatch):
    """Tests never start VS Code: the code window finds none, and starting one is only noted."""
    started = []
    monkeypatch.setattr("qt_graphkit.widgets.evidence.find_editor", lambda: "")
    monkeypatch.setattr("qt_graphkit.widgets.evidence._start", lambda cmd: not started.append(cmd))
    return started


@pytest.fixture(autouse=True)
def choices_at_once(monkeypatch):
    """A test presses a callout's choice as soon as it is there."""
    monkeypatch.setattr("qt_graphkit.widgets.speaking_box.SpeakingBox.deaf_ms", 0)


class SilentVoice:
    """Tests make no sound and start no speech program: this only notes what it would say."""

    name = "silent"

    def __init__(self, _after=None, rate=0):
        self.rate, self.said, self.stops = rate, [], 0

    @property
    def settings(self):
        return {"rate": self.rate}

    def available(self):
        return ""

    def speak(self, text, done):
        self.said.append(text)

    def stop(self):
        self.stops += 1


class SilentPlayer:
    """No recording sounds in a test, and no program is started: what would play is noted."""

    def __init__(self, _after=None):
        self.played, self.stops = [], 0

    def available(self):
        return ""

    def note(self, pace):
        return ""

    def play(self, path, pace, done):
        self.played.append((path, pace))
        self.done = done

    def stop(self):
        self.stops += 1


@pytest.fixture(autouse=True)
def silent_voice(monkeypatch):
    monkeypatch.setattr("qt_graphkit_app.main.system_voice", SilentVoice)
    monkeypatch.setattr("qt_graphkit_app.main.system_player", SilentPlayer)


@pytest.fixture(autouse=True)
def speaking_as_left(monkeypatch):
    """Speaking starts as the last run left it, as if ``speak_at_start = false``: the silent
    voice never finishes a line, and most tests are about something else. A test of the setting
    puts the real rule back."""
    monkeypatch.setattr("qt_graphkit_app.main.speaks_at_start", lambda _extra: False)


@pytest.fixture
def run_core(tmp_path):
    """Start graphkit-core in this process for a work items directory (as the extension would
    start it), so the window finds it instead of starting one."""
    from graphkit_core import sidecar
    from graphkit_core.rpc.server import SocketServer
    from graphkit_core.settings.store import Settings

    started = []

    def start(work_items_dir):
        core = sidecar.Core(work_items_dir, Settings(author="Ada"), tmp_path / "core-state")
        core.server = SocketServer(core.dispatcher, str(core.work_items_dir))
        core.server.start()
        started.append(core)
        return core

    yield start
    for core in started:
        core.presenter.stop()
        core.server.stop()


class MemoryKeyring(keyring.backend.KeyringBackend):
    priority = 1

    def __init__(self) -> None:
        super().__init__()
        self.entries: dict[tuple[str, str], str] = {}

    def get_password(self, service, username):
        return self.entries.get((service, username))

    def set_password(self, service, username, password):
        self.entries[(service, username)] = password

    def delete_password(self, service, username):
        if (service, username) not in self.entries:
            raise keyring.errors.PasswordDeleteError(username)
        del self.entries[(service, username)]


@pytest.fixture(autouse=True)
def memory_keyring():
    """Tests never read or write the developer's own keyring (nor look for it on D-Bus)."""
    ring = MemoryKeyring()
    keyring.set_keyring(ring)
    return ring
