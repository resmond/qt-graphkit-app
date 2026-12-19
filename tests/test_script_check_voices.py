"""A presented script may borrow voices from a settings file, only reading it (2026-12-19)."""

from qt_graphkit_app.script_check import parse, read_voices

SETTINGS = """
speech_rate = -30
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
    assert got["speech_rate"] == -30
    assert list(read_voices(path)["voices"]) == ["local", "cloud"]
    assert path.read_text() == SETTINGS  # only read


def test_answers_and_voices_are_options():
    args = parse(["x.toml", "--open", "--voices", "s.toml", "--voice-order", "local"])
    assert args.voices.name == "s.toml" and args.voice_order == "local" and args.answers is None
