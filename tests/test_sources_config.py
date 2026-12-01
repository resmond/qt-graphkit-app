"""The local sources config: parsing, credentials from a command, refusals."""

import sys
from pathlib import Path

import pytest
import qt_graphkit

from qt_graphkit_app.main import MainWindow
from qt_graphkit_app.sources import ConfigError, Start, command_auth, load_config, registry

CONFIG = """
[sources.codegraph]
uri = "bolt://localhost:1"
preset = "codegraph"
auth_command = "echo NEO4J_AUTH=neo4j/s3cret"
start = { query = "class_callers", name = "PartDesign::FeatureExtrude" }
"""


def write(tmp_path, text):
    p = tmp_path / "sources.toml"
    p.write_text(text)
    return p


def test_missing_config_means_builtins_only(tmp_path):
    assert list(registry(tmp_path / "absent.toml")) == ["demo"]


def test_neo4j_entry_and_start(tmp_path):
    entries = load_config(write(tmp_path, CONFIG))
    assert entries["codegraph"].start == Start(
        (), "class_callers", {"name": "PartDesign::FeatureExtrude"}
    )
    assert list(registry(write(tmp_path, CONFIG))) == ["demo", "codegraph"]


@pytest.mark.parametrize(
    "printed,user,expected",
    [
        ("NEO4J_AUTH=neo4j/s3cret", None, ("neo4j", "s3cret")),
        ("neo4j/pa=ss", None, ("neo4j", "pa=ss")),
        ("s3cret", "reader", ("reader", "s3cret")),
    ],
)
def test_command_auth(printed, user, expected):
    cmd = f"{sys.executable} -c 'print(\"{printed}\")'"
    assert command_auth(cmd, user)() == expected


def test_passwords_in_the_config_are_refused(tmp_path):
    with pytest.raises(ConfigError, match="no passwords"):
        load_config(write(tmp_path, CONFIG + 'password = "x"\n'))
    with pytest.raises(ConfigError, match="missing uri"):
        load_config(write(tmp_path, '[sources.x]\npreset = "codegraph"\nauth_command = "true"\n'))


def test_unreachable_database_is_reported_not_raised(qtbot, tmp_path):
    w = MainWindow(registry(write(tmp_path, CONFIG)))
    qtbot.addWidget(w)
    # nothing listens on port 1; the driver connects lazily, so the source opens (its Query
    # menu lists codegraph's named queries) and the start query fails on the worker
    with qtbot.waitSignal(w.graph_widget.query_failed, timeout=15000) as sig:
        w.open_source("codegraph")
    assert sig.args[0].startswith("query failed: ") and not w.graph_widget.busy
    assert w.source_name == "codegraph" and w.query_menu.isEnabled()
    assert "Class by name" in [a.text() for a in w.query_menu.actions()]


MOVIES = Path(qt_graphkit.__file__).resolve().parents[2] / "examples/mappings/movies.toml"


def test_mapping_file_and_write_flag(tmp_path):
    text = CONFIG.replace('preset = "codegraph"', f'mapping = "{MOVIES}"\nwrite = true')
    src = load_config(write(tmp_path, text))["codegraph"].factory()  # connects lazily
    try:
        assert src.mapping.name == "movies" and src.writable
        assert src.describe().can_edit("Person", "born")
    finally:
        src.close()
    ro = load_config(write(tmp_path, CONFIG))["codegraph"].factory()
    assert not ro.writable
    ro.close()


BAD = {
    "neither": (CONFIG.replace('preset = "codegraph"\n', ""), "either preset or mapping"),
    "both": (CONFIG + 'mapping = "m.toml"\n', "either preset or mapping"),
    "write-type": (CONFIG + 'write = "yes"\n', "write is true or false"),
}


@pytest.mark.parametrize("case", BAD)
def test_config_refusals(tmp_path, case):
    text, message = BAD[case]
    with pytest.raises(ConfigError, match=message):
        load_config(write(tmp_path, text))
