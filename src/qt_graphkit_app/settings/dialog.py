"""``SettingsDialog``: the user's Claude API key and choices, and their local model servers.

Keys typed here go to the user's keyring (``settings.keys``) when OK is pressed, never to a file;
a stored key is never shown again, only replaced or removed. Everything else goes to the user's
``settings.toml`` (``settings.store``). Local model servers listed in the hand-written
``sources.toml`` are shown but edited in that file. So are the voices that read callouts aloud
(D42), which are written by hand in ``settings.toml``: what is there when OK is pressed stays.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from graphkit_core.exhibit.change_page import COLOUR_BLIND, STANDARD
from graphkit_core.local_llm import LLMConfigError, LocalLLMConfig
from graphkit_core.settings import keys
from graphkit_core.settings.store import (
    CLAUDE_MODELS,
    EFFORTS,
    MESSAGE_SIZES,
    MIN_OPACITY,
    PANEL_TEXT,
    THEMES,
    ClaudeSettings,
    Settings,
    SettingsError,
    save_settings,
    settings_path,
)
from graphkit_core.talk import Recordings
from qt_graphkit._qt import QtCore, QtWidgets, Signal

NAME_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789-_")


def check_claude_key(key: str | None) -> str:
    """One free request (list models) with ``key``, or the SDK's own lookup when None."""
    import anthropic

    try:
        client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        page = client.models.list(limit=1)
        return f"Key accepted ({page.data[0].id if page.data else 'no models listed'})."
    except anthropic.AuthenticationError:
        return "Key refused by the API (check it was copied whole)."
    except anthropic.APIConnectionError:
        return "Cannot reach the API (network)."
    except anthropic.APIStatusError as exc:
        return f"API error {exc.status_code}: {exc.message}"
    except TypeError as exc:
        if "authentication method" in str(exc):
            return "No key: type one above, or set ANTHROPIC_API_KEY."
        raise


class _Result(QtCore.QObject):
    ready = Signal(str)  # emitted from a worker thread, delivered on the GUI thread


@dataclass
class _LLMEntry:
    original: str | None  # its name when the dialog opened (None: added here)
    fields: dict[str, Any]
    has_stored_key: bool = False
    new_key: str = ""
    clear_key: bool = False


class SettingsDialog(QtWidgets.QDialog):
    def __init__(
        self,
        settings: Settings,
        file_llms: dict[str, LocalLLMConfig] | None = None,
        parent: QtWidgets.QWidget | None = None,
        path: Path | None = None,
        key_tester: Callable[[str | None], str] = check_claude_key,
        recordings: Recordings | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(720, 520)
        self.original = settings
        self.settings = settings  # the saved settings once OK is pressed
        self.file_llms = dict(file_llms or {})
        self.path = path
        self.key_tester = key_tester
        self.changed_keys: set[str] = set()  # chat backend names whose key changed on OK
        self.store = keys.store_name()

        tabs = QtWidgets.QTabWidget()
        tabs.addTab(self._claude_tab(settings), "Claude")
        tabs.addTab(self._llm_tab(settings), "Local LLMs")
        tabs.addTab(self._general_tab(settings), "General")
        self.recordings = recordings
        if recordings is not None:
            now = settings.with_hand_written(path)  # it may have been edited meanwhile
            tabs.addTab(self._voices_tab(now, recordings), "Voices")
        self.tabs = tabs
        tabs.currentChanged.connect(self._tab_changed)
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok
            | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(tabs)
        layout.addWidget(buttons)

    # ---- Claude --------------------------------------------------------------------------
    def _claude_tab(self, settings: Settings) -> QtWidgets.QWidget:
        page = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(page)
        self.claude_stored = self._stored(keys.CLAUDE)
        self.claude_clear = False
        self.claude_status = QtWidgets.QLabel()
        self.claude_status.setWordWrap(True)
        form.addRow(self.claude_status)

        self.claude_key = QtWidgets.QLineEdit()
        self.claude_key.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.claude_key.setPlaceholderText("sk-ant-... (from platform.claude.com > API keys)")
        show = QtWidgets.QCheckBox("Show")
        show.toggled.connect(
            lambda on: self.claude_key.setEchoMode(
                QtWidgets.QLineEdit.EchoMode.Normal if on else QtWidgets.QLineEdit.EchoMode.Password
            )
        )
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.claude_key)
        row.addWidget(show)
        form.addRow("API key:", row)

        self.claude_remove = QtWidgets.QPushButton("Remove stored key")
        self.claude_remove.clicked.connect(self._remove_claude_key)
        self.claude_test = QtWidgets.QPushButton("Test key")
        self.claude_test.clicked.connect(self._test_claude)
        self.claude_test_result = QtWidgets.QLabel()
        self.claude_test_result.setWordWrap(True)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.claude_remove)
        row.addWidget(self.claude_test)
        row.addWidget(self.claude_test_result, 1)
        form.addRow(row)
        self._result = _Result(self)
        self._result.ready.connect(self._tested)

        self.claude_model = QtWidgets.QComboBox()
        self.claude_model.setEditable(True)  # any model id the API offers
        self.claude_model.addItems(CLAUDE_MODELS)
        self.claude_model.setCurrentText(settings.claude.model)
        form.addRow("Model:", self.claude_model)
        self.claude_effort = QtWidgets.QComboBox()
        self.claude_effort.addItems(EFFORTS)
        self.claude_effort.setCurrentText(settings.claude.effort)
        form.addRow("Effort:", self.claude_effort)
        self.claude_max_tokens = QtWidgets.QSpinBox()
        self.claude_max_tokens.setRange(1, 128000)
        self.claude_max_tokens.setSingleStep(1000)
        self.claude_max_tokens.setValue(settings.claude.max_tokens)
        form.addRow("Max tokens per reply:", self.claude_max_tokens)

        note = QtWidgets.QLabel(
            "Requests are billed to the Claude Console organization the key belongs to, "
            "separately from any claude.ai or Claude Code subscription. Each user of this "
            "computer stores their own key."
        )
        note.setWordWrap(True)
        form.addRow(note)
        self._claude_status_text()
        return page

    def _stored(self, entry: str) -> bool:
        try:
            return keys.get_key(entry) is not None
        except keys.KeyStoreError:
            return False

    def _claude_status_text(self) -> None:
        if self.store is None:
            text = (
                "No keyring on this system, so keys cannot be stored. Set ANTHROPIC_API_KEY "
                "in the environment the app starts from instead."
            )
        elif self.claude_clear:
            text = "The stored key will be removed when you press OK."
        elif self.claude_stored:
            text = f"A key is stored in your keyring ({self.store}). Type a new one to replace it."
        else:
            text = (
                f"No key stored. A key typed here is kept in your keyring ({self.store}); "
                "without one the app uses ANTHROPIC_API_KEY if it is set."
            )
        self.claude_status.setText(text)
        self.claude_remove.setEnabled(self.claude_stored and not self.claude_clear)
        self.claude_key.setEnabled(self.store is not None)

    def _remove_claude_key(self) -> None:
        self.claude_clear = True
        self.claude_key.clear()
        self._claude_status_text()

    def _test_claude(self) -> None:
        typed = self.claude_key.text().strip()
        try:
            key = typed or (None if self.claude_clear else keys.get_key(keys.CLAUDE))
        except keys.KeyStoreError as exc:
            self.claude_test_result.setText(str(exc))
            return
        self.claude_test.setEnabled(False)
        self.claude_test_result.setText("Testing...")

        def run() -> None:
            try:
                text = self.key_tester(key)
            except Exception as exc:  # noqa: BLE001 - shown in the dialog
                text = f"{type(exc).__name__}: {exc}"
            self._result.ready.emit(text)

        threading.Thread(target=run, daemon=True).start()

    def _tested(self, text: str) -> None:
        self.claude_test.setEnabled(True)
        self.claude_test_result.setText(text)

    # ---- Local LLMs ----------------------------------------------------------------------
    def _llm_tab(self, settings: Settings) -> QtWidgets.QWidget:
        self.llm_entries: list[_LLMEntry] = []
        for name, cfg in settings.llms.items():
            fields = {"name": name, **cfg.to_mapping()}
            self.llm_entries.append(
                _LLMEntry(name, fields, has_stored_key=self._stored(keys.llm_key(name)))
            )
        self._row = -1

        page = QtWidgets.QWidget()
        outer = QtWidgets.QHBoxLayout(page)
        left = QtWidgets.QVBoxLayout()
        self.llm_list = QtWidgets.QListWidget()
        for entry in self.llm_entries:
            self.llm_list.addItem(entry.fields["name"])
        left.addWidget(self.llm_list)
        row = QtWidgets.QHBoxLayout()
        add = QtWidgets.QPushButton("Add")
        add.clicked.connect(self.add_llm)
        self.llm_remove = QtWidgets.QPushButton("Remove")
        self.llm_remove.clicked.connect(self.remove_llm)
        row.addWidget(add)
        row.addWidget(self.llm_remove)
        left.addLayout(row)
        if self.file_llms:
            files = QtWidgets.QLabel(
                "Also listed in sources.toml (edit that file): " + ", ".join(self.file_llms)
            )
            files.setWordWrap(True)
            left.addWidget(files)
        outer.addLayout(left, 1)

        self.llm_form = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(self.llm_form)
        self.f_name = QtWidgets.QLineEdit()
        self.f_name.setPlaceholderText("a short name: letters, digits, - and _")
        self.f_name.textEdited.connect(self._rename_item)
        self.f_title = QtWidgets.QLineEdit()
        self.f_title.setPlaceholderText("shown in the Chat menu (optional)")
        self.f_url = QtWidgets.QLineEdit()
        self.f_url.setPlaceholderText("http://127.0.0.1:8080/v1")
        self.f_model = QtWidgets.QLineEdit()
        self.f_model.setPlaceholderText("local")
        self.f_tools = QtWidgets.QCheckBox("Offer the graph tools (the server must support them)")
        self.f_timeout = QtWidgets.QSpinBox()
        self.f_timeout.setRange(1, 86400)
        self.f_timeout.setSuffix(" s")
        self.f_max_tokens = QtWidgets.QSpinBox()
        self.f_max_tokens.setRange(0, 1_000_000)
        self.f_max_tokens.setSpecialValueText("server's default")
        self.f_context = QtWidgets.QSpinBox()
        self.f_context.setRange(0, 10_000_000)
        self.f_context.setSpecialValueText("ask the server")
        self.f_ssh = QtWidgets.QLineEdit()
        self.f_ssh.setPlaceholderText("user@host (optional: reach a server that listens locally)")
        self.f_ssh_command = QtWidgets.QLineEdit()
        self.f_ssh_command.setPlaceholderText("ssh")
        self.f_key = QtWidgets.QLineEdit()
        self.f_key.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.f_key_clear = QtWidgets.QCheckBox("Remove the stored key")
        self.f_key_command = QtWidgets.QLineEdit()
        self.f_key_command.setPlaceholderText("or a command that prints it, e.g. pass show llm")
        for label, widget in [
            ("Name:", self.f_name),
            ("Title:", self.f_title),
            ("URL:", self.f_url),
            ("Model:", self.f_model),
            ("", self.f_tools),
            ("Timeout:", self.f_timeout),
            ("Max tokens:", self.f_max_tokens),
            ("Context tokens:", self.f_context),
            ("SSH tunnel:", self.f_ssh),
            ("SSH command:", self.f_ssh_command),
            ("API key:", self.f_key),
            ("", self.f_key_clear),
            ("API key command:", self.f_key_command),
        ]:
            form.addRow(label, widget)
        outer.addWidget(self.llm_form, 2)

        self.llm_list.currentRowChanged.connect(self._select_llm)
        if self.llm_entries:
            self.llm_list.setCurrentRow(0)
        else:
            self._select_llm(-1)
        return page

    def _select_llm(self, row: int) -> None:
        self._store_form()
        self._row = row
        enabled = 0 <= row < len(self.llm_entries)
        self.llm_form.setEnabled(enabled)
        self.llm_remove.setEnabled(enabled)
        if enabled:
            self._load_form(self.llm_entries[row])

    def _load_form(self, entry: _LLMEntry) -> None:
        f = entry.fields
        self.f_name.setText(f.get("name", ""))
        self.f_title.setText(f.get("title", ""))
        self.f_url.setText(f.get("url", ""))
        self.f_model.setText("" if f.get("model", "local") == "local" else f["model"])
        self.f_tools.setChecked(bool(f.get("tools", True)))
        self.f_timeout.setValue(int(f.get("timeout", 900)))
        self.f_max_tokens.setValue(int(f.get("max_tokens") or 0))
        self.f_context.setValue(int(f.get("context_tokens") or 0))
        self.f_ssh.setText(f.get("ssh_tunnel") or "")
        self.f_ssh_command.setText("" if f.get("ssh_command", "ssh") == "ssh" else f["ssh_command"])
        self.f_key.setText(entry.new_key)
        self.f_key.setPlaceholderText(
            "stored in your keyring (type to replace)"
            if entry.has_stored_key
            else "optional bearer token, kept in your keyring"
        )
        self.f_key.setEnabled(self.store is not None)
        self.f_key_clear.setChecked(entry.clear_key)
        self.f_key_clear.setVisible(entry.has_stored_key)
        self.f_key_command.setText(f.get("api_key_command") or "")

    def _store_form(self) -> None:
        if not 0 <= self._row < len(self.llm_entries):
            return
        entry = self.llm_entries[self._row]
        fields: dict[str, Any] = {
            "name": self.f_name.text().strip(),
            "url": self.f_url.text().strip(),
            "tools": self.f_tools.isChecked(),
            "timeout": self.f_timeout.value(),
        }
        for key, widget in [
            ("title", self.f_title),
            ("model", self.f_model),
            ("ssh_tunnel", self.f_ssh),
            ("ssh_command", self.f_ssh_command),
            ("api_key_command", self.f_key_command),
        ]:
            if widget.text().strip():
                fields[key] = widget.text().strip()
        if self.f_max_tokens.value():
            fields["max_tokens"] = self.f_max_tokens.value()
        if self.f_context.value():
            fields["context_tokens"] = self.f_context.value()
        entry.fields = fields
        entry.new_key = self.f_key.text().strip()
        entry.clear_key = self.f_key_clear.isChecked()

    def _rename_item(self, text: str) -> None:
        item = self.llm_list.item(self._row)
        if item is not None:
            item.setText(text.strip() or "(unnamed)")

    def add_llm(self) -> None:
        names = {e.fields.get("name") for e in self.llm_entries} | set(self.file_llms)
        n = 1
        while f"local{n}" in names:
            n += 1
        name = f"local{n}"
        self.llm_entries.append(_LLMEntry(None, {"name": name, "url": "http://127.0.0.1:8080/v1"}))
        self.llm_list.addItem(name)
        self.llm_list.setCurrentRow(len(self.llm_entries) - 1)
        self.f_name.setFocus()
        self.f_name.selectAll()

    def remove_llm(self) -> None:
        row = self._row
        if not 0 <= row < len(self.llm_entries):
            return
        self._row = -1  # the form belongs to the removed entry: do not store it
        del self.llm_entries[row]
        self.llm_list.takeItem(row)
        self._select_llm(self.llm_list.currentRow())

    # ---- General -------------------------------------------------------------------------
    def _general_tab(self, settings: Settings) -> QtWidgets.QWidget:
        page = QtWidgets.QWidget()
        form = QtWidgets.QFormLayout(page)
        self.start_chat = QtWidgets.QComboBox()
        self.start_chat.setEditable(False)
        form.addRow("Chat at start:", self.start_chat)
        self._fill_start_chat(settings.start_chat)
        self.theme = QtWidgets.QComboBox()
        for name in THEMES:
            self.theme.addItem(name.capitalize(), name)
        self.theme.setCurrentIndex(max(self.theme.findData(settings.theme), 0))
        form.addRow("Appearance:", self.theme)
        # the graph's overlays (D27)
        self.message_size = QtWidgets.QComboBox()
        for name in MESSAGE_SIZES:
            self.message_size.addItem(name.capitalize(), name)
        self.message_size.setCurrentIndex(max(self.message_size.findData(settings.message_size), 0))
        form.addRow("Graph messages:", self.message_size)
        self.panel_text = QtWidgets.QSpinBox()
        self.panel_text.setRange(*PANEL_TEXT)
        self.panel_text.setSingleStep(10)
        self.panel_text.setSuffix(" % of the desktop's text size")
        self.panel_text.setValue(settings.panel_text)
        form.addRow("Panel text:", self.panel_text)
        self.properties_floating = QtWidgets.QCheckBox("Float over the graph (else a side panel)")
        self.properties_floating.setChecked(settings.properties_floating)
        self.properties_opacity = QtWidgets.QSpinBox()
        self.properties_opacity.setRange(int(MIN_OPACITY * 100), 100)
        self.properties_opacity.setSuffix(" % opaque")
        self.properties_opacity.setValue(round(settings.properties_opacity * 100))
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.properties_floating)
        row.addWidget(self.properties_opacity)
        row.addStretch(1)
        form.addRow("Properties:", row)
        self.make_room = QtWidgets.QCheckBox("Make room for what is in focus")
        self.make_room.setChecked(settings.make_room)
        self.make_room.setToolTip(
            "Lenses, the code window and the graph: the one you click in or open gets the room it "
            "needs, and the others fold to a strip at the left edge if they must. Close it, and "
            "everything goes back. What you move, resize or pin stays."
        )
        self.make_room_movement = QtWidgets.QCheckBox("Show the movement")
        self.make_room_movement.setChecked(settings.make_room_movement)
        self.make_room_movement.setEnabled(settings.make_room)
        self.make_room.toggled.connect(self.make_room_movement.setEnabled)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.make_room)
        row.addWidget(self.make_room_movement)
        row.addStretch(1)
        form.addRow("Space:", row)
        self.change_colours = QtWidgets.QCheckBox("Orange and blue instead of red and green")
        self.change_colours.setChecked(settings.change_colours == COLOUR_BLIND)
        self.change_colours.setToolTip(
            "Removed and added lines of a proposed change. They have their signs in both cases."
        )
        form.addRow("Changes:", self.change_colours)
        self.arrangements_space = QtWidgets.QCheckBox("Offer planes in space (the stack)")
        self.arrangements_space.setChecked(settings.arrangements_space)
        self.arrangements_space.setToolTip(
            "Windows > Arrangement: a layered graph as planes in space. Off: flat and melded views "
            "only, and a stack asked for is shown flat."
        )
        form.addRow("Arrangements:", self.arrangements_space)
        self.author = QtWidgets.QLineEdit(settings.author)
        self.author.setPlaceholderText("written in the work item versions you save")
        form.addRow("Your name:", self.author)
        self.work_items_dir = QtWidgets.QLineEdit(settings.work_items_dir)
        self.work_items_dir.setPlaceholderText(".work-items/ at the repository root (default)")
        browse = QtWidgets.QPushButton("Browse...")
        browse.clicked.connect(self._browse_work_items)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.work_items_dir)
        row.addWidget(browse)
        form.addRow("Work items directory:", row)
        self.shared_parts_dir = QtWidgets.QLineEdit(settings.shared_parts_dir)
        self.shared_parts_dir.setPlaceholderText("none (the job builder's shared parts)")
        browse = QtWidgets.QPushButton("Browse...")
        browse.clicked.connect(self._browse_shared_parts)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.shared_parts_dir)
        row.addWidget(browse)
        form.addRow("Shared parts directory:", row)
        return page

    # ---- voices --------------------------------------------------------------------------
    def _voices_tab(self, settings: Settings, recordings: Recordings) -> QtWidgets.QWidget:
        """Who reads callouts aloud, what each was sent, and the recordings. Shown, not edited."""
        page = QtWidgets.QWidget()
        box = QtWidgets.QVBoxLayout(page)

        def text(words: str) -> QtWidgets.QLabel:
            label = QtWidgets.QLabel(words)
            label.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            label.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
            label.setWordWrap(True)
            box.addWidget(label)
            return label

        order = settings.voices_in_order()
        titles = [settings.voices[n].title for n in order]
        text(f"Callouts are read by: {', then '.join([*titles, 'this computer'])}.")
        rows = recordings.use(settings.voices, order)
        months = list(rows[0].sent) if rows else []
        heads = ["Voice", "Kind", *months, "Monthly limit", "Recordings", "State"]
        self.voices = table = QtWidgets.QTableWidget(len(rows), len(heads))
        table.setHorizontalHeaderLabels(heads)
        table.verticalHeader().hide()
        table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        for y, use in enumerate(rows):
            v = use.voice
            kind = [v.kind, "remote" if v.remote else "", "paid" if v.paid else ""] if v else []
            cells = [
                v.title if v else use.name,
                ", ".join(k for k in kind if k),
                *(f"{n:,}" for n in use.sent.values()),
                f"{use.limit:,}" if use.limit else "none",
                str(use.recordings),
                use.why or "ready",
            ]
            for x, cell in enumerate(cells):
                item = QtWidgets.QTableWidgetItem(cell)
                item.setToolTip(cell)
                table.setItem(y, x, item)
        table.resizeColumnsToContents()
        table.horizontalHeader().setStretchLastSection(True)
        table.setVisible(bool(rows))
        box.addWidget(table, 1)
        if rows:
            text(
                "The months count the characters sent to each voice. A remote voice is sent only "
                "what an agent wrote to be spoken."
            )
        unknown = {v.title: v.unknown for v in settings.voices.values() if v.unknown}
        if unknown:
            text(
                "Not known, so without effect: "
                + "; ".join(f"{name}: {', '.join(keys)}" for name, keys in unknown.items())
            )
        self.recordings_text = text("")
        self.delete_free = QtWidgets.QPushButton("Delete the recordings that cost nothing...")
        self.delete_free.clicked.connect(self._delete_free)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.delete_free)
        row.addStretch(1)
        box.addLayout(row)
        text(f"Voices are added by hand, in {self.path or settings_path()}; the README says how.")
        if not rows:
            box.addStretch(1)
        self._show_recordings()
        return page

    def _show_recordings(self) -> None:
        library = self.recordings
        kept = [r for r in library.all().values() if r.path.is_file()]
        words = f"Recordings: {len(kept)}, {library.size() / 1e6:.1f} MB, in {library.folder}."
        self.recordings_text.setText(f"{words} {library.warning()}".strip())
        self.delete_free.setEnabled(any(not r.paid for r in kept))

    def _delete_free(self) -> None:
        ask = QtWidgets.QMessageBox.question(
            self,
            "Recordings",
            "Delete every recording of the voices that cost nothing? They are made again when "
            "they are needed. Those of paid voices stay.",
        )
        if ask == QtWidgets.QMessageBox.StandardButton.Yes:
            self.recordings.delete_free()
            self._show_recordings()

    def _browse_work_items(self) -> None:
        self._browse(self.work_items_dir, "Work items directory")

    def _browse_shared_parts(self) -> None:
        self._browse(self.shared_parts_dir, "Shared parts directory")

    def _browse(self, field: QtWidgets.QLineEdit, title: str) -> None:
        path = QtWidgets.QFileDialog.getExistingDirectory(self, title, field.text())
        if path:
            field.setText(path)

    def _chat_names(self) -> list[str]:
        llms = [e.fields.get("name", "") for e in self.llm_entries] + list(self.file_llms)
        return ["claude", *(f"llm:{n}" for n in llms if n), "echo"]

    def _fill_start_chat(self, current: str) -> None:
        self.start_chat.clear()
        self.start_chat.addItems(self._chat_names())
        index = self.start_chat.findText(current)
        self.start_chat.setCurrentIndex(max(index, 0))

    def _tab_changed(self, _index: int) -> None:
        self._store_form()
        self._fill_start_chat(self.start_chat.currentText())

    # ---- OK ------------------------------------------------------------------------------
    def collect(self) -> Settings:
        """The settings the dialog shows; raises SettingsError for what must be fixed."""
        self._store_form()
        llms: dict[str, LocalLLMConfig] = {}
        for entry in self.llm_entries:
            fields = dict(entry.fields)
            name = fields.pop("name", "")
            if not name or not set(name) <= NAME_CHARS:
                raise SettingsError(
                    f"Local LLM name {name!r}: use lower-case letters, digits, - and _"
                )
            if name in llms or name in self.file_llms:
                where = "sources.toml" if name in self.file_llms else "this list"
                raise SettingsError(f"Local LLM name {name!r} is already used in {where}")
            try:
                llms[name] = LocalLLMConfig.from_mapping(name, fields)
            except LLMConfigError as exc:
                raise SettingsError(str(exc)) from None
        model = self.claude_model.currentText().strip()
        if not model:
            raise SettingsError("Claude: choose a model")
        claude = ClaudeSettings(
            model, self.claude_effort.currentText(), self.claude_max_tokens.value()
        )
        start = self.start_chat.currentText()
        if start not in self._chat_names():
            start = "claude"
        return replace(  # settings the dialog does not show are kept as they were
            self.original,
            claude=claude,
            start_chat=start,
            llms=llms,
            author=self.author.text().strip(),
            work_items_dir=self.work_items_dir.text().strip(),
            theme=self.theme.currentData(),
            shared_parts_dir=self.shared_parts_dir.text().strip(),
            message_size=self.message_size.currentData(),
            panel_text=self.panel_text.value(),
            properties_floating=self.properties_floating.isChecked(),
            properties_opacity=self.properties_opacity.value() / 100,
            make_room=self.make_room.isChecked(),
            arrangements_space=self.arrangements_space.isChecked(),
            make_room_movement=self.make_room_movement.isChecked(),
            change_colours=COLOUR_BLIND if self.change_colours.isChecked() else STANDARD,
        )

    def key_changes(self) -> list[tuple[str, str, str | None]]:
        """Keyring changes OK applies: ("set", entry, key), ("delete", entry, None) and
        ("move", old entry, new entry)."""
        ops: list[tuple[str, str, str | None]] = []
        typed = self.claude_key.text().strip()
        if typed:
            ops.append(("set", keys.CLAUDE, typed))
        elif self.claude_clear and self.claude_stored:
            ops.append(("delete", keys.CLAUDE, None))
        kept = set()
        for entry in self.llm_entries:
            name = entry.fields["name"]
            kept.add(entry.original)
            if entry.new_key:
                ops.append(("set", keys.llm_key(name), entry.new_key))
                if entry.original and entry.original != name and entry.has_stored_key:
                    ops.append(("delete", keys.llm_key(entry.original), None))
            elif entry.clear_key and entry.has_stored_key:
                ops.append(("delete", keys.llm_key(entry.original or name), None))
            elif entry.original and entry.original != name and entry.has_stored_key:
                ops.append(("move", keys.llm_key(entry.original), keys.llm_key(name)))
        for name in self.original.llms:
            if name not in kept:
                ops.append(("delete", keys.llm_key(name), None))
        return ops

    def accept(self) -> None:
        try:
            settings = self.collect()
        except SettingsError as exc:
            QtWidgets.QMessageBox.warning(self, "Settings", str(exc))
            return
        try:
            for op, entry, value in self.key_changes():
                if op == "set":
                    keys.set_key(entry, value or "")
                elif op == "delete":
                    keys.delete_key(entry)
                else:  # move
                    key = keys.get_key(entry)
                    if key:
                        keys.set_key(value or "", key)
                    keys.delete_key(entry)
                self.changed_keys.add(_backend_of(value if op == "move" else entry))
        except keys.KeyStoreError as exc:
            QtWidgets.QMessageBox.warning(self, "Settings", f"Could not store the key: {exc}")
            return
        settings = settings.with_hand_written(self.path)
        try:
            save_settings(settings, self.path)
        except OSError as exc:
            QtWidgets.QMessageBox.warning(self, "Settings", f"Could not save the settings: {exc}")
            return
        self.settings = settings
        super().accept()


def _backend_of(entry: str | None) -> str:
    """The chat backend name a keyring entry belongs to."""
    if entry == keys.CLAUDE:
        return "claude"
    return entry or ""  # "llm:<name>" is both the keyring entry and the backend name
