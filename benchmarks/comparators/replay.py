"""Grade a directed comparator roster offline from pinned source objects and observed bytes."""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path

from .capture import HERE, PROTOCOL
from .source import source_bytes
from .workflow import LIMIT_FILES, LIMIT_LINES, expansion_spans, ranked_paths


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(value):
    raw = base64.b64decode(value["base64"], validate=True)
    require(len(raw) == value["bytes"] and digest(raw) == value["sha256"], "artifact digest mismatch")
    return raw


def targets(task, objects):
    if task == "development":
        return "src/vanilla.ts", {"declaration": (60, 60)}
    raw = (HERE.parent / "zustand-heldout/oracle.json").read_bytes()
    require(digest(raw) == PROTOCOL["oracle_sha256"], "wrong oracle")
    oracle = json.loads(raw)
    require(oracle["prompt"] == PROTOCOL["prompts"]["heldout"], "wrong prompt")
    lines = source_bytes(objects, oracle["path"]).splitlines(keepends=True)
    for fact in oracle["facts"]:
        lo, hi = fact["lines"]
        require([len(b"".join(lines[:lo-1])), len(b"".join(lines[:hi]))] == fact["bytes"],
                "oracle byte/line mismatch")
    return oracle["path"], {f["id"]: f["lines"] for f in oracle["facts"]}


def grade_attempt(a, objects, on_coverage=None):
    tool, task = a["tool"], a["task"]
    prompt = PROTOCOL["prompts"][task]
    path, spans = targets(task, objects)
    found = []
    coverage = {"native-expansion": set(), "source-read": set()}
    errors = []
    events = iter(a["events"])
    current_event = None
    require(a["application_state"] == "fresh-export" and all(a[k] is None for k in
            ("os_cache", "grounded_success", "provider_tokens", "agent_seconds")), "invalid measurement boundary")

    workflow_error = a.get("workflow_error")
    if workflow_error is not None:
        require(isinstance(workflow_error, str) and workflow_error and a["events"]
                and a["setup_error"] is None, "invalid interrupted workflow")

    class EndOfFailedWorkflow(Exception):
        pass

    def next_observation():
        nonlocal current_event
        event = next(events, None)
        current_event = event
        if event is None and workflow_error:
            raise EndOfFailedWorkflow
        return event

    def command(stage, argv):
        event = next_observation()
        require(event and event["stage"] == stage and event["argv"] == argv, "missing or unexpected command")
        require(type(event["elapsed_ns"]) is int and event["elapsed_ns"] >= 0, "invalid elapsed time")
        stdout = decode(event["stdout"])
        decode(event["stderr"])
        if event["error"] or event["returncode"] != 0:
            errors.append([stage, event["error"], event["returncode"]])
            require("query_context" not in event, "failed command supplying query context")
            return None
        if stage in ("discovery", "native-expansion") and tool == "sigmap":
            return decode(event["query_context"])
        return stdout

    def check_span(stage, candidate, first, last, data):
        lines = source_bytes(objects, candidate).splitlines(keepends=True)
        require(type(first) is int and type(last) is int and 1 <= first <= last <= len(lines),
                "invalid source range")
        require(b"".join(lines[first-1:last]) == data, "wrong source bytes or coordinates")
        if candidate == path:
            labels = {name for name, (lo, hi) in spans.items() if first <= lo and hi <= last}
            coverage[stage].update(labels)
            if on_coverage is not None:
                on_coverage(current_event, labels)

    try:
        if a["setup_error"] is not None:
            require(isinstance(a["setup_error"], str) and a["setup_error"] and not a["events"],
                    "invalid unavailable attempt")
            errors.append(["input-setup", a["setup_error"], None])
        else:
            identity = a["identity"]
            expected = PROTOCOL[tool]
            for key, value in expected.items():
                require(identity.get(key) == value, "incorrect tool identity")
            binary_digest = identity["node_sha256" if tool == "sigmap" else "executable_sha256"]
            require(re.fullmatch("[0-9a-f]{64}", binary_digest), "missing executable digest")
            if tool == "rg":
                identifier = re.search(r"\b[a-z]+(?:[A-Z][a-zA-Z]*)+\b", prompt).group()
                listing = command("discovery", ["{rg}", "--no-config", "--sort", "path", "-l", "-F", "--",
                                                identifier, "src"])
                found = listing.decode().splitlines() if listing else []
            elif command("setup", ["{node}", "{sigmap}"]) is not None:
                argv = ["{node}", "{sigmap}", "ask", prompt]
                listing = command("discovery", argv)
                found = ranked_paths(listing) if listing else []
                expanded = command("native-expansion", [*argv, "--with-source"])
                for candidate, first, last, data in expansion_spans(expanded or b""):
                    check_span("native-expansion", candidate, first, last, data)
            for candidate in dict.fromkeys(found[:LIMIT_FILES]):
                event = next_observation()
                require(event and event["stage"] == "source-read" and event["path"] == candidate,
                        "missing or reordered discovered source read")
                require(type(event["elapsed_ns"]) is int and event["elapsed_ns"] >= 0, "invalid source read time")
                if event["error"]:
                    require("source" not in event, "failed read supplied source")
                    errors.append(["source-read", event["error"], None])
                else:
                    first, last = event["first"], event["last"]
                    require(first == 1 and last <= LIMIT_LINES, "read outside frozen budget")
                    require(last == min(len(source_bytes(objects, candidate).splitlines()), LIMIT_LINES),
                            "incomplete bounded source read")
                    check_span("source-read", candidate, first, last, decode(event["source"]))

    except EndOfFailedWorkflow:
        pass
    except UnicodeDecodeError:
        # The driver can stop while interpreting a retained discovery artifact.
        # Accept that prefix only when capture recorded the same failure.
        require(workflow_error == "UnicodeDecodeError", "unrecorded discovery decoding failure")
    require(next(events, None) is None, "unexpected additional event")
    if workflow_error:
        errors.append(["workflow", workflow_error, None])
    seen = coverage["native-expansion"] | coverage["source-read"]
    return {"tool": tool, "task": task, "discovered": path in found,
            "relevance_rank": found.index(path) + 1 if tool == "sigmap" and path in found else None,
            "native_expansion": sorted(coverage["native-expansion"]), "source_read": sorted(coverage["source-read"]),
            "missing": sorted(set(spans) - seen), "errors": errors,
            "provider_tokens": None, "agent_seconds": None, "grounded_success": None}


def replay(record, objects, on_coverage=None):
    require(record["version"] == 1 and record["revision"] == PROTOCOL["revision"]
            and record["tree"] == PROTOCOL["tree"], "incorrect corpus or record version")
    require(digest((HERE / "protocol.json").read_bytes()) == record["protocol_sha256"], "changed protocol")
    # Original published captures predate retention of interrupted workflow prefixes.
    original = "72efb0578ccbd5fe5750471bbc03303a67fe5e987ae19e3f2e11a74194819862"
    require(record["workflow_sha256"] in (original, digest((HERE / "workflow.py").read_bytes())),
            "unknown workflow identity")
    roster = [(tool, task) for tool in PROTOCOL["tools"] for task in PROTOCOL["prompts"]]
    require([(a["tool"], a["task"]) for a in record["attempts"]] == roster, "incomplete or reordered roster")
    return [grade_attempt(a, objects, on_coverage) for a in record["attempts"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=HERE / "attempts.json")
    parser.add_argument("--objects", type=Path, default=HERE / "source-objects.json")
    args = parser.parse_args()
    print(json.dumps(replay(json.loads(args.record.read_bytes()), json.loads(args.objects.read_bytes())),
                     indent=2))
