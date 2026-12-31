"""A presented script may borrow voices from a settings file, only reading it (2026-12-19)."""

import pytest
from graphkit_core.sequence.script import read_script
from graphkit_core.talk import Recordings

from qt_graphkit_app.rehearsal.checks.voice import said_by_the_voice
from qt_graphkit_app.rehearsal.play_pen import make_example, play_pen
from qt_graphkit_app.rehearsal.tool import parse, read_voices, use_recordings

SETTINGS = """
speech_rate = -30
speech_delay = 140
voice_order = ["local", "cloud"]

[voices.local]
title = "Local"
kind = "http"
url = "http://127.0.0.1:1"

[voices.cloud]
title = "Cloud"
kind = "command"
command = ["say"]
paid = true
"""


def test_only_the_voices_named_are_kept(tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text(SETTINGS)
    got = read_voices(path, "local")
    assert list(got["voices"]) == ["local"] and got["voice_order"] == ("local",)
    assert got["speech_rate"] == -30 and got["speech_delay"] == 140
    assert list(read_voices(path)["voices"]) == ["local", "cloud"]
    assert path.read_text() == SETTINGS  # only read


def test_answers_and_voices_are_options():
    args = parse(["x.toml", "--open", "--voices", "s.toml", "--voice-order", "local"])
    assert args.voices.name == "s.toml" and args.voice_order == "local" and args.answers is None


def test_the_pass_and_the_level_are_options():
    args = parse(["x.toml", "--open"])
    assert (args.pass_, args.level) == ("first", "")  # nothing is said: a first pass
    args = parse(["x.toml", "--open", "--pass", "repeat", "--level", "shipwright"])
    assert (args.pass_, args.level) == ("repeat", "shipwright")
    assert parse(["x.toml", "--screen", "2560x1440", "--pass", "repeat"]).pass_ == "repeat"
    for wrong in (["--pass", "second"], ["--level", "expert"]):
        with pytest.raises(SystemExit):
            parse(["x.toml", *wrong])


def test_a_walkthrough_may_be_presented_and_rehearsed_without_the_presenters_window():
    assert parse(["x.toml", "--open", "--one-window"]).one_window
    assert not parse(["x.toml", "--open"]).one_window
    # rehearsed so too: only then the speaking box has the questions and takes the answers
    assert parse(["x.toml", "--screen", "2560x1440", "--one-window"]).one_window
    with pytest.raises(SystemExit):  # the plain hidden test has both windows
        parse(["x.toml", "--one-window"])


def test_a_rehearsal_may_have_the_voice_checked():
    args = ["x.toml", "--screen", "2560x1440", "--voices", "s.toml", "--recordings", "r"]
    assert parse([*args, "--hearing", "host"]).hearing == "host"
    for wrong in (["--open", "--hearing", "host"], ["--recordings", "r"]):
        with pytest.raises(SystemExit):
            parse(["x.toml", *wrong])


def test_a_voice_that_does_not_answer_fails_and_what_is_recorded_is_used(qtbot, tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text(SETTINGS.replace("[voices.cloud]", "remote = false\n\n[voices.cloud]"))
    changes, checkouts = make_example(tmp_path / "x")
    window = play_pen(changes, checkouts, voices=read_voices(path, "local"))
    qtbot.addWidget(window)
    script = read_script(
        'kind = "guide script"\ntitle = "T"\n[[step]]\nname = "a"\ntitle = "A"\ntext = "Look."\n'
    )
    good, told = said_by_the_voice(window, script, tmp_path / "kept")
    assert not good and "Local said 0 of 2 lines" in told[-1] and "Local failed" in told[0]

    use_recordings(window, tmp_path / "kept")
    speaker = window.guide_display.guide.talk.speaker
    line, voice = window.scripts.lines_of(script).lines[0], speaker.voices["local"]
    assert speaker.recording(line) is None
    Recordings(tmp_path / "kept").add(line.text, voice, b"RIFF", "wav", 0.1)
    assert speaker.recording(line) is not None
