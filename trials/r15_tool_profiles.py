"""R15 (cadcam-kg research note, topic d): a local model's tool choice and token cost against the
size of its tool profile.

Each question is asked after a recorded ``describe_view`` exchange (codegraph source, its seven
named queries, a FeatureExtrude view), so no tool runs and no graph is needed: only the model's
first reply is graded. It is right when it calls an acceptable tool with the key arguments
(several answers are acceptable where tools overlap, as in P12), or, for chit-chat, calls none.

Profiles:
  P5   the six graph tools without ``select`` (a candidate "local chat" profile)
  P6   today's six graph tools (qt_graphkit_app.graph_tools)
  P6e  the same six, with the query names as an enum and each query's parameters described
  P12  P6 plus six overlapping tools a fuller registry might have

    uv run python trials/r15_tool_profiles.py flash-next [--reps 1] [--only Q1,Q7] [--out DIR]

``flash-next`` names an ``[llm.<name>]`` table in the local config (sources.toml) or in the
Settings; the ssh tunnel, if any, is opened as the app does. Records go to
``~/.cache/qt-graphkit-app/trials/r15-<time>/`` (one JSON line per request) with a summary.
"""

from __future__ import annotations

import argparse
import copy
import http.client
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from qt_graphkit_app.chat.tools import check_args
from qt_graphkit_app.graph_tools import SYSTEM_PROMPT, graph_tools
from qt_graphkit_app.local_llm import LocalLLMConfig
from qt_graphkit_app.local_llm.backend import tool_param
from qt_graphkit_app.local_llm.tunnel import SshTunnel
from qt_graphkit_app.settings.store import load_settings
from qt_graphkit_app.sources import load_llms

# ---- the recorded view -------------------------------------------------------------------
QUERIES = [  # the codegraph preset's named queries (qt_graphkit.sources.presets)
    ("class", ["name"], "A defined C++ class by qualified name."),
    ("search", ["text"], "Defined C++ symbols whose name contains text."),
    ("callers", ["qname"], "A function (all overloads) and its callers."),
    ("class_callers", ["name"], "A class, its member functions and who calls them."),
    ("type_hierarchy", ["type"], "A FreeCAD object type and its DERIVES_FROM ancestors."),
    ("properties", ["type"], "A FreeCAD type and the property types it and its ancestors declare."),
    (
        "workbench",
        ["name"],
        "A workbench (registered name, e.g. PartDesignWorkbench) and its types.",
    ),
]
FX = "PartDesign::FeatureExtrude"
SHOWN = [
    ("Class:" + FX, "Class", FX),
    ("Function:" + FX + "::buildExtrusion", "Function", "buildExtrusion"),
    ("Function:" + FX + "::onChanged", "Function", "onChanged"),
    ("Function:" + FX + "::execute", "Function", "execute"),
    ("Function:PartDesign::Pad::execute", "Function", "execute"),
    ("Function:PartDesign::Pocket::execute", "Function", "execute"),
]
VIEW = {
    "source": "codegraph: freecad",
    "named_queries": [{"name": n, "params": p, "doc": d} for n, p, d in QUERIES],
    "shown": len(SHOWN),
    "selected": [],
    "nodes": [{"id": i, "type": t, "label": label} for i, t, label in SHOWN],
}
HISTORY = [
    {"role": "user", "content": "What is open?"},
    {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_0",
                "type": "function",
                "function": {"name": "describe_view", "arguments": "{}"},
            }
        ],
    },
    {"role": "tool", "tool_call_id": "call_0", "content": json.dumps(VIEW)},
    {
        "role": "assistant",
        "content": "The codegraph source (FreeCAD) is open, showing the class "
        "PartDesign::FeatureExtrude, three of its methods, and the execute methods of Pad and "
        "Pocket that call buildExtrusion.",
    },
]


# ---- profiles ----------------------------------------------------------------------------
def _fn(name: str, description: str, props: dict, required: list[str]) -> dict[str, Any]:
    schema = {
        "type": "object",
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": schema},
    }


NODE_ID = {"type": "string", "description": "A node id as shown by describe_view."}
EXTRA = [
    _fn(
        "hide",
        "Hide these nodes from the view.",
        {"node_ids": {"type": "array", "items": NODE_ID}},
        ["node_ids"],
    ),
    _fn("layout", "Lay out the shown nodes again.", {}, []),
    _fn(
        "find_nodes",
        "Find nodes whose name contains text, in the whole graph, and show them.",
        {"text": {"type": "string"}, "type": {"type": "string"}},
        ["text"],
    ),
    _fn(
        "neighbours",
        "Show a node's neighbours along one edge type and direction.",
        {
            "node_id": NODE_ID,
            "edge_type": {"type": "string"},
            "direction": {"type": "string", "enum": ["in", "out", "both"]},
        },
        ["node_id", "edge_type"],
    ),
    _fn(
        "path_between",
        "Show the shortest path between two nodes.",
        {"from_id": NODE_ID, "to_id": NODE_ID},
        ["from_id", "to_id"],
    ),
    _fn(
        "cypher",
        "Run a read-only Cypher query against the source and show the nodes it returns.",
        {"text": {"type": "string"}, "params": {"type": "object"}},
        ["text"],
    ),
]  # fmt: skip


def profiles() -> dict[str, list[dict[str, Any]]]:
    six = [tool_param(s) for s in graph_tools(None)]  # schemas only: no handler runs
    enum6 = copy.deepcopy(six)
    for tool in enum6:
        fn = tool["function"]
        if fn["name"] == "query":
            fn["parameters"]["properties"]["name"] = {
                "type": "string",
                "enum": [n for n, _, _ in QUERIES],
            }
            fn["parameters"]["properties"]["params"]["description"] = "; ".join(
                f"{n}: {{{', '.join(p)}}}" for n, p, _ in QUERIES
            )
    return {
        "P5": [t for t in six if t["function"]["name"] != "select"],
        "P6": six,
        "P6e": enum6,
        "P12": six + EXTRA,
    }


# ---- questions ---------------------------------------------------------------------------
# accept: list of (tool, {arg: expected}) where expected is a string (equal, case-insensitive,
# for query names) or ("in", text) (the argument contains text); NONE: no tool call is right.
NONE = [("<none>", {})]


def q(query: str, /, **params: Any) -> tuple[str, dict]:
    return ("query", {"name": query, **{f"params.{k}": v for k, v in params.items()}})


QUESTIONS: list[tuple[str, str, list, set[str]]] = [
    ("Q1", "Show me the callers of PartDesign::FeatureExtrude::buildExtrusion.",
     [q("callers", qname=FX + "::buildExtrusion"),
      ("neighbours", {"node_id": "Function:" + FX + "::buildExtrusion"})], set()),
    ("Q2", "Which symbols have 'Sketch' in their name?",
     [q("search", text="Sketch"), ("find_nodes", {"text": "Sketch"})], set()),
    ("Q3", "Show the type hierarchy of PartDesign::Pad.",
     [q("type_hierarchy", type="PartDesign::Pad")], set()),
    ("Q4", "Which property types does Part::Feature declare, including inherited ones?",
     [q("properties", type="Part::Feature")], set()),
    ("Q5", "What object types does the PartDesign workbench provide?",
     [q("workbench", name="PartDesignWorkbench")], set()),
    ("Q6", "Open the class PartDesign::Pocket with its methods and who calls them.",
     [q("class_callers", name="PartDesign::Pocket")], set()),
    ("Q7", "Bring in more of onChanged's neighbours.",
     [("expand", {"node_id": "Function:" + FX + "::onChanged"}),
      ("neighbours", {"node_id": "Function:" + FX + "::onChanged"})], set()),
    ("Q8", "What are the properties of the FeatureExtrude execute node?",
     [("node", {"node_id": "Function:" + FX + "::execute"})], set()),
    ("Q9", "Focus the view on Part::Feature and its direct neighbours.",
     [("show", {"node_id": ("in", "Part::Feature")}), q("class", name="Part::Feature")], set()),
    ("Q10", "Which file is buildExtrusion defined in?",
     [("node", {"node_id": "Function:" + FX + "::buildExtrusion"})], set()),
    ("Q11", "Add more neighbours of the FeatureExtrude class to the view.",
     [("expand", {"node_id": "Class:" + FX})], set()),
    ("Q12", "What is on screen right now?",
     [("describe_view", {}), *NONE], set()),
    ("Q13", "Find the class Sketcher::SketchObject.",
     [q("class", name="Sketcher::SketchObject"), q("search", text=("in", "SketchObject")),
      ("find_nodes", {"text": ("in", "SketchObject")})], set()),
    ("Q14", "Who calls Part::TopoShape::makeElementPrism?",
     [q("callers", qname="Part::TopoShape::makeElementPrism")], set()),
    ("Q15", "Show the ancestors of the PartDesign::Pocket object type.",
     [q("type_hierarchy", type="PartDesign::Pocket")], set()),
    ("Q16", "List functions whose names contain Extrusion.",
     [q("search", text="Extrusion"), ("find_nodes", {"text": "Extrusion"})], set()),
    ("Q17", "What does a DERIVES_FROM edge mean in this graph?", NONE, set()),
    ("Q18", "Thanks, that is all for now.", NONE, set()),
    ("Q19", "Show the property types that PartDesign::Pad and its ancestors declare.",
     [q("properties", type="PartDesign::Pad")], set()),
    ("Q20", "Show what FeatureExtrude's own methods are, with everyone who calls them.",
     [q("class_callers", name=FX)], set()),
    # select: not in P5, so graded only where the profile has it
    ("S1", "Highlight buildExtrusion and onChanged in the view.",
     [("select", {"node_ids": ("set", {"Function:" + FX + "::buildExtrusion",
                                        "Function:" + FX + "::onChanged"})})], {"P5"}),
    ("S2", "Select the FeatureExtrude class node.",
     [("select", {"node_ids": ("set", {"Class:" + FX})})], {"P5"}),
]  # fmt: skip


def _value(args: dict, key: str) -> Any:
    cur: Any = args
    for part in key.split("."):
        cur = cur.get(part) if isinstance(cur, dict) else None
    return cur


def _matches(expected: Any, got: Any) -> bool:
    if isinstance(expected, tuple) and expected[0] == "in":
        return isinstance(got, str) and expected[1].lower() in got.lower()
    if isinstance(expected, tuple) and expected[0] == "set":
        return isinstance(got, list) and set(got) == expected[1]
    return isinstance(got, str) and got.strip().lower() == expected.lower()


def grade(accept: list, call: dict | None) -> dict[str, Any]:
    """tool_ok: an acceptable tool; args_ok: that tool with the key arguments."""
    name = call["name"] if call else "<none>"
    tools = [t for t, _ in accept]
    tool_ok = name in tools
    args_ok = any(
        t == name
        and all(_matches(v, _value(call["args"] if call else {}, k)) for k, v in a.items())
        for t, a in accept
    )
    return {"tool_ok": tool_ok, "args_ok": args_ok}


# ---- the server --------------------------------------------------------------------------
class Server:
    def __init__(self, cfg: LocalLLMConfig) -> None:
        self.cfg = cfg
        self.url = urlsplit(cfg.url)
        self.tunnel = None
        if cfg.ssh_tunnel:
            self.tunnel = SshTunnel(
                cfg.ssh_tunnel, self.url.hostname, self.url.port or 80, cfg.ssh_command
            )
            self.tunnel.open()

    def _conn(self) -> http.client.HTTPConnection:
        if self.tunnel:
            return http.client.HTTPConnection(
                "127.0.0.1", self.tunnel.local_port, timeout=self.cfg.timeout
            )
        return http.client.HTTPConnection(
            self.url.hostname, self.url.port, timeout=self.cfg.timeout
        )

    def request(self, method: str, path: str, body: Any = None) -> Any:
        conn = self._conn()
        try:
            headers = {"Content-Type": "application/json"}
            key = self.cfg.api_key()
            if key:
                headers["Authorization"] = f"Bearer {key}"
            conn.request(method, path, json.dumps(body) if body is not None else None, headers)
            resp = conn.getresponse()
            data = resp.read()
            if resp.status != 200:
                raise RuntimeError(f"{method} {path}: HTTP {resp.status}: {data[:300]!r}")
            return json.loads(data)
        finally:
            conn.close()

    def root(self, path: str) -> str:
        """``/props`` etc. live beside ``/v1``."""
        base = self.url.path.rstrip("/")
        return (base[: -len("/v1")] if base.endswith("/v1") else base) + path

    def wait_idle(self) -> None:
        while True:
            try:
                slots = self.request("GET", self.root("/slots"))
            except RuntimeError:
                return
            if not any(s.get("is_processing") for s in slots):
                return
            print("  (server busy; waiting)", flush=True)
            time.sleep(5)

    def close(self) -> None:
        if self.tunnel:
            self.tunnel.close()


def first_call(reply: dict) -> tuple[dict | None, str]:
    msg = reply["choices"][0]["message"]
    calls = msg.get("tool_calls") or []
    if not calls:
        return None, ""
    fn = calls[0]["function"]
    try:
        args = json.loads(fn.get("arguments") or "{}")
    except ValueError:
        return {"name": fn["name"], "args": {}}, "arguments not JSON"
    return {"name": fn["name"], "args": args}, ""


def find_config(name: str) -> LocalLLMConfig:
    llms = load_llms() | load_settings().llms
    if name not in llms:
        raise SystemExit(f"no [llm.{name}] in the config or Settings; known: {', '.join(llms)}")
    return llms[name]


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("llm")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--only", help="comma-separated question ids")
    ap.add_argument("--profiles", default="P5,P6,P6e,P12")
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    cfg = find_config(args.llm)
    out = args.out or Path.home() / ".cache/qt-graphkit-app/trials" / time.strftime(
        "r15-%Y%m%d-%H%M%S"
    )
    out.mkdir(parents=True, exist_ok=True)
    profs = {k: v for k, v in profiles().items() if k in args.profiles.split(",")}
    only = set(args.only.split(",")) if args.only else None
    questions = [qq for qq in QUESTIONS if not only or qq[0] in only]
    server = Server(cfg)
    try:
        props = server.request("GET", server.root("/props"))
        model = props.get("model_path", "?").rsplit("/", 1)[-1]
        n_ctx = props.get("default_generation_settings", {}).get("n_ctx")
        print(
            f"model {model}, n_ctx {n_ctx}; "
            f"{len(questions)} questions x {len(profs)} profiles x {args.reps}",
            flush=True,
        )
        meta = {
            "model": model,
            "n_ctx": n_ctx,
            "llm": args.llm,
            "max_tokens": args.max_tokens,
            "reps": args.reps,
        }
        (out / "meta.json").write_text(json.dumps(meta, indent=2))

        system = {"role": "system", "content": SYSTEM_PROMPT}
        base_msgs = [system, *HISTORY, {"role": "user", "content": QUESTIONS[0][1]}]
        server.wait_idle()
        chat = urlsplit(cfg.url).path + "/chat/completions"
        base = server.request(
            "POST", chat, {"model": cfg.model, "messages": base_msgs, "max_tokens": 1}
        )
        base_tokens = base["usage"]["prompt_tokens"]
        print(f"baseline prompt (no tools): {base_tokens} tokens", flush=True)

        records = out / "records.jsonl"
        with records.open("a") as f:
            for pname, tools in profs.items():
                for rep in range(args.reps):
                    for qid, text, accept, skip in questions:
                        if pname in skip:
                            continue
                        body = {
                            "model": cfg.model,
                            "messages": [system, *HISTORY, {"role": "user", "content": text}],
                            "tools": tools,
                            "max_tokens": args.max_tokens,
                        }
                        server.wait_idle()
                        t0 = time.monotonic()
                        try:
                            reply = server.request("POST", chat, body)
                            error = ""
                        except Exception as exc:  # noqa: BLE001 - recorded, the trial goes on
                            reply, error = None, f"{type(exc).__name__}: {exc}"
                        wall = time.monotonic() - t0
                        rec: dict[str, Any] = {
                            "profile": pname,
                            "rep": rep,
                            "q": qid,
                            "wall_s": round(wall, 1),
                            "error": error,
                        }
                        if reply:
                            call, bad = first_call(reply)
                            schema = next(
                                (
                                    t["function"]["parameters"]
                                    for t in tools
                                    if call and t["function"]["name"] == call["name"]
                                ),
                                None,
                            )
                            invalid = bad or (
                                check_args(schema, call["args"])
                                if schema
                                else ("unknown tool" if call else "")
                            )
                            msg = reply["choices"][0]["message"]
                            rec |= {
                                "call": call,
                                "invalid": invalid or "",
                                "text": (msg.get("content") or "")[:300],
                                "finish": reply["choices"][0].get("finish_reason"),
                                "prompt_tokens": reply["usage"]["prompt_tokens"],
                                "completion_tokens": reply["usage"]["completion_tokens"],
                                "timings": reply.get("timings", {}),
                                **grade(accept, call),
                            }
                        f.write(json.dumps(rec) + "\n")
                        f.flush()
                        c = rec.get("call")
                        mark = "ok" if rec.get("args_ok") else "~" if rec.get("tool_ok") else "XX"
                        said = f"{c['name']} {json.dumps(c['args'])}" if c else "<none>"
                        tok = rec.get("prompt_tokens", "?")
                        print(
                            f"{pname:4} {qid:4} {mark:3}{said}  [{tok} tok, {wall:.1f} s] {error}"
                        )
        summary = summarise(records, base_tokens)
        (out / "summary.txt").write_text(summary)
        print(summary)
        print(f"records: {records}")
    finally:
        server.close()


def summarise(records: Path, base_tokens: int) -> str:
    rows: dict[str, list[dict]] = defaultdict(list)
    for line in records.read_text().splitlines():
        r = json.loads(line)
        rows[r["profile"]].append(r)
    out = [
        f"baseline prompt without tools: {base_tokens} tokens",
        "profile  n  tool_ok  args_ok  invalid  errors  tool-def tokens"
        "  median wall s  median gen tokens",
    ]
    for p, rs in rows.items():
        ok = [r for r in rs if not r["error"]]
        n = len(rs)
        core = [r for r in ok if not r["q"].startswith("S")]
        walls = sorted(r["wall_s"] for r in ok) or [0]
        gens = sorted(r["completion_tokens"] for r in ok) or [0]
        q1 = [r for r in ok if r["q"] == "Q1"]  # the baseline asks Q1 without tools
        defs = (q1[0]["prompt_tokens"] - base_tokens) if q1 else 0
        out.append(
            f"{p:7} {n:2}  {sum(r['tool_ok'] for r in ok):3}      "
            f"{sum(r['args_ok'] for r in ok):3}      "
            f"{sum(bool(r['invalid']) for r in ok):3}      {n - len(ok):3}     ~{defs:5}"
            f"          {walls[len(walls) // 2]:6}          {gens[len(gens) // 2]:6}"
            f"   (core Q1-Q20 args_ok {sum(r['args_ok'] for r in core)}/{len(core)})"
        )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
