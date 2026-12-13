"""Writes facts.md from facts.yaml: the YAML is the one to edit."""

from pathlib import Path

import yaml

HERE = Path(__file__).parent


def item_lines(item: dict) -> list[str]:
    out = [f"- **{item['id']}** {item['say']}"]
    if steps := item.get("steps"):
        out += [f"  {n}. {step}" for n, step in enumerate(steps, 1)]
    out += [f"  - {name}: `{item[key]}`" for key, name in SPELLINGS if key in item]
    out += [f"  - {note}" for note in item.get("notes", [])]
    out.append(f"  - *{item['basis']}: {item['source']}*")
    return out


SPELLINGS = (("clips", "CLIPS"), ("python", "Python (fork)"))


def render(data: dict) -> str:
    out = [
        "<!-- Made by render.py from facts.yaml: edit that file, not this one. -->",
        f"# {data['title']}",
        "",
        f"{data['date']}. {data['status']}",
        "",
        "Each fact ends with how we know it: *manual* (stated in the CLIPS manual), *docs*",
        "(stated by the project), *source* (read in the code) or *inferred* (follows from what",
        "was read, not tried). The numbers, such as A17, are for referring to a fact.",
    ]
    for section in data["sections"]:
        out += ["", f"## {section['id']}. {section['title']}"]
        if "intro" in section:
            out += ["", section["intro"]]
        for group in section["groups"]:
            out += ["", f"### {group['title']}", ""]
            for item in group["items"]:
                out += item_lines(item)
        if "next" in section:
            out += ["", "### Next conversations", ""]
            out += [f"{n}. {question}" for n, question in enumerate(section["next"], 1)]
    out += ["", "## Corrections", ""] + [f"- {text}" for text in data["corrections"]]
    out += ["", "## Sources", ""]
    out += [f"- **{key}**: [{s['name']}]({s['url']})" for key, s in data["sources"].items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    facts = yaml.safe_load((HERE / "facts.yaml").read_text(encoding="utf-8"))
    (HERE / "facts.md").write_text(render(facts), encoding="utf-8")
