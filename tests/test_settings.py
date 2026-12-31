"""Settings: the per-user file, keys in the keyring, the dialog, and the window applying them."""

import threading
from dataclasses import replace

import pytest
from graphkit_core.claude_chat import ClaudeBackend
from graphkit_core.local_llm import LocalLLMConfig
from graphkit_core.settings import keys
from graphkit_core.settings.store import (
    ClaudeSettings,
    Settings,
    load_settings,
    save_settings,
    settings_path,
)

FLASH = LocalLLMConfig.from_mapping(
    "flash",
    {"url": "http://127.0.0.1:8080/v1", "ssh_tunnel": "me@gpu.local", "timeout": 600},
)


def test_claude_backend_reports_an_unreadable_key():
    def locked():
        raise keys.KeyStoreError("keyring: locked")

    b = ClaudeBackend(api_key=locked)
    from qt_graphkit_app.chat import DirectTools, Failed

    events = list(b.send("hi", DirectTools(), threading.Event()))
    assert events == [Failed("Claude: cannot read the API key: keyring: locked")]
    assert b.messages == []


@pytest.fixture
def no_message_boxes(monkeypatch):
    shown = []
    from qt_graphkit._qt import QtWidgets

    monkeypatch.setattr(
        QtWidgets.QMessageBox, "warning", lambda *a, **k: shown.append(a[2]) or None
    )
    return shown


def dialog(qtbot, settings=None, file_llms=None, **kw):
    from qt_graphkit_app.settings.dialog import SettingsDialog

    d = SettingsDialog(settings or Settings(), file_llms, **kw)
    qtbot.addWidget(d)
    return d


def test_dialog_stores_keys_in_the_keyring_and_choices_in_the_file(qtbot, memory_keyring):
    d = dialog(qtbot)
    assert "No key stored" in d.claude_status.text()
    d.claude_key.setText("sk-ant-typed")
    d.claude_model.setCurrentText("claude-sonnet-5-5")
    d.claude_effort.setCurrentText("high")
    d.add_llm()
    d.f_name.setText("flash")
    d.f_ssh.setText("me@gpu.local")
    d.f_key.setText("llm-token")
    d.tabs.setCurrentIndex(2)  # General: the new server is a start choice
    d.start_chat.setCurrentText("llm:flash")
    d.accept()
    assert d.result() == d.DialogCode.Accepted
    assert memory_keyring.entries == {
        ("qt-graphkit-app", "anthropic-api-key"): "sk-ant-typed",
        ("qt-graphkit-app", "llm:flash"): "llm-token",
    }
    assert d.changed_keys == {"claude", "llm:flash"}
    saved = load_settings()
    assert saved == d.settings
    assert saved.claude == ClaudeSettings("claude-sonnet-5-5", "high", 64000)
    assert saved.start_chat == "llm:flash"
    assert saved.llms["flash"].ssh_tunnel == "me@gpu.local"
    text = settings_path().read_text()
    assert "llm-token" not in text and "sk-ant" not in text


def test_a_stored_key_is_never_shown_and_can_be_removed(qtbot, memory_keyring):
    keys.set_key(keys.CLAUDE, "sk-ant-old")
    d = dialog(qtbot)
    assert "A key is stored" in d.claude_status.text()
    assert d.claude_key.text() == ""
    d.claude_remove.click()
    d.accept()
    assert keys.get_key(keys.CLAUDE) is None
    assert d.changed_keys == {"claude"}


def test_renaming_a_server_moves_its_key_and_removing_one_deletes_it(qtbot):
    keys.set_key(keys.llm_key("flash"), "t1")
    keys.set_key(keys.llm_key("other"), "t2")
    other = LocalLLMConfig.from_mapping("other", {"url": "http://h:1/v1"})
    d = dialog(qtbot, Settings(llms={"flash": FLASH, "other": other}))
    assert d.f_name.text() == "flash" and d.f_ssh.text() == "me@gpu.local"
    d.f_name.setText("flash2")
    d.llm_list.setCurrentRow(1)
    d.remove_llm()
    d.accept()
    assert set(d.settings.llms) == {"flash2"}
    assert d.settings.llms["flash2"].ssh_tunnel == "me@gpu.local"
    assert keys.get_key(keys.llm_key("flash2")) == "t1"
    assert keys.get_key(keys.llm_key("flash")) is None
    assert keys.get_key(keys.llm_key("other")) is None


@pytest.mark.parametrize(
    "name, url, message",
    [
        ("Bad Name", "http://h/v1", "lower-case"),
        ("ok", "not a url", "url must be"),
        ("fromfile", "http://h/v1", "sources.toml"),
    ],
)
def test_dialog_refuses_what_must_be_fixed(qtbot, no_message_boxes, name, url, message):
    d = dialog(qtbot, file_llms={"fromfile": FLASH})
    d.add_llm()
    d.f_name.setText(name)
    d.f_url.setText(url)
    d.accept()
    assert d.result() != d.DialogCode.Accepted
    assert message in no_message_boxes[0]
    assert not settings_path().exists()


def test_test_key_uses_the_typed_key_off_the_gui_thread(qtbot):
    seen = []

    def tester(key):
        seen.append((key, threading.current_thread() is threading.main_thread()))
        return "Key accepted (claude-opus-5-5)."

    d = dialog(qtbot, key_tester=tester)
    d.claude_key.setText("sk-ant-typed")
    d.claude_test.click()
    qtbot.waitUntil(lambda: d.claude_test_result.text().startswith("Key accepted"))
    assert seen == [("sk-ant-typed", False)]
    assert d.claude_test.isEnabled()


def test_window_starts_with_the_chosen_chat_and_model(qtbot):
    from qt_graphkit_app.main import MainWindow

    s = Settings(ClaudeSettings("claude-haiku-5-5"), "llm:flash", {"flash": FLASH})
    w = MainWindow(sources={}, llms={}, settings=s)
    qtbot.addWidget(w)
    assert w.chat_backend_name == "llm:flash"
    assert list(w.chat_actions) == ["claude", "llm:flash", "echo"]
    assert w.chat_actions["llm:flash"].isChecked()
    assert w.chat_actions["claude"].text() == "Claude (claude-haiku-5-5)"
    offered = w.desk_view.build_options("chat").actions()  # the Chat panel's ⋯
    assert {*w.chat_actions.values(), w.explore_action} <= set(offered)
    w.use_chat_backend("claude")
    assert w.chat.session.backend.model == "claude-haiku-5-5"


def test_settings_file_is_read_at_start(qtbot):
    from qt_graphkit_app.main import MainWindow

    save_settings(Settings(start_chat="echo"))
    w = MainWindow(sources={}, llms={})
    qtbot.addWidget(w)
    assert w.chat_backend_name == "echo"


def test_a_bad_settings_file_does_not_stop_the_app(qtbot):
    from qt_graphkit_app.main import MainWindow

    settings_path().write_text('[claude]\neffort = "huge"')
    w = MainWindow(sources={}, llms={})
    qtbot.addWidget(w)
    assert w.settings == Settings()
    assert "settings not read" in w.graph_widget.status.said()


def test_applying_settings_restarts_only_the_chat_they_change(qtbot):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(sources={}, llms={}, settings=Settings())
    qtbot.addWidget(w)
    first = w.chat.session.backend
    w.apply_settings(Settings(llms={"flash": FLASH}))  # Claude unchanged: same conversation
    assert w.chat.session.backend is first
    assert "llm:flash" in w.chat_actions
    w.apply_settings(Settings(llms={"flash": FLASH}), changed_keys={"claude"})
    assert w.chat.session.backend is not first  # a new key: a new client, a new conversation
    second = w.chat.session.backend
    w.apply_settings(Settings(ClaudeSettings(effort="high")))
    assert w.chat.session.backend is not second and w.chat.session.backend.effort == "high"
    w.use_chat_backend("echo")
    w.apply_settings(Settings(ClaudeSettings(effort="low")))
    assert w.chat_backend_name == "echo" and w.chat_actions["echo"].isChecked()


def test_a_removed_server_falls_back_to_claude(qtbot):
    from qt_graphkit_app.main import MainWindow

    w = MainWindow(sources={}, llms={}, settings=Settings(llms={"flash": FLASH}))
    qtbot.addWidget(w)
    w.use_chat_backend("llm:flash")
    w.apply_settings(Settings())
    assert w.chat_backend_name == "claude" and w.chat_actions["claude"].isChecked()


def test_sources_toml_servers_win_a_name_clash(qtbot):
    from qt_graphkit_app.main import MainWindow

    from_file = LocalLLMConfig.from_mapping("flash", {"url": "http://file:1/v1"})
    w = MainWindow(sources={}, llms={"flash": from_file}, settings=Settings(llms={"flash": FLASH}))
    qtbot.addWidget(w)
    assert w.llms == {"flash": from_file}


def test_author_and_work_items_directory_round_trip(qtbot):
    s = Settings(author="Ada", work_items_dir="~/work/.work-items", shared_parts_dir="~/shared")
    save_settings(s)
    assert load_settings() == s
    d = dialog(qtbot, s)
    assert d.author.text() == "Ada" and d.work_items_dir.text() == "~/work/.work-items"
    assert d.shared_parts_dir.text() == "~/shared"
    d.author.setText("Ada L")
    d.accept()
    assert load_settings().author == "Ada L"
    assert load_settings().shared_parts_dir == "~/shared"


def test_the_theme_setting_dresses_the_whole_app_from_the_design_table(qtbot):
    from graphkit_core.mwidget import design
    from qt_graphkit._qt import QtWidgets
    from qt_graphkit.widgets.look import scheme_at

    from qt_graphkit_app.main import MainWindow

    app = QtWidgets.QApplication.instance()
    assert Settings().theme == "dark"  # the main look (qt-graphkit D79)
    w = MainWindow(sources={}, llms={}, settings=Settings())
    qtbot.addWidget(w)
    try:
        assert scheme_at() == "dark" == w.desk.theme["scheme"]
        d = dialog(qtbot, w.settings)
        assert not hasattr(d, "theme")  # light or dark is the Layout card's Scheme alone (D82)
        w.apply_settings(replace(w.settings, theme="light"))  # a change made in the file
        assert scheme_at() == "light" == w.desk.theme["scheme"]
        assert app.palette().window().color().name() == design.colour("light", "surface")
        assert app.style().objectName() == "fusion" or app.styleSheet()
        w.desk_view.op({"op": "scheme", "value": "dark"})  # the Layout card's choice
        assert scheme_at() == "dark"
        w.apply_settings(replace(w.settings, author="Ada"))  # another setting: the scheme stays
        assert scheme_at() == "dark" == w.desk.theme["scheme"]
    finally:
        w.apply_settings(Settings())


def test_the_app_looks_the_same_on_a_light_and_on_a_dark_desktop(qtbot):
    from qt_graphkit._qt import QtGui, QtWidgets
    from qt_graphkit.widgets.look import qt_palette

    from qt_graphkit_app.main import MainWindow

    app = QtWidgets.QApplication.instance()
    before, roles = app.palette(), QtGui.QPalette.ColorRole
    seen = []
    for desktop in ("light", "dark"):
        app.setProperty("worn", None)
        app.setPalette(qt_palette(desktop))
        w = MainWindow(sources={}, llms={}, settings=Settings())
        qtbot.addWidget(w)
        qtbot.wait(20)  # Qt tells its windows about a palette with its next events
        parts = (w, w.statusBar(), w.menuBar())
        names = (roles.Window, roles.WindowText, roles.Button, roles.Highlight)
        seen.append([[p.palette().color(r).name() for r in names] for p in parts])
    app.setPalette(before)
    app.setProperty("worn", None)
    assert seen[0] == seen[1]


def test_making_room_is_off_until_it_is_chosen(qtbot):
    d = dialog(qtbot)
    assert not d.make_room.isChecked() and not d.make_room_movement.isEnabled()
    d.make_room.setChecked(True)
    d.make_room_movement.setChecked(False)
    d.accept()
    saved = load_settings()
    assert saved.make_room and not saved.make_room_movement


def test_properties_are_off_until_they_are_ticked(qtbot):
    d = dialog(qtbot)
    assert not d.properties_shown.isChecked()
    d.properties_shown.setChecked(True)
    d.accept()
    assert load_settings().properties_shown


def test_the_colours_of_a_change_and_play_pen_survive_the_dialog(qtbot):
    d = dialog(qtbot, Settings(play_pen=True))
    assert not d.change_colours.isChecked()
    d.change_colours.setChecked(True)
    d.accept()
    saved = load_settings()
    assert saved.change_colours == "colour-blind" and saved.play_pen
