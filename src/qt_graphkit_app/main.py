"""Main window: GraphWidget (scene, property panel, status), Source and View menus, and a Python
console whose ``gk`` drives the same widget the user sees.

    qt-graphkit-app [--source demo|<configured>] [--script examples/expand_callers.py]
                    [--config ~/.config/qt-graphkit-app/sources.toml]
"""

# ruff: noqa: I001  (qt_graphkit._qt must load before pyqtgraph so both pick PySide6)
from __future__ import annotations

import argparse
import dataclasses
import getpass
import json
import os
import runpy
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import qt_graphkit
from qt_graphkit import _qt, api
from qt_graphkit._qt import Qt, QtCore, QtGui, QtWidgets
from qt_graphkit.api import Graphkit
from qt_graphkit.widgets import (
    GraphWidget,
    BackstageWindow,
    CaptureBar,
    MPanels,
    UnfoldingBody,
    ZoomControls,
)
from qt_graphkit.widgets.capture import add_targets as add_capture_targets
from qt_graphkit.widgets.receding import switches_sheet

from pyqtgraph.console import ConsoleWidget

from graphkit_core import tool_profiles
from graphkit_core.agent_writes import AgentWrites
from graphkit_core.agent_writes import line as agent_write_line
from graphkit_core.mwidget.desk import Desk
from graphkit_core.mwidget.tools import GROUP as LAYOUT_GROUP
from graphkit_core.mwidget.tools import layout_tools
from graphkit_core.variants.tools import variant_tools
from graphkit_core.lens import (
    LensStore,
    Results,
    find_run,
    memberships,
    overlay_values,
    runs_in,
)
from graphkit_core.lens.results import git_source_lines, same_revision
from graphkit_core.lens.tools import lens_tools
from qt_graphkit_app.lenses_widget import LensesPane
from qt_graphkit_app.guide_targets import guide_display
from qt_graphkit_app.room import Room
from qt_graphkit_app.quick_notes import QuickNotes
from qt_graphkit_app.evidence import CodeExhibits
from qt_graphkit_app.explorer_host import ExplorerHost
from qt_graphkit_app.changes import ProposedChanges
from qt_graphkit_app.presenting import PresentersWindow
from graphkit_core.exhibit.tools import GROUP as EXHIBIT_GROUP
from graphkit_core.guide import GROUP as GUIDE_GROUP
from graphkit_core.guide import guide_tools
from graphkit_core.heard import Outlet
from graphkit_core.talk import (
    LISTENING,
    OFF,
    Capture,
    FoundPlayer,
    HeardLog,
    Hearing,
    Preferences,
    Recordings,
    SpdSay,
    SpokenLog,
    pace_of,
    speaks_at_start,
)
from graphkit_core.view_material import ViewMaterial, keep_view_tool, view_material
from graphkit_core.graph_tools import (
    graph_tools,
    perspective_file_tools,
    perspective_tools,
    reveal_tools,
)
from graphkit_core.perspective import VIEWPOINTS, PerspectiveError, PerspectiveStore
from graphkit_core.perspective import load as load_perspective
from graphkit_core.perspective.palette import PaletteError, load_palette, use_palette
from graphkit_core.backstage import TemplateStore, TuningStore
from graphkit_core.schema import SchemaStore
from graphkit_core.walk_tools import walk_tools
from graphkit_core.arrangement.tools import arrangement_tools
from qt_graphkit_app.arrangements import Arrangements
from graphkit_core.perspective.trail import CHAT, PERSON, by_initiator
from graphkit_core.rpc.focus import EditorFocus
from graphkit_core.viewer.model import Views
from graphkit_core.viewer.tools import view_tools
from qt_graphkit_app.agent_writes import NOTICE_MS, WHO, AgentWritesWindow
from qt_graphkit_app.presenter import PresenterHost
from qt_graphkit_app.presentation import RuleSets
from graphkit_core.findings_tools import findings_tools
from graphkit_core.near_miss_tools import near_miss_tools
from qt_graphkit_app.viewer.widget import ViewerWidget
from qt_graphkit_app.appearance import (
    STATUS_MARGINS,
    BarFit,
    StatusStrut,
    apply_theme,
    scheme_of_theme,
    status_line_height,
    status_bar_qss,
)
from graphkit_core.mwidget import design
from qt_graphkit_app.console_panel import ConsolePanel
from qt_graphkit_app.panels import PanelSwitch, TypeIntoInput, theme_icon
from qt_graphkit_app.scripts import GuideScripts
from qt_graphkit_app.bars import kept_before, make_bottom, make_mwidgets
from qt_graphkit_app.journeys import JourneyError, JourneyHost, journey_files
from qt_graphkit_app.preview import PreviewPane
from qt_graphkit_app.chat import ChatWidget, EchoBackend, ToolBox
from graphkit_core.claude_chat import ClaudeBackend
from qt_graphkit_app import state as app_state
from qt_graphkit_app.graph_tools import SYSTEM_PROMPT, source_tools
from graphkit_core.local_llm import LocalLLMBackend, LocalLLMConfig
from graphkit_core.settings import keys
from qt_graphkit_app.settings.dialog import SettingsDialog
from graphkit_core.settings.store import Settings, SettingsError, load_settings
from qt_graphkit_app.sources import SourceEntry, load_llms, registry
from qt_graphkit_app.stages import Stages
import yaml
from graphkit_core.job_builder import PartsCatalog, part_tools, project_places
from graphkit_core.job_builder.tools import draft_tools
from qt_graphkit_app.core_client import CoreClient, CoreError
from qt_graphkit_app.job_builder.widget import JobBuilderWidget
from graphkit_core.work_items import (
    Materials,
    WorkItemStore,
    find_directory,
    material_tools,
    work_item_tools,
)
from qt_graphkit_app.work_items.widget import WorkItemsWidget

# panels that open docked until the person floats them (a chat grows)
DOCKED_FIRST = {"chat", "explorer"}
CORE_CLIENT = "graphkit-core"  # the client name graphkit-core's presenter link says hello with
WORK_ITEM_WRITES = {"create_work_item", "save_iteration", "revise_charter"}
PART_WRITES = {"save_part"}
LENS_WRITES = {"save_lens", "review_result"}
VARIANT_CHANGES = {"save_variant_matrix", "run_variants", "stop_variant_run"}
MATERIAL_WRITES = {
    "add_material",
    "import_material",
    "annotate_materials",
    "keep_view",
    "keep_variant_comparison",
}
DRIVING_WRITES = {"claim_work_item", "release_work_item"}  # who is driving: the marker only
PAD = 8  # pixels between the window's left and right edges and the text beside them
PREVIEW_SOURCES = (
    ("version", "Work item version"),
    ("material", "Selected material"),
    ("draft", "Job draft (YAML)"),
    ("part", "Selected part"),
)
BASE_PX = 13  # the desk's text size at 100% panel text (Settings: panel text, in percent)
UNSEEN = " \u2022"  # on the Console button: output arrived while the console was not shown
MIN_PROPERTIES_WIDTH = 200  # the property panel's Value column stays readable

CONSOLE_HELP = (
    "qt-graphkit console. gk drives the graph above, e.g.:\n"
    "  gk.show('PartDesign::Pad'); gk.expand('PartDesign::Pad'); gk.selected\n"
    "  gk.on_selection(print); run('examples/expand_callers.py')\n"
    "Names: gk, app_window, qt_graphkit, run, and the qt_graphkit.api types.\n"
)

CLAUDE_HINT = (
    "Claude: no API key, or the API refused it. Enter your key in Chat > Settings... "
    "(or set ANTHROPIC_API_KEY), then send again."
)


BUILTIN_WALK_TEMPLATES = Path(__file__).parent / "walk_templates"  # codegraph's, read-only


def walk_templates(work_items: Path) -> TemplateStore:
    """The person's walk templates beside the work items, over the bundled ones (D35)."""
    return TemplateStore(work_items / "walk-templates", [BUILTIN_WALK_TEMPLATES])


def _keyring_key(entry: str) -> str | None:
    return keys.get_key(entry)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(
        self,
        sources: dict[str, SourceEntry] | None = None,
        llms: dict[str, LocalLLMConfig] | None = None,
        settings: Settings | None = None,
    ) -> None:
        """``llms``: the local model servers in sources.toml; ``settings``: the user's settings
        (default: their settings.toml), which add the servers entered in the Settings dialog."""
        super().__init__()
        self.sources = sources if sources is not None else registry()
        self.file_llms = llms if llms is not None else load_llms()
        settings_problem = ""
        if settings is None:
            try:
                settings = load_settings()
            except SettingsError as exc:
                settings, settings_problem = Settings(), f"settings not read: {exc}"
        self.settings = settings
        apply_theme(settings.theme)
        self.setWindowTitle(f"qt-graphkit app {qt_graphkit.__version__}")
        self.resize(1400, 900)

        # Layout: work items top left (a dock), the graph in the middle, the property panel top
        # right (in the graph widget); along the bottom the chat (left) and the console (right),
        # half each, with the job builder as a tab beside the console so Claude stays beside it.
        # The property panel floats over the graph or is docked beside it (D27): the person's
        # last choice, else the settings'.
        mode = app_state.properties_mode() or (
            "floating" if settings.properties_floating else "docked"
        )
        self.graph_widget = GraphWidget(properties_side="right", properties_mode=mode)
        self.apply_overlay_settings(settings)
        self.graph_widget.properties_mode_changed.connect(self._properties_mode_changed)
        # The property panel keeps its width when the window is resized (maximised, restored),
        # as the work items panel does, so the graph stays centred; the graph takes the rest.
        split = self.graph_widget.splitter
        split.setStretchFactor(split.indexOf(self.graph_widget.properties_box), 0)
        self._first_show = True  # the property panel's width is set when the window is shown
        # Every panel is a surface of one desk (qt-graphkit D69, MPanels): the graph in the
        # centre, the work items on the left, Lenses, Review and the Revelation-renderer on the
        # right, the Cypher viewer, the chat, the job builder and the console along the bottom.
        # Each docks in its area or floats over the graph; the desk zooms and pans.
        self.desk = Desk()
        self.desk_view = MPanels(
            self.desk,
            {},
            base_px=max(6, round(BASE_PX * settings.panel_text / 100)),  # styled once, not twice
            extras={},
            context_text=lambda name: name,
        )
        self.desk_view.add(
            "graph",
            "Graph",
            self.graph_widget,
            area="centre",
            family="graph",
            plain=True,
            fixed=True,
        )
        self.setCentralWidget(self.desk_view)
        self.desk_view.look_changed.connect(self._desk_look)
        self.gk = Graphkit(widget=self.graph_widget)
        self.source_name: str | None = None
        self.empty_hint = EmptyHint(self.graph_widget.sync.node_graph.widget)

        self.namespace = {name: getattr(api, name) for name in api.__all__}
        self.namespace |= {
            "gk": self.gk,
            "app_window": self,
            "qt_graphkit": qt_graphkit,
            "run": self.run_script,
        }
        self.console = ConsoleWidget(namespace=self.namespace, text=CONSOLE_HELP)
        # The console's dock flips between the console and a read-only preview of the work
        # item version, a material, the job draft or a catalog part (Console / Preview).
        self.preview = PreviewPane()
        console_panel = self._console_panel()  # its surface comes last in the bottom row

        # Work items: top left; found from the repository the open source's files (or the
        # app's start directory) are in, unless Settings names a directory
        self.home: Path | None = None
        self.work_items = WorkItemsWidget(WorkItemStore(self.work_items_dir()), self.author)
        self.gk.perspectives = PerspectiveStore(self.work_items_dir() / "perspectives")
        self.gk.tuning_sets = TuningStore(self.work_items_dir() / "tuning-sets")
        self.gk.walk_templates = walk_templates(self.work_items_dir())  # D35, slice 4
        self.gk.schema_store = SchemaStore(app_state.cache_dir() / "schemas")  # D35
        self._use_palette(self.work_items_dir())
        self.backstage_window: BackstageWindow | None = None
        self.work_items.open_in_chat.connect(self.open_work_item_in_chat)
        self.work_items.open_in_builder.connect(self.open_job_builder)
        self.work_items.materials_pane.open_in_chat.connect(self.open_material_in_chat)
        self.work_items.materials_pane.show_nodes.connect(self.show_anchors)
        self.work_items.materials_pane.keep_view.connect(self.ask_keep_view)
        # shown at start only with the classic panels (VS Code has them now: on demand)
        self.desk_view.add(
            "work-items",
            "Work items",
            self.work_items,
            area="left",
            family="work",
            shown=self.settings.classic_panels,
        )
        self.work_items_dock = self.desk_view.handle("work-items")
        # dragging the edge between the work items and the graph: the property panel follows,
        # so the graph stays centred (re-centred once the drag pauses)
        self._center_timer = QtCore.QTimer(self)
        self._center_timer.setSingleShot(True)
        self._center_timer.setInterval(30)
        self._center_timer.timeout.connect(self.center_graph)
        self.desk_view.panel("work-items").installEventFilter(self)

        # Lenses (D26): named selections over a model job's results, reviewed node by node;
        # on the right, hidden until View > Lenses
        self.code: CodeExhibits | None = None  # the code window (D41), once there is a guide
        self.lenses = LensesPane(
            self.lens_store,
            self.results_for,
            lambda: [p.name for p in self.result_runs()],
            self.lens_source_lines,
            self.lens_query,
            self.author,
            self.is_stale,
            lambda results, uid: self.code.no_code(results, uid) if self.code else "not ready",
            lambda uid, place: self.code.show_member(uid, place),
            lambda: self.settings.rule_folders,
            lambda: app_state.load().get("finding_order", ""),
        )
        self.lenses.order_picked.connect(lambda o: app_state.remember(finding_order=o))
        self.lenses.show_members.connect(self.show_lens_members)
        self.lenses.show_member.connect(lambda uid: self.show_anchors([uid]))
        self.lenses.picked_changed.connect(self._lens_picked)
        self.graph_widget.on_node_menu(
            lambda menu, nid: self.lenses.fill_node_menu(
                menu, nid, self.gk.graph.nodes[nid].type if nid in self.gk.graph else ""
            )
        )
        self.lenses.reviewed.connect(lambda _: self.gk.widget.refresh_lenses())
        self.graph_widget.on_node_menu(self._open_in_editor_menu)  # while the core presents
        self._revisions: dict[tuple[str, str], str | None] = {}  # (source, project) -> rev
        # perspective rules matching lens = "...": results lenses only (a query lens would
        # change what the view shows while it is being drawn)
        self.gk.lens_members(
            lambda names: memberships(names, self.lens_store(), self.results_for)[0]
        )
        self.desk_view.add(
            "lenses",
            "Lenses",
            self.lenses,
            area="right",
            family="review",
            shown=False,
            float_at=("top-left", 0.4, 0.88),
        )
        self.lenses_dock = self.desk_view.handle("lenses")
        # Review (D45): a proposed change, judged step by step, with its diff in a window beside
        self.changes = ProposedChanges(self)
        self.review = self.changes.pane
        self.desk_view.add(
            "review",
            "Review",
            self.review,
            area="right",
            family="review",
            shown=False,
            float_at=("top-left", 0.36, 0.94),
        )
        self.review_dock = self.desk_view.handle("review")
        self.work_items_dock.visibilityChanged.connect(lambda _: self._center_timer.start())

        # Explorer: the person's repositories and folders, and what the chat is about; and Diff
        self._link_caller: str | None = None  # the initiator of the link call running now
        self.explorer = ExplorerHost(
            self, lambda: self._link_caller is None, lambda: self.settings.change_colours
        )

        # Chat dock: the shared chat widget; the Chat menu picks its backend (plan: "Queued:
        # chat windows in the app"): Claude, each local model server (sources.toml and
        # Settings), and the model-free echo backend; Settings chooses the one at start.
        self._make_chat_backends()
        start = self.settings.start_chat
        self.chat_backend_name = start if start in self.chat_backends else "claude"
        self.chat_explore = False  # Chat > Explore only: no tool that writes or runs

        def made_with() -> str:
            """Who drafted what a tool writes: the app's chat, or who called over the link."""
            caller = self._link_caller
            if caller is None:
                return self.chat.session.backend.title
            return {"host-agent": "Claude Code (MCP bridge)", "agent": "a model (editor link)"}.get(
                caller, ""
            )  # the person, acting in the editor: no model

        self.made_with = made_with

        # graphkit-core holds the job being built (D23); this window shows it (B5)
        self.core = CoreClient(self.work_items_dir, self)
        self.views = Views(self.work_items_dir)
        # rule sets (D65): the View card's "Show:" choice, the exception hook, code proposals
        self.rule_sets = RuleSets(self)

        # View > Arrangement (qt-graphkit D70): a layered graph flat, melded or as planes in space
        self.arrangements = Arrangements(
            self,
            lambda: self.settings.arrangements_space,
            lambda text: self.statusBar().showMessage(text, 8000),
        )
        tools = (
            graph_tools(self.gk)
            + perspective_tools(self.gk, lambda: self.gk.perspectives)
            + walk_tools(self.gk, by="")  # in tandem with the user; gk.driver says who (D35)
            + arrangement_tools(self.arrangements)  # asked as the person asks, logged (D70)
            + perspective_file_tools(
                lambda: self.gk.perspectives,
                lambda: (self.gk.perspective, self.gk.camera),
                lambda: len(self.gk.trail),
            )
            + source_tools(lambda: list(self.sources), lambda: self.source_name, self.open_source)
            + work_item_tools(lambda: self.work_items.store, self.author, made_with)
            + material_tools(lambda: Materials(self.work_items.store.root), self.author, made_with)
            + list(
                keep_view_tool(
                    self.view_material,
                    lambda: Materials(self.work_items.store.root),
                    self.author,
                    made_with,
                )
            )
            + variant_tools(
                lambda: self.work_items.store,
                lambda: Materials(self.work_items.store.root),
                self.author,
                made_with,
            )
            + lens_tools(
                self.lens_store,
                self.results_for,
                self.result_runs,
                self.lens_query,
                self.author,
                self.lens_source_lines,
            )
            + part_tools(self._builder_catalog, self.author, made_with)
            + view_tools(lambda: self.views, self.author, made_with)
            + near_miss_tools(lambda: self.rule_sets.hook, lambda: made_with() or self.author())
            + reveal_tools(lambda: self.rule_sets.revealer())
            # the findings probe (open-source analysis base): measures and analyzer findings
            + findings_tools(lambda: self.gk.widget.text, lambda i: self.gk.graph.nodes.get(i))
            + self.explorer.tools()
            + core_draft_tools(self.core)
        )
        toolbox = ToolBox(tools, available=self._tool_offered)
        toolbox.calling = self._tool_calling
        toolbox.called.connect(self._tool_called)
        self.toolbox = toolbox
        self.link = None  # the editor link (rpc.server.LinkServer), when turned on
        self.editor_focus = EditorFocus()  # what the editor has selected (rpc.focus)
        self.chat = ChatWidget(self.chat_backends[self.chat_backend_name][0](), toolbox)
        self.explorer.follow_with(
            self.chat, lambda: self.chat_backends[self.chat_backend_name][0]()
        )
        self.namespace["chat"] = self.chat
        self.chat.setContentsMargins(PAD, 0, 0, 0)

        # The viewer: pages Claude publishes (viewer.model), formatted or as Cypher text
        self.viewer = ViewerWidget(self.views)
        self.viewer.setContentsMargins(PAD, 0, 0, 0)
        self.viewer.status.hide()  # room for the page (feedback: to be placed later)
        self.viewer.layout().setContentsMargins(0, 0, 0, 0)  # level with the console's output
        # the bottom row, left to right: the viewer, the chat, the job builder, the console
        self.desk_view.add(
            "cypher",
            "Cypher viewer",
            self.viewer,
            area="bottom",
            family="code",
            shown=False,
            float_at=("bottom-left", 0.45, 0.4),
        )
        # one row: its controls name it (the title stays the panel's, for menus and guides)
        self.desk_view.set_controls("cypher", self.viewer.controls, show_title=False)
        self.viewer_dock = self.desk_view.handle("cypher")
        self.desk_view.add(
            "chat",
            "Chat",
            self.chat,
            area="bottom",
            family="talk",
            shown=self.settings.classic_panels,
        )
        self.chat_dock_widget = self.desk_view.handle("chat")
        self.gk.on_selection(self._selection_for_viewer)
        # present.* from graphkit-core over the editor link (B5)
        self.presenter = PresenterHost(self)
        # Claude Code's writes, approved in its prompt: shown and listed, not asked again
        self.agent_writes = AgentWritesWindow(
            lambda: AgentWrites(self.work_items_dir()), self.open_work_item, self
        )

        # Job builder: opens as a third column between the chat and the console (hidden until
        # a work item is opened in it); a work item's Open in job builder fills it
        self.job_builder = JobBuilderWidget(self.core, self.parts_catalog)
        self.job_builder.ask_claude.connect(self.ask_in_chat)
        self.core.changed.connect(self._core_changed)
        self._job_version: str | None = None
        self.desk_view.add(
            "job-builder",
            "Job builder",
            self.job_builder,
            area="bottom",
            family="work",
            shown=False,
        )
        self.job_builder_dock = self.desk_view.handle("job-builder")
        self.desk_view.add(
            "console",
            "Console",
            console_panel,
            area="bottom",
            family="tools",
            shown=False,
            float_at=("bottom-right", 0.42, 0.4),
        )
        self.desk_view.set_controls("console", self.console_controls, show_title=False)
        self.console_dock = self.desk_view.handle("console")
        self.set_console_mode(0)  # its title: Console
        self._panel_switches()
        # an agent points, explains and asks here, over the editor link (graphkit_core.guide)
        self.guide_display = guide_display(self)
        self.code = CodeExhibits(self)  # code in a window, for the person and for an agent
        self.changes.connect()
        self._review_signals()
        self.stages: Stages | None = None  # whose stage it is, and the way back (D47)
        self.room = Room(self)  # panels give way to the one in focus, if the setting is on (D43)
        self.room.apply(self.settings.make_room, self.settings.make_room_movement)
        self.stages = Stages(self)
        self._talk_panel()
        self.scripts = GuideScripts(self)
        self.presenters = PresentersWindow(self)  # for the second screen, once it is opened (D49)
        # a journey's guesses, offered in the Journey menu (experimental, D29)
        self.journeys = JourneyHost(self)
        self.apply_panel_text(self.settings.panel_text)  # every panel is made by now
        last = app_state.load().get("last_journey")
        if isinstance(last, str) and Path(last).is_file():
            self.open_journey(last, remember=False)

        # the preview follows what it shows (a short delay: typing in the builder re-renders
        # once it pauses)
        self._preview_timer = QtCore.QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(150)
        self._preview_timer.timeout.connect(self.refresh_preview)
        for signal in (
            self.work_items.version_shown,
            self.work_items.materials_pane.list.currentRowChanged,
            self.job_builder.shown,
            self.job_builder.tree.currentItemChanged,
        ):
            signal.connect(lambda *_: self._preview_timer.start())

        self._status_strut = StatusStrut()  # holds the bar open to its message font
        self.statusBar().addPermanentWidget(self._status_strut)
        self._restore_desk()
        self._desk_look()
        self._build_menus()
        self.bindings = _qt.check_bindings()
        self.statusBar().showMessage(
            "Qt bindings: "
            + ", ".join(f"{k}={v}" for k, v in self.bindings.items())
            + (f"; {settings_problem}" if settings_problem else ""),
            0 if settings_problem else 10000,  # good news goes away
        )

    @property
    def llms(self) -> dict[str, LocalLLMConfig]:
        """Local model servers: sources.toml's, then the Settings dialog's (a name in both:
        sources.toml's)."""
        return self.file_llms | {
            n: c for n, c in self.settings.llms.items() if n not in self.file_llms
        }

    def _make_chat_backends(self) -> None:
        """``chat_backends``: name -> (factory, menu title); ``_backend_specs``: what each was
        made from, to tell which ones a settings change touches."""
        claude = self.settings.claude
        self.chat_backends = {
            "claude": (
                lambda: ClaudeBackend(
                    model=claude.model,
                    effort=claude.effort,
                    max_tokens=claude.max_tokens,
                    system=self._system_text(),
                    api_key=lambda: _keyring_key(keys.CLAUDE),
                    no_key_hint=CLAUDE_HINT,
                ),
                f"Claude ({claude.model})",
            )
        }
        self._backend_specs: dict[str, object] = {"claude": claude}
        for name, cfg in self.llms.items():
            from_settings = name not in self.file_llms
            self.chat_backends[f"llm:{name}"] = (
                lambda c=cfg, s=from_settings: LocalLLMBackend(
                    c,
                    system=self._system_text(),
                    api_key=(lambda: _keyring_key(keys.llm_key(c.name))) if s else None,
                ),
                cfg.title or f"Local LLM: {name}",
            )
            self._backend_specs[f"llm:{name}"] = cfg
        self.chat_backends["echo"] = (EchoBackend, "Echo (no model)")
        self._backend_specs["echo"] = None

    def _system_text(self) -> str:
        """For a conversation that begins now: what the tools do, and the repository it is about."""
        return self.explorer.system(SYSTEM_PROMPT)

    def _build_menus(self) -> None:
        source_menu = self.menuBar().addMenu("&Source")
        for name in self.sources:
            act = source_menu.addAction(name)
            act.triggered.connect(lambda _=False, n=name: self.open_source(n))

        view = self.menuBar().addMenu("&View")
        self._panels_menu(view)
        view.addSeparator()
        self.console_action = view.addAction("&Console")
        self.console_action.setCheckable(True)
        self.console_action.setChecked(False)  # shown from its button over the graph
        self.console_action.setShortcut(QtGui.QKeySequence("Ctrl+`"))
        self.console_action.toggled.connect(self.set_console_shown)
        lenses = view.addAction("&Lenses")
        lenses.setShortcut(QtGui.QKeySequence("Ctrl+Shift+L"))
        lenses.triggered.connect(lambda _=False: self.panel_switches["lenses"].toggle())
        author = view.addAction("&Author a query on the schema")
        author.setToolTip("Choose offers from a cursor on the open source's schema (D67)")
        author.triggered.connect(lambda _=False: self.open_authoring())
        review = view.addAction("&Review a proposed change")
        review.setShortcut(QtGui.QKeySequence("Ctrl+Shift+R"))
        review.triggered.connect(lambda _=False: self.panel_switches["review"].toggle())
        chat = view.addAction("C&hat")
        chat.setShortcut(QtGui.QKeySequence("Ctrl+Shift+C"))
        chat.triggered.connect(lambda _=False: self.panel_switches["chat"].toggle())
        act = view.addAction("&Preview")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+P"))
        act.triggered.connect(
            lambda _=False: self.show_in_preview(self.preview_source.currentData())
        )
        act = view.addAction("&Backstage window")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+K"))
        act.setToolTip("This view's query, perspective and settings as a graph, tuned live")
        act.triggered.connect(lambda _=False: self.show_backstage())
        act = view.addAction("Presenter's &window")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+N"))
        act.setToolTip("For your second screen: the steps, the words and what comes next")
        act.triggered.connect(lambda _=False: self.presenters.open())
        self.arrangement_menu = view.addMenu("&Arrangement")
        self.arrangements.fill_menu(self.arrangement_menu)
        self.talk_action = view.addAction("&Talk panel")
        self.talk_action.setCheckable(True)
        self.talk_action.setChecked(self.guide_display.receding.presence.shown)
        self.talk_action.setToolTip("Speaking, Listening and Selecting: off, on or once")
        self.talk_action.toggled.connect(self.set_talk_panel_shown)
        act = listen = view.addAction("L&isten")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+Space"))
        act.setToolTip("Say something: the words wait in a line for Go. Again: stop listening")
        act.triggered.connect(lambda _=False: self.capture_bar.toggle())
        act = view.addAction("Open the talk panel")
        act.setShortcut(QtGui.QKeySequence("Alt+T"))
        act.setToolTip("Opens it and moves the keyboard there; Escape sends it back to rest")
        act.triggered.connect(lambda _=False: self.open_talk_panel())
        view.addSeparator()
        self.view_actions: dict[str, QtGui.QAction] = {"listen": listen}
        for text, shortcut, slot in [
            ("&Fit all", "Ctrl+0", self.gk.fit_all),
            ("&Layout", "Ctrl+L", self.gk.layout),
            ("&Expand selected", "Ctrl+E", self.expand_selected),
            ("&Hide selected", "Delete", self.hide_selected),
            ("Show &text of selected", "Ctrl+T", self.show_text_selected),
            ("Hide all te&xt", "Ctrl+Shift+T", self.gk.hide_text),
        ]:
            act = view.addAction(text)
            act.setShortcut(QtGui.QKeySequence(shortcut))
            act.triggered.connect(lambda _=False, s=slot: s())
            self.view_actions[text.replace("&", "").lower()] = act
        # the bottom bar: an MWidget the person rearranges in place (qt-graphkit D63)
        self.mwidgets = make_mwidgets(self)
        # the controls that stand along the bottom of the window, in bottom.yaml's order (D72)
        self.bottom = make_bottom(self)
        self.mwidgets.stand_along(self.bottom)
        messages = self.graph_widget.seat_status(self.statusBar())
        self.mwidgets.offer("bottom-bar/message", messages)  # every message, in one place (D73)
        # quick notes (D68): one entry point, on the bottom bar and the Quick notes card
        self.note_action = view.addAction("&Quick note")
        self.note_action.setShortcut(QtGui.QKeySequence("Ctrl+Alt+N"))
        self.note_action.setToolTip("A note while the moment is fresh, typed or spoken (D68)")
        self.note_action.setCheckable(True)  # pressed while the note is open
        self.note_action.triggered.connect(lambda _=False: self._note_pressed())
        self.quick_notes = QuickNotes(
            self,
            self.mwidgets,
            self._note_context,
            lambda: self.settings.hearing,
            lambda: self.settings.extra.get("cleaner"),
            bottom=self.bottom,
        )
        self.quick_notes.shown.connect(self.note_action.setChecked)
        bottom = {
            "listen": self.view_actions["listen"],
            "fit": self.view_actions["fit all"],
            "layout": self.view_actions["layout"],
            "expand": self.view_actions["expand selected"],
            "console": self.console_action,
            "note": self.note_action,
        }
        for key, action in bottom.items():
            self.mwidgets.offer(f"bottom-bar/{key}", action)
        self.bottom_bar = self.mwidgets.bar("bottom-bar")
        self.statusBar().addPermanentWidget(self.bottom_bar, 1)  # all the room there is
        # the desk's zoom at a glance: − 100% + Fit all (D69)
        self.zoom_controls = ZoomControls(self.desk_view)
        self.statusBar().addPermanentWidget(self.zoom_controls)
        self.guide_display.add("desk.zoom", "The desk's zoom: − 100% + Fit all", self.zoom_controls)
        z = self.zoom_controls  # each a guide script may press: they change only the view
        for name, title, button in (
            ("desk.zoom-out", "Zoom the desk out", z.out_b),
            ("desk.zoom-home", "The desk at 100%", z.level),
            ("desk.zoom-in", "Zoom the desk in", z.in_b),
            ("desk.fit", "Fit all panels in view", z.fit_b),
        ):
            self.guide_display.add(name, title, button, safe=True)
        # the panel buttons down the graph's top right edge: an MWidget column (D63)
        for name, switch in self.panel_switches.items():
            self.mwidgets.offer(f"panel-strip/{name}", switch.button)
        self.panel_strip = self.mwidgets.bar("panel-strip")
        self.graph_widget.set_panel_bar(self.panel_strip)
        self.text_inside_action = view.addAction("Text &inside nodes")
        self.text_inside_action.setCheckable(True)
        self.text_inside_action.setToolTip(
            "Show a node's text in the node itself rather than in a viewer beside it"
        )
        self.text_inside_action.toggled.connect(
            lambda on: setattr(self.graph_widget, "text_inside", on)
        )
        # D65: the layout follows what is shown (reflow) and the view fits it (follow framing)
        self.follow_action = view.addAction("&Follow changes")
        self.follow_action.setCheckable(True)
        self.follow_action.setChecked(True)
        self.follow_action.setToolTip(
            "When what is shown changes shape, close the gaps and fit the view again "
            "(until you zoom or pan by hand)"
        )
        self.follow_action.toggled.connect(lambda on: self.gk.follow_changes(on))

        self._layout_menu()
        self.query_menu = self.menuBar().addMenu("&Query")
        self.query_menu.setEnabled(False)

        self.perspective_menu = self.menuBar().addMenu("&Perspective")
        self.perspective_menu.aboutToShow.connect(self._build_perspective_menu)
        self._build_perspective_menu()

        self.journey_menu = self.menuBar().addMenu("&Journey")
        self.journey_menu.aboutToShow.connect(self._build_journey_menu)

        self.chat_menu = self.menuBar().addMenu("&Chat")
        self._build_chat_menu()

        items = self.menuBar().addMenu("&Work items")
        act = items.addAction("&Show work items")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+W"))
        act.triggered.connect(lambda _=False: self.show_work_items())
        act = items.addAction("&New work item...")
        act.triggered.connect(lambda _=False: self.work_items.ask_new_item())
        act = items.addAction("&Job builder")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+J"))
        act.triggered.connect(lambda _=False: self.show_job_builder())
        act = items.addAction("&Agent writes...")
        act.setToolTip("The writes Claude Code made (approved in its prompt), newest first")
        act.triggered.connect(lambda _=False: self.agent_writes.open())
        items.addSeparator()
        self.link_action = items.addAction("&Editor link (VS Code, scripts)")
        self.link_action.setCheckable(True)
        self.link_action.setToolTip(
            "Let an editor on this machine (your user only) use this window's tools"
        )
        self.link_action.toggled.connect(self.set_editor_link)
        act = items.addAction("&Open selected node in editor")
        act.setShortcut(QtGui.QKeySequence("Ctrl+Shift+E"))
        act.setToolTip("VS Code opens the selected node's file at its line (through graphkit-core)")
        act.triggered.connect(lambda _=False: self.open_selected_in_editor())

        # the menu bar: an MWidget too (qt-graphkit D63); each menu offered as its menu action
        menus = {
            "source": source_menu,
            "view": view,
            "layout": self.layout_menu,
            "query": self.query_menu,
            "perspective": self.perspective_menu,
            "journey": self.journey_menu,
            "chat": self.chat_menu,
            "work-items": items,
        }
        for key, menu in menus.items():
            self.mwidgets.offer(f"menu-bar/{key}", menu.menuAction())
        self.menu_bar = self.mwidgets.menu_bar("menu-bar", self.menuBar())

        # the talk panel's lines: an MWidget card it draws itself; right-click it for its editor
        panel = self.guide_display.talk_panel
        self.mwidgets.follow("talk-panel", panel.arrange)
        new = not kept_before("talk-panel")
        card = self.mwidgets.card("talk-panel", self.guide_display.receding)
        self.mwidgets.seat("talk-panel", "bottom-bar/talk")  # its label is the bar's item
        if self.mwidgets.kept_open("talk-panel") or (new and self._talk_pinned_before):
            panel.pin.setChecked(True)  # open (pinned), and kept so
        for part in (panel, card.chip):  # open or at rest, right-click it for its editor
            part.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            part.customContextMenuRequested.connect(
                lambda at, w=part: self._talk_panel_menu(w.mapToGlobal(at))
            )

        # a card built from its spec's items, in the bottom left corner (D63)
        view_card = {
            "inside": self.text_inside_action,
            "follow": self.follow_action,
            "fit": self.view_actions["fit all"],
            "layout": self.view_actions["layout"],
            "expand": self.view_actions["expand selected"],
            "hide-text": self.view_actions["hide all text"],
        }
        for key, action in view_card.items():
            self.mwidgets.offer(f"view-card/{key}", action)
        self.mwidgets.offer("view-card/show", self.rule_sets.choice)
        self.view_card = self.mwidgets.make_card("view-card", self, UnfoldingBody)
        self.mwidgets.seat("view-card", "bottom-bar/view")
        self.bar_fit = BarFit(
            self.statusBar(), [self.bottom_bar, self.zoom_controls], self.guide_display.receding
        )
        self.quick_notes.seen_values()  # every toggle is offered by now

    def _note_pressed(self) -> None:
        """Its button or key: open a note; again: close it, unless something is written in it."""
        if self.quick_notes.idle:
            self.quick_notes.close()
        else:
            self.quick_note()
        self.note_action.setChecked(self.quick_notes.card is not None)

    def quick_note(self, trigger: str = "by hand", why: str = "", text: str = ""):
        """Open a quick note (D68); the card stays for the next one until Esc."""
        return self.quick_notes.open(trigger, why, text)

    def _note_context(self) -> dict:
        stage = self.stages.path.now
        selected = list(self.gk.selected)[:20] if stage.kind == "graph" else []
        return {
            "nodes": selected,
            "where": f"{self.source_name or 'no source'} · {stage.kind}: {stage.title}",
            "state": {"source": self.source_name, "shows": stage.kind},
        }

    def open_authoring(self, schema=None, label: str | None = None, moves=()):
        """The authoring window (D67) on ``schema`` (default: the open source's, probed or from
        the cache), its cards' state kept in this window's MWidget store."""
        from qt_graphkit_app.authoring import AuthoringWindow

        schema = schema or self.gk.schema or self.gk.load_schema(wait=True)
        if schema is None:
            self.graph_widget.status.setText("Author a query: this source has no schema to probe")
            return None
        window = AuthoringWindow(
            schema, label, moves, store=self.mwidgets.store, rules=self.mwidgets.rules, parent=self
        )
        window.setWindowFlag(Qt.WindowType.Window, True)
        window.resize(1600, 980)
        window.show()
        self.authoring_window = window
        return window

    def _talk_panel_menu(self, at: QtCore.QPoint) -> None:
        """At ``at`` (global): the talk panel's editor (its expanded state)."""
        menu = QtWidgets.QMenu(self)
        menu.addAction("Edit talk panel...").triggered.connect(
            lambda _=False: self.mwidgets.edit("talk-panel", self)
        )
        menu.exec(at)

    def _build_chat_menu(self) -> None:
        menu = self.chat_menu
        menu.clear()
        group = QtGui.QActionGroup(menu)
        self.chat_actions = {}
        for name, (_, title) in self.chat_backends.items():
            act = menu.addAction(title)
            act.setCheckable(True)
            act.setChecked(name == self.chat_backend_name)
            group.addAction(act)
            act.triggered.connect(lambda _=False, n=name: self.use_chat_backend(n))
            self.chat_actions[name] = act
        menu.addSeparator()
        act = menu.addAction("&Explore only (no writes)")
        act.setCheckable(True)
        act.setChecked(self.chat_explore)
        act.setToolTip("The chat may look and steer the view, and saves or runs nothing")
        act.toggled.connect(self.set_chat_explore)
        self.explore_action = act
        menu.addSeparator()
        act = menu.addAction("&Settings...")
        act.setShortcut(QtGui.QKeySequence("Ctrl+,"))
        act.setMenuRole(QtGui.QAction.MenuRole.PreferencesRole)
        act.triggered.connect(lambda _=False: self.open_settings())

    # ---- perspectives (qt-graphkit D25) -----------------------------------------------------
    TURNS = (
        ("Turn &left", "Ctrl+Shift+Left", -30.0, 0.0),
        ("Turn &right", "Ctrl+Shift+Right", 30.0, 0.0),
        ("Tilt &up", "Ctrl+Shift+Up", 0.0, 15.0),
        ("Tilt &down", "Ctrl+Shift+Down", 0.0, -15.0),
    )

    def _build_perspective_menu(self) -> None:
        """Saved perspectives (read when the menu opens), the plain look, a file; the
        viewpoints and turns of an arranged view; back a step; save."""
        menu = self.perspective_menu
        menu.clear()
        store = self.gk.perspectives
        entries = store.entries() if store is not None else []
        current = self.gk.perspective.name if self.gk.perspective else None
        for entry in entries:
            if "error" in entry:
                act = menu.addAction(f"{entry['file']} (cannot be read)")
                act.setToolTip(entry["error"])
                act.setEnabled(False)
                continue
            act = menu.addAction(entry["name"])
            act.setCheckable(True)
            act.setChecked(entry["name"] == current)
            act.setToolTip(entry.get("description") or ", ".join(entry.get("tags", [])))
            act.triggered.connect(lambda _=False, f=entry["file"]: self.use_perspective(f))
        if not entries:
            menu.addAction("No saved perspectives").setEnabled(False)
        menu.addSeparator()
        menu.addAction("&Open file...").triggered.connect(self.open_perspective_file)
        menu.addAction("&Plain look").triggered.connect(lambda: self.use_perspective(None))
        menu.addSeparator()
        arranged = self.gk.camera is not None
        views = menu.addMenu("&Viewpoint")
        views.setEnabled(arranged)
        for name in VIEWPOINTS:
            act = views.addAction(name)
            act.setCheckable(True)
            act.setChecked(arranged and self.gk.camera.viewpoint == name)
            act.triggered.connect(lambda _=False, n=name: self.gk.viewpoint(n))
        # shortcuts stay enabled: the menu is rebuilt only when it opens
        for text, shortcut, yaw, pitch in self.TURNS:
            act = menu.addAction(text)
            act.setShortcut(QtGui.QKeySequence(shortcut))
            act.triggered.connect(lambda _=False, y=yaw, p=pitch: self.turn_view(y, p))
        menu.addSeparator()
        back = menu.addAction("&Back (a stage, or else a step of the view)")
        back.setShortcut(QtGui.QKeySequence("Alt+Left"))
        back.triggered.connect(self.go_back)
        forward = menu.addAction("&Forward to the next stage")
        forward.setShortcut(QtGui.QKeySequence("Alt+Right"))
        forward.triggered.connect(self.go_forward)
        save = menu.addAction("&Save perspective...")
        save.setEnabled(self.gk.perspective is not None and store is not None)
        save.triggered.connect(self.save_perspective)

    # ---- journeys (experimental, qt-graphkit D29) ------------------------------------------
    def _build_journey_menu(self) -> None:
        """The example journeys (read when the menu opens), a file, and closing the one open;
        then the open journey's guesses. Below, the guide scripts."""
        menu = self.journey_menu
        menu.clear()
        host = getattr(self, "journeys", None)
        current = host.journey.path if host is not None and host.journey else None
        for path in journey_files():
            act = menu.addAction(path.stem)
            act.setCheckable(True)
            act.setChecked(path.resolve() == current)
            act.triggered.connect(lambda _=False, p=path: self.open_journey(p))
        menu.addSeparator()
        menu.addAction("&Open file...").triggered.connect(self.open_journey_file)
        close = menu.addAction("&Close journey")
        close.setEnabled(current is not None)
        close.triggered.connect(self.close_journey)
        if host is not None and host.journey is not None:
            menu.addSeparator()
            for g in host.journey.guesses:
                act = menu.addAction(g.label)
                act.setCheckable(True)
                act.setChecked(g.name == host.current)
                act.triggered.connect(lambda _=False, n=g.name: host.show_guess(n))
        menu.addSection("Guide scripts")
        self.scripts.fill(menu, self.scripts.start, self)

    def open_journey(self, path, remember: bool = True) -> None:
        try:
            journey = self.journeys.open(path)
        except (JourneyError, OSError) as exc:
            self.statusBar().showMessage(f"Journey: {exc}", 10000)
            return
        if remember:
            app_state.remember(last_journey=str(journey.path))
        self.statusBar().showMessage(
            f"Journey {journey.name}: {len(journey.guesses)} guesses in the Journey menu", 8000
        )

    def open_journey_file(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Open journey",
            str(journey_files()[0].parent if journey_files() else ""),
            "Journeys (*.toml)",
        )
        if path:
            self.open_journey(path)

    def close_journey(self) -> None:
        self.journeys.close()
        app_state.remember(last_journey=None)

    def use_perspective(self, perspective) -> None:
        try:
            self.gk.use(perspective)
        except (PerspectiveError, OSError, RuntimeError) as exc:
            self.statusBar().showMessage(f"Perspective: {exc}", 10000)

    def open_perspective_file(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Open perspective", str(self.work_items_dir()), "Perspectives (*.toml)"
        )
        if path:
            self.use_perspective(path)

    def turn_view(self, yaw: float, pitch: float) -> None:
        if not self.gk.pivot(yaw, pitch):
            self.statusBar().showMessage("The perspective arranges nothing to turn", 5000)

    def go_back(self) -> None:
        """Alt+Left: to the earlier stage (D47); on the first one, the last step in the graph."""
        if not self.stages.step(-1):
            self.perspective_back()

    def go_forward(self) -> None:
        if not self.stages.step(1):
            self.statusBar().showMessage("There is no later stage", 5000)

    def perspective_back(self) -> None:
        if len(self.gk.trail):
            self.gk.back()
        else:
            self.statusBar().showMessage("Nothing to go back to", 5000)

    def save_perspective(self) -> None:
        p = self.gk.perspective
        if p is None:
            return
        name, ok = QtWidgets.QInputDialog.getText(self, "Save perspective", "Name:", text=p.name)
        if not ok or not name.strip():
            return
        tags, ok = QtWidgets.QInputDialog.getText(
            self, "Save perspective", "Tags (comma-separated):", text=", ".join(p.tags)
        )
        if not ok:
            return
        try:
            path = self.gk.save(
                name.strip(), tags=[t.strip() for t in tags.split(",") if t.strip()]
            )
        except PerspectiveError as exc:
            if "exists" not in str(exc):
                self.statusBar().showMessage(f"Perspective: {exc}", 10000)
                return
            answer = QtWidgets.QMessageBox.question(
                self, "Save perspective", f"{exc.args[0].split(';')[0]}. Replace it?"
            )
            if answer != QtWidgets.QMessageBox.StandardButton.Yes:
                return
            path = self.gk.save(
                name.strip(),
                tags=[t.strip() for t in tags.split(",") if t.strip()],
                overwrite=True,
            )
        self.statusBar().showMessage(f"Saved {path.name}", 8000)

    def _build_query_menu(self) -> None:
        """One action per named query of the open source; parameters asked for in a dialog."""
        self.query_menu.clear()
        queries = self.graph_widget.explorer.source.describe().queries
        for spec in queries:
            act = self.query_menu.addAction(spec.title or spec.name)
            act.setToolTip(spec.doc)
            act.triggered.connect(lambda _=False, sp=spec: self.ask_query(sp))
        self.query_menu.setEnabled(bool(queries))
        self.query_menu.setToolTipsVisible(True)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        win = getattr(self, "backstage_window", None)
        if win is not None and obj is win and event.type() == QtCore.QEvent.Type.Close:
            self.remember_backstage_place()
        if (
            obj is self.desk_view.panel("work-items")
            and event.type() == QtCore.QEvent.Type.Resize
            and not self._first_show
            and not self.work_items_dock.isFloating()
        ):
            self._center_timer.start()
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        if self._first_show:
            self._first_show = False
            QtCore.QTimer.singleShot(0, self.center_graph)  # once the panels have their sizes

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        timer = getattr(self, "_center_timer", None)  # None: the window is being made
        if timer is not None:
            timer.start()

    def _talk_panel(self) -> None:
        """Speaking, Listening and Selecting (D40), as they were left: Speaking's choice and how
        it speaks, the panel's place and whether it shows. The voices are the settings' and this
        computer's own (D42). What is heard waits in the capture window (D51)."""
        talk, panel = self.guide_display.guide.talk, self.guide_display.talk_panel
        after, speech = self.guide_display.after, app_state.speech_dir()
        talk.voice = system_voice(after, self.settings.speech_rate)
        talk.log = SpokenLog(app_state.spoken_log())
        talk.log.extra = self.tag()
        talk.preferences = Preferences(speech / "preferences.jsonl")
        self.recordings = Recordings(speech)
        talk.speaker.connect(after, self.recordings, system_player(after))
        self._use_voices(self.settings)
        guide, display = self.guide_display.guide, self.guide_display
        guide.view = self._view_facts
        outlet = Outlet(guide, display.expects_words, display.reply, lambda t: copy_text(t))
        self.capture = Capture(talk, after, outlet, display.answers)
        self.capture.log = HeardLog(app_state.heard_log())
        self.capture.log.extra = self.tag()
        self.capture_bar = CaptureBar(self, self.capture)
        add_capture_targets(self.capture_bar, self.guide_display.add)
        self.guide_display.lead_from(self.capture_bar)  # a click in it does not pause a guide
        self.capture_bar.stand_above(panel)
        self.capture_bar.stand_above(self.graph_widget.choices)
        self.capture_bar.stood.connect(self.guide_display.room_changed)
        kept = app_state.talk()
        if "pace" not in kept:  # the setting from before the slider
            kept["pace"] = pace_of(self.settings.speech_rate)
        talk.restore(kept, speak_at_start=speaks_at_start(self.settings.extra))
        talk.watch(lambda: app_state.remember_talk(**talk.remembered()))
        if "place" in kept:  # the person put it there; else it rests in the status bar (D48)
            panel.set_share(*kept["place"])
        panel.placed.connect(lambda x, y: app_state.remember_talk(place=(round(x, 4), round(y, 4))))
        panel.show_how(kept.get("how") is True)
        panel.how_shown.connect(lambda shown: app_state.remember_talk(how=shown))
        panel.refresh()
        receding = self.guide_display.receding
        # its pin is kept as the card's state in the MWidget store (D63); the old setting seeds it
        self._talk_pinned_before = kept.get("pinned") is True
        receding.start(kept.get("shown") is not False, False)

    def _use_voices(self, settings: Settings) -> None:
        self.recordings.max_bytes = settings.recordings_mb * 1_000_000
        speaker = self.guide_display.guide.talk.speaker
        speaker.set_voices(settings.voices, settings.voices_in_order())
        self._use_hearing(settings)

    def _use_hearing(self, settings: Settings) -> None:
        talk = self.guide_display.guide.talk
        if talk.recogniser is None or talk.recogniser.config != settings.hearing:
            talk.choose(LISTENING, OFF)
            talk.recogniser = Hearing(self.guide_display.after, settings.hearing)

    def _view_facts(self) -> dict:
        """What is shown while the person says something, for the agent that hears it (D51)."""
        stage = self.stages.path.now
        facts = {"source": self.source_name, "shows": stage.kind, "title": stage.title}
        if stage.kind == "graph":
            facts["selected"] = list(self.gk.selected)[:20]
        return {k: v for k, v in facts.items() if v}

    def set_talk_panel_shown(self, shown: bool) -> None:
        self.guide_display.receding.show(shown)
        self.guide_display.raise_parts()
        app_state.remember_talk(shown=shown)

    def open_talk_panel(self) -> None:
        self.talk_action.setChecked(True)
        self.guide_display.receding.open()

    def apply_overlay_settings(self, settings: Settings) -> None:
        """Message size and the floating property card's opacity (D27)."""
        self.graph_widget.status.set_size(settings.message_size)
        self.graph_widget.properties_card.set_opacity(settings.properties_opacity)

    def apply_panel_text(self, percent: int) -> None:
        """The text size of every panel, docked or floating, and of the guide's callouts."""
        font = QtGui.QFont(QtWidgets.QApplication.font())
        font.setPointSizeF(max(font.pointSizeF() * percent / 100, 6.0))
        for panel in self.graph_widget.cards:
            panel.setFont(font)
        # the desk's panels: text size by style sheet (an app style sheet would undo setFont)
        px = max(6, round(BASE_PX * percent / 100))
        if px != self.desk_view.base_px:
            self.desk_view.base_px = px
            self.desk_view.refresh()
            self._desk_look()  # the menus and the status bar follow the text size
        self.graph_widget.properties.setFont(font)  # in its card or its side panel
        card = self.graph_widget.properties_card
        if not card.moved:
            card.resize(round(320 * max(percent, 100) / 100), card.height())
        self.guide_display.set_text_scale(percent / 100)
        self.capture_bar.set_font(self.guide_display.talk_panel.text_font())
        self.code.windows.set_font(font)
        self.changes.windows.set_font(font)
        self.stages.set_font(font)
        self.presenters.set_font(font)

    def _properties_mode_changed(self, mode: str) -> None:
        app_state.remember(properties_mode=mode)
        if mode == "docked":
            QtCore.QTimer.singleShot(0, self.center_graph)

    def center_graph(self) -> None:
        """Give the property panel (right) the work items dock's width (left), so the graph sits
        in the middle: the space left of the graph equals the space right of it. With the panel
        floating over the graph, the graph has the whole width and there is nothing to do."""
        if self.graph_widget.properties_mode != "docked":
            return
        split = self.graph_widget.splitter
        props = split.indexOf(self.graph_widget.properties_box)
        total = sum(split.sizes())

        def set_width(width: int) -> int:
            width = max(width, MIN_PROPERTIES_WIDTH)
            sizes = [max(total - width, 1)] * 2
            sizes[props] = width
            split.setSizes(sizes)
            return width

        work = self.desk_view.panel("work-items")
        if not work.isVisibleTo(self) or self.work_items_dock.isFloating():
            set_width(max(self.width() // 5, MIN_PROPERTIES_WIDTH))  # nothing on the left
            return
        width = set_width(work.width() - PAD)
        scene = self.graph_widget.sync.node_graph.widget
        left = scene.mapTo(self, scene.rect().topLeft()).x()
        right = self.width() - (left + scene.width())
        if left != right:  # splitter handle and dock separator widths: correct once
            set_width(width + left - right)

    def show_backstage(self) -> BackstageWindow:
        """Open (or raise) the backstage window (qt-graphkit D32), where it was last put: it is
        a window of its own, so it can live on another screen."""
        win = self.backstage_window
        if win is None or not win.isVisible():
            if win is not None:
                win.deleteLater()
            win = self.backstage_window = BackstageWindow(self.gk)
            geometry = (state := app_state.load()).get("backstage_geometry") or state.get(
                "workings_geometry"  # its name before the rename
            )
            if isinstance(geometry, str):
                win.restoreGeometry(QtCore.QByteArray.fromBase64(geometry.encode("ascii")))
            win.installEventFilter(self)  # its place is remembered when it closes
        win.show()
        win.raise_()
        win.activateWindow()
        return win

    def remember_backstage_place(self) -> None:
        win = self.backstage_window
        if win is not None:
            place = bytes(win.saveGeometry().toBase64()).decode("ascii")
            app_state.remember(backstage_geometry=place)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self.backstage_window is not None:
            self.backstage_window.close()
        self.scripts.close()
        self.presenters.close()
        self.set_editor_link(False)
        self.guide_display.guide.talk.close()  # silent, also if the guide was not over the link
        self.room.make.set_on(False)
        self.core.close()
        self.explorer.close()
        self.chat.shutdown()
        super().closeEvent(event)

    # ---- actions -----------------------------------------------------------------------
    def open_source(self, name: str) -> None:
        """Switch to a registered source and show its starting point. A named-query start runs
        off the GUI thread (a database); seeds load at once (built-in, in memory)."""
        entry = self.sources[name]
        try:
            source = entry.factory()
        except Exception as exc:  # noqa: BLE001 - shown to the user; the old source stays
            self.graph_widget.status.setText(f"{name}: cannot open: {type(exc).__name__}: {exc}")
            return
        try:  # which nodes have text for the text viewer (from the config's checkouts)
            text = entry.text(source) if entry.text is not None else None
        except Exception as exc:  # noqa: BLE001 - the graph still opens, without text
            text = None
            self.console.repl.write(f"\n{name}: no node text: {exc}\n", style="output_first_line")
        self.stages.restart()
        self.gk.open(source, text)
        self.gk.load_schema()  # cached per revision; else probed off the GUI thread (D35)
        self.source_name = name
        self.empty_hint.hide()
        app_state.remember(last_source=name)  # reopened at the next start
        self.home = entry.home
        self._update_work_items_dir()
        self._build_query_menu()
        # what a source could not read (a HAL file not found, a Tcl file skipped, ...)
        warnings = list(getattr(source, "warnings", ()))
        if warnings:
            text = "".join(f"  {w}\n" for w in warnings)
            # style "output_first_line": "output" fails before the first command is typed
            # (pyqtgraph 0.14 ReplWidget._lastCommandRow is None until then)
            self.console.repl.write(
                f"\n{name}: {len(warnings)} warning(s)\n{text}", style="output_first_line"
            )
        start = entry.start
        self.stages.starts_at(start.seeds, start.params if start.query else {})
        if start.perspective is not None:
            self._start_with(start.perspective, start.params)
        elif start.query:
            self.graph_widget.load_async(named=start.query, params=dict(start.params))
        elif start.seeds:
            self.gk.show(*start.seeds, depth=1)

    def _start_with(self, path: Path, params: Mapping[str, object]) -> None:
        """A source's start is a perspective: draw with it at once, and fetch what it selects
        off the GUI thread, so that the window does not wait for a database."""
        try:
            perspective = load_perspective(path)
            selection = perspective.bind(**params).selection
            self.gk.use(perspective, fetch=False, **params)
        except (PerspectiveError, OSError, ValueError, KeyError) as exc:
            self.graph_widget.status.setText(f"{self.source_name}: cannot start with {path}: {exc}")
            return
        if selection is not None and selection.query is not None:
            self.graph_widget.load_async(named=selection.query, params=dict(selection.args))

    def use_chat_backend(self, name: str) -> None:
        """Switch the chat dock to a backend in ``chat_backends``; starts a new conversation."""
        self.explorer.forget()
        self.chat.set_backend(self.chat_backends[name][0]())
        self.chat_backend_name = name
        self.chat_actions[name].setChecked(True)

    def open_settings(self) -> bool:
        """The Settings dialog; on OK, applies what changed (a chat whose settings or key
        changed starts a new conversation)."""
        dialog = SettingsDialog(self.settings, self.file_llms, self, recordings=self.recordings)
        if not dialog.exec():
            return False
        self.apply_settings(dialog.settings, dialog.changed_keys)
        return True

    def apply_settings(self, settings: Settings, changed_keys: set[str] | frozenset = frozenset()):
        old = dict(self._backend_specs)
        previous, self.settings = self.settings, settings
        apply_theme(settings.theme)
        if settings.theme != previous.theme:  # the desk follows a new theme
            self.desk_view.op({"op": "scheme", "value": scheme_of_theme(settings.theme)})
        self.apply_overlay_settings(settings)
        self.apply_panel_text(settings.panel_text)
        self.room.apply(settings.make_room, settings.make_room_movement)
        self.changes.set_colours(settings.change_colours)
        self.explorer.restyle()
        if settings.arrangements_space != previous.arrangements_space:
            self.arrangements.apply_space(settings.arrangements_space)
        self._show_play_pen()
        self._use_voices(settings)  # from the next callout
        self.guide_display.talk_panel.refresh()
        if settings.properties_floating != previous.properties_floating:  # a new choice wins
            self.graph_widget.set_properties_mode(
                "floating" if settings.properties_floating else "docked"
            )
        self._make_chat_backends()
        current = self.chat_backend_name
        if current not in self.chat_backends:
            current = "claude"
        if current != self.chat_backend_name or (
            current in changed_keys or old.get(current) != self._backend_specs[current]
        ):
            self.chat_backend_name = current
            self.explorer.forget()
            self.chat.set_backend(self.chat_backends[current][0]())
        self._build_chat_menu()
        self._update_work_items_dir()

    # ---- work items --------------------------------------------------------------------
    def author(self) -> str:
        return self.settings.author or getpass.getuser()

    def work_items_dir(self) -> Path:
        if self.settings.work_items_dir:
            return Path(self.settings.work_items_dir).expanduser()
        return find_directory(self.home or Path.cwd())

    # ---- proposed changes and what they share with Lenses (D45) -----------------------------
    def tag(self) -> dict[str, bool]:
        """What every verdict and log line also says: nothing, or that it was play."""
        return {"play_pen": True} if self.settings.play_pen else {}

    def _review_signals(self) -> None:
        guide = self.guide_display.guide
        guide.review = self._judged_now
        self.lenses.moved.connect(guide.review_moved)
        self.review.changed.connect(guide.review_moved)
        self.review.order_picked.connect(lambda _order: guide.review_moved())
        self.review.given.connect(
            lambda r: guide.verdict_given({k: r[k] for k in ("verdict", "subject", "note")})
        )
        self.lenses.reviewed.connect(
            lambda r: guide.verdict_given(
                {"verdict": r["verdict"], "subject": r["symbol"], "note": r["note"]}
            )
        )
        for windows in (self.code.windows, self.changes.windows):
            windows.shown.connect(lambda _ex: self._code_in_view())
            windows.gone.connect(lambda _n: self._code_in_view())
            windows.rested.connect(lambda _on: self._code_in_view())
        one, other = self.panel_switches["review"], self.panel_switches["lenses"]
        one.shown_changed.connect(lambda on: self._one_review(one, other, on))
        other.shown_changed.connect(lambda on: self._one_review(other, one, on))
        self._show_play_pen()

    def _judged_now(self) -> dict[str, Any] | None:
        """For an agent and a script: the proposed change or the finding that is in view."""
        lenses = self.panel_switches["lenses"].shown()
        return self.changes.where() or (self.lenses.where() if lenses else None)

    def _one_review(self, one: PanelSwitch, other: PanelSwitch, shown: bool) -> None:
        """Review and Lenses float at the same place: the one opened takes it."""
        if not shown:
            if one is self.panel_switches["review"]:
                self.changes.windows.rest(True)
            self.guide_display.guide.review_moved()
            return
        if one.placement == other.placement == "floating" and other.shown():
            other.set_shown(False)
        if one is self.panel_switches["review"]:
            self.changes.refresh()
            self.changes.windows.rest(False)

    def _code_in_view(self) -> None:
        """Code or a change is on the screen: the property panel leaves it the room."""
        some = [*self.code.windows.windows, *self.changes.windows.windows]
        self.graph_widget.hold_properties(any(w.number and not w.resting for w in some))

    def _show_play_pen(self) -> None:
        """The sign that this is only trying things out."""
        sign = getattr(self, "play_pen_sign", None)
        if sign is None:
            sign = self.play_pen_sign = QtWidgets.QLabel("PLAY-PEN: nothing here counts")
            sign.setStyleSheet(
                "background: #ffd33d; color: #1f2328; font-weight: bold; padding: 3px 12px;"
            )
            self.menuBar().setCornerWidget(sign)
        on = self.settings.play_pen
        sign.setVisible(on)
        self.menuBar().adjustSize()
        self.setWindowTitle(
            f"qt-graphkit app {qt_graphkit.__version__}" + (" (PLAY-PEN)" if on else "")
        )
        log = self.guide_display.guide.talk.log
        if log is not None:
            log.extra = self.tag()

    # ---- lenses (D26) ---------------------------------------------------------------------
    def _source_entry(self) -> SourceEntry | None:
        return self.sources.get(self.source_name or "")

    def lens_store(self) -> LensStore:
        """Lenses are kept with the work items (``lenses/``), like perspectives."""
        return LensStore(self.work_items_dir() / "lenses")

    def result_runs(self) -> list[Path]:
        """The results collections the open source names (its ``results`` folders)."""
        e = self._source_entry()
        return runs_in(e.results) if e else []

    def results_for(self, run: str) -> Results:
        """A results collection by name (in the open source's results folders) or path, with
        the source's reviews folder."""
        e = self._source_entry()
        found = Results(find_run(run, e.results if e else ()), e.reviews if e else None)
        found.extra = self.tag()
        return found

    def lens_source_lines(self, results: Results):
        """How a verdict's anchor reads its lines: the project's checkout, from the source."""
        e = self._source_entry()
        return git_source_lines(e.checkouts, results.project) if e else None

    def graph_revision(self, project: str) -> str | None:
        """The revision the open source was read at for ``project`` (asked once), to mark
        results judged at another one stale; None when the source cannot say."""
        key = (self.source_name or "", project)
        if key not in self._revisions:
            explorer = self.graph_widget.explorer
            ask = getattr(explorer.source if explorer is not None else None, "revision", None)
            try:
                self._revisions[key] = ask(project) if ask is not None else None
            except Exception:  # noqa: BLE001 - a source that cannot say: no revision
                self._revisions[key] = None
        return self._revisions[key]

    def is_stale(self, results: Results, uid: str) -> bool:
        """Whether a result was judged at another revision than the graph's (if known)."""
        revision = self.graph_revision(results.project)
        return bool(revision) and not same_revision(results.records[uid].revision, revision)

    def _lens_picked(self, uids: list[str], collections: list[Results]) -> None:
        """The picked lenses in the view: members highlighted, their results as an overlay."""
        self.gk.highlight(*uids)
        values: dict[str, dict] = {}
        for res in collections:
            for uid, v in overlay_values([res], self.graph_revision(res.project)).items():
                values.setdefault(uid, {}).update(v)
        self.gk.overlay(values or None)

    def lens_query(self, name: str, args) -> list[str]:
        """A query lens's members: the named query's nodes, shown in the view."""
        return self.gk.query(name, **dict(args))

    def parts_catalog(self, item_id: str | None = None) -> PartsCatalog:
        """The job builder's parts: the work item's own (when given), the project's, and the
        shared directory from Settings."""
        places = project_places(self.work_items_dir(), item_id, self.settings.shared_parts_dir)
        return PartsCatalog(places)

    def _builder_catalog(self) -> PartsCatalog:
        """The catalog the chat tools see: with the work item open in the job builder."""
        job = self.core.job
        return self.parts_catalog(job.get("work_item") or None if job else None)

    def set_chat_explore(self, on: bool) -> None:
        """Explore only: the chat is offered the tools that read or change the view, from its
        next request (tool_profiles, explore mode)."""
        self.chat_explore = on
        if self.explore_action.isChecked() != on:
            self.explore_action.setChecked(on)
        what = "explore only: it saves and runs nothing" if on else "every tool it is allowed"
        self.statusBar().showMessage(f"Chat: {what}", 8000)

    def _tool_offered(self, spec) -> bool:
        """The tool profile of the chat in use (tool_profiles)."""
        core = getattr(self, "core", None)
        open_ = core is not None and core.job is not None
        engine = tool_profiles.engine_of(self.chat_backend_name)
        explore = getattr(self, "chat_explore", False)
        return tool_profiles.available(spec, engine, open_, explore)

    def _named_queries(self) -> tuple:
        explorer = self.graph_widget.explorer
        return explorer.source.describe().queries if explorer is not None else ()

    def open_job_builder(self, version) -> bool:
        """Open a work item's job in graphkit-core's Job Builder (its latest version: the job
        it links, else a new one), and show it here."""
        try:
            self.core.call(
                "events.action",
                panel="workItems",
                node=f"item:{version.item_id}",
                action="open-in-builder",
            )
        except CoreError as exc:
            self.statusBar().showMessage(f"Job builder: {exc}", 10000)
            return False
        self.core.refresh_state()  # describes the job here (changed), before its notification
        self.show_job_builder()
        return True

    def _core_changed(self) -> None:
        """The core's state changed: a save makes a new iteration of the work item."""
        job = self.core.job
        version = job.get("version") if job else None
        if job and version and self._job_version and version != self._job_version:
            self.work_items.refresh(select=job.get("work_item"), version=version)
        self._job_version = version

    def show_job_builder(self) -> None:
        """Show the builder in the bottom row (the desk shares the row evenly)."""
        self.job_builder_dock.show()
        self.job_builder_dock.raise_()

    # ---- panels shown from the graph's buttons (D28) -------------------------------------
    def _panel_switches(self) -> None:
        """The Explorer, the Cypher viewer, the console, Lenses, Review and the chat: each shown
        from its button down the graph's top right edge, floating over the graph or docked in its
        area (the person's last choice)."""
        sp = QtWidgets.QStyle.StandardPixmap
        self.panel_switches: dict[str, PanelSwitch] = {}
        for name, icons, fallback, tip in [
            (
                "explorer",
                ("folder-git", "folder-open", "folder"),
                sp.SP_DirOpenIcon,
                "Explorer: repositories and folders",
            ),
            (
                "cypher",
                ("code-context", "database", "text-x-script"),
                sp.SP_FileDialogDetailedView,
                "Cypher viewer",
            ),
            (
                "console",
                ("utilities-terminal", "terminal", "system-run"),
                sp.SP_ComputerIcon,
                "Console (Ctrl+`)",
            ),
            (
                "lenses",
                ("view-filter", "search", "edit-find"),
                sp.SP_FileDialogContentsView,
                "Lenses (Ctrl+Shift+L)",
            ),
            (
                "review",
                ("vcs-diff", "document-edit-verify", "dialog-ok-apply"),
                sp.SP_DialogApplyButton,
                "Review a proposed change (Ctrl+Shift+R)",
            ),
            (
                "chat",
                ("internet-chat", "dialog-messages", "mail-message-new"),
                sp.SP_MessageBoxQuestion,
                "Chat (Ctrl+Shift+C)",
            ),
        ]:
            button = self.graph_widget.add_panel_button(name, theme_icon(icons, fallback), tip)
            first = "docked" if name in DOCKED_FIRST else "floating"  # until the person moves it
            switch = PanelSwitch(
                name, self.desk_view, button, app_state.panel_placement(name) or first
            )
            switch.placement_changed.connect(
                lambda placement, n=name: app_state.remember_panel_placement(n, placement)
            )
            self.panel_switches[name] = switch
        self.panel_switches["console"].shown_changed.connect(self._console_shown_changed)

    def dock_panels(self, *names: str) -> None:
        """Show these panels (default: the Cypher viewer and the console) docked in their
        areas."""
        for name in names or ("cypher", "console"):
            self.panel_switches[name].set_placement("docked")

    def set_panel_available(self, name: str, available: bool, why: str = "") -> None:
        """Grey out (or not) a panel's button; every panel is available for now."""
        self.graph_widget.panel_buttons.set_available(name, available, why)

    def _console_shown_changed(self, shown: bool) -> None:
        if self.console_action.isChecked() != shown:
            self.console_action.setChecked(shown)

    # ---- the desk (D69) ------------------------------------------------------------------
    def bottom_docks(self) -> list:
        """The panels shown docked side by side in the bottom row, left to right (their
        dock-like handles)."""
        docked = self.desk.docked()
        row = [sid for sid in docked if self.desk.surface(sid).area == "bottom"]
        return [self.desk_view.handle(sid) for sid in sorted(row, key=lambda sid: docked[sid].x)]

    def _keep_desk(self) -> None:
        """The desk's layout, kept for the next run (once the window is made)."""
        if getattr(self, "_desk_ready", False):
            self._desk_timer.start()

    def _restore_desk(self) -> None:
        """The layout kept from the last run, but every panel starts shown or hidden as it is
        registered (as the docks did); the guide's step is never kept."""
        kept = app_state.load().get("desk")
        if isinstance(kept, dict):
            registered = {s.id: s.shown for s in self.desk.surfaces}
            kept = dict(kept)
            kept["surfaces"] = [
                {**x, "shown": registered.get(x.get("id"), x.get("shown", True))}
                if isinstance(x, dict)
                else x
                for x in kept.get("surfaces") or []
            ]
            self.desk_view.restore(kept)
        else:
            self.desk_view.op({"op": "scheme", "value": scheme_of_theme(self.settings.theme)})
        self._desk_timer = QtCore.QTimer(self)
        self._desk_timer.setSingleShot(True)
        self._desk_timer.setInterval(400)
        self._desk_timer.timeout.connect(lambda: app_state.remember(desk=self.desk.to_json()))
        self.desk_view.changed.connect(self._keep_desk)
        self._desk_ready = True

    def _layout_menu(self) -> None:
        """Layout: the standard layout, Make room, the desk's zoom, and its looks."""
        menu = self.menuBar().addMenu("La&yout")
        self.layout_menu = menu
        act = menu.addAction("&Standard layout")
        act.setToolTip("Every panel home, docked, at its standard size; the desk at 100%")
        act.triggered.connect(lambda _=False: self.desk_view.op({"op": "standard"}))
        self.make_room_action = menu.addAction("&Make room for what is in focus")
        self.make_room_action.setCheckable(True)
        self.make_room_action.setChecked(self.settings.make_room)
        self.make_room_action.toggled.connect(
            lambda on: self.room.apply(on, self.settings.make_room_movement)
        )
        menu.addSeparator()
        self.desk_view.zoom_actions(menu)
        menu.addSeparator()
        self._look_at = menu.addSeparator()  # the looks go above it, made afresh on each show
        self._look_actions: list[QtGui.QAction] = []
        menu.aboutToShow.connect(lambda: self._refresh_looks(menu))
        self._refresh_looks(menu)
        self.desk_shortcuts = self.desk_view.bind_keys(self)

    def _panels_menu(self, view: QtWidgets.QMenu) -> None:
        """View > Panels: every panel of the desk, ticked while shown."""
        panels = view.addMenu("&Panels")
        for s in self.desk.surfaces:
            if s.id in self.desk_view.fixed:
                continue
            a = panels.addAction(s.title)
            a.setCheckable(True)
            a.triggered.connect(lambda on, sid=s.id: self._show_surface(sid, on))
            panels.aboutToShow.connect(
                lambda a=a, sid=s.id: a.setChecked(self.desk.surface(sid).shown)
            )

    def _refresh_looks(self, menu: QtWidgets.QMenu) -> None:
        """Density, Motion, Scheme and Tone as the desk has them now (an agent may have
        changed them)."""
        for a in self._look_actions:
            menu.removeAction(a)
        tmp = QtWidgets.QMenu(menu)
        self.desk_view.look_menus(tmp)
        self._look_actions = list(tmp.actions())
        for a in self._look_actions:
            menu.insertAction(self._look_at, a)

    def _show_surface(self, sid: str, on: bool) -> None:
        switch = self.panel_switches.get(sid)
        if switch is not None:
            switch.set_shown(on)
        else:
            self.desk_view.op({"op": "show" if on else "hide", "surface": sid})

    def _desk_look(self) -> None:
        """The menu bar's menus in the theme's scheme and the look's density (the panels style
        themselves; a style sheet on the whole window would restyle every widget in it)."""
        look = self.desk.look
        sheet = design.app_qss(self.desk.theme["scheme"], look["density"], self.desk_view.base_px)
        self.menuBar().setStyleSheet(sheet)
        colours = design.COLOURS[design.scheme_of(self.desk.theme["scheme"])]
        bar = self.statusBar()
        bar.setStyleSheet(status_bar_qss(colours, self.desk_view.base_px) + switches_sheet(colours))
        bar.setContentsMargins(*STATUS_MARGINS)
        self._status_strut.set_height(status_line_height(self.desk_view.base_px))

    def set_console_shown(self, shown: bool) -> None:
        self.panel_switches["console"].set_shown(shown)

    # ---- console and preview -----------------------------------------------------------
    def _console_panel(self) -> QtWidgets.QWidget:
        """The console's dock: Console / Preview buttons, the preview's Show choice, and the
        two views in a stack (the console keeps its history while the preview is shown)."""
        panel = QtWidgets.QWidget()
        self.console_button = QtWidgets.QToolButton()
        self.console_button.setText("Console")
        self.preview_button = QtWidgets.QToolButton()
        self.preview_button.setText("Preview")
        group = QtWidgets.QButtonGroup(panel)
        for i, b in enumerate((self.console_button, self.preview_button)):
            b.setCheckable(True)
            group.addButton(b, i)
        self.console_button.setChecked(True)
        self.preview_source = QtWidgets.QComboBox()
        for key, title in PREVIEW_SOURCES:
            self.preview_source.addItem(title, key)
        self.preview_source.currentIndexChanged.connect(lambda _: self.refresh_preview())
        # material text comes from outside: shown as written unless asked to render
        self.render_materials = QtWidgets.QCheckBox("Render Markdown")
        self.render_materials.setToolTip(
            "Materials are shown as text by default: rendering could hide what the source says"
        )
        self.render_materials.toggled.connect(lambda _: self.refresh_preview())
        self.console.output.textChanged.connect(self._console_output)
        # input on top, output below (a splitter); history and exceptions open under them
        self.console_panel = ConsolePanel(self.console)
        # its smaller forms slide as the desk's look says (reduced motion: at once)
        self.console_panel.motion = lambda: design.MOTION_MS[self.desk.look["motion"]]
        self.console_input = self.console_panel.input
        TypeIntoInput(self.console.output, self.console_input)  # typing anywhere in it works
        self.console_stack = QtWidgets.QStackedWidget()
        self.console_stack.addWidget(self.console_panel)
        self.console_stack.addWidget(self.preview)
        group.idClicked.connect(self.set_console_mode)
        # the buttons and choices go in the dock's title row (title_controls, once docked)
        self.console_controls = QtWidgets.QWidget()
        head = QtWidgets.QHBoxLayout(self.console_controls)
        head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(self.console_button)
        head.addWidget(self.preview_button)
        self.show_label = QtWidgets.QLabel("Show:")
        head.addWidget(self.show_label)
        head.addWidget(self.preview_source, 1)
        head.addWidget(self.render_materials)
        head.addStretch(1)
        head.addWidget(self.console_panel.history_button)
        head.addWidget(self.console_panel.exceptions_button)
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, PAD, 0)
        layout.addWidget(self.console_stack, 1)
        self.set_console_mode(0)
        return panel

    def set_console_mode(self, mode: int | str) -> None:
        """0 or "console": the Python console; 1 or "preview": the text / Markdown preview."""
        index = {"console": 0, "preview": 1}.get(mode, mode)
        self.console_stack.setCurrentIndex(int(index))
        (self.console_button, self.preview_button)[int(index)].setChecked(True)
        for w in (self.show_label, self.preview_source):
            w.setVisible(index == 1)
        for w in (self.console_panel.history_button, self.console_panel.exceptions_button):
            w.setVisible(index == 0)
        self.render_materials.setVisible(
            index == 1 and self.preview_source.currentData() == "material"
        )
        if index == 0:
            self._mark_console_output(False)
        dock = getattr(self, "console_dock", None)  # None: the panel is being made
        if dock is not None:
            dock.setWindowTitle("Console" if index == 0 else "Preview")
        if index == 1:
            self.refresh_preview()

    def show_in_preview(self, source: str) -> None:
        """Flip to the preview and show one of PREVIEW_SOURCES ("version", "material",
        "draft", "part")."""
        self.preview_source.setCurrentIndex(self.preview_source.findData(source))
        self.set_console_shown(True)
        self.set_console_mode("preview")

    def refresh_preview(self) -> None:
        if self.console_stack.currentIndex() != 1:
            return  # nothing to render while the console is shown
        source = self.preview_source.currentData()
        self.render_materials.setVisible(source == "material")
        title, text, fmt = self._preview_content(source)
        render = source != "material" or self.render_materials.isChecked()
        self.preview.show_text(title, text, fmt, render)

    def _console_output(self) -> None:
        console = self.panel_switches["console"]
        hidden = not console.shown() or self.console_stack.currentIndex() != 0
        if hidden:
            self._mark_console_output(True)

    def _mark_console_output(self, unseen: bool) -> None:
        """Mark the Console button and the console toggle while output waits unseen."""
        self.console_unseen = unseen
        self.console_button.setText("Console" + (UNSEEN if unseen else ""))
        tip = "New console output" if unseen else ""
        self.console_button.setToolTip(tip)
        action = getattr(self, "console_action", None)  # made with the menus, after the panel
        if action is not None:
            action.setText("&Console" + (UNSEEN if unseen else ""))
            action.setToolTip(tip or "Show or hide the console")

    def _preview_content(self, source: str) -> tuple[str, str, str]:
        if source == "version":
            v = self.work_items.current_version()
            if v is None:
                return "No work item selected", "", "txt"
            return f"{v.title}, {v.label}", v.body, "md"
        if source == "material":
            m = self.work_items.materials_pane.current()
            if m is None:
                return "No material selected (Work items, Materials tab)", "", "txt"
            try:
                text = m.text()
            except OSError as exc:
                text = str(exc)
            return f"{m.title} ({m.id})", text, m.content_path.suffix
        if source == "draft":
            if self.core.job is None:
                return "No job open in the job builder", "", "txt"
            try:
                d = self.core.tool("read_job_draft", {})
            except CoreError as exc:
                return f"graphkit-core: {exc}", "", "txt"
            text = yaml.safe_dump(
                {
                    "name": d.get("name", ""),
                    "notes": d["fields"].get("notes", ""),
                    "spec": d.get("spec"),
                },
                sort_keys=False,
                allow_unicode=True,
                width=100,
            )
            title = f"Job draft {d.get('name') or '(no name yet)'}, as it would be saved"
            return title, text, "yaml"
        if source == "part":
            part = self.job_builder.selected_part()
            if part is None:
                return "No part selected (Job builder, parts catalog)", "", "txt"
            v = part.versions[-1]
            return f"{part.kind} {v.ref} ({part.origin})", v.text(), "yaml"
        return "", "", "txt"

    def _use_palette(self, root: Path) -> None:
        """The work items folder's palette.toml, if it has one, names the colours (D33)."""
        path = root / "palette.toml"
        self.palette_problem = ""
        if not path.is_file():
            use_palette(None)
            return
        try:
            use_palette(load_palette(path))
        except PaletteError as exc:
            use_palette(None)
            self.palette_problem = f"palette.toml not used: {exc}"
            print(self.palette_problem, file=sys.stderr, flush=True)

    def _update_work_items_dir(self) -> None:
        root = self.work_items_dir()
        # saved perspectives (D25) are kept with the work items, so they are shared alike
        self.gk.perspectives = PerspectiveStore(root / "perspectives")
        self.gk.tuning_sets = TuningStore(root / "tuning-sets")  # D32, kept alike
        self.gk.walk_templates = walk_templates(root)
        self._use_palette(root)
        if root != self.work_items.store.root:
            self.work_items.set_store(WorkItemStore(root))
        builder = getattr(self, "job_builder", None)
        if builder is not None:  # Settings may change the places too (shared parts)
            builder.reload_catalog()
        lenses = getattr(self, "lenses", None)
        if lenses is not None:  # another source: other lenses, results and reviews
            lenses.refresh()
            self.gk.widget.refresh_lenses()
            self.changes.refresh()

    def show_work_items(self) -> None:
        self.work_items_dock.show()
        self.work_items_dock.raise_()

    def open_work_item(self, item_id: str) -> None:
        """Select a work item in the work items widget and bring it into view."""
        self.work_items.refresh(select=item_id)
        self.show_work_items()

    def show_agent_write(self, entry: dict) -> None:
        """A write Claude Code made: a notice that stays a while and takes no focus."""
        self.statusBar().showMessage(agent_write_line(entry), NOTICE_MS)
        if self.agent_writes.isVisible():
            self.agent_writes.refresh()

    def open_work_item_in_chat(self, version) -> None:
        """Start a conversation about a work item version: a prompt (not sent) that asks the
        model to read it with its tool, so the file's text reaches the model as tool data."""
        self.ask_in_chat(
            f'Let\'s work on the work item "{version.title}" ({version.item_id}, '
            f"{version.ref}). Read it with read_work_item first, then help me develop it. When "
            "we have more, save where things stand as a new iteration."
        )

    def open_material_in_chat(self, item_id: str, material) -> None:
        """A prompt (not sent) to read a material with its tool, as data, in its work item."""
        self.ask_in_chat(
            f'Read the material "{material.title}" ({material.id}) of work item {item_id} with '
            "read_material, and tell me what it adds to the work item."
        )

    def view_material(self) -> ViewMaterial:
        """What the graph view shows, as a material (graphkit-core ``view_material``), each
        node with the revision its project was read at (asked once per project and source)."""
        explorer = self.graph_widget.explorer
        source = explorer.source if explorer is not None else None
        ask = getattr(source, "revision", None)
        known: dict[str, str | None] = {}

        def revision(node) -> str | None:
            project = str(node.properties.get("project") or "")
            if ask is None:
                return None
            if project not in known:
                try:
                    known[project] = ask(project) if project else ask()
                except Exception:  # noqa: BLE001 - a source that cannot say: no revision
                    known[project] = None
            return known[project]

        return view_material(self.gk, revision)

    def ask_keep_view(self, item_id: str, summary: str | None = None) -> None:
        """Materials > Keep view: the view as a private material of ``item_id``; asks for a
        one-line summary unless given."""
        try:
            vm = self.view_material()
        except ValueError as exc:
            self.statusBar().showMessage(str(exc), 8000)
            return
        if summary is None:
            summary, ok = QtWidgets.QInputDialog.getText(
                self,
                "Keep view",
                f"{vm.title}\n{vm.nodes} nodes, {vm.edges} edges.\n\nWhat does it show (one line)?",
            )
            if not ok:
                return
        m = Materials(self.work_items.store.root).add(
            item_id,
            vm.title,
            vm.markdown,
            "md",
            "excerpt",
            vm.origin,
            summary=summary.strip(),
            anchors=vm.anchors,
            author=self.author(),
            tags=["graph-view"],
        )
        self.work_items.materials_pane.refresh(m.id)
        self.statusBar().showMessage(f"Kept the view as material {m.id}", 8000)

    def show_anchors(self, node_ids: list) -> None:
        """Show, select and frame the nodes a material is anchored to, where the source has
        them (also present.select from graphkit-core)."""
        shown = []
        for node_id in node_ids:
            try:
                node_id = self.gk.canonical(node_id)  # a bare key (a codegraph uid): its id
                self.gk.show(node_id, replace=False)
                shown.append(node_id)
            except (KeyError, ValueError) as exc:
                self.statusBar().showMessage(f"Not in this source: {node_id} ({exc})", 8000)
        if shown:
            self.gk.select(*shown)
            self.gk.frame(*shown)

    def show_lens_members(self, uids: list) -> None:
        """Show in view: a lens's members alone, in place of what was shown, fitted beside
        the panel (Highlight marks them; none is selected, so no one node's card opens)."""
        ids, missing = [], 0
        for uid in uids:
            try:
                ids.append(self.gk.canonical(uid))
            except (KeyError, ValueError):
                missing += 1
        try:
            if ids:
                self.gk.show(*ids)
        except (KeyError, ValueError):  # a source that only says so when asked: one by one
            wanted, ids = ids, []
            for node_id in wanted:
                try:
                    self.gk.show(node_id, replace=not ids)
                    ids.append(node_id)
                except (KeyError, ValueError):
                    missing += 1
        if ids:
            self.graph_widget.fit_all()
        what = "member" if len(ids) == 1 else "members"
        text = f"{len(ids)} {what} of {self.lenses.picked_title()} shown"
        if missing:
            text += f"; not in this source: {missing}"
        self.graph_widget.status.setText(text)

    def ask_in_chat(self, text: str) -> None:
        """Put a prompt in the chat's box for the user to edit and send (never sent here)."""
        self.chat_dock_widget.show()
        self.chat_dock_widget.raise_()
        self.chat.prompt.setPlainText(text)
        self.chat.prompt.setFocus()

    # ---- the editor link (D18) ---------------------------------------------------------
    def set_editor_link(self, on: bool) -> None:
        """Open or close the editor link: a local socket (this user only) where an editor,
        a script or the MCP shim calls this window's tools (rpc.protocol)."""
        from graphkit_core.rpc.protocol import Dispatcher
        from qt_graphkit_app.rpc.server import LinkServer

        if not on:
            if self.link is not None:
                self.presenter.closing()
                self.presenter.cancel()
                self.guide_display.guide.finish()
                heard = self.guide_display.guide.heard
                heard.left(heard.key)
                self.link.stop()
                self.link = None
        elif self.link is None:
            dispatcher = Dispatcher(
                LinkServer.new_token(),
                lambda: [
                    *self.toolbox.all_specs,
                    self.editor_focus.spec(),
                    *guide_tools(self.guide_display.guide),  # over the link only, for now
                    *self.code.tools(),  # likewise
                    # the desk's layout (D69): a guide brings panels into view
                    *layout_tools(
                        lambda: self.desk,
                        self.desk_view.apply_strict,
                        lambda: self.desk_view.hovered,
                    ),
                ],
                self._link_offered,
                approver=lambda spec, args: bool(
                    self.toolbox.approver and self.toolbox.approver(spec, args)
                ),
                info=self._link_info,
                called=self._link_called,
                calling=self._link_calling,
                refuse=self.guide_display.guide.refuse,  # paused or stopped: hands off the view
            )
            dispatcher.add_method("view.show", self._link_show)
            dispatcher.add_method("window.raise", self._link_raise)
            dispatcher.add_method("editor.focus", self.editor_focus.set)
            for name, method in self.presenter.methods().items():
                dispatcher.add_method(name, method)
            link = LinkServer(dispatcher, str(self.work_items_dir()), self)
            heard = self.guide_display.guide.heard
            heard.caller, link.left = lambda: link.caller, heard.left
            try:
                name = link.start()
            except OSError as exc:
                self.statusBar().showMessage(str(exc), 10000)
                on = False
            else:
                self.link = link
                self.statusBar().showMessage(f"Editor link open: {name}", 8000)
        if self.link_action.isChecked() != on:
            self.link_action.blockSignals(True)
            self.link_action.setChecked(on)
            self.link_action.blockSignals(False)

    def _link_offered(self, spec, initiator: str) -> bool:
        """The person acting in the editor gets every tool; a model (asked in the app or in its
        host, ``agent`` or ``host-agent``), Claude's profile."""
        if initiator == "user":
            return True
        open_ = self.core.job is not None
        return tool_profiles.available(spec, tool_profiles.CLAUDE, open_)

    def _link_info(self) -> dict:
        return {
            "app": "qt-graphkit-app",
            "pid": os.getpid(),
            "work_items_dir": str(self.work_items_dir()),
            "work_item": self.work_items.current_item_id(),
            "source": self.source_name,
        }

    def _link_calling(self, _name: str, initiator: str) -> None:
        self._link_caller = initiator  # made_with() says who drafted what the tool writes
        self.gk.driver = by_initiator(initiator)  # and the trail, who made each step (D35)

    def _link_called(self, name: str, args, outcome, initiator: str) -> None:
        self._link_caller = None
        self.gk.driver = PERSON  # the call is over
        if initiator == "host-agent" and self.link is not None:
            self._agent_wrote(name, args, outcome)
        if self.explorer.is_tool(name):
            return  # its result is not there yet, and it is about the caller's work, not the chat's
        if not name.startswith((f"{GUIDE_GROUP}_", f"{EXHIBIT_GROUP}_", f"{LAYOUT_GROUP}_")):
            self.toolbox.called.emit(name, args, outcome)  # as if the chat had called it

    def _agent_wrote(self, name: str, args, outcome) -> None:
        """A write Claude Code made through this window's link: kept in the core's log and
        shown, as the core does for its own tools (the entry and the log are the core's)."""
        spec = next((s for s in self.link.dispatcher.specs() if s.name == name), None)
        if spec is None or spec.side_effect not in ("write", "run"):
            return
        writes = AgentWrites(self.work_items_dir())
        entry = writes.entry(
            name,
            args if isinstance(args, dict) else {},
            WHO,
            outcome.content if outcome.is_error else "",
        )
        try:
            writes.record(entry)
        except OSError as exc:  # the write itself stands; say why it is not kept
            self.statusBar().showMessage(f"Agent write not kept: {exc}", NOTICE_MS)
            return
        self.show_agent_write(entry)

    def _link_show(self, params) -> dict:
        nodes = [str(n) for n in params.get("nodes", [])]
        self.show_anchors(nodes)
        return {"shown": nodes}

    def _link_raise(self, _params) -> dict:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        return {"ok": True}

    def core_presenting(self) -> bool:
        """graphkit-core is connected to this window's link (it presents here, B5)."""
        return self.link is not None and CORE_CLIENT in self.link.clients

    def _open_in_editor_menu(self, menu, node_id: str) -> None:
        if self.core_presenting():
            act = menu.addAction("Open in editor")
            act.setToolTip("VS Code opens this node's file at its line (through graphkit-core)")
            act.triggered.connect(lambda _=False, n=node_id: self.open_in_editor(n))

    def open_in_editor(self, node_id: str) -> None:
        """Ask graphkit-core to open a node's place in the editors (``events.open``): where
        the node's text is, is the core's to find (``graphkit_core.locate``)."""
        self.notify_link("events.open", {"id": node_id, "source": self.source_name or ""})
        self.statusBar().showMessage(f"Opening {node_id} in the editor...", NOTICE_MS)

    def open_selected_in_editor(self) -> None:
        selected = list(self.gk.selected)
        if not self.core_presenting():
            self.statusBar().showMessage(
                "Open in editor needs graphkit-core on the editor link (open the link; VS Code "
                "starts the core)",
                NOTICE_MS,
            )
        elif len(selected) != 1:
            self.statusBar().showMessage("Select one node to open it in the editor", NOTICE_MS)
        else:
            self.open_in_editor(selected[0])

    def notify_link(self, method: str, params: dict | None = None) -> None:
        if self.link is not None:
            self.link.notify(method, params)

    def _tool_calling(self, name: str) -> None:
        if self.explorer.is_tool(name):
            return  # it changes no view, and git may take long
        self.gk.driver = CHAT  # the steps this call makes are the chat's (D35)

    def _tool_called(self, name: str, _args, outcome) -> None:
        self.gk.driver = PERSON  # the call is over: what happens next is the person's
        if name == "publish_view" and not outcome.is_error:
            self.viewer.refresh()
            self.panel_switches["cypher"].set_shown(True)
        if name in WORK_ITEM_WRITES and not outcome.is_error:
            self.work_items.refresh(select=_written_item(outcome.content))  # open what it wrote
        if name in DRIVING_WRITES and not outcome.is_error:
            self.work_items.refresh()  # the dot and the line, at once
        if name in WORK_ITEM_WRITES | MATERIAL_WRITES | DRIVING_WRITES and not outcome.is_error:
            self.notify_link("workItems.changed", {"tool": name})
        if name in MATERIAL_WRITES and not outcome.is_error:
            self.work_items.refresh_materials()
        if name in PART_WRITES and not outcome.is_error:
            self.job_builder.reload_catalog()
        if name in LENS_WRITES and not outcome.is_error:
            self.lenses.refresh()  # a new lens, or a verdict given in the chat
            self.gk.widget.refresh_lenses()
        if name in VARIANT_CHANGES and not outcome.is_error:
            self.work_items.variants_pane.refresh()  # a new matrix, or a run started or stopped

    def ask_query(self, spec) -> bool:
        """Ask for a named query's parameters, then run it off the GUI thread."""
        params = {}
        for p in spec.params:
            text, ok = QtWidgets.QInputDialog.getText(self, spec.title or spec.name, f"{p}:")
            if not ok:
                return False
            params[p] = text.strip()
        return self.run_query(spec.name, **params)

    def run_query(self, name: str, **params) -> bool:
        self.views.record("query", query=name, params=params)
        return self.graph_widget.load_async(named=name, params=params)

    def _selection_for_viewer(self, node_ids: list[str]) -> None:
        if node_ids:
            self.views.record("selection", nodes=list(node_ids[:20]), count=len(node_ids))
        self.viewer._show_status()

    def expand_selected(self) -> None:
        for node_id in self.gk.selected:
            self.gk.expand(node_id)

    def hide_selected(self) -> None:
        if self.graph_widget.aside:  # nobody sees what would go
            return
        self.gk.hide(*self.gk.selected)

    def show_text_selected(self) -> None:
        """Open text viewers beside the selected nodes that have text; say why for the rest."""
        if not self.gk.selected:
            self.graph_widget.status.setText("Show text: select a node first")
            return
        refused = self.gk.show_text()
        if refused:
            why = "; ".join(f"{self.gk.node(i).label}: {r}" for i, r in list(refused.items())[:3])
            self.graph_widget.status.setText(f"No text for {len(refused)} node(s) - {why}")

    def run_script(self, path: str | Path) -> dict:
        """Run a Python script with this window's console names (gk, ...); returns its globals."""
        return runpy.run_path(str(path), init_globals=dict(self.namespace))


class EmptyHint(QtWidgets.QLabel):
    """A line in the middle of the empty graph view, until a source is opened."""

    TEXT = "No source open: choose one in the Source menu, or ask Claude to open one."

    def __init__(self, view: QtWidgets.QWidget) -> None:
        super().__init__(self.TEXT, view)
        self.setObjectName("empty-hint")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setStyleSheet("color: palette(mid); font-size: 15px; background: transparent;")
        view.installEventFilter(self)
        self.setGeometry(view.rect())

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        if event.type() == QtCore.QEvent.Type.Resize:
            self.setGeometry(obj.rect())
        return super().eventFilter(obj, event)


def _written_item(content: str) -> str | None:
    """The work item id in a work item tool's result, or None if it names none."""
    try:
        data = json.loads(content)
    except ValueError:
        return None
    return data.get("id") if isinstance(data, dict) else None


def copy_text(text: str) -> None:
    """To the clipboard (tests put another one here)."""
    QtWidgets.QApplication.clipboard().setText(text)


def system_player(after) -> FoundPlayer:
    """What plays the recordings of the settings' voices (D42)."""
    return FoundPlayer(after)


def system_voice(after, rate: int) -> SpdSay:
    """The voice callouts are read with: this computer's own (tests put a silent one here)."""
    return SpdSay(after, rate)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="qt-graphkit-app",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--source", help="source to open at start (demo, or one in the config)")
    ap.add_argument("--config", type=Path, help="sources config (default: see sources.py)")
    ap.add_argument("--script", help="Python script to run once the window is up (names: gk ...)")
    ap.add_argument(
        "--editor-link",
        action="store_true",
        help="open the editor link (a local socket for VS Code and scripts) at start",
    )
    return ap.parse_args(argv)


def build_window(args: argparse.Namespace) -> MainWindow:
    sources = registry(args.config)
    if args.source and args.source not in sources:
        raise SystemExit(f"unknown source {args.source!r}; known: {', '.join(sources)}")
    window = MainWindow(sources, load_llms(args.config))
    start = args.source or app_state.last_source()
    if start in sources:  # --source, else the one open when the app last ran
        window.open_source(start)
    if args.editor_link or window.settings.editor_link:
        window.set_editor_link(True)
    if args.script:
        window.run_script(args.script)
    return window


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    window = build_window(args)
    before = sys.excepthook

    def offer_a_note(kind, value, tb):  # an error inside the app: a quick note offered (D68)
        try:
            window.quick_notes.error(f"{kind.__name__}: {value}")
        except Exception:  # noqa: BLE001 - never in the way of the error itself
            pass
        before(kind, value, tb)

    sys.excepthook = offer_a_note
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())


def core_draft_tools(core: CoreClient) -> list:
    """The job draft tools for this window's chat: the core's own, called over its link, so
    the chat fills the job VS Code shows (B5)."""

    def proxy(name: str):
        return lambda **args: core.tool(name, args)

    specs = draft_tools(lambda: None, lambda draft, step: None, lambda: None)
    return [dataclasses.replace(s, handler=proxy(s.name)) for s in specs]
