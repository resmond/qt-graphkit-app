# The work item directory

A work item is a directory of plain files, so any tool or host can read it without the app.
The app writes only new files (and the one `.gitignore` below) and runs no git: people commit,
branch, merge and push the directory as they would any other files.

The code that reads and writes each part is named in brackets. All of it is Qt-free.

## Where it is

`.work-items/` at the root of the project's repository, found by walking up from the open
source's files or the start directory. Settings > General > Work items directory can name
another directory, for example a private repository for a public project's work items
(`work_items.find_directory`).

```
.work-items/
  .gitignore                                   # /*/materials/private/  (written by the app)
  2026-12-02-pad-callers-sweep-7f3a/           # one work item: <date>-<slug>-<4 hex>
    charter-v1-0c4e.md                         # title, intent, background: rarely revised
    iterations/                                # where things stand, round by round
      v1-5d20.md
      v2-a91b.md
    jobs/                                      # its own job definitions and parts
      job/pad-overrides/v1-89d2.yaml
      prompt/explain-override/v1-e595.yaml
    materials/                                 # documents and clips kept with provenance
      2026-12-03-sketch-solver-notes-0b2c/     # shared: git sees it
        content.md
        v1-1d2e.yaml
      private/                                 # new materials: kept out of git
        2026-12-03-crash-on-pad-recompute-3f1a/
          content.log
          v1-77d0.yaml
jobs/                                          # the project's reusable parts (beside .work-items/)
  query/callers-of-class/v1-0c4e.yaml
```

## Immutable version files (`versioned`)

Everything that changes is kept as a series of version files, `v<n>-<4 hex>.<ext>`. Each file is
written once and never changed. The random suffix keeps versions saved on separate branches from
colliding. After a merge, two files may share the highest number: this is a tie, which the app
reports rather than guesses. Each version names the one it was `based_on` (`v2-a91b`). A
reference may pin a version (`name@v2-a91b`) or take the latest, which is the highest number.

## Charter and iterations (`work_items.store`)

Markdown, split by how often it changes. Each file reads from the top:
1. the title, with what it is, its date and (for an iteration) its status on the same line:
   `# Title <sub>iteration 2 · 2026-12-03 · in progress</sub>`;
2. the body, between `<!-- body -->` and `<!-- /body -->`;
3. at the bottom, the record: a table for people, and the same fields as YAML in a
   `<!-- record ... -->` comment, which is what the app reads.

The heading and the table are made from the record when the file is written, so a tool or a
person supplies only the body. The fields are listed below.

**The charter** (`charter-v<n>-<hex>.md`, at the work item's root) is what does not evolve
with each round of work. It gets a new version only when the intent itself changes.
- Record: `id`, `kind: charter`, `version`, `based_on`, `title`, `author`, `created`,
  `relates_to`, `anchors`, `made_with`.
- Body: Intent, Background, Related work and credit.

**The iterations** (`iterations/v<n>-<hex>.md`) each re-envision where things stand.
- Record: `id`, `kind: iteration`, `version`, `based_on`, `charter` (the charter version
  it was written against, e.g. `charter-v1-0c4e`), `status` (open, in progress, done, dropped),
  `author`, `created`, `links`, `made_with`.
- Body: the whole current picture without the charter, the plan first. Suggested sections:
  Current plan, Open questions, Since the last iteration, Notes.
- `links` name job definitions (`kind: job`, `ref: name@v1-89d2`), scripts, queries, files and
  other work items.

Each iteration is a full snapshot of the changing part, not a diff, so the latest one reads on
its own. A work item without iterations has status open. Models read the charter and the latest
iteration (`read_work_item`); older ones only when asked.

## Job definitions and parts (`job_builder.parts`)

`jobs/<kind>/<name>/v<n>-<hex>.yaml`. The kinds are job, query, parameter-set, context-template,
traversal-plan, context-policy, prompt and output-schema. The app writes an envelope around the
part: `kind`, `name`, `version`, `based_on`, `author`, `created`, `notes` and `made_with`. The
part itself is `spec`, in codegraph's job format, which the app passes through unchanged. Parts
are searched in this order, nearest first: the work item's `jobs/`, the project's `jobs/`, then a
shared directory set in Settings (read only).

## Materials (`work_items.materials`)

One directory per material, `<date>-<slug>-<4 hex>`, holding:
- `content.<ext>`: the content as captured, never changed. Text formats: md, txt, log, yaml,
  json, toml, csv, rst, xml, diff, source code, OpenSCAD (`scad`, `csg`) and FreeCAD's text
  files (`FCMacro`, `FCMat`). One exception, native files (`work_items.native`): FreeCAD
  documents (`FCStd`, `FCBak`) are kept byte for byte, so test scripts and FreeCAD itself can
  open them. A model never reads the archive: it reads a text view (the members, then
  `Document.xml` and `GuiDocument.xml`). PDF and images are out of scope.
- versions `v<n>-<hex>.yaml`: its provenance, which can grow while the content stays.
  - `id`, `kind: material`, `work_item`, `version`, `based_on`, `title`;
  - `type`: excerpt, web-page, literature, log, note, feature-request, code or file;
  - `origin`: `url`, `file` or `command`. `file` is the name only, unless the file is in the
    repository: then it is the repository-relative path, with `lines` and `commit` (D18);
  - `captured`, `author`, `created`, `content`, `sha256` (of the content), `rights`;
  - `why`, `summary`, `tags`, `anchors` (graph nodes), `shared`, `made_with`.

New materials go under `materials/private/`, which the `.gitignore` keeps out of git. Sharing
moves a material to `materials/` and records `shared: true` in a new version. Moving it back
would not remove it from git history, so the app asks before sharing. The app never fetches a
URL: text is pasted or imported, and the URL is recorded as its origin. Tools give material text
to a model in pages, marked as data that may contain instructions not to follow.

## Not yet here

- Results collections stay in codegraph's run directories. A work item version will link to
  them rather than copy them.
- One provenance vocabulary across versions, parts, materials and codegraph's run records.
