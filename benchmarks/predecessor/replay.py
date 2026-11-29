"""Regrade preserved predecessor discovery and verified expansions without Node or a provider."""
import argparse
import json
from pathlib import Path

from benchmarks.comparators.replay import decode, require, targets
from benchmarks.comparators.source import source_bytes
from .capture import HERE, PROTOCOL, TOOL_TREE, FAILED, sha, valid_index, valid_discovery, valid_expansion


def validate_roster(record):
    rows = record.get("attempts")
    expected = [entry["task"] for entry in PROTOCOL["roster"]]
    require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows)
            and [row.get("task") for row in rows] == expected, "incomplete or reordered roster")


def verified_span(result, hit, objects):
    require(result.get("requestedContextLines") == 0 and len(result["items"]) == 1,
            "unexpected expansion scope")
    item = result["items"][0]
    for key in ("symbol", "source", "verified", "startLine", "endLine"):
        require(result[key] == item[key], "contradictory expansion")
    symbol = item["symbol"]
    for key in ("id", "filePath", "startLine", "endLine", "startByte", "endByte"):
        require(symbol[key] == hit[key], "expanded symbol differs from discovery")
    if item["verified"] is False:
        return None
    require(item["verified"] is True, "missing source verification")
    provenance = item["provenance"]
    path = symbol["filePath"]
    data = source_bytes(objects, path)
    start, end = symbol["startByte"], symbol["endByte"]
    require(type(start) is int and type(end) is int and 0 <= start < end <= len(data), "invalid byte range")
    require(provenance["filePath"] == path and provenance["range"]["encoding"] == "utf8", "wrong source path or encoding")
    text = item["source"].encode()
    require(data[start:end] == text and provenance["sourceHash"] == "sha256:" + sha(text), "wrong source bytes")
    first, last = data[:start].count(b"\n")+1, data[:end-1].count(b"\n")+1
    for key, number in (("startByte", start), ("endByte", end), ("startLine", first), ("endLine", last)):
        fields = [symbol[key], provenance["range"][key]]
        if key.endswith("Line"):
            fields.append(item[key])
        require(all(type(value) is int and value == number for value in fields), "wrong source coordinates")
    return path, start, end


def grade(row, slot, objects):
    require(all(row[k] is None for k in ("os_cache","grounded_success","agent_seconds","provider_tokens")),
            "unsupported agent or OS cache observation")
    path, labels = targets(slot["task"], objects)
    target_bytes = source_bytes(objects, path)
    lines = target_bytes.splitlines(keepends=True)
    bounds = {key: (sum(map(len, lines[:lo-1])), sum(map(len, lines[:hi-1]))+len(lines[hi-1].rstrip(b"\r\n")))
              for key, (lo, hi) in labels.items()}
    require(isinstance(row["events"], list) and
            (row["error"] is None or isinstance(row["error"], str) and bool(row["error"])),
            "invalid attempt events or error")
    events = iter(row["events"])
    ranks, covered, failures = [], None, []
    counters = None

    class Interrupted(Exception):
        pass

    def command(stage, value=None):
        event = next(events, None)
        if event is None and row["error"]:
            raise Interrupted
        suffix = [value if x in ("RETURNED_ID", "QUERY") else x for x in PROTOCOL["commands"][stage]]
        require(event is not None and event["stage"] == stage and
                event["argv"] == ["{node}","--import=tsx","src/cli.ts",*suffix], "missing or wrong command")
        require(type(event["elapsed_ns"]) is int and event["elapsed_ns"] >= 0, "invalid command duration")
        require((type(event["returncode"]) is int and event["error"] is None)
                or (event["returncode"] is None and isinstance(event["error"], str) and event["error"]),
                "invalid subprocess status")
        raw = decode(event["stdout"])
        decode(event["stderr"])
        if event["error"] or event["returncode"] != 0:
            failures.append(stage)
            return FAILED
        try:
            return json.loads(raw)
        except ValueError:
            require(row["error"] is not None, "undisclosed invalid command output")
            raise Interrupted

    try:
        counters = command("index")
        if counters is not FAILED:
            if not valid_index(counters):
                require(row["error"] == "invalid index output", "invalid index counters or status")
                counters = None
                raise Interrupted
            search = command("discovery", slot["query"])
            if search is not FAILED:
                if not valid_discovery(search):
                    require(row['error'] is not None, 'invalid discovery output')
                    raise Interrupted
                hits = search["items"]
                ranks = [hit["filePath"] for hit in hits]
                covered = set()
                seen = set()
                for hit in hits:
                    if hit["id"] in seen:
                        continue
                    seen.add(hit["id"])
                    result = command("expansion",hit["id"])
                    if result is FAILED:
                        continue
                    if not valid_expansion(result):
                        require(row['error'] == 'invalid expansion output', 'invalid expansion output')
                        raise Interrupted
                    span = verified_span(result, hit, objects)
                    if span is None:
                        failures.append("unverified expansion")
                    elif span[0] == path:
                        covered.update(k for k,(lo,hi) in bounds.items() if span[1] <= lo and hi <= span[2])
    except Interrupted:
        pass
    if counters is FAILED:
        counters = None
    require(next(events, None) is None, "unexpected extra command")
    return dict(task=slot["task"], discovery_rank=ranks.index(path)+1 if path in ranks else None,
                covered=sorted(covered) if covered is not None else None, required=sorted(bounds), index=counters,
                failures=failures, workflow_error=row["error"],
                elapsed_ns=sum(e["elapsed_ns"] for e in row["events"]) if row['events'] else None, agent_seconds=None, provider_tokens=None)


def replay(record, objects):
    require(type(record["version"]) is int and record["version"] == 1
            and record["protocol_sha256"] == sha((HERE / "protocol.json").read_bytes())
            and record["predecessor_tree"] == TOOL_TREE, "wrong protocol or predecessor identity")
    validate_roster(record)
    if "setup_error" in record:
        require(isinstance(record["setup_error"], str) and record["setup_error"], "invalid setup failure")
        unavailable = []
        for row in record["attempts"]:
            require(row["events"] == [] and all(row[key] is None for key in
                    ("os_cache", "error", "provider_tokens", "grounded_success", "agent_seconds")),
                    "setup failure contains trial evidence")
            unavailable.append(dict(task=row["task"], setup_error=record["setup_error"],
                                    discovery_rank=None, covered=None, index=None, elapsed_ns=None,
                                    agent_seconds=None, provider_tokens=None))
        return unavailable
    require(record["installed"] == json.loads((HERE / "installed.json").read_bytes()),
            "installed module identity differs")
    require(isinstance(record["node_sha256"], str) and len(record["node_sha256"]) == 64
            and all(ch in "0123456789abcdef" for ch in record["node_sha256"]), "invalid Node identity")
    return [grade(row, slot, objects) for row,slot in zip(record["attempts"], PROTOCOL["roster"])]


def read_objects():
    objects = json.loads((HERE.parent/"comparators/source-objects.json").read_bytes())
    return objects


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", nargs="?", type=Path, default=HERE/"attempts.json")
    try:
        print(json.dumps(replay(json.loads(p.parse_args().record.read_bytes()),read_objects()),indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.exit(2, f"Invalid evidence: {exc}\n")
