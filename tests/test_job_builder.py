"""job_builder: the parts catalog as version files on a search path, and its chat tools."""

import json

import pytest
import yaml
from qt_graphkit._qt import Qt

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


# ---- draft and save --------------------------------------------------------------------
from qt_graphkit_app.job_builder.draft import JobDraft, save_job  # noqa: E402
from qt_graphkit_app.work_items import WorkItemStore  # noqa: E402


@pytest.fixture
def project(tmp_path):
    """A work item, and a catalog with a prompt and an output schema."""
    store = WorkItemStore(tmp_path / ".work-items")
    charter = store.create("Explain Pad's overrides", author="Ada")
    v = store.add_iteration(
        charter.item_id, "## Plan\n", "Ada", links=[{"kind": "query", "ref": "x"}]
    )
    catalog = PartsCatalog(project_places(store.root, v.item_id))
    prompt = catalog.save("prompt", "explain", {"text": "Explain."}, "Explains one method.")
    schema = catalog.save("output-schema", "finding", {"type": "object"}, "One finding.")
    return store, v, catalog, prompt, schema


def test_draft_steps_and_problems(project):
    _store, v, _catalog, prompt, schema = project
    d = JobDraft(v.item_id, v.ref)
    assert d.step_state("intent")[0] and not d.step_state("selection")[0]
    assert set(d.problems()) == {
        "no job name",
        "no targets chosen",
        "no prompt and no output schema",
    }
    d.name, d.source_query, d.source_params = "pad-overrides", "callers", {"symbol": "Pad"}
    d.prompt, d.output_schema = prompt.ref, schema.ref
    assert d.problems() == []
    assert d.step_state("traversal") == (True, "none: each target on its own")
    assert not d.step_state("dry-run")[0]  # waits for codegraph's runner
    spec = d.to_spec()
    assert spec["selection"] == {"source_query": {"name": "callers", "params": {"symbol": "Pad"}}}
    assert spec["prompt"] == prompt.ref and "traversal_plan" not in spec
    assert JobDraft.from_spec(d.name, spec) == d
    assert "+ Selection: source query callers" in d.describe()


def test_save_job_writes_the_job_and_a_linking_version(project):
    store, v, catalog, prompt, schema = project
    d = JobDraft(v.item_id, v.ref, "pad-overrides", "callers", {"symbol": "Pad"})
    d.prompt, d.output_schema = prompt.ref, schema.ref
    job, v2 = save_job(d, catalog, store, "First try.", "Ada", {"backend": "test"})
    assert job.origin == "work item" and job.kind == "job"
    assert job.path.is_relative_to(store.root / v.item_id / "jobs" / "job" / "pad-overrides")
    assert job.spec["work_item"] == {"id": v.item_id, "version": v.ref}
    assert v2.number == 2 and v2.body == v.body and v2.meta["based_on"] == v.ref
    assert v2.meta["links"] == [
        {"kind": "query", "ref": "x"},
        {"kind": "job", "ref": job.ref, "note": "job definition"},
    ]
    # saving again: a new job version, and the link moves to it
    job2, v3 = save_job(d, catalog, store, "Second try.", "Ada")
    assert job2.number == 2 and [x["ref"] for x in v3.meta["links"]] == ["x", job2.ref]


def test_save_job_refuses_without_writing(project):
    store, v, catalog, prompt, _schema = project
    d = JobDraft(v.item_id, v.ref, "pad-overrides", "callers")
    d.prompt, d.output_schema = prompt.ref, "finding@v9-0000"
    with pytest.raises(PartsError, match="no version v9-0000"):
        save_job(d, catalog, store, "notes")
    assert len(store.item(v.item_id).iterations) == 1
    assert not (store.root / v.item_id / "jobs" / "job").exists()


# ---- the builder window ----------------------------------------------------------------
def test_builder_opens_a_work_item_and_saves(qtbot, project):
    from qt_graphkit.sources import QuerySpec

    from qt_graphkit_app.job_builder.widget import JobBuilderWidget

    store, v, catalog, prompt, schema = project
    previews = []
    w = JobBuilderWidget(
        lambda item: PartsCatalog(project_places(store.root, item)),
        lambda: store,
        lambda: "Ada",
        named_queries=lambda: (QuerySpec("callers", "Callers", ("symbol",)),),
        preview=lambda name, params: previews.append((name, params)),
    )
    qtbot.addWidget(w)
    assert not w.save_button.isEnabled() and not w.ask_button.isEnabled()
    w.open(v)
    assert w.intent.toPlainText() == v.body
    assert w.steps.item(1).text().startswith("- 2.")  # selection missing

    w.source_query.setCurrentIndex(1)
    w.param_edits["symbol"].setText("Pad")
    assert w.run_preview() and previews == [("callers", {"symbol": "Pad"})]

    # a catalog part goes into its own step only
    w.steps.setCurrentRow(4)  # Task
    w.tree.setCurrentItem(_tree_item(w, "explain"))
    assert w.use_selected_part() and w.draft.prompt == prompt.ref
    w.steps.setCurrentRow(2)  # Traversal plan
    w.tree.setCurrentItem(_tree_item(w, "finding"))
    assert not w.use_selected_part() and "belongs in Task" in w.message.text()
    w.pickers["output-schema"].set_ref(schema.ref)

    w.name.setText("pad-overrides")
    assert w.steps.item(1).text().startswith("+ 2.") and w.save_button.isEnabled()
    assert "Explain Pad's overrides" in w.prompt_for_step("context")
    with qtbot.waitSignal(w.saved) as sig:
        assert w.save()
    job, v2 = sig.args
    assert job.spec["selection"]["source_query"]["params"] == {"symbol": "Pad"}
    assert w.draft.work_item_version == v2.ref
    assert w.message.text().startswith(f"Saved {job.ref}")


def _tree_item(w, name):
    found = w.tree.findItems(name, Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchRecursive, 0)
    assert found, name
    return found[0]


def test_window_opens_the_builder_from_work_items(qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    v = w.work_items.new_item("Pad sweep", "Find what calls Pad.")
    w.work_items.builder_button.click()
    assert w.job_builder.version == v and w.job_builder.draft.work_item == v.item_id
    assert w.job_builder.source_query.count() == 1  # the demo source has no named queries
    assert not w.job_builder.preview_button.isEnabled()
    assert w._builder_catalog().places["work item"] == tmp_path / ".work-items" / v.item_id / "jobs"
    w.job_builder.ask_button.click()
    assert "Pad sweep" in w.chat.prompt.toPlainText()


# ---- filling a step (the chat's fill_job_step) -----------------------------------------
from qt_graphkit.sources import QuerySpec  # noqa: E402

from qt_graphkit_app.job_builder.draft import fill  # noqa: E402
from qt_graphkit_app.job_builder.tools import draft_tools  # noqa: E402

CALLERS = QuerySpec("callers", "Callers", ("symbol",), "Who calls a symbol.")


def test_fill_pins_parts_and_checks_fields(project):
    _store, v, catalog, prompt, schema = project
    d = JobDraft(v.item_id, v.ref)
    d2, changed = fill(d, "task", {"prompt": "explain", "max_tokens": 8192}, catalog)
    assert d2.prompt == prompt.ref and d2.max_tokens == 8192 and d.prompt == ""  # a copy
    assert changed == ["prompt", "max_tokens"]
    d3, changed = fill(d2, "task", {"prompt": ""}, catalog)
    assert d3.prompt == "" and changed == ["prompt"]
    with pytest.raises(ValueError, match="step traversal takes traversal_plan, name, notes"):
        fill(d, "traversal", {"prompt": "explain"}, catalog)
    with pytest.raises(PartsError, match="no prompt 'missing'"):
        fill(d, "task", {"prompt": "missing"}, catalog)
    with pytest.raises(ValueError, match="max_tokens"):
        fill(d, "task", {"max_tokens": 10}, catalog)
    with pytest.raises(PartsError, match="not a part reference"):
        fill(d, "save", {"name": "Bad Name"}, catalog)


def test_fill_source_query_checks_the_source(project):
    _store, v, catalog, *_ = project
    d = JobDraft(v.item_id, v.ref)
    d2, _ = fill(
        d,
        "selection",
        {"source_query": "callers", "source_params": {"symbol": "Pad"}},
        catalog,
        [CALLERS],
    )
    assert (d2.source_query, d2.source_params) == ("callers", {"symbol": "Pad"})
    d3, _ = fill(d2, "selection", {"source_params": {"symbol": "Sketch"}}, catalog, [CALLERS])
    assert d3.source_params == {"symbol": "Sketch"}
    with pytest.raises(ValueError, match="no named query 'hotspots' .it has: callers"):
        fill(d, "selection", {"source_query": "hotspots"}, catalog, [CALLERS])
    with pytest.raises(ValueError, match="callers takes symbol"):
        fill(
            d,
            "selection",
            {"source_query": "callers", "source_params": {"depth": "2"}},
            catalog,
            [CALLERS],
        )
    d4, _ = fill(d3, "selection", {"source_query": ""}, catalog, [CALLERS])
    assert (d4.source_query, d4.source_params) == ("", {})


def test_draft_tools_read_and_fill(project):
    _store, v, catalog, prompt, schema = project
    state = {"draft": None, "shown": []}

    def apply(d, step):
        state["draft"] = d
        state["shown"].append(step)

    tools = DirectTools(
        draft_tools(lambda: state["draft"], apply, lambda: catalog, lambda: [CALLERS])
    )
    assert not any(s.needs_approval for s in tools.specs)
    out = tools.call("read_job_draft", {})
    assert out.is_error and "No work item is open" in out.content

    state["draft"] = JobDraft(v.item_id, v.ref)
    read = json.loads(tools.call("read_job_draft", {}).content)
    assert read["source_queries"][0] == {
        "name": "callers",
        "title": "Callers",
        "params": ["symbol"],
        "doc": "Who calls a symbol.",
    }
    assert [s["step"] for s in read["steps"]][:2] == ["intent", "selection"]
    assert read["step_part_kinds"]["task"] == ["prompt", "output-schema"]

    out = tools.call(
        "fill_job_step",
        {"step": "task", "prompt": "explain", "output_schema": "finding", "name": "pad-x"},
    )
    assert not out.is_error, out.content
    res = json.loads(out.content)
    assert res["ready"] and res["problems"] == ["no targets chosen"] and state["shown"] == ["task"]
    assert state["draft"].output_schema == schema.ref

    out = tools.call("fill_job_step", {"step": "context", "prompt": "explain"})
    assert out.is_error and "step context takes" in out.content
    out = tools.call("fill_job_step", {"step": "dry-run"})
    assert out.is_error and "not one of" in out.content


def test_chat_fills_the_builder_window(qtbot, tmp_path):
    from qt_graphkit_app.main import MainWindow
    from qt_graphkit_app.settings.store import Settings

    w = MainWindow(settings=Settings(work_items_dir=str(tmp_path / ".work-items")))
    qtbot.addWidget(w)
    w.open_source("demo")
    out = w.chat.tools.call("read_job_draft", {})
    assert out.is_error and "not offered" in out.content  # no work item in the builder

    v = w.work_items.new_item("Pad sweep", "Find what calls Pad.")
    w.work_items.builder_button.click()
    w._builder_catalog().save("prompt", "explain", {}, "Explains.")  # (save_part asks first)
    out = w.chat.tools.call(
        "fill_job_step",
        {"step": "task", "prompt": "explain", "thinking": True, "notes": "First go."},
    )
    assert not out.is_error, out.content
    b = w.job_builder
    assert b.steps.currentRow() == 4  # shows the Task step
    assert b.pickers["prompt"].ref().startswith("explain@v1-") and b.thinking.isChecked()
    assert b.notes.toPlainText() == "First go." and b.draft.notes == "First go."
    assert b.draft.work_item == v.item_id


# ---- reopening a saved job ---------------------------------------------------------------
def _builder(qtbot, store):
    from qt_graphkit_app.job_builder.widget import JobBuilderWidget

    w = JobBuilderWidget(
        lambda item: PartsCatalog(project_places(store.root, item)),
        lambda: store,
        named_queries=lambda: (CALLERS,),
    )
    qtbot.addWidget(w)
    return w


def _saved(qtbot, project):
    store, v, catalog, prompt, schema = project
    d = JobDraft(v.item_id, v.ref, "pad-overrides", "callers", {"symbol": "Pad"})
    d.prompt, d.output_schema, d.thinking = prompt.ref, schema.ref, True
    job, v2 = save_job(d, catalog, store, "First try.")
    return job, v2


def test_opening_a_work_item_reloads_its_linked_job(qtbot, project):
    store = project[0]
    job, v2 = _saved(qtbot, project)
    w = _builder(qtbot, store)
    w.open(v2)
    d = w.draft
    assert (d.name, d.source_query, d.source_params) == (
        "pad-overrides",
        "callers",
        {"symbol": "Pad"},
    )
    assert d.prompt == project[3].ref and d.thinking and d.notes == "First try."
    assert d.work_item_version == v2.ref and w.steps.currentRow() == 0
    assert w.job_base == ("pad-overrides", job.version)
    assert w.saved_jobs.ref() == job.ref and w.message.text().startswith(f"Opened {job.ref}")
    # saving again continues the job's versions
    w.max_tokens.setValue(8192)
    assert w.save()
    job2 = project[2].resolve("job", "pad-overrides")
    assert job2.number == 2 and job2.meta["based_on"] == job.version
    assert job2.spec["model"]["max_tokens"] == 8192


def test_reopening_an_older_version_bases_the_next_on_it(qtbot, project):
    store, v, catalog, *_ = project
    job1, _ = _saved(qtbot, project)
    w = _builder(qtbot, store)
    w.open(store.item(v.item_id).iteration)
    w.thinking.setChecked(False)
    assert w.save()  # v2, based on v1
    w.saved_jobs.set_ref(job1.ref)
    assert w.open_job() and w.steps.currentRow() == 7  # shows the summary
    assert w.draft.thinking and w.job_base == ("pad-overrides", job1.version)
    assert w.save()
    v3 = catalog.resolve("job", "pad-overrides")
    assert v3.number == 3 and v3.meta["based_on"] == job1.version


def test_a_project_job_is_reused_for_this_work_item(qtbot, project):
    store, v, catalog, prompt, schema = project
    spec = JobDraft("2026-01-01-other-0000", "v1-0000", "shared-job", "callers").to_spec()
    spec["prompt"], spec["output_schema"] = prompt.ref, schema.ref
    catalog.save("job", "shared-job", spec, "A project job.", origin="project")
    w = _builder(qtbot, store)
    w.open(v)
    assert w.draft.name == ""  # v links no job
    w.saved_jobs.set_ref(catalog.resolve("job", "shared-job").ref)
    assert w.open_job()
    assert w.draft.work_item == v.item_id and w.job_base is None
    assert "made for work item 2026-01-01-other-0000" in w.message.text()
    assert w.save()
    copy = catalog.part("job", "shared-job", "work item").latest
    assert copy.number == 1 and copy.spec["work_item"]["id"] == v.item_id


def test_a_job_that_cannot_be_read_is_reported(qtbot, project):
    store, v, catalog, *_ = project
    catalog.save("job", "broken", ["not", "a", "mapping"], "Broken.", origin="project")
    w = _builder(qtbot, store)
    w.open(v)
    assert not w.open_job("broken")
    assert "spec is not a mapping" in w.message.text()
    assert not w.open_job("missing") and "no job 'missing'" in w.message.text()


def test_a_reopened_source_query_the_source_lacks_is_kept(qtbot, project):
    from qt_graphkit_app.job_builder.widget import JobBuilderWidget

    store = project[0]
    _job, v2 = _saved(qtbot, project)
    w = JobBuilderWidget(
        lambda item: PartsCatalog(project_places(store.root, item)),
        lambda: store,
        named_queries=lambda: (),  # this source has no "callers"
        preview=lambda *_: None,
    )
    qtbot.addWidget(w)
    w.open(v2)
    assert (w.draft.source_query, w.draft.source_params) == ("callers", {"symbol": "Pad"})
    assert "not in this source" in w.source_query.currentText()
    assert not w.preview_button.isEnabled() and w.param_edits["symbol"].text() == "Pad"
    assert w.save()
    job = project[2].resolve("job", "pad-overrides")
    assert job.spec["selection"]["source_query"] == {"name": "callers", "params": {"symbol": "Pad"}}
