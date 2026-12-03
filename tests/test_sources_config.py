"""The local sources config: parsing, credentials from a command, refusals."""

import sys
from pathlib import Path

import graphkit_core
import pytest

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


MOVIES = Path(graphkit_core.__file__).resolve().parents[2] / "examples/mappings/movies.toml"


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


# ---- kind = "hal": LinuxCNC HAL configurations from their files ---------------------------
HAL = """\
loadrt motmod servo_period_nsec=1000000 num_joints=1
loadrt pid count=1
addf motion-controller servo-thread
addf pid.0.do-pid-calcs servo-thread
net x-cmd joint.0.motor-pos-cmd => pid.0.command
"""


def hal_dir(tmp_path):
    (tmp_path / "m.hal").write_text(HAL)
    (tmp_path / "m.ini").write_text(
        "[EMC]\nMACHINE = test mill\n[HAL]\nHALFILE = m.hal\nHALFILE = gone.hal\n"
    )
    return tmp_path


def test_hal_entry_from_ini_starts_with_the_overview(tmp_path):
    d = hal_dir(tmp_path)
    entry = load_config(write(tmp_path, f'[sources.mill]\nkind = "hal"\nini = "{d / "m.ini"}"\n'))[
        "mill"
    ]
    assert entry.start == Start(query="overview")
    src = entry.factory()
    assert src.describe().name == "HAL: test mill"
    assert any("gone.hal" in w for w in src.warnings)


def test_hal_entry_from_files_with_start(tmp_path):
    d = hal_dir(tmp_path)
    text = (
        f'[sources.m]\nkind = "hal"\nfiles = ["{d / "m.hal"}"]\n'
        'start = { query = "thread", name = "servo-thread" }\n'
    )
    entry = load_config(write(tmp_path, text))["m"]
    assert entry.start == Start((), "thread", {"name": "servo-thread"})
    assert entry.factory().describe().name == "HAL: m"


HAL_BAD = {
    "neither": ('kind = "hal"\n', "either ini or files"),
    "both": ('kind = "hal"\nini = "a.ini"\nfiles = ["a.hal"]\n', "either ini or files"),
    "files-type": ('kind = "hal"\nfiles = "a.hal"\n', "files is a list"),
    "unknown-key": ('kind = "hal"\nini = "a.ini"\nuri = "x"\n', "unknown keys"),
    "unknown-kind": ('kind = "sqlite"\n', "unknown kind 'sqlite'"),
}


@pytest.mark.parametrize("case", HAL_BAD)
def test_hal_config_refusals(tmp_path, case):
    text, message = HAL_BAD[case]
    with pytest.raises(ConfigError, match=message):
        load_config(write(tmp_path, "[sources.x]\n" + text))


def test_hal_source_in_the_window(qtbot, tmp_path):
    d = hal_dir(tmp_path)
    w = MainWindow(
        registry(write(tmp_path, f'[sources.mill]\nkind = "hal"\nini = "{d / "m.ini"}"\n'))
    )
    qtbot.addWidget(w)
    with qtbot.waitSignal(w.graph_widget.loaded, timeout=10000):
        w.open_source("mill")
    shown = set(w.graph_widget.graph.nodes)
    assert {"inst:pid.0", "thr:servo-thread", "fn:pid.0.do-pid-calcs"} <= shown  # the overview
    assert not any(i.startswith(("pin:", "sig:")) for i in shown)
    assert "Signal" in [a.text() for a in w.query_menu.actions()]
    assert "gone.hal" in w.console.repl.output.toPlainText()  # warnings go to the console


def test_hal_entry_with_pin_directions(tmp_path):
    d = hal_dir(tmp_path)
    comp = tmp_path / "lcnc" / "src" / "hal" / "components" / "pid.comp"
    comp.parent.mkdir(parents=True)
    comp.write_text("component pid;\npin in float command;\n")
    text = (
        f'[sources.mill]\nkind = "hal"\nini = "{d / "m.ini"}"\n'
        f'linuxcnc_src = "{tmp_path / "lcnc"}"\n'
    )
    src = load_config(write(tmp_path, text))["mill"].factory()
    assert src.graph.node("pin:pid.0.command").properties["direction"] == "in"


def test_query_defaults_choose_the_project(tmp_path):
    text = CONFIG + 'query_defaults = { project = "openscad" }\n'
    src = load_config(write(tmp_path, text))["codegraph"].factory()  # connects lazily
    try:
        assert src.defaults == {"project": "openscad"}
    finally:
        src.close()
    with pytest.raises(ConfigError, match="query_defaults is a table"):
        load_config(write(tmp_path, CONFIG + 'query_defaults = "openscad"\n'))
