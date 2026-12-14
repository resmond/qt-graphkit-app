"""Writes each .md of PAIRS from the YAML of its name: the YAML is the one to edit.

Given YAML files on the command line, it writes the .md beside each of those instead.
"""

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
PAIRS = ("facts", "our-graph", "linq", "nodegraphqt", "one-chain")


def item_lines(item: dict) -> list[str]:
    out = [f"- **{item['id']}** {item['say']}"]
    if steps := item.get("steps"):
        out += [f"  {n}. {step}" for n, step in enumerate(steps, 1)]
    out += [f"  - {name}: `{item[key]}`" for key, name in SPELLINGS if key in item]
    out += [f"  - {note}" for note in item.get("notes", [])]
    out.append(f"  - *{item['basis']}: {item['source']}*")
    return out


SPELLINGS = (("clips", "CLIPS"), ("python", "Python (fork)"))


PREFACE = (
    "Each fact ends with how we know it: *manual* (stated in the CLIPS manual), *docs*\n"
    "(stated by the project), *source* (read in the code) or *inferred* (follows from what\n"
    "was read, not tried). The numbers, such as A17, are for referring to a fact."
)


def table_lines(table: dict) -> list[str]:
    rows = [table["columns"], ["---"] * len(table["columns"]), *table["rows"]]
    return ["| " + " | ".join(row) + " |" for row in rows]


def diagram_lines(diagram: dict) -> list[str]:
    return ["", diagram["caption"], "", "```mermaid", diagram["mermaid"].rstrip(), "```"]


def source_line(key: str, source: dict) -> str:
    name = f"[{source['name']}]({source['url']})" if "url" in source else source["name"]
    return f"- **{key}**: {name}"


def render(data: dict, name: str = "facts") -> str:
    out = [
        f"<!-- Made by render.py from {name}.yaml: edit that file, not this one. -->",
        f"# {data['title']}",
        "",
        f"{data['date']}. {data['status']}",
        "",
        data.get("preface", PREFACE),
    ]
    for section in data["sections"]:
        out += ["", f"## {section['id']}. {section['title']}"]
        if "intro" in section:
            out += ["", section["intro"]]
        if "table" in section:
            out += ["", *table_lines(section["table"])]
        if "code" in section:
            out += ["", "```python", section["code"].rstrip(), "```"]
        if "diagram" in section:
            out += diagram_lines(section["diagram"])
        for group in section.get("groups", []):
            out += ["", f"### {group['title']}"]
            if "diagram" in group:
                out += diagram_lines(group["diagram"])
            out.append("")
            for item in group["items"]:
                out += item_lines(item)
        if "next" in section:
            out += ["", "### Next conversations", ""]
            out += [f"{n}. {question}" for n, question in enumerate(section["next"], 1)]
    if "questions" in data:
        out += ["", "## Questions for you", ""]
        out += [f"{n}. {question}" for n, question in enumerate(data["questions"], 1)]
    if "corrections" in data:
        out += ["", "## Corrections", ""] + [f"- {text}" for text in data["corrections"]]
    out += ["", "## Sources", ""]
    out += [source_line(key, source) for key, source in data["sources"].items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    given = [Path(name) for name in sys.argv[1:]]
    for path in given or [HERE / f"{pair}.yaml" for pair in PAIRS]:
        read = yaml.safe_load(path.read_text(encoding="utf-8"))
        path.with_suffix(".md").write_text(render(read, path.stem), encoding="utf-8")
