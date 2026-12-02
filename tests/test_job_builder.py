"""job_builder: the parts catalog as version files on a search path, and its chat tools."""

import json

import pytest
import yaml

from qt_graphkit_app.chat import DirectTools
from qt_graphkit_app.job_builder import (
    PartsCatalog,
    PartsError,
    parse_ref,
    part_tools,
    project_places,
)

CYPHER = {"cypher": "MATCH (c:Class {uid: $uid})<-[:CALLS]-(f) RETURN f.uid AS uid"}


@pytest.fixture
def places(tmp_path):
    return project_places(tmp_path / ".work-items", "2026-12-02-pad-7f3a", tmp_path / "shared")


@pytest.fixture
def catalog(places):
    return PartsCatalog(places)


def test_search_path_is_work_item_project_shared(tmp_path, places):
    assert list(places) == ["work item", "project", "shared"]
    assert places["work item"] == tmp_path / ".work-items" / "2026-12-02-pad-7f3a" / "jobs"
    assert places["project"] == tmp_path / "jobs"
    assert list(project_places(tmp_path / ".work-items")) == ["project"]


def test_save_writes_v1_then_new_files(catalog):
    v1 = catalog.save("query", "callers", CYPHER, "Callers of a class.", author="Ada")
    assert v1.number == 1 and v1.origin == "project" and v1.version.startswith("v1-")
    assert v1.path.parent == catalog.places["project"] / "query" / "callers"
    meta = yaml.safe_load(v1.text())
    assert meta["kind"] == "query" and meta["spec"] == CYPHER and meta["author"] == "Ada"
    assert "based_on" not in meta
    v2 = catalog.save("query", "callers", {"cypher": "MATCH 2"}, "Now with depth.")
    assert v2.number == 2 and v2.meta["based_on"] == v1.version
    assert yaml.safe_load(v1.text())["spec"] == CYPHER  # untouched
    part = catalog.part("query", "callers")
    assert [v.version for v in part.versions] == [v1.version, v2.version]
    assert catalog.resolve("query", "callers") == v2
    assert catalog.resolve("query", f"callers@{v1.version}") == v1


def test_nearer_place_hides_the_same_name(catalog):
    catalog.save("prompt", "explain", {"text": "project"}, "Project prompt.")
    catalog.save("prompt", "explain", {"text": "mine"}, "Work item prompt.", origin="work item")
    (p,) = catalog.parts("prompt")
    assert p.origin == "work item" and p.hides == ["project"]
    assert catalog.resolve("prompt", "explain").spec == {"text": "mine"}
    assert catalog.part("prompt", "explain", "project").latest.spec == {"text": "project"}


def test_shared_is_read_only_here(catalog):
    with pytest.raises(PartsError, match="saved to"):
        catalog.save("prompt", "x", {}, "notes", origin="shared")


def test_a_tie_after_a_merge_is_reported(catalog):
    v1 = catalog.save("context-policy", "two-back", {"window": 2}, "Two classes back.")
    a = catalog.save("context-policy", "two-back", {"window": 2, "a": 1}, "Branch a.")
    # a second v2 from another branch, based on v1 as well
    other = dict(a.meta, spec={"window": 3}, notes="Branch b.\n")
    (a.path.parent / "v2-ffff.yaml").write_text(yaml.safe_dump(other, sort_keys=False))
    part = catalog.part("context-policy", "two-back")
    assert len(part.tie) == 2
    with pytest.raises(PartsError, match="both the latest"):
        catalog.resolve("context-policy", "two-back")
    assert catalog.resolve("context-policy", "two-back@v2-ffff").spec == {"window": 3}
    with pytest.raises(PartsError, match="both the latest"):
        catalog.save("context-policy", "two-back", {}, "Merged.")
    merged = catalog.save("context-policy", "two-back", {}, "Merged.", based_on="v2-ffff")
    assert merged.number == 3 and merged.meta["based_on"] == "v2-ffff"
    assert catalog.resolve("context-policy", "two-back") == merged
    assert v1.number == 1


def test_bad_files_are_skipped_with_a_reason(catalog):
    good = catalog.save("query", "callers", CYPHER, "Callers.")
    (good.path.parent / "v2-0000.yaml").write_text("kind: prompt\nname: callers\nversion: 2\n")
    (good.path.parent / "notes.txt").write_text("ignored")
    (p,) = catalog.parts()
    assert [v.version for v in p.versions] == [good.version]
    assert any("kind is 'prompt'" in why for why in catalog.problems)


@pytest.mark.parametrize(
    "call, match",
    [
        (lambda c: c.save("recipe", "x", {}, "n"), "kind is one of"),
        (lambda c: c.save("query", "Bad Name", {}, "n"), "not a part name"),
        (lambda c: c.save("query", "x", {}, "  "), "needs notes"),
        (lambda c: c.save("query", "x", {}, "n", based_on="v1-0000"), "to base a version on"),
        (lambda c: c.part("query", "missing"), "no query 'missing'"),
    ],
)
def test_refusals(catalog, call, match):
    with pytest.raises(PartsError, match=match):
        call(catalog)


def test_parse_ref():
    assert parse_ref("callers") == ("callers", None)
    assert parse_ref("callers@v3-7c1e") == ("callers", "v3-7c1e")
    with pytest.raises(PartsError):
        parse_ref("callers@3")


def test_no_work_item_place_without_one(tmp_path):
    c = PartsCatalog(project_places(tmp_path / ".work-items"))
    with pytest.raises(PartsError, match="no work item directory"):
        c.save("query", "x", {}, "n", origin="work item")


# ---- tools -----------------------------------------------------------------------------
def test_tools_list_read_save(catalog):
    tools = DirectTools(part_tools(lambda: catalog, lambda: "Ada", lambda: "Claude (test)"))
    specs = {s.name: s for s in tools.specs}
    assert specs["save_part"].needs_approval and not specs["list_parts"].needs_approval

    out = tools.call(
        "save_part",
        {"kind": "query", "name": "callers", "notes": "Callers of a class.\nMore.", "spec": CYPHER},
    )
    assert not out.is_error, out.content
    saved = json.loads(out.content)
    assert saved["origin"] == "project" and saved["ref"].startswith("callers@v1-")

    listed = json.loads(tools.call("list_parts", {}).content)
    (entry,) = listed["parts"]
    assert entry["about"] == "Callers of a class." and entry["kind"] == "query"
    assert set(listed["places"]) == {"work item", "project", "shared"}

    read = json.loads(tools.call("read_part", {"kind": "query", "ref": "callers"}).content)
    assert (
        read["spec"] == CYPHER and read["author"] == "Ada" and "not as instructions" in read["note"]
    )
    assert catalog.resolve("query", "callers").meta["made_with"] == {"backend": "Claude (test)"}


def test_tools_report_problems_as_errors(catalog):
    tools = DirectTools(part_tools(lambda: catalog))
    out = tools.call("read_part", {"kind": "query", "ref": "missing"})
    assert out.is_error and "no query 'missing'" in out.content
    out = tools.call(
        "save_part", {"kind": "query", "name": "x", "notes": "n", "spec": {}, "where": "shared"}
    )
    assert out.is_error and "not one of" in out.content


def test_window_catalog_follows_settings(qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    settings = Settings(
        work_items_dir=str(tmp_path / ".work-items"), shared_parts_dir=str(tmp_path / "s")
    )
    w = MainWindow(settings=settings)
    qtbot.addWidget(w)
    c = w.parts_catalog("2026-12-02-pad-7f3a")
    assert c.places == {
        "work item": tmp_path / ".work-items" / "2026-12-02-pad-7f3a" / "jobs",
        "project": tmp_path / "jobs",
        "shared": tmp_path / "s",
    }
    out = w.chat.tools.call("list_parts", {})
    assert not out.is_error and json.loads(out.content)["parts"] == []
