"""local_llm: config, and the backend against a scripted OpenAI-compatible server on loopback."""

import sys
from pathlib import Path

from graphkit_core.local_llm import LocalLLMConfig

ADD_SCHEMA = {
    "type": "object",
    "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
    "required": ["a", "b"],
    "additionalProperties": False,
}


def test_window_lists_local_llms_in_the_chat_menu(qtbot):
    from qt_graphkit_app.main import MainWindow

    llms = {"local": LocalLLMConfig.from_mapping("local", {"url": "http://127.0.0.1:9/v1"})}
    w = MainWindow(llms=llms)
    qtbot.addWidget(w)
    assert list(w.chat_actions) == ["claude", "llm:local", "echo"]
    assert w.chat_actions["llm:local"].text() == "Local LLM: local"
    w.use_chat_backend("llm:local")
    assert w.chat.session.backend.title == "Local LLM (local)"
    assert w.chat.session.backend.system.startswith("You are the assistant inside qt-graphkit")


FAKE_SSH = f"{sys.executable} {Path(__file__).with_name('fake_ssh.py')}"
