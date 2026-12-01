import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def no_user_config(tmp_path, monkeypatch):
    """Tests never read the developer's own ~/.config/qt-graphkit-app/sources.toml."""
    monkeypatch.setenv("QT_GRAPHKIT_APP_CONFIG", str(tmp_path / "none.toml"))
