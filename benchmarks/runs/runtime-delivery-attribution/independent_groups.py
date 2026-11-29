"""Independently recount the eight retained #284 root-thread journeys."""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import tiktoken


def require(condition):
    if not condition:
        raise ValueError("unexpected historical trace shape")


def reconstruct(bundle, encoder):
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    cells, starts, ends, parents, deliveries = {}, {}, {}, {}, {}

    def read(event, field, kind):
        ref = event[field]
        path = Path(ref["path"])
        require(len(path.parts) == 2 and path.parts[0] == "payloads"
                and path.suffix == ".json" and path.stem.isascii() and path.stem.isdecimal()
                and ref["raw_payload_id"] == "raw_payload:" + path.stem
                and ref["kind"] == {"type": kind})
        source = bundle / path
        require(source.resolve() == source and source.is_file())
        return json.loads(source.read_bytes())

    for seq, line in enumerate((bundle / "trace.jsonl").read_bytes().splitlines(), 1):
        row = json.loads(line)
        require(row["seq"] == seq and row["rollout_id"] == manifest["rollout_id"])
        if row.get("thread_id") not in (None, manifest["root_thread_id"]):
            continue
        e = row["payload"]
        kind = e["type"]
        if kind == "code_cell_started":
            require(e["runtime_cell_id"] not in cells)
            cells[e["runtime_cell_id"]] = e["model_visible_call_id"]
        elif kind == "tool_call_started":
            data = read(e, "invocation_payload", "tool_invocation")
            name = data["tool_name"]
            if data.get("tool_namespace") == "mcp__astrograph":
                require(name in ("search_code", "read_selected"))
            else:
                require(not data.get("tool_namespace") and name in ("exec_command", "write_stdin"))
            key = e["tool_call_id"]
            require(key not in starts)
            starts[key] = (seq, e.get("model_visible_call_id"), e["requester"].get("runtime_cell_id"), name)
        elif kind == "tool_call_runtime_ended":
            key = e["tool_call_id"]
            require(key not in ends and e["status"] in ("completed", "failed"))
            ends[key] = e["status"]
        elif kind == "inference_completed":
            for item in read(e, "response_payload", "inference_response")["output_items"]:
                if item["type"] in ("custom_tool_call", "function_call"):
                    key = item["call_id"]
                    require(key not in parents)
                    parents[key] = seq
        elif kind == "inference_started":
            for item in read(e, "request_payload", "inference_request")["input"]:
                if item["type"] in ("custom_tool_call_output", "function_call_output"):
                    value = item["output"]
                    if isinstance(value, str):
                        parts = [value]
                    else:
                        require(all(p["type"] == "input_text" for p in value))
                        parts = [p["text"] for p in value]
                    deliveries.setdefault(item["call_id"], []).append(sum(
                        len(encoder.encode_ordinary(part)) for part in parts))

    require(starts.keys() == ends.keys() and parents.keys() == deliveries.keys())
    groups = {k: [0, 0, 0] for k in ("astrograph_only", "shell_only", "mixed", "unmatched")}
    families = {p: set() for p in parents}
    operations = dict.fromkeys(("search_code", "read_selected", "exec_command", "write_stdin"), 0)
    early = 0
    for seq, direct, cell, name in starts.values():
        links = {p for p in (direct, cells.get(cell)) if p is not None}
        require(len(links) == 1)
        parent = links.pop()
        require(parent in parents)
        early += seq < parents[parent]
        operations[name] += 1
        families[parent].add("astrograph_only" if name in ("search_code", "read_selected") else "shell_only")
    for parent, names in families.items():
        group = "mixed" if len(names) == 2 else next(iter(names), "unmatched")
        g = groups[group]
        g[0] += 1
        g[1] += len(deliveries[parent])
        g[2] += sum(deliveries[parent])
    return dict(groups=groups, operations=operations, starts_before_parent=early,
                terminal={k: list(ends.values()).count(k) for k in ("completed", "failed")})


def main():
    require(version("tiktoken") == "0.14.0")
    encoder = tiktoken.get_encoding("o200k_base")
    roster = Path(sys.argv[1]).resolve(strict=True)
    received = sorted(p.name for p in roster.glob("slot-*"))
    require(received == ["slot-" + str(i) for i in range(1, 9)])
    slots = []
    for i in range(1, 9):
        bundle, = (roster / ("slot-" + str(i)) / "traces").glob("trace-*")
        require(bundle.resolve() == bundle)
        slots.append(dict(slot=i, **reconstruct(bundle, encoder)))
    print(json.dumps(dict(group_columns=["parents", "deliveries", "portable_result_tokens"], slots=slots),
                     sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
