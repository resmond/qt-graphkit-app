"""The talk panel in the window (D40): what is remembered, read aloud, logged and shown to an
agent. The voice is ``conftest``'s silent one."""

import json
import sys
import wave

import pytest
from graphkit_core.settings.store import Settings, load_settings, save_settings, settings_path
from graphkit_core.talk import FoundPlayer, SpdSay, read_voices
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
    w.open_talk_panel()
    button = w.guide_display.talk_panel.buttons[name, choice]
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


def choices(w):
    return [r.choice for r in w.guide_display.guide.talk.rows()]


def test_the_panel_shows_at_first_and_its_place_choice_and_absence_are_remembered(qtbot, make):
    w = make()
    panel = w.guide_display.talk_panel
    chip = w.guide_display.receding.chip
    assert chip.isVisible() and w.talk_action.isChecked() and choices(w) == ["off"] * 3
    for name in ("speaking", "listening", "selecting"):
        press(qtbot, w, name, "on")
    panel.set_share(0.25, 0.5)
    panel.placed.emit(0.25, 0.5)
    w.talk_action.trigger()
    assert not panel.isVisible() and not chip.isVisible()
    w.close()
    again = make()
    assert choices(again) == ["on", "off", "off"]
    assert again.guide_display.talk_panel.share == (0.25, 0.5)
    assert not again.guide_display.talk_panel.isVisible() and not again.talk_action.isChecked()
    again.talk_action.trigger()
    assert again.guide_display.receding.chip.isVisible()
    again.guide_display.receding.open()
    again.guide_display.talk_panel.pin.click()
    again.close()
    assert make().guide_display.talk_panel.isVisible()  # it was pinned


def test_a_fresh_window_starts_with_speaking_on_unless_the_setting_says_false(monkeypatch, make):
    from graphkit_core.talk import speaks_at_start

    monkeypatch.setattr("qt_graphkit_app.main.speaks_at_start", speaks_at_start)
    assert choices(make(extra={"speak_at_start": False})) == ["off"] * 3  # as it was left
    assert choices(make()) == ["on", "off", "off"]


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


def test_the_old_speed_is_the_first_pace_and_the_slider_is_remembered(qtbot, make):
    w = make(speech_rate=-30)
    talk, panel = w.guide_display.guide.talk, w.guide_display.talk_panel
    assert talk.speaker.pace == 0.85 and panel.pace.value() == 85
    press(qtbot, w, "speaking", "on")
    w.guide_display.guide.start("Lenses")
    assert talk.voice.rate == -30
    dialog = SettingsDialog(w.settings, {}, w)
    assert dialog.collect() == w.settings  # the old value stays, for an older version
    qtbot.mouseClick(panel.level_buttons["more"], Qt.MouseButton.LeftButton)  # Voice is at 3
    qtbot.mouseClick(panel.fold, Qt.MouseButton.LeftButton)
    panel.pace.setValue(125)
    panel.details["all"].click()
    w.close()
    again = make(speech_rate=-30)
    again.open_talk_panel()
    panel = again.guide_display.talk_panel
    assert again.guide_display.guide.talk.speaker.pace == 1.25 and panel.pace.value() == 125
    assert panel.how.isVisible() and again.guide_display.guide.talk.detail == "all"
    assert panel.level == 3  # the level it was left at


@pytest.fixture
def narrator(tmp_path):
    """A voice of the settings: a command that writes a sound file. (Nothing plays it.)"""
    sound = tmp_path / "sound.wav"
    with wave.open(str(sound), "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", ""))
        f.writeframes(b"\0\0" * 80)
    script = (
        "import pathlib, sys; sys.stdin.read(); "
        f"sys.stdout.buffer.write(pathlib.Path({str(sound)!r}).read_bytes())"
    )
    program = [sys.executable, "-c", script]
    return {"title": "Narrator", "kind": "command", "command": program, "paid": True}


def test_a_voice_of_the_settings_speaks_and_its_recording_is_kept(qtbot, make, narrator):
    w = make(voices=read_voices({"narrator": narrator}))
    talk = w.guide_display.guide.talk
    press(qtbot, w, "speaking", "on")
    w.guide_display.guide.start("Lenses", spoken="May I show you the lenses?")
    qtbot.waitUntil(lambda: bool(talk.speaker.player.played))
    path, _ = talk.speaker.player.played[0]
    assert path.parent == state.data_dir() / "speech" / "recordings" and path.is_file()
    assert w.guide_display.talk_panel.statuses["speaking"].text() == "Narrator"
    dialog = SettingsDialog(w.settings, {}, w, recordings=w.recordings)
    row = [dialog.voices.item(0, x).text() for x in range(dialog.voices.columnCount())]
    assert row[:3] == ["Narrator", "command, remote, paid", "26"] and row[-1] == "ready"
    assert "Recordings: 1," in dialog.recordings_text.text()
    assert not dialog.delete_free.isEnabled()  # it was paid for


def test_voices_written_by_hand_meanwhile_are_not_lost_by_the_dialog(make):
    w = make()
    save_settings(w.settings)
    with settings_path().open("a") as f:
        f.write("[voices.workshop]\nkind = 'http'\nurl = 'http://127.0.0.1:1'\n")
    dialog = SettingsDialog(w.settings, {}, w, recordings=w.recordings)
    assert dialog.voices.item(0, 0).text() == "workshop"
    dialog.accept()
    assert "workshop" in load_settings().voices
    w.apply_settings(dialog.settings)
    assert w.guide_display.guide.talk.speaker.order == ("workshop",)


def test_the_apps_own_voice_is_this_computers(monkeypatch):
    monkeypatch.undo()  # the real one, only made: it starts nothing until it speaks
    from qt_graphkit_app.main import system_player, system_voice

    voice = system_voice(None, 10)
    assert isinstance(voice, SpdSay) and voice.settings == {"rate": 10}
    assert isinstance(system_player(None), FoundPlayer)


def test_an_agent_reads_the_rows_and_the_buttons_are_not_its_to_press(make):
    w = make()
    found = w.guide_display.guide.describe("talk")
    assert found["talk"]["listening"] == {
        "choice": "off",
        "activity": "idle",
        "not_ready": "no speech server in the settings",
    }
    assert len(found["targets"]) == 22 and all(t["person_only"] for t in found["targets"])


def test_speak_and_listen_unfolds_and_its_x_rests_it_in_the_bar(qtbot, make):
    """D68: the app's talk panel unfolds by its spec (1.5x, levels, no tearing). D73: its x rests
    it, as every card in the bar; View > Talk panel takes it out of the bar."""
    w = make()
    w.open_talk_panel()
    panel = w.guide_display.talk_panel
    assert panel.head.isVisible() and panel.zoom == 1.5 and panel.level == 2
    assert panel.spec is not None and panel.spec.tears is False
    assert w.talk_action.isChecked()
    qtbot.mouseClick(panel.level_buttons["away"], Qt.MouseButton.LeftButton)
    chip = w.guide_display.receding.chip
    assert not panel.isVisible() and chip.isVisible() and w.talk_action.isChecked()
    w.talk_action.trigger()
    assert not chip.isVisible()
