"""The talk panel in the window (D40): what is remembered, read aloud, logged and shown to an
agent. The voice is ``conftest``'s silent one."""

import json
from dataclasses import replace

import pytest
from graphkit_core.settings.store import Settings
from graphkit_core.talk import SpdSay
from qt_graphkit._qt import Qt

from qt_graphkit_app import state
from qt_graphkit_app.settings.dialog import SettingsDialog


@pytest.fixture
def make(qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow

    def make(**settings):
        w = MainWindow(
            llms={}, settings=Settings(work_items_dir=str(tmp_path / ".work-items"), **settings)
        )
        qtbot.addWidget(w)
        w.resize(1400, 900)
        w.show()
        return w

    return make


def press(qtbot, w, name, choice):
    button = w.guide_display.talk_panel.buttons[name, choice]
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


def choices(w):
    return [r.choice for r in w.guide_display.guide.talk.rows()]


def test_the_panel_shows_at_first_and_its_place_choice_and_absence_are_remembered(qtbot, make):
    w = make()
    panel = w.guide_display.talk_panel
    assert panel.isVisible() and w.talk_action.isChecked() and choices(w) == ["off"] * 3
    for name in ("speaking", "listening", "selecting"):
        press(qtbot, w, name, "on")
    panel.set_share(0.25, 0.5)
    panel.placed.emit(0.25, 0.5)
    w.talk_action.trigger()
    assert not panel.isVisible()
    w.close()
    again = make()
    assert choices(again) == ["on", "off", "off"]
    assert again.guide_display.talk_panel.share == (0.25, 0.5)
    assert not again.guide_display.talk_panel.isVisible() and not again.talk_action.isChecked()
    again.talk_action.trigger()
    assert again.guide_display.talk_panel.isVisible()


def test_a_state_file_with_nonsense_is_no_problem(make):
    state.remember(talk={"place": ["left", None], "speaking": 7})
    assert choices(make()) == ["off"] * 3
    state.remember(talk="?")
    assert choices(make()) == ["off"] * 3


def test_a_callout_is_read_and_logged_beside_the_state_file(qtbot, make):
    w = make()
    press(qtbot, w, "speaking", "on")
    w.guide_display.guide.start("**Lenses**")
    voice = w.guide_display.guide.talk.voice
    assert voice.said == ["An agent would like to show you: Lenses"]
    entry = json.loads(state.spoken_log().read_text())
    assert entry["spoken"] == voice.said[0] and "**Lenses**" in entry["shown"]
    w.close()
    assert voice.stops == 1


def test_the_speed_is_a_setting(qtbot, make):
    w = make(speech_rate=20)
    voice = w.guide_display.guide.talk.voice
    assert voice.rate == 20
    dialog = SettingsDialog(w.settings, {}, w)
    dialog.speech_rate.setValue(-30)
    assert dialog.collect() == replace(w.settings, speech_rate=-30)
    w.apply_settings(dialog.collect())
    assert voice.rate == -30


def test_the_apps_own_voice_is_this_computers(monkeypatch):
    monkeypatch.undo()  # the real one, only made: it starts nothing until it speaks
    from qt_graphkit_app.main import system_voice

    voice = system_voice(None, 10)
    assert isinstance(voice, SpdSay) and voice.settings == {"rate": 10}


def test_an_agent_reads_the_rows_and_the_buttons_are_not_its_to_press(make):
    w = make()
    found = w.guide_display.guide.describe("talk")
    assert found["talk"]["listening"] == {
        "choice": "off",
        "activity": "idle",
        "not_ready": "no recogniser yet",
    }
    assert len(found["targets"]) == 10 and all(t["person_only"] for t in found["targets"])
