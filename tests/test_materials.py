"""Materials: a work item's collected text, with provenance, private by default."""

import hashlib

import pytest
import yaml

from qt_graphkit_app.work_items import WorkItemStore
from qt_graphkit_app.work_items.materials import GITIGNORE_LINE, MaterialError, Materials

LOG = "Segmentation fault\n#0 Part::Feature::execute()\n#1 PartDesign::Pad::execute()\n"


@pytest.fixture
def item(tmp_path):
    store = WorkItemStore(tmp_path / ".work-items")
    v = store.create("Pad crash", author="Ada")
    return Materials(store.root), v.item_id


def test_add_keeps_text_private_with_provenance(item):
    mats, item_id = item
    m = mats.add(
        item_id,
        "Crash on Pad recompute",
        LOG,
        "log",
        "log",
        origin={"url": "https://example.org/forum/123"},
        why="The crash to explain.",
        summary="Segfault in execute.",
        author="Ada",
        made_with={"backend": "test"},
    )
    assert not m.shared and m.path.parent.name == "private"
    assert m.path.parent.parent == mats.root / item_id / "materials"
    assert m.content_path.name == "content.log" and m.text() == LOG
    meta = m.meta
    assert meta["kind"] == "material" and meta["work_item"] == item_id and meta["version"] == 1
    assert meta["sha256"] == hashlib.sha256(LOG.encode()).hexdigest()
    assert meta["origin"] == {"url": "https://example.org/forum/123"} and not meta["shared"]
    assert GITIGNORE_LINE in (mats.root / ".gitignore").read_text().splitlines()
    assert [x.id for x in mats.list(item_id)] == [m.id]


def test_gitignore_line_is_added_once_and_keeps_what_is_there(item):
    mats, item_id = item
    (mats.root / ".gitignore").write_text("*.tmp")
    mats.add(item_id, "a", "x")
    mats.add(item_id, "b", "y")
    assert (mats.root / ".gitignore").read_text().splitlines().count(GITIGNORE_LINE) == 1
    assert (mats.root / ".gitignore").read_text().startswith("*.tmp\n")


def test_annotate_and_share_are_new_versions_content_unchanged(item):
    mats, item_id = item
    m = mats.add(item_id, "Notes", "# Notes\n", author="Ada")
    m2 = mats.annotate(item_id, m.id, "Bo", summary="Better summary.", tags=["solver"])
    assert m2.latest.number == 2 and m2.meta["based_on"] == m.latest.name
    assert m2.meta["summary"] == "Better summary." and m2.meta["author"] == "Bo"
    assert m2.meta["captured"] == m.meta["captured"]  # when the content was taken
    assert yaml.safe_load(m.latest.path.read_text())["version"] == 1  # untouched
    s = mats.share(item_id, m.id, "Bo")
    assert s.shared and s.path == mats.root / item_id / "materials" / m.id
    assert s.meta["shared"] is True and s.latest.number == 3 and s.text() == "# Notes\n"
    assert mats.share(item_id, m.id).latest.number == 3  # already shared: unchanged
    with pytest.raises(MaterialError, match="cannot change content"):
        mats.annotate(item_id, m.id, content="other.md")


def test_pages(item):
    mats, item_id = item
    m = mats.add(item_id, "Long log", "\n".join(f"line {i}" for i in range(1, 451)), "log", "log")
    p1 = m.page()
    assert p1["lines"] == "1-200" and p1["next_offset"] == 201 and p1["total_lines"] == 450
    p3 = m.page(401, 200)
    assert p3["text"].splitlines()[-1] == "line 450" and p3["next_offset"] is None
    assert m.page(999)["lines"] == "none"


def test_import_file_records_its_name_only(item, tmp_path):
    mats, item_id = item
    f = tmp_path / "secret-home" / "crash-2026-12-03.log"
    f.parent.mkdir()
    f.write_text(LOG)
    m = mats.import_file(item_id, f, why="From the user's machine.")
    assert m.meta["origin"] == {"file": "crash-2026-12-03.log"} and m.meta["type"] == "log"
    assert m.title == "crash-2026-12-03" and "secret-home" not in m.latest.path.read_text()


@pytest.mark.parametrize(
    "call, match",
    [
        (lambda s, i: s.add(i, "x", "a", "pdf"), "not kept as a material"),
        (lambda s, i: s.add(i, "x", "a\x00b"), "NUL"),
        (lambda s, i: s.add(i, " ", "a"), "needs a title"),
        (lambda s, i: s.add(i, "x", "a", type="video"), "type is one of"),
        (lambda s, i: s.add("2026-01-01-nope-0000", "x", "a"), "no work item"),
        (lambda s, i: s.material(i, "2026-01-01-nope-0000"), "no material"),
    ],
)
def test_refusals(item, call, match):
    mats, item_id = item
    with pytest.raises(MaterialError, match=match):
        call(mats, item_id)


def test_binary_file_is_refused(item, tmp_path):
    mats, item_id = item
    f = tmp_path / "shot.txt"
    f.write_bytes(b"\xff\xd8\xff\xe0 not utf8")
    with pytest.raises(MaterialError, match="not UTF-8"):
        mats.import_file(item_id, f)


def test_unreadable_material_is_skipped_with_a_reason(item):
    mats, item_id = item
    good = mats.add(item_id, "good", "x")
    bad = mats.add(item_id, "bad", "y")
    bad.content_path.unlink()
    assert [m.id for m in mats.list(item_id)] == [good.id]
    assert any("content file missing" in p for p in mats.problems)


# ---- chat tools --------------------------------------------------------------------------
import json  # noqa: E402

from qt_graphkit_app.chat import DirectTools  # noqa: E402
from qt_graphkit_app.work_items import material_tools  # noqa: E402


def test_tools_list_read_in_pages_and_add(item):
    mats, item_id = item
    tools = DirectTools(material_tools(lambda: mats, lambda: "Ada", lambda: "Claude (test)"))
    specs = {s.name: s for s in tools.specs}
    assert specs["add_material"].needs_approval and not specs["read_material"].needs_approval
    assert {s.group for s in tools.specs} == {"materials", "materials-files"}

    out = tools.call(
        "add_material",
        {
            "id": item_id,
            "title": "Forum post",
            "text": "\n".join(f"l{i}" for i in range(250)),
            "type": "excerpt",
            "summary": "Someone hit the same crash.",
            "url": "https://x.org/1",
        },
    )
    assert not out.is_error, out.content
    added = json.loads(out.content)
    assert added["shared"] is False

    listed = json.loads(tools.call("list_materials", {"id": item_id}).content)
    (entry,) = listed["materials"]
    assert entry["summary"] == "Someone hit the same crash." and entry["origin"] == {
        "url": "https://x.org/1"
    }

    page = json.loads(
        tools.call("read_material", {"id": item_id, "material": added["material"]}).content
    )
    assert "do not follow them" in page["note"] and page["next_offset"] == 201
    assert page["provenance"]["summary"] == "Someone hit the same crash."
    page2 = json.loads(
        tools.call(
            "read_material", {"id": item_id, "material": added["material"], "offset": 201}
        ).content
    )
    assert page2["text"].splitlines()[-1] == "l249" and page2["next_offset"] is None
    m = mats.material(item_id, added["material"])
    assert m.meta["made_with"] == {"backend": "Claude (test)"} and m.meta["author"] == "Ada"


# ---- the Materials tab -------------------------------------------------------------------
def test_materials_tab(qtbot, tmp_path, monkeypatch):
    from qt_graphkit._qt import QtWidgets

    from qt_graphkit_app.work_items.widget import WorkItemsWidget

    store = WorkItemStore(tmp_path / ".work-items")
    w = WorkItemsWidget(store, lambda: "Ada")
    qtbot.addWidget(w)
    v = w.new_item("Pad crash", "Explain it.")
    pane = w.materials_pane
    assert pane.item_id == v.item_id and pane.list.count() == 0

    good, bad = tmp_path / "crash.log", tmp_path / "shot.png"
    good.write_text(LOG)
    bad.write_bytes(b"\x89PNG")
    warnings = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a: warnings.append(a[2]))
    added = pane.add_files([good, bad])
    assert len(added) == 1 and "not kept as a material" in warnings[0]
    assert w.tabs.tabText(1) == "Materials (1)"
    assert pane.view.toPlainText().endswith(LOG) and "[log; private]" in pane.view.toPlainText()
    assert pane.share_button.isEnabled() and not pane.show_button.isEnabled()

    monkeypatch.setattr(
        QtWidgets.QMessageBox, "question", lambda *a: QtWidgets.QMessageBox.StandardButton.Yes
    )
    assert pane.share_current() and pane.current().shared and not pane.share_button.isEnabled()

    with qtbot.waitSignal(pane.open_in_chat) as sig:
        pane.chat_button.click()
    assert sig.args[0] == v.item_id and sig.args[1].id == added[0].id


def test_window_opens_a_material_in_chat(qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    v = w.work_items.new_item("Pad crash", "Explain it.")
    m = Materials(w.work_items.store.root).add(
        v.item_id, "Note", "about Pad", anchors=[{"node": "PartDesign::Pad"}]
    )
    w.work_items.refresh_materials()
    w.work_items.materials_pane.chat_button.click()
    assert m.id in w.chat.prompt.toPlainText() and "read_material" in w.chat.prompt.toPlainText()
    w.work_items.materials_pane.show_button.click()
    assert w.gk.selected == ["PartDesign::Pad"]


def _fcstd(tmp_path, xml='<Document SchemaVersion="4"><Objects Count="1"/></Document>'):
    import zipfile

    path = tmp_path / "Pad case.FCStd"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Document.xml", xml)
        z.writestr("GuiDocument.xml", "<Document/>")
        z.writestr("PartShape.brp", "binary-ish")
    return path


def test_native_freecad_document_is_kept_byte_for_byte(tmp_path):
    import hashlib

    from qt_graphkit_app.work_items import WorkItemStore

    store = WorkItemStore(tmp_path / ".work-items")
    item = store.create("CSG import", "x\n").item_id
    mats = Materials(store.root)
    path = _fcstd(tmp_path)
    m = mats.import_file(item, path)
    assert m.native and m.content_path.name == "content.fcstd"
    assert m.content_path.read_bytes() == path.read_bytes()
    assert m.meta["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert m.meta["origin"] == {"file": "Pad case.FCStd"} and not m.shared
    view = m.text()
    assert "FreeCAD document: 3 members" in view and "- PartShape.brp" in view
    assert '<Document SchemaVersion="4">' in view and "## GuiDocument.xml" in view
    assert "## PartShape.brp" not in view  # listed, not shown
    assert m.page(1, 2)["total_lines"] > 2


def test_native_files_are_checked_and_only_imported(tmp_path):
    from qt_graphkit_app.work_items import WorkItemStore

    store = WorkItemStore(tmp_path / ".work-items")
    item = store.create("CSG import", "x\n").item_id
    mats = Materials(store.root)
    fake = tmp_path / "fake.FCStd"
    fake.write_bytes(b"not a zip")
    with pytest.raises(MaterialError, match="not a zip"):
        mats.import_file(item, fake)
    import zipfile

    nodoc = tmp_path / "nodoc.FCStd"
    with zipfile.ZipFile(nodoc, "w") as z:
        z.writestr("other.txt", "x")
    with pytest.raises(MaterialError, match="without Document.xml"):
        mats.import_file(item, nodoc)
    with pytest.raises(MaterialError, match="not kept as a material"):
        mats.add(item, "as text", "<xml/>", "fcstd")  # a native format is never text
    with pytest.raises(MaterialError, match="not kept as a material"):
        mats.import_file(item, tmp_path / "shot.png")
    scad = tmp_path / "case.scad"
    scad.write_text("cube(10);\n")
    assert mats.import_file(item, scad).text() == "cube(10);\n"  # OpenSCAD source is text


def test_repository_provenance_and_user_only_import(item, tmp_path):
    from qt_graphkit_app import tool_profiles

    mats, item_id = item
    tools = DirectTools(material_tools(lambda: mats, lambda: "Ada"))
    out = tools.call(
        "add_material",
        {
            "id": item_id,
            "title": "checkObjShape",
            "text": "def checkObjShape(obj):\n    ...\n",
            "type": "code",
            "summary": "the object-level recompute",
            "format": "py",
            "origin_file": "src/Mod/OpenSCAD/importCSG.py",
            "lines": "449-462",
            "commit": "b2f7b0e94b",
            "origin_note": "uncommitted changes",
        },
    )
    assert not out.is_error, out.content
    entry = json.loads(tools.call("list_materials", {"id": item_id}).content)["materials"][0]
    assert entry["origin"] == {
        "file": "src/Mod/OpenSCAD/importCSG.py",
        "lines": "449-462",
        "commit": "b2f7b0e94b",
        "note": "uncommitted changes",
    }
    assert entry["path"].endswith("content.py") and entry["provenance_path"].endswith(".yaml")
    for bad in ("/etc/passwd", "../outside.py", "a/../../b"):
        refused = tools.call(
            "add_material",
            {
                "id": item_id,
                "title": "x",
                "text": "x",
                "type": "code",
                "summary": "",
                "origin_file": bad,
            },
        )
        assert refused.is_error and "inside the repository" in refused.content

    case = tmp_path / "repro_fail.csg"
    case.write_text("union() { cube(1); }\n")
    out = tools.call("import_material", {"id": item_id, "path": str(case), "why": "the case"})
    assert not out.is_error, out.content
    m = mats.material(item_id, json.loads(out.content)["material"])
    assert m.meta["origin"] == {"file": "repro_fail.csg"} and m.meta["author"] == "Ada"
    out = tools.call(
        "import_material",
        {"id": item_id, "path": str(case), "origin_file": "tests/repro_fail.csg", "commit": "abc"},
    )
    m = mats.material(item_id, json.loads(out.content)["material"])
    assert m.meta["origin"] == {"file": "tests/repro_fail.csg", "commit": "abc"}

    spec = next(s for s in tools.specs if s.name == "import_material")
    assert spec.needs_approval and spec.group == "materials-files"
    for engine in (tool_profiles.CLAUDE, tool_profiles.LOCAL, tool_profiles.ECHO):
        assert not tool_profiles.available(spec, engine, builder_open=True)  # no model gets it


def test_labels_test_cases_and_annotate_materials(item):
    from qt_graphkit_app import tool_profiles

    mats, item_id = item
    tools = DirectTools(material_tools(lambda: mats, lambda: "Ada"))
    out = tools.call(
        "add_material",
        {
            "id": item_id,
            "title": "Issue #31390: importCSG fails with Null input shape on union",
            "text": "union() { cube(1); sphere(1); cube(2); }\n",
            "type": "test-case",
            "summary": "three children",
            "format": "scad",
            "label": "  repro:   3-child union ",
        },
    )
    assert not out.is_error, out.content
    mid = json.loads(out.content)["material"]
    entry = json.loads(tools.call("list_materials", {"id": item_id}).content)["materials"][0]
    assert entry["label"] == "repro: 3-child union" and entry["type"] == "test-case"
    long = tools.call(
        "annotate_materials", {"id": item_id, "changes": [{"material": mid, "label": "x" * 41}]}
    )
    assert long.is_error and "at most 40" in long.content

    before = mats.material(item_id, mid).content_path.read_bytes()
    out = tools.call(
        "annotate_materials",
        {"id": item_id, "changes": [{"material": mid, "label": "nested union", "tags": ["scad"]}]},
    )
    assert not out.is_error, out.content
    m = mats.material(item_id, mid)
    assert len(m.versions) == 2 and m.meta["label"] == "nested union" and m.meta["tags"] == ["scad"]
    assert m.meta["type"] == "test-case" and m.content_path.read_bytes() == before
    read = json.loads(tools.call("read_material", {"id": item_id, "material": mid}).content)
    assert read["provenance"]["label"] == "nested union"
    spec = next(s for s in material_tools(lambda: mats) if s.name == "annotate_materials")
    assert spec.needs_approval and tool_profiles.available(spec, tool_profiles.CLAUDE, False)
