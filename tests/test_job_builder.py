"""job_builder: the parts catalog as version files on a search path, and its chat tools."""

import json

import pytest
from graphkit_core.job_builder import (
    PartsCatalog,
    project_places,
)
from qt_graphkit._qt import Qt

CYPHER = {"cypher": "MATCH (c:Class {uid: $uid})<-[:CALLS]-(f) RETURN f.uid AS uid"}


@pytest.fixture
def catalog(places):
    return PartsCatalog(places)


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


from graphkit_core.job_builder.draft import JobDraft, save_job  # noqa: E402
from graphkit_core.work_items import WorkItemStore  # noqa: E402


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


def test_builder_opens_a_work_item_and_saves(qtbot, project):
    from graphkit_core.sources import QuerySpec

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


from graphkit_core.sources import QuerySpec  # noqa: E402

CALLERS = QuerySpec("callers", "Callers", ("symbol",), "Who calls a symbol.")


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
