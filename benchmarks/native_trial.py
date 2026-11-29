"""Run one fresh read-only client trial and print a sanitized, scored record."""
import argparse
import hashlib
import platform
import re
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

if __package__:
    from .measurement_replay import SCORER_REVISION
    from .replay import ROOT, check_question
else:
    from measurement_replay import SCORER_REVISION
    from replay import ROOT, check_question

SUFFIX = (" Inspect only the current directory with local read tools. Return a single JSON object "
          "with string answer, path relative to the current directory, integer start and end "
          "(one-based inclusive lines), and excerpt containing those exact lines joined by newlines "
          "without a trailing newline. Cite the condition and its result if the question asks about "
          "a switch. Limit the citation to eight lines. No other text.")


def command(client, prompt, run):
    if client == "codex":
        return ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
                "-s", "read-only", "--json", "-o", str(run / "answer"), prompt]
    return ["copilot", "--disable-builtin-mcps", "--no-custom-instructions", "--no-auto-update",
            "--no-ask-user", "--available-tools", "view", "glob", "grep", "--allow-tool",
            "view", "glob", "grep", "--output-format", "json", "--usage-output-file",
            str(run / "usage"), "--max-ai-credits", "30", "-p", prompt]


def citation_fields(payload):
    if not isinstance(payload, dict):
        raise ValueError("invalid citation")
    citation = {k: payload.get(k) for k in ("path", "start", "end", "excerpt")}
    if any(not isinstance(citation[k], str) or len(citation[k]) > 4096 for k in ("path", "excerpt")):
        raise ValueError("invalid citation text")
    if any(type(citation[k]) is not int or abs(citation[k]) > 1000000 for k in ("start", "end")):
        raise ValueError("invalid citation range")
    return citation


USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens",
                "reasoning_output_tokens", "cache_write_input_tokens")
PINNED_CODEX = "codex-cli 0.162.1"
USAGE_REVISION = "092d3acd6bec3e3a14bdc7e7a2810ab628ab759d"
TIMING = "version-probe-and-model-command-excluding-grading"
MODEL_TIMEOUT_SECONDS = 100


def counter(value):
    return value if type(value) is int and value >= 0 else None


def normalized_tokens(row):
    snapshots = row["usage_observations"]
    if (row["client"] != "codex" or row["version"] != PINNED_CODEX or row["process_status"] != 0
            or not row["event_stream_complete"] or not row["final_usage_observed"] or not snapshots):
        return None
    previous = {}
    for usage in snapshots:
        if (not isinstance(usage, dict) or not set(usage) <= set(USAGE_FIELDS)
                or not {"input_tokens", "output_tokens"} <= set(usage) or any(counter(v) is None for v in usage.values())
                or usage.get("cached_input_tokens", 0) > usage["input_tokens"]
                or usage.get("reasoning_output_tokens", 0) > usage["output_tokens"]
                or any(key in usage and usage[key] < value for key, value in previous.items())):
            return None
        previous.update(usage)
    last = snapshots[-1]
    if not (last["input_tokens"] or last["output_tokens"]):
        return None
    # The pinned writer retains the previous turn's total when no new usage arrives.
    if len(snapshots) > 1 and all(last[key] == snapshots[-2][key] for key in ("input_tokens", "output_tokens")):
        return None
    return dict(total=last["input_tokens"] + last["output_tokens"], input=last["input_tokens"],
                output=last["output_tokens"], uncached_input=(last["input_tokens"] - last["cached_input_tokens"]
                                if "cached_input_tokens" in last else None),
                cache_read_input=last.get("cached_input_tokens"), cache_write_input=last.get("cache_write_input_tokens"),
                reasoning_output=last.get("reasoning_output_tokens"))


def copilot_usage(raw):
    if not isinstance(raw, dict):
        raise ValueError("invalid usage")
    details = raw.get("tokenDetails")
    usage = {key: counter(raw.get(key)) for key in ("totalNanoAiu", "totalPremiumRequestCost")}
    usage["tokenDetails"] = None
    if isinstance(details, dict):
        usage["tokenDetails"] = {
            key: {"tokenCount": counter(details[key].get("tokenCount"))}
            for key in ("input", "output", "cache_read", "cache_write") if isinstance(details.get(key), dict)}
    return usage


def summary(client, question, trial, run, process_status, elapsed, version, score_response=None):
    record = dict(id=question["id"], revision=question["revision"], trial=trial, client=client,
                  version=version, elapsed_seconds=elapsed, process_status=process_status,
                  status="unverified", reason=None, model=None, native_usage=None, tool_calls=[],
                  portable_transcript_tokens=None, schema_version=1,
                  suite="native-fresh" if score_response is None else "native-full-corpus",
                  question=question["id"], source_revision=question["revision"],
                  source_sha256=question.get("sha256"),
                  scorer_revision=SCORER_REVISION if score_response is None else None,
                  timing_boundary=TIMING, usage_observations=[], event_stream_complete=True,
                  final_usage_observed=False, monetary_cost=None,
                  usage_semantics_revision=USAGE_REVISION if client == "codex" and version == PINNED_CODEX else None,
                  session="ephemeral" if client == "codex" else None, config=None)
    answer = None
    seen_thread = False
    try:
        with (run / "events").open("rb") as events:
            for line in events:
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                        raise ValueError("invalid event")
                    kind = event["type"]
                    if client == "codex":
                        if kind == "thread.started":
                            if seen_thread:
                                record["event_stream_complete"] = False
                            seen_thread = True
                        if kind in ("turn.started", "turn.failed", "thread.started", "error",
                                    "item.started", "item.completed", "item.updated"):
                            record["final_usage_observed"] = False
                        if kind in ("turn.failed", "error"):
                            record["event_stream_complete"] = False
                        if kind == "turn.completed":
                            usage = event.get("usage")
                            observation = {key: counter(usage[key]) for key in USAGE_FIELDS if key in usage} if isinstance(usage, dict) else {}
                            record["usage_observations"].append(observation)
                            record["native_usage"] = observation
                            record["final_usage_observed"] = True
                        if kind == "item.completed":
                            item = event["item"]
                            if item.get("type") == "command_execution":
                                record["tool_calls"].append({"name": "command_execution", "ok": item.get("exit_code") == 0})
                    elif kind == "tool.execution_start":
                        name = event["data"]["toolName"]
                        record["tool_calls"].append({"name": name if name in ("view", "glob", "grep") else "other"})
                    elif kind == "assistant.message":
                        answer = event["data"].get("content")
                except (KeyError, ValueError, AttributeError, TypeError):
                    record["event_stream_complete"] = False
        if client == "copilot" and (run / "usage").exists():
            usage = json.loads((run / "usage").read_text())
            record["native_usage"] = copilot_usage(usage)
            metrics = usage.get("modelMetrics", {})
            if isinstance(metrics, dict):
                record["model"] = sorted(k for k in metrics if re.fullmatch(r"(?:gpt|claude|gemini)-[\w.-]{1,64}", k)) or None
    except (OSError, ValueError):
        record["event_stream_complete"] = False
    record["normalized_tokens"] = normalized_tokens(record)
    record["usage_complete"] = record["normalized_tokens"] is not None
    if process_status != 0 or not record["event_stream_complete"]:
        record.update(status="unavailable" if process_status == "unavailable" else "failed",
                      reason=f"process status: {process_status}" if process_status != 0 else "invalid event stream")
        return record
    try:
        if client == "codex":
            answer = (run / "answer").read_text()
        payload = json.loads(answer)
        if not isinstance(payload, dict):
            raise ValueError("answer must be an object")
        answer = payload.get("answer")
        if not isinstance(answer, str) or len(answer) > 4096:
            raise ValueError("invalid answer")
        if score_response is None:
            response = dict(citation_fields(payload), answer=answer)
        else:
            citations = payload.get("citations")
            if not isinstance(citations, list) or len(citations) > 8:
                raise ValueError("invalid citations")
            response = {"answer": answer, "citations": [citation_fields(c) for c in citations]}
        record["response"] = response
        if score_response is None:
            row = dict(response, id=question["id"], revision=question["revision"], status="answered")
            check_question(question, row, ROOT / "corpora")
        else:
            score_response(question, response)
        record["status"] = "passed"
    except (OSError, ValueError, TypeError):
        record.update(status="failed", reason="invalid or incorrect response")
    return record


def run_client(client, q, trial, run, workspace, prompt, score_response=None):
    cmd = command(client, prompt, run)
    executable = shutil.which(client)
    identity = None
    if executable:
        try:
            with open(executable, "rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1 << 20), b""):
                    digest.update(chunk)
                identity = digest.hexdigest()
        except OSError:
            pass
    version = None
    model_start = None
    probe_end = None
    start = time.monotonic()
    with (run / "events").open("w") as out:
        try:
            lines = subprocess.check_output([client, "--version"], cwd=workspace, stderr=subprocess.DEVNULL,
                                            timeout=15, text=True).splitlines()
            probe_end = time.monotonic()
            if lines:
                version = lines[0] if re.fullmatch(r"(?:codex-cli |(?:GitHub )?Copilot CLI )?[0-9][\w.+-]*(?:\.[\w.+-]+)*", lines[0], re.I) else None
            model_start = time.monotonic()
            status = subprocess.run(cmd, cwd=workspace, stdout=out, stderr=subprocess.DEVNULL,
                                    timeout=MODEL_TIMEOUT_SECONDS).returncode
        except (OSError, subprocess.CalledProcessError, UnicodeError):
            status = "unavailable"
        except subprocess.TimeoutExpired:
            status = "timeout"
    end = time.monotonic()
    result = summary(client, q, trial, run, status, round(end - start, 1), version, score_response)
    result.update(version_probe_seconds=round((probe_end or end) - start, 6),
                  model_command_seconds=round(end - model_start, 6) if model_start is not None else None,
                  probe_and_command_seconds=round(end - start, 6), verdict=result["status"],
                  launcher_sha256=identity, platform=platform.system(), architecture=platform.machine(),
                  artifact=None, config={"arguments": [str(arg) if str(arg) != str(run / "usage") else "<usage-file>"
                                                       for arg in cmd[1:-1]]})
    if client == "codex":
        result["config"]["arguments"] = ["<answer-file>" if arg == str(run / "answer") else arg for arg in cmd[1:-1]]
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    questions = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text())}
    parser.add_argument("client", choices=("codex", "copilot"))
    parser.add_argument("question", choices=questions)
    parser.add_argument("trial", type=int)
    args = parser.parse_args()
    q = questions[args.question]
    with tempfile.TemporaryDirectory(prefix="astrograph-native-") as directory:
        run = Path(directory)
        workspace = run / "workspace"
        shutil.copytree(ROOT / "corpora" / q["corpus"], workspace)
        result = run_client(args.client, q, args.trial, run, workspace, q["question"] + SUFFIX)
        print(json.dumps(result, indent=2))
        return int(result["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
