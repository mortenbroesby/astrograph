"""Verify fresh Stage 0 attempt records and summarize comparable trials offline."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

if __package__:
    from . import measurement_replay as historical, native_trial as native, replay
else:
    import measurement_replay as historical
    import native_trial as native
    import replay


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(row, questions):
    require(type(row.get("schema_version")) is int and row["schema_version"] == 1
            and row.get("suite") == "native-fresh", "unsupported fresh record version or suite")
    require(row["client"] in ("codex", "copilot") and row["scorer_revision"] == historical.SCORER_REVISION
            and row["timing_boundary"] == native.TIMING and type(row["trial"]) is int and row["trial"] > 0,
            "invalid attempt identity")
    fields = {"id", "revision", "trial", "client", "version", "elapsed_seconds", "process_status",
              "status", "reason", "model", "native_usage", "tool_calls", "portable_transcript_tokens",
              "schema_version", "suite", "question", "source_revision", "source_sha256", "scorer_revision",
              "timing_boundary", "usage_observations", "event_stream_complete", "final_usage_observed",
              "monetary_cost", "usage_semantics_revision", "session", "config", "normalized_tokens",
              "usage_complete", "version_probe_seconds", "model_command_seconds", "probe_and_command_seconds",
              "verdict", "launcher_sha256", "platform", "architecture", "artifact"}
    require(fields <= row.keys() <= fields | {"response"}, "unexpected or missing record fields")
    expected_args = native.command(row["client"], "", Path("."))[1:-1]
    expected_args = ["<answer-file>" if a == "answer" else "<usage-file>" if a == "usage" else a for a in expected_args]
    require(row["config"] == {"arguments": expected_args} and row["session"] ==
            ("ephemeral" if row["client"] == "codex" else None) and row["artifact"] is None,
            "inconsistent native settings")
    require(row["version"] is None or isinstance(row["version"], str) and len(row["version"]) < 128,
            "invalid client version")
    require(all(isinstance(row[k], str) and re.fullmatch(r"[A-Za-z0-9._-]{0,80}", row[k])
                for k in ("platform", "architecture")), "invalid host identity")
    require(row["model"] is None or row["client"] == "copilot" and isinstance(row["model"], list)
            and all(isinstance(m, str) and re.fullmatch(r"(?:gpt|claude|gemini)-[\w.-]{1,64}", m)
                    for m in row["model"]), "invalid model identity")
    require(isinstance(row["tool_calls"], list), "invalid tool calls")
    for tool in row["tool_calls"]:
        if row["client"] == "codex":
            require(isinstance(tool, dict) and set(tool) == {"name", "ok"} and tool["name"] == "command_execution"
                    and type(tool["ok"]) is bool, "invalid Codex tool call")
        else:
            require(isinstance(tool, dict) and set(tool) == {"name"} and tool["name"] in
                    ("view", "glob", "grep", "other"), "invalid Copilot tool call")
    if "response" in row:
        response = row["response"]
        require(isinstance(response, dict) and set(response) == {"answer", "path", "start", "end", "excerpt"}
                and isinstance(response["answer"], str) and len(response["answer"]) <= 4096,
                "invalid sanitized response")
        native.citation_fields(response)
    question = questions[row["question"]]
    require(row["id"] == question["id"] and row["revision"] == row["source_revision"] == question["revision"]
            and row["source_sha256"] == question["sha256"], "source identity differs from frozen task")
    source = replay.verified_source(question, replay.ROOT / "corpora")
    status = row["process_status"]
    require(type(status) is int or status in ("unavailable", "timeout"), "invalid process outcome")
    require(type(row["event_stream_complete"]) is bool and type(row["usage_complete"]) is bool
            and type(row["final_usage_observed"]) is bool, "invalid completeness fields")
    require(row["launcher_sha256"] is None or re.fullmatch("[a-f0-9]{64}", row["launcher_sha256"]),
            "invalid executable identity")
    require(row["portable_transcript_tokens"] is None and row["monetary_cost"] is None,
            "unverified portable consumption or cost")
    for key in ("version_probe_seconds", "probe_and_command_seconds", "elapsed_seconds", "model_command_seconds"):
        value = row[key]
        if key == "model_command_seconds" and value is None and status in ("unavailable", "timeout"):
            continue
        require(type(value) in (int, float) and math.isfinite(value) and value >= 0, "invalid elapsed seconds")
    require(abs(row["elapsed_seconds"] - row["probe_and_command_seconds"]) <= .050001
            and row["version_probe_seconds"] + (row["model_command_seconds"] or 0)
            <= row["probe_and_command_seconds"] + .000002, "inconsistent timing boundaries")

    snapshots = row["usage_observations"]
    require(isinstance(snapshots, list) and all(isinstance(s, dict) and set(s) <= set(native.USAGE_FIELDS)
            and all(v is None or native.counter(v) is not None for v in s.values()) for s in snapshots),
            "invalid raw usage observations")
    if row["client"] == "codex":
        require(not row["final_usage_observed"] or snapshots, "missing declared final snapshot")
        require(row["native_usage"] == (snapshots[-1] if snapshots else None), "final usage snapshot differs")
    else:
        require(not snapshots and not row["final_usage_observed"]
                and (row["native_usage"] is None or native.copilot_usage(row["native_usage"]) == row["native_usage"]),
                "invalid Copilot usage")
    expected_semantics = native.USAGE_REVISION if row["client"] == "codex" and row["version"] == native.PINNED_CODEX else None
    require(row["usage_semantics_revision"] == expected_semantics, "unexpected provider semantics")
    normalized = native.normalized_tokens(row)
    require(row["usage_complete"] == (normalized is not None)
            and json.dumps(row["normalized_tokens"], sort_keys=True) == json.dumps(normalized, sort_keys=True),
            "provider accounting differs from raw evidence")

    verdict = "unavailable" if status == "unavailable" else "failed"
    require("response" not in row or status == 0 and row["event_stream_complete"],
            "failed capture contains unexpected response")
    if status != 0:
        reason = f"process status: {status}"
    elif not row["event_stream_complete"]:
        reason = "invalid event stream"
    else:
        reason = "invalid or incorrect response"
        if "response" in row:
            try:
                replay.check_question(question, dict(row["response"], revision=row["revision"], status="answered"),
                                      replay.ROOT / "corpora", source)
            except ValueError:
                pass
            else:
                verdict, reason = "passed", None
    require(verdict == row["status"] == row["verdict"] and reason == row["reason"],
            "saved verdict differs from offline replay")
    return verdict


def summarize(rows):
    for path in ("replay.py", "questions.json"):
        require(hashlib.sha256((replay.ROOT / path).read_bytes()).hexdigest() == historical.PINS[path],
                "frozen scorer or labels changed")
    questions = {q["id"]: q for q in json.loads((replay.ROOT / "questions.json").read_text())}
    grouped = defaultdict(list)
    seen = set()
    require(rows, "no attempt records")
    keys = ("suite", "client", "question", "source_revision", "version", "launcher_sha256", "model",
            "config", "session", "platform", "architecture", "timing_boundary")
    for row in rows:
        verify(row, questions)
        key = json.dumps({name: row[name] for name in keys}, sort_keys=True)
        identity = (key, row["trial"])
        require(identity not in seen, "duplicate attempt in comparison group")
        seen.add(identity)
        grouped[key].append(row)
    groups = []
    for key, trials in sorted(grouped.items()):
        successes = sum(row["verdict"] == "passed" for row in trials)
        elapsed = [row["probe_and_command_seconds"] for row in trials]
        tokens = [row["normalized_tokens"]["total"] if row["usage_complete"] else None for row in trials]
        groups.append(dict(json.loads(key), schema_version=1, attempts=len(trials), grounded_successes=successes,
                           elapsed_seconds=elapsed, failure_reasons=[r["reason"] for r in trials if r["reason"]],
                           seconds_per_grounded_success=historical.rate(elapsed, successes),
                           model_command_seconds_per_grounded_success=historical.rate(
                               [r["model_command_seconds"] for r in trials], successes),
                           tokens_per_grounded_success=historical.rate(tokens, successes),
                           monetary_cost_per_grounded_success=None))
    return dict(schema_version=1, scorer_revision=historical.SCORER_REVISION, attempts=rows, groups=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, nargs="+", help="sanitized JSON record(s) printed by native_trial.py")
    args = parser.parse_args()
    try:
        rows = [json.loads(path.read_bytes()) for path in args.records]
        print(json.dumps(summarize(rows), indent=2, allow_nan=False))
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        print(f"invalid fresh native record ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
