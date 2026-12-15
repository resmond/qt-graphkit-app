"""Writes layer-stack.md from layer-stack.yaml: the YAML is the one to edit."""

from pathlib import Path

import yaml

HERE = Path(__file__).parent

PREFACE = (
    "Each item ends with how we know it: *owner* (said by the owner), *measured* (seen in\n"
    "the layer-shapes draft), *source* (read in our code), *known* (established practice\n"
    "elsewhere, named so it can be looked up) or *proposal* (Claude's idea, for discussion).\n"
    "The numbers, such as B3, are for referring to an item."
)


def render(data: dict) -> str:
    out = [
        "<!-- Made by render.py from layer-stack.yaml: edit that file, not this one. -->",
        f"# {data['title']}",
        "",
        f"{data['date']}. {data['status']}",
        "",
        PREFACE,
    ]
    for section in data["sections"]:
        out += ["", f"## {section['id']}. {section['title']}"]
        if "intro" in section:
            out += ["", section["intro"]]
        out.append("")
        for item in section["items"]:
            out.append(f"- **{item['id']}** {item['say']}")
            out += [f"  {n}. {step}" for n, step in enumerate(item.get("steps", []), 1)]
            out.append(f"  - *{item['basis']}*")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = yaml.safe_load((HERE / "layer-stack.yaml").read_text(encoding="utf-8"))
    (HERE / "layer-stack.md").write_text(render(data), encoding="utf-8")
