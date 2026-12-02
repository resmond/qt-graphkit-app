"""The job builder: from a work item to a job definition, built from reusable parts.

``parts`` (the parts catalog as files, no Qt) and ``tools`` (chat tools, no Qt). The builder
window and the client for codegraph's runner come later (qt-graphkit ``docs/plan.md``,
"Queued: job builder").
"""

from qt_graphkit_app.job_builder.parts import (
    KINDS,
    ORIGINS,
    Part,
    PartsCatalog,
    PartsError,
    PartVersion,
    parse_ref,
    project_places,
)
from qt_graphkit_app.job_builder.tools import part_tools

__all__ = [
    "KINDS",
    "ORIGINS",
    "Part",
    "PartVersion",
    "PartsCatalog",
    "PartsError",
    "parse_ref",
    "part_tools",
    "project_places",
]
