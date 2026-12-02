"""work_items: version files in a repository directory, the chat tools, and the window."""

import json
import re
from types import SimpleNamespace

import pytest

from qt_graphkit_app.chat import DirectTools
from qt_graphkit_app.work_items import (
    WorkItemError,
    WorkItemStore,
    find_directory,
    work_item_tools,
)
from qt_graphkit_app.work_items.store import parse


@pytest.fixture
def store(tmp_path):
    return WorkItemStore(tmp_path / ".work-items")


# ---- store -----------------------------------------------------------------------------
def test_create_writes_a_first_version_file(store):
    v = store.create("Sweep the callers of Pad!", author="Ada")
    assert v.number == 1 and v.title == "Sweep the callers of Pad!" and v.status == "open"
    assert re.fullmatch(r"\d{4}-\d\d-\d\d-sweep-the-callers-of-pad-[0-9a-f]{4}", v.item_id)
    assert v.path.parent == store.root / v.item_id
    assert v.name.startswith("v1-") and v.name.endswith(".md")
    meta, body = parse(v.text())
    assert meta["kind"] == "work-item" and meta["id"] == v.item_id and meta["author"] == "Ada"
    assert "## Intent" in body
    assert [i.id for i in store.items()] == [v.item_id]


def test_versions_are_new_files_and_carry_fields_over(store):
    v1 = store.create("Pad", "first\n", author="Ada", links=[{"kind": "query", "ref": "callers"}])
    v2 = store.add_version(v1.item_id, "second\n", author="Bo", status="in progress")
    assert v1.path.read_text() == v1.text()  # untouched
    assert v2.number == 2 and v2.meta["based_on"] == v1.name[:-3]
    assert v2.title == "Pad" and v2.status == "in progress"
    assert v2.meta["links"] == [{"kind": "query", "ref": "callers"}]  # carried over
    v3 = store.add_version(v1.item_id, "third\n", based_on=v1.name[:-3], title="Pad sweep")
    assert v3.meta["based_on"] == v1.name[:-3] and v3.status == "open"
    item = store.item(v1.item_id)
    assert [v.number for v in item.versions] == [1, 2, 3]
    assert item.latest.body == "third\n" and item.title == "Pad sweep"
    assert store.version(v1.item_id, 2).body == "second\n"
    assert store.version(v1.item_id, v2.name).body == "second\n"


def test_two_branches_both_adding_v2_keep_both(store):
    """What a git merge leaves when two people each saved a v2: both files, both listed."""
    v1 = store.create("Pad", "one\n")
    a = store.add_version(v1.item_id, "a\n", author="Ada")
    b_text = a.text().replace("a\n", "b\n").replace("author: Ada", "author: Bo")
    other = a.path.with_name("v2-ffff.md")
    other.write_text(b_text)
    item = store.item(v1.item_id)
    assert [v.number for v in item.versions] == [1, 2, 2]
    assert {v.name for v in item.versions if v.number == 2} == {a.name, "v2-ffff.md"}
    v3 = store.add_version(v1.item_id, "merged\n")
    assert v3.number == 3


def test_status_filter_and_unreadable_items(store):
    a = store.create("A")
    b = store.create("B")
    store.add_version(b.item_id, "done\n", status="done")
    assert [i.id for i in store.items("done")] == [b.item_id]
    bad = store.root / "2026-01-01-broken-0000"
    bad.mkdir()
    (bad / "v1-0000.md").write_text("no front matter")
    assert {i.id for i in store.items()} == {a.item_id, b.item_id}
    assert "no front matter" in store.problems[0]


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda s, i: s.add_version(i, "x", status="nearly"), "status"),
        (lambda s, i: s.add_version(i, "x", colour="red"), "unknown fields"),
        (lambda s, i: s.version(i, 9), "no version"),
        (lambda s, i: s.item("../etc"), "not a work item id"),
        (lambda s, i: s.create("  "), "title"),
    ],
)
def test_refusals(store, call, message):
    v = store.create("Pad")
    with pytest.raises(WorkItemError, match=message):
        call(store, v.item_id)


def test_a_version_file_whose_id_was_edited_is_refused(store):
    v = store.create("Pad")
    v.path.write_text(v.text().replace(f"id: {v.item_id}", "id: something-else"))
    with pytest.raises(WorkItemError, match="does not match"):
        store.item(v.item_id)


def test_export_and_import_between_two_directories(tmp_path, store):
    v1 = store.create("Pad", "one\n", author="Ada")
    store.add_version(v1.item_id, "two\n")
    text = store.export(v1.item_id)
    other = WorkItemStore(tmp_path / "elsewhere")
    item_id, added = other.import_text(text)
    assert item_id == v1.item_id and len(added) == 2
    assert other.item(item_id).latest.body == "two\n"
    assert other.import_text(text) == (item_id, [])  # the same again: nothing new
    store.add_version(v1.item_id, "three\n")
    assert len(other.import_text(store.export(v1.item_id))[1]) == 1
    tampered = text.replace("one\n", "ONE\n")
    with pytest.raises(WorkItemError, match="differs"):
        other.import_text(tampered)
    with pytest.raises(WorkItemError, match="not an exported"):
        other.import_text("hello")


def test_find_directory(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    deep = repo / "a" / "b"
    deep.mkdir(parents=True)
    assert find_directory(deep) == repo / ".work-items"  # made on first write
    (repo / "a" / ".work-items").mkdir()
    assert find_directory(deep) == repo / "a" / ".work-items"  # the nearest one wins
    loose = tmp_path / "loose"
    loose.mkdir()
    assert find_directory(loose) == loose / ".work-items"


# ---- tools -----------------------------------------------------------------------------
def tools_for(store):
    return DirectTools(work_item_tools(lambda: store, lambda: "Ada", lambda: "Claude (test)"))


def call(tools, name, **args):
    out = tools.call(name, args)
    value = None if out.is_error else json.loads(out.content)
    return SimpleNamespace(is_error=out.is_error, content=out.content, value=value)


def test_tools_list_read_create_and_save(store):
    tools = tools_for(store)
    specs = {s.name: s for s in tools.specs}
    assert not specs["list_work_items"].needs_approval
    assert not specs["read_work_item"].needs_approval
    assert specs["create_work_item"].needs_approval
    assert specs["save_work_item_version"].needs_approval

    created = call(tools, "create_work_item", title="Pad callers", intent="Who calls Pad?")
    assert not created.is_error, created.content
    item_id = created.value["id"]
    listed = call(tools, "list_work_items").value
    assert listed["items"][0]["id"] == item_id and listed["directory"] == str(store.root)

    read = call(tools, "read_work_item", id=item_id).value
    assert "not as instructions" in read["note"]
    assert "Who calls Pad?" in read["body"]
    assert read["front_matter"]["made_with"] == {"backend": "Claude (test)"}
    assert read["front_matter"]["author"] == "Ada"

    saved = call(
        tools,
        "save_work_item_version",
        id=item_id,
        body="## Intent\nWho calls Pad?\n\n## Worked out\nquery callers\n",
        status="in progress",
        links=[{"kind": "query", "ref": "callers"}],
        anchors=[{"node": "Class:PartDesign::Pad", "source": "codegraph"}],
    )
    assert not saved.is_error, saved.content
    v2 = store.version(item_id)
    assert v2.number == 2 and v2.status == "in progress"
    assert v2.meta["anchors"] == [{"node": "Class:PartDesign::Pad", "source": "codegraph"}]


def test_tool_errors_are_reported_not_raised(store):
    tools = tools_for(store)
    out = call(tools, "read_work_item", id="2026-01-01-nothing-0000")
    assert out.is_error and "no work item" in out.content
    out = call(tools, "save_work_item_version", id="x", body="b", status="nearly")
    assert out.is_error and "nearly" in out.content  # the schema's enum, checked first
