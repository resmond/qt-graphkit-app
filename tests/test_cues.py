"""The example of a narration that points (D53): every phrase lights up what it names."""

from graphkit_core.sequence.run import ScriptRun
from graphkit_core.sequence.script import load_script
from test_guide import press

from qt_graphkit_app.rehearsal.play_pen import EXAMPLES, make_example, play_pen
from qt_graphkit_app.rehearsal.tool import run_test

GRAPH = EXAMPLES / "modules" / "graph.toml"
SCRIPT = EXAMPLES / "modules" / "scripts" / "part.toml"
CORE = ["Component:Gui", "Component:Base", "Component:App"]


def test_the_example_lights_up_what_it_names(qtbot, tmp_path):
    changes, checkouts = make_example(tmp_path / "example")
    window = play_pen(changes, checkouts, GRAPH)
    qtbot.addWidget(window)
    window.show()
    window.open_source("demo")
    display, script = window.guide_display, load_script(SCRIPT)
    layer, show, seen = display.cue_layer, display.show_cues, []

    def note(begun):
        show(begun)
        strong = [n for n, level in layer.nodes.items() if level == 1]
        seen.append((strong, sum(level == 1 for level in layer.links.values())))

    display.show_cues = note
    display.guide.talk.set_pace(2)
    window.graph_widget.select(["Component:Mod/Web"])
    run = window.scripts.run = ScriptRun(script, display.guide)
    run.next()
    press(qtbot, window, "Start")
    qtbot.waitUntil(lambda: len(seen) == 5, timeout=20_000)
    (modules, links), *others = seen
    assert len(modules) == links == 13
    assert others == [([n], 1) for n in ["Component:Mod/PartDesign", *CORE]]
    assert window.graph_widget.selected_ids() == ["Component:Mod/Web"]
    press(qtbot, window, "Next")
    assert seen[-1] == ([], 0) and run.ended == "Finished"
    qtbot.waitUntil(lambda: not layer.isVisible())


def test_the_example_passes_as_a_test(qtbot, tmp_path):
    changes, checkouts = make_example(tmp_path / "example")
    window = play_pen(changes, checkouts, GRAPH)
    qtbot.addWidget(window)
    window.show()
    window.open_source("demo")
    run = run_test(window, load_script(SCRIPT))
    assert run.ended == "Finished" and run.strip().says == "Finished: 1 passed"
