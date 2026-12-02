"""Work items as files (no Qt): a purpose with its background, developed in versions.

A work item is a directory under the work items directory (usually ``.work-items/`` at a
repository root). Each version is a Markdown file with YAML front matter, written once and never
changed, so the directory follows ordinary git practice: the user commits, branches, merges and
pushes; the app reads and writes files only::

    .work-items/
      2026-12-02-pad-callers-sweep-7f3a/
        v1-0c4e.md
        v2-a91b.md

The random suffix in each name keeps files from colliding when people work on separate branches:
two "v3" files after a merge are both kept, each naming the version it was ``based_on``.

Front matter follows the programme briefs' conventions (``id``, ``kind``, ``status``,
``relates_to``) plus the work item's own fields::

    ---
    id: 2026-12-02-pad-callers-sweep-7f3a
    kind: work-item
    version: 2
    based_on: v1-0c4e
    title: Sweep the callers of Pad
    status: in progress            # open, in progress, done, dropped
    author: Ada
    created: 2026-12-02T09:30:00-06:00
    relates_to: []                 # other work item ids
    links: []                      # {kind: job | script | query | file, ref: ..., note: ...}
    anchors: []                    # {node: <node id>, source: <source name>, revision: ...}
    made_with: {backend: Claude (claude-opus-5-5)}   # when a chat drafted it
    ---
    ## Intent
    ...
"""

from __future__ import annotations

import datetime as dt
import os
import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

KIND = "work-item"
STATUSES = ("open", "in progress", "done", "dropped")
DIR_NAME = ".work-items"
EXPORT_MARK = "<!-- work-item file: {} -->"
_EXPORT_RE = re.compile(r"^<!-- work-item file: ([^ /\\]+\.md) -->$", re.M)
_VERSION_RE = re.compile(r"^v(\d+)-([0-9a-f]{4})\.md$")
_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+-[0-9a-f]{4}$")
_LIST_FIELDS = ("relates_to", "links", "anchors")

TEMPLATE = """\
## Intent
{intent}

## Background

## Open questions
"""


class WorkItemError(ValueError):
    pass


def slug(title: str, limit: int = 40) -> str:
    words = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return words[:limit].rstrip("-") or "item"


def _now() -> str:
    return dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


@dataclass(frozen=True)
class Version:
    item_id: str
    name: str  # the file name: v<n>-<hex>.md
    meta: dict[str, Any]
    body: str
    path: Path

    @property
    def number(self) -> int:
        return int(self.meta["version"])

    @property
    def title(self) -> str:
        return str(self.meta.get("title", ""))

    @property
    def status(self) -> str:
        return str(self.meta.get("status", "open"))

    @property
    def label(self) -> str:
        """For lists: "v2 (a91b) 2026-12-02 Ada"."""
        suffix = self.name[:-3].split("-", 1)[1]
        when = str(self.meta.get("created", ""))[:10]
        who = self.meta.get("author", "")
        return " ".join(p for p in (f"v{self.number} ({suffix})", when, str(who)) if p)

    def text(self) -> str:
        return self.path.read_text(encoding="utf-8")


@dataclass
class WorkItem:
    id: str
    path: Path
    versions: list[Version] = field(default_factory=list)  # oldest first

    @property
    def latest(self) -> Version:
        return self.versions[-1]

    @property
    def title(self) -> str:
        return self.latest.title

    @property
    def status(self) -> str:
        return self.latest.status


def parse(text: str, where: str = "") -> tuple[dict[str, Any], str]:
    """Front matter and body of a version file."""
    if not text.startswith("---\n"):
        raise WorkItemError(f"{where}: no front matter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise WorkItemError(f"{where}: front matter not closed")
    try:
        meta = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError as exc:
        raise WorkItemError(f"{where}: front matter: {exc}") from None
    if not isinstance(meta, dict):
        raise WorkItemError(f"{where}: front matter is not a mapping")
    return meta, text[end + 5 :]


def render(meta: dict[str, Any], body: str) -> str:
    front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=100)
    return f"---\n{front}---\n{body if body.endswith(chr(10)) else body + chr(10)}"


def find_directory(start: Path) -> Path:
    """The work items directory for ``start``: the nearest ``.work-items/`` in it or a parent;
    else ``.work-items/`` at the root of the repository it is in (made on first write); else
    ``.work-items/`` in ``start`` itself."""
    start = start.resolve()
    if start.is_file():
        start = start.parent
    for d in (start, *start.parents):
        if (d / DIR_NAME).is_dir():
            return d / DIR_NAME
    for d in (start, *start.parents):
        if (d / ".git").exists():
            return d / DIR_NAME
    return start / DIR_NAME


class WorkItemStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.problems: list[str] = []  # why items were skipped by the last items()

    # ---- reading -------------------------------------------------------------------------
    def items(self, status: str | None = None) -> list[WorkItem]:
        """Work items, most recently changed first; items that cannot be read are skipped
        (``problems`` says why)."""
        self.problems: list[str] = []
        found = []
        if not self.root.is_dir():
            return []
        for d in sorted(self.root.iterdir()):
            if not d.is_dir() or not _ID_RE.match(d.name):
                continue
            try:
                item = self.item(d.name)
            except WorkItemError as exc:
                self.problems.append(str(exc))
                continue
            if status is None or item.status == status:
                found.append(item)
        found.sort(key=lambda i: str(i.latest.meta.get("created", "")), reverse=True)
        return found

    def item(self, item_id: str) -> WorkItem:
        path = self._dir(item_id)
        if not path.is_dir():
            raise WorkItemError(f"no work item {item_id!r}")
        versions = []
        for f in path.iterdir():
            if _VERSION_RE.match(f.name):
                versions.append(self._read(item_id, f))
        if not versions:
            raise WorkItemError(f"{item_id}: no versions")
        versions.sort(key=lambda v: (v.number, str(v.meta.get("created", "")), v.name))
        return WorkItem(item_id, path, versions)

    def version(self, item_id: str, name: str | int | None = None) -> Version:
        """A version by file name (``v2-a91b.md`` or ``v2-a91b``), by number (the newest file
        with it), or the latest."""
        item = self.item(item_id)
        if name is None:
            return item.latest
        if isinstance(name, int) or str(name).isdigit():
            matches = [v for v in item.versions if v.number == int(name)]
        else:
            n = str(name) if str(name).endswith(".md") else f"{name}.md"
            matches = [v for v in item.versions if v.name == n]
        if not matches:
            raise WorkItemError(f"{item_id}: no version {name!r}")
        return matches[-1]

    def _read(self, item_id: str, f: Path) -> Version:
        where = f"{item_id}/{f.name}"
        meta, body = parse(f.read_text(encoding="utf-8"), where)
        number = int(_VERSION_RE.match(f.name).group(1))
        if meta.get("kind") != KIND:
            raise WorkItemError(f"{where}: kind is not {KIND}")
        if meta.get("id") != item_id:
            raise WorkItemError(f"{where}: id {meta.get('id')!r} does not match its directory")
        if meta.get("version") != number:
            raise WorkItemError(f"{where}: version {meta.get('version')!r} does not match")
        return Version(item_id, f.name, meta, body, f)

    def _dir(self, item_id: str) -> Path:
        if not _ID_RE.match(item_id):
            raise WorkItemError(f"not a work item id: {item_id!r}")
        return self.root / item_id

    # ---- writing (new files only) --------------------------------------------------------
    def create(self, title: str, body: str | None = None, author: str = "", **meta: Any) -> Version:
        """A new work item with its first version."""
        title = title.strip()
        if not title:
            raise WorkItemError("a work item needs a title")
        today = dt.date.today().isoformat()
        for _ in range(20):
            item_id = f"{today}-{slug(title)}-{secrets.token_hex(2)}"
            try:
                (self.root / item_id).mkdir(parents=True)
                break
            except FileExistsError:
                continue
        else:
            raise WorkItemError("could not pick a free work item id")
        text = body if body is not None else TEMPLATE.format(intent="")
        return self._write(item_id, 1, None, title, text, author, meta)

    def add_version(
        self,
        item_id: str,
        body: str,
        author: str = "",
        based_on: str | None = None,
        title: str | None = None,
        status: str | None = None,
        **meta: Any,
    ) -> Version:
        """A new version, numbered after the newest. Fields not given are carried over from the
        version it is based on (default: the latest)."""
        item = self.item(item_id)
        base = self.version(item_id, based_on) if based_on else item.latest
        carried = {k: base.meta[k] for k in _LIST_FIELDS if k in base.meta}
        number = max(v.number for v in item.versions) + 1
        return self._write(
            item_id,
            number,
            base.name[:-3],
            title if title is not None else base.title,
            body,
            author,
            {**carried, "status": status or base.status, **meta},
        )

    def _write(
        self,
        item_id: str,
        number: int,
        based_on: str | None,
        title: str,
        body: str,
        author: str,
        extra: dict[str, Any],
    ) -> Version:
        status = extra.pop("status", "open")
        if status not in STATUSES:
            raise WorkItemError(f"status is one of {', '.join(STATUSES)}, not {status!r}")
        unknown = set(extra) - {*_LIST_FIELDS, "made_with"}
        if unknown:
            raise WorkItemError(f"unknown fields {sorted(unknown)}")
        meta: dict[str, Any] = {"id": item_id, "kind": KIND, "version": number}
        if based_on:
            meta["based_on"] = based_on
        meta |= {"title": title, "status": status, "author": author, "created": _now()}
        for key in _LIST_FIELDS:
            meta[key] = list(extra.get(key) or [])
        if extra.get("made_with"):
            meta["made_with"] = extra["made_with"]
        return self._write_file(item_id, f"v{number}-{secrets.token_hex(2)}.md", render(meta, body))

    def _write_file(self, item_id: str, name: str, text: str) -> Version:
        path = self._dir(item_id) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)  # never overwrite
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        return self._read(item_id, path)

    # ---- one file to send ----------------------------------------------------------------
    def export(self, item_id: str) -> str:
        """All versions of a work item as one Markdown text, to send outside git."""
        item = self.item(item_id)
        return "".join(f"{EXPORT_MARK.format(v.name)}\n{v.text()}" for v in item.versions)

    def import_text(self, text: str) -> tuple[str, list[str]]:
        """Add the versions in an exported text: (item id, the file names added). A version
        already here is skipped; the same file name with other content is refused."""
        marks = list(_EXPORT_RE.finditer(text))
        if not marks:
            raise WorkItemError("not an exported work item")
        parts = []
        for i, m in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            parts.append((m.group(1), text[m.end() + 1 : end]))
        ids = {parse(body, name)[0].get("id") for name, body in parts}
        if len(ids) != 1 or not _ID_RE.match(str(next(iter(ids)))):
            raise WorkItemError("an export holds one work item")
        item_id = str(ids.pop())
        added = []
        for name, body in parts:  # check everything before writing anything
            m = _VERSION_RE.match(name)
            if not m:
                raise WorkItemError(f"not a version file name: {name!r}")
            meta = parse(body, name)[0]
            if meta.get("kind") != KIND or meta.get("version") != int(m.group(1)):
                raise WorkItemError(f"{name}: not version {m.group(1)} of a work item")
        for name, body in parts:
            existing = self._dir(item_id) / name
            if existing.exists():
                if existing.read_text(encoding="utf-8") != body:
                    raise WorkItemError(f"{item_id}/{name} differs from the one here")
                continue
            self._write_file(item_id, name, body)
            added.append(name)
        return item_id, added
