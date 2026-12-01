"""Audit retained raw MCP and authenticated Codex requests from the same calls."""
import argparse
import ast
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "trace-connecting-source"))
import guidance
import trial as trace_trial

native = trace_trial.load("delivery_native", trace_trial.ROOT / "benchmarks/native-cli-trial/preflight.py")
VERSIONS = ("original", "edited")
QUESTION = ("Use Astrograph search_code with query react-dom, limit 8, max_result_bytes 12000. "
            "Then report whether it returned source rows and cite one returned match if present. "
            "Do not use shell for this interface check.")
DIRECT_VISIBILITY = 'mcp_servers.astrograph.omit_tools_from=["deferred"]'


WIRE_RECORDER = "650047725eaef28732494bbd61a32edae0b873ea8d69388815be48e2dcab5a46"


def staged_binary(stage):
    wrapper = stage / "tools/astrograph-local"
    assert not wrapper.is_symlink()
    raw = wrapper.read_text()
    invocation = ast.parse(raw).body[-1].value
    argv = ast.literal_eval(invocation.args[1].left)
    python, flag, recorder, binary, output = argv
    assert raw == (
        "#!/usr/bin/env python3\nimport os,sys\n"
        f"os.execv({python!r},{argv!r}+sys.argv[1:])\n"
    )
    assert flag == "-B"
    assert Path(recorder) == stage / "tools/record_wire.py"
    assert trace_trial.sha(recorder) == WIRE_RECORDER
    assert Path(output) == stage / "mcp-wire.jsonl"
    executable = Path(binary)
    assert executable.is_absolute() and executable.is_file()
    return executable


def checked_row(root, study, version, candidate, freeze, binary_sha256):
    stage = root / f"omit-deferred-{version}"
    corpus = stage / "corpus"
    plan = trace_trial.read(stage / "plan.json")
    binary = staged_binary(stage)
    assert trace_trial.sha(binary) == binary_sha256, "staged binary differs from reported digest"
    client = (stage / "tools/codex").resolve()
    assert trace_trial.sha(client) == freeze["client_executable_sha256"]
    assert trace_trial.sha(stage / "client-config/models.json") == freeze["model_catalog_sha256"]
    launcher = stage / "tools/astrograph-codex"
    assert not launcher.is_symlink()
    assert trace_trial.sha(launcher) == freeze["artifact_sha256"]["bin/astrograph-codex"]
    launch_args = trace_trial.command("candidate", stage, binary, client, QUESTION)
    launch_args[-1:-1] = ["-c", DIRECT_VISIBILITY]
    stages = [root / f"omit-deferred-{kind}" for kind in VERSIONS]
    native.scope(launch_args, corpus, [*stages, Path("/private/var/tmp")], stage, "mcp")
    assert plan["argv"] == launch_args, "staged launcher arguments differ"
    trace_trial.verify_source(corpus, version, study)
    trace, requests, calls = guidance.requests(stage)
    call, = calls
    assert (call["tool_namespace"], call["tool_name"]) == ("mcp__astrograph", "search_code")
    wire, = guidance.audit.rows(stage / "mcp-wire.jsonl")
    arguments = call["payload"]["arguments"]
    if isinstance(arguments, str):
        arguments = json.loads(arguments)
    params = wire["request"]["params"]
    assert params["name"] == "search_code" and params["arguments"] == arguments
    assert arguments == {"query": "react-dom", "limit": 8, "max_result_bytes": 12000}

    result = wire["reply"]["result"]
    hits = json.loads(result["content"][0]["text"])
    assert len(hits) == 8
    for hit in hits:
        trace_trial.authenticate(hit, corpus)
    tool_events = [row["payload"] for row in guidance.audit.rows(trace)
                   if row["payload"]["type"] == "tool_call_started"]
    tool_event, = tool_events
    payloads = [item["output"] for request in requests for item in request["input"]
                if item["type"] == "function_call_output"
                and item["call_id"] == tool_event["model_visible_call_id"]]
    received, = payloads
    rendered = json.loads(received.split("Output:\n", 1)[-1])
    assert rendered == result["structuredContent"]
    expected = {"source_coverage": "complete"}
    if candidate:
        expected["hits"] = hits
    assert rendered == expected
    wire_bytes = len(json.dumps(result, separators=(",", ":"), ensure_ascii=False).encode())
    assert wire_bytes <= arguments["max_result_bytes"]

    first = requests[0]
    user_messages = ["".join(part.get("text", "") for part in item.get("content", []))
                     for item in first["input"] if item.get("role") == "user"]
    assert user_messages.count(launch_args[-1]) == 1, "recorded provider prompt differs"
    assert first["model"] == freeze["settings"]["model"]
    assert first["reasoning"]["effort"] == freeze["settings"]["effort"]
    tools = first.get("tools", []) + [tool for item in first["input"]
                                    for tool in item.get("tools", [])]
    astrograph, = [tool for tool in tools if tool.get("name") == "mcp__astrograph"]
    assert {tool["name"] for tool in astrograph["tools"]} == {
        "search_code", "read_selected", "follow_import"}
    assert all(request["model"] == first["model"]
               and request["reasoning"]["effort"] == first["reasoning"]["effort"]
               for request in requests)
    return {
        "variant": version,
        "source_manifest_sha256": study["source_pins"][version]["manifest_sha256"],
        "request_sha256": trace_trial.digest(json.dumps(arguments, sort_keys=True).encode()),
        "wire_sha256": trace_trial.sha(stage / "mcp-wire.jsonl"),
        "trace_sha256": trace_trial.sha(trace),
        "wire_text_hits": len(hits),
        "model_visible_hits": len(rendered.get("hits", [])),
        "wire_result_bytes": wire_bytes,
        "request_count": len(requests),
        "model": first["model"],
        "effort": first["reasoning"]["effort"],
        "exact_wire_excerpts": True,
        "shell_calls": 0,
    }


def run(released, candidate):
    released, candidate = released.resolve(), candidate.resolve()
    freeze = trace_trial.read(HERE.parent / "trace-connecting-source" / "freeze.json")
    study = freeze["interactions"]["dependency-map"]
    old, new = (trace_trial.read(root / "summary.json") for root in (released, candidate))
    for key in ("client_sha256", "catalog_sha256", "config_delta"):
        assert old[key] == new[key]
    assert new["client_sha256"] == freeze["client_executable_sha256"]
    assert new["catalog_sha256"] == freeze["model_catalog_sha256"]
    assert new["config_delta"] == DIRECT_VISIBILITY
    assert old["binary_sha256"] == freeze["binary_sha256"]
    assert old["binary_sha256"] != new["binary_sha256"]
    return {
        "kind": "directed same-call MCP delivery check",
        "client_sha256": new["client_sha256"],
        "catalog_sha256": new["catalog_sha256"],
        "config_delta": new["config_delta"],
        "released_binary_sha256": old["binary_sha256"],
        "candidate_binary_sha256": new["binary_sha256"],
        "released": [checked_row(released, study, version, False, freeze, old["binary_sha256"]) for version in VERSIONS],
        "candidate": [checked_row(candidate, study, version, True, freeze, new["binary_sha256"]) for version in VERSIONS],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("released", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.released, args.candidate), indent=2))
