"""Settings: the per-user file, keys in the keyring, the dialog, and the window applying them."""

import stat
import threading

import keyring
import pytest
from keyring.backends import fail

from qt_graphkit_app.claude_chat import ClaudeBackend
from qt_graphkit_app.local_llm import LocalLLMConfig
from qt_graphkit_app.settings import keys
from qt_graphkit_app.settings.store import (
    ClaudeSettings,
    Settings,
    SettingsError,
    load_settings,
    save_settings,
    settings_path,
)

FLASH = LocalLLMConfig.from_mapping(
    "flash",
    {"url": "http://127.0.0.1:8080/v1", "ssh_tunnel": "me@gpu.local", "timeout": 600},
)


# ---- store -----------------------------------------------------------------------------
def test_defaults_when_there_is_no_file():
    assert not settings_path().exists()
    assert load_settings() == Settings()


def test_save_and_load_round_trip(tmp_path):
    s = Settings(ClaudeSettings("claude-sonnet-5-5", "high", 32000), "llm:flash", {"flash": FLASH})
    path = save_settings(s)
    assert path == settings_path()
    assert load_settings() == s
    assert stat.S_IMODE(path.stat().st_mode) == 0o600  # the user's own
    text = path.read_text()
    assert "ssh_tunnel" in text and "api_key" not in text


def test_local_llm_config_to_mapping_round_trips():
    full = LocalLLMConfig.from_mapping(
        "x",
        {
            "url": "http://h:1/v1",
            "model": "m",
            "tools": False,
            "max_tokens": 10,
            "context_tokens": 4096,
            "title": "T",
            "api_key_command": "pass show x",
        },
    )
    for cfg in (FLASH, full):
        assert LocalLLMConfig.from_mapping(cfg.name, cfg.to_mapping()) == cfg
    assert FLASH.to_mapping() == {
        "url": "http://127.0.0.1:8080/v1",
        "ssh_tunnel": "me@gpu.local",
        "timeout": 600.0,
    }


@pytest.mark.parametrize(
    "text, message",
    [
        ('[claude]\neffort = "huge"', "effort"),
        ("colour = 1", "unknown settings"),
        ('[llm.x]\nurl = "ftp://h"', "url"),
        ('[llm.x]\nurl = "http://h/v1"\napi_key = "k"', "no keys"),
        ("not toml [", "settings.toml"),
    ],
)
def test_bad_settings_are_refused(text, message):
    settings_path().write_text(text)
    with pytest.raises(SettingsError, match=message):
        load_settings()


# ---- keys ------------------------------------------------------------------------------
def test_keys_live_in_the_keyring(memory_keyring):
    assert keys.get_key(keys.CLAUDE) is None
    keys.set_key(keys.CLAUDE, "sk-ant-1")
    assert memory_keyring.entries[("qt-graphkit-app", "anthropic-api-key")] == "sk-ant-1"
    assert keys.get_key(keys.CLAUDE) == "sk-ant-1"
    keys.delete_key(keys.CLAUDE)
    keys.delete_key(keys.CLAUDE)  # nothing stored: no error
    assert keys.get_key(keys.CLAUDE) is None


def test_without_a_keyring_keys_are_not_stored():
    keyring.set_keyring(fail.Keyring())
    assert keys.store_name() is None
    with pytest.raises(keys.KeyStoreError, match="no keyring"):
        keys.set_key(keys.CLAUDE, "sk-ant-1")


# ---- backends read the key when they need it ------------------------------------------
def test_claude_backend_uses_the_key_it_is_given():
    b = ClaudeBackend(api_key=lambda: "sk-ant-given")
    assert b._make_client().api_key == "sk-ant-given"


def test_claude_backend_reports_an_unreadable_key():
    def locked():
        raise keys.KeyStoreError("keyring: locked")

    b = ClaudeBackend(api_key=locked)
    from qt_graphkit_app.chat import DirectTools, Failed

    events = list(b.send("hi", DirectTools(), threading.Event()))
    assert events == [Failed("Claude: cannot read the API key: keyring: locked")]
    assert b.messages == []


def test_haiku_is_asked_without_fallback():
    assert ClaudeBackend().uses_fallback
    b = ClaudeBackend(model="claude-haiku-5-5")
    assert not b.uses_fallback
    assert not {"betas", "fallbacks"} & set(b._request([]))


# ---- dialog ----------------------------------------------------------------------------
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


# ---- window ----------------------------------------------------------------------------
def test_window_starts_with_the_chosen_chat_and_model(qtbot):
    from qt_graphkit_app.main import MainWindow

    s = Settings(ClaudeSettings("claude-haiku-5-5"), "llm:flash", {"flash": FLASH})
    w = MainWindow(sources={}, llms={}, settings=s)
    qtbot.addWidget(w)
    assert w.chat_backend_name == "llm:flash"
    assert list(w.chat_actions) == ["claude", "llm:flash", "echo"]
    assert w.chat_actions["llm:flash"].isChecked()
    assert w.chat_actions["claude"].text() == "Claude (claude-haiku-5-5)"
    assert "&Settings..." in [a.text() for a in w.chat_menu.actions()]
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
    assert "settings not read" in w.statusBar().currentMessage()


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


def test_theme_setting_switches_dark_and_back(qtbot):
    from qt_graphkit._qt import QtGui, QtWidgets

    from qt_graphkit_app.main import MainWindow

    app = QtWidgets.QApplication.instance()
    window_role = QtGui.QPalette.ColorRole.Window
    start_style, start_colour = app.style().name(), app.palette().color(window_role)
    w = MainWindow(sources={}, llms={}, settings=Settings())
    qtbot.addWidget(w)
    try:
        d = dialog(qtbot, w.settings)
        assert d.theme.currentData() == "light"
        d.theme.setCurrentIndex(d.theme.findData("dark"))
        d.accept()
        assert load_settings().theme == "dark"
        w.apply_settings(d.settings)
        assert app.style().name().lower() == "fusion"
        assert app.palette().color(window_role).lightness() < 100
        w.apply_settings(Settings(theme="light"))
        assert app.style().name() == start_style
        assert app.palette().color(window_role) == start_colour
    finally:
        w.apply_settings(Settings())


def test_unknown_theme_is_refused():
    settings_path().write_text('theme = "purple"')
    with pytest.raises(SettingsError, match="theme"):
        load_settings()
