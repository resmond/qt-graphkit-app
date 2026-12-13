# qt-graphkit-app

Standalone host and test bed for the qt-graphkit component (`../qt-graphkit`, editable path
dependency). Its logic, rules and stores are in graphkit-core (`../graphkit-core`, editable path
dependency, D20). Plan of record: `../qt-graphkit/docs/plan.md`.
Decisions live in `../qt-graphkit/docs/decisions.md`.

## Rules for Claude
1. Component logic belongs in qt-graphkit, and logic with no UI (rules, policies, stores, tools)
   in graphkit-core (programme ADR 0006); this repo holds only app glue (window, panels, menus,
   console, example scripts, packaging). Don't add Qt-free logic here: move it to the core.
2. The app picks the Qt binding: PySide6 6.11.3. Import qt_graphkit's Qt module before
   pyqtgraph so every layer uses the same binding; `check_bindings()` runs at startup.
3. `uv run lint-imports`, `uv run ruff check`, `uv run ruff format --check .` and `uv run pytest`
   pass before each commit.
4. Commit with a clear message after each working change.
5. `chat/` (shared by the planned Claude chat and Local LLM windows) never imports the window,
   the source config or other app glue, and its backends and tools never import Qt, so it can
   move out of the app later (import-linter contracts in `pyproject.toml`).

## Commands the user would run
Don't give the user a command to copy and paste. Ask with the question dialog (AskUserQuestion): say
in plain words what it does, show the exact command, and offer Yes and No (the dialog adds Other). On
Yes, run exactly that with the Bash tool, its output also in `~/claude-logs/<name>.log`; one command
per question. Only what needs the user's own terminal (a sudo password, an interactive login) is
given as text. A refused or blocked command is not tried again another way.
