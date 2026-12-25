"""Arrangement in the Explorer's Frontiers (qt-graphkit D70, D82): the choices, the window, the
switch in the settings, the example script, and a model asking through the arrangement tools."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from graphkit_core.arrangement import FLAT, MELD, MODEL, STACK

from qt_graphkit_app.frontiers import frontiers
from qt_graphkit_app.main import MainWindow

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def window(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    return w


def _texts(window):
    found = next(f for f in frontiers(window) if f.key == "arrangement")
    return [c.label for c in found.choices]


def test_frontiers_offers_the_arrangements(window):
    texts = _texts(window)
    assert "Stack in space" in texts and "Meld two layers, woven" in texts


def test_stack_is_absent_when_switched_off(window):
    window.apply_settings(replace(window.settings, arrangements_space=False))
    assert "Stack in space" not in _texts(window)
    window.apply_settings(replace(window.settings, arrangements_space=True))
    assert "Stack in space" in _texts(window)


def test_a_choice_arranges_the_window(window, qtbot):
    window.apply_settings(replace(window.settings, arrangements_space=False))
    foot = window.explorer_foot
    assert foot.act("choose-frontier", ("arrangement", "meld-woven"))
    w = window.arrangements.window
    assert w is not None and w.isVisible()
    shown = w.view.arranger.shown
    assert shown.kind == MELD and shown.style == "woven"
    assert ("meld-woven", "Meld two layers, woven", True) in window.arrangements.offered()
    w.layer.setCurrentText("schema")
    foot.act("choose-frontier", ("arrangement", "flat"))
    assert w.view.arranger.shown.kind == FLAT
    assert w.view.arranger.shown.depths == (w.view.layered.depth("schema"),)


def test_a_model_asks_through_the_tools_and_is_logged(window):
    window.apply_settings(replace(window.settings, arrangements_space=False))
    out = window.toolbox.call("set_arrangement", {"arrangement": "stack"})
    assert not out.is_error, out.content
    result = json.loads(out.content)
    assert result["arrangement"] == FLAT and "switched off" in result["reason"]
    arranger = window.arrangements.window.view.arranger
    assert arranger.log[-1].by == MODEL
    out = window.toolbox.call("describe_arrangement", {})
    assert STACK not in json.loads(out.content)["available"]
    assert "asked by a model" in window.statusBar().currentMessage()


def test_switching_off_with_a_window_open_shows_flat(window):
    w = window.arrangements.show()
    if w.view.planes is None:
        pytest.skip(f"no planes here: {w.view.planes_reason}")
    assert w.view.arranger.shown.kind == STACK
    window.apply_settings(replace(window.settings, arrangements_space=False))
    assert w.view.arranger.shown.kind == FLAT


def test_the_example_script_opens_the_chain_woven(window):
    window.run_script(EXAMPLES / "arrangements" / "arrangements.py")
    w = window.arrangements.window
    assert w is not None
    assert w.view.layered.layers[0] == "presentation" and len(w.view.layered.elements) == 46
    assert w.view.arranger.shown.style == "woven"
    assert len(w.view.flat.graph.nodes) == 8
