"""Run one fresh read-only client trial and print a sanitized, scored record."""
import argparse
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

if __package__:
    from .replay import ROOT, check_question
else:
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


def summary(client, question, trial, run, process_status, elapsed, version, score_response=None):
    record = {"id": question["id"], "revision": question["revision"], "trial": trial,
              "client": client, "version": version, "elapsed_seconds": elapsed,
              "process_status": process_status, "status": "unverified", "model": None,
              "native_usage": None, "tool_calls": [], "portable_transcript_tokens": None}
    if process_status != 0:
        record["status"] = "unavailable" if process_status == "unavailable" else "failed"
        return record
    answer = ""
    try:
        for line in (run / "events").read_text().splitlines():
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("invalid event")
            kind = event.get("type")
            data = event.get("data", {})
            item = event.get("item", {})
            if not isinstance(data, dict) or not isinstance(item, dict):
                raise ValueError("invalid event")
            if kind == "item.completed" and item.get("type") == "command_execution":
                record["tool_calls"].append({"name": "command_execution", "ok": item.get("exit_code") == 0})
            if kind == "turn.completed":
                record["native_usage"] = event.get("usage")
            if kind == "tool.execution_start":
                name = data.get("toolName")
                if not isinstance(name, str) or len(name) > 128:
                    raise ValueError("invalid event")
                record["tool_calls"].append({"name": name})
            if kind == "assistant.message" and data.get("content"):
                answer = data["content"]
        if client == "codex":
            answer = (run / "answer").read_text()
        elif (run / "usage").exists():
            usage = json.loads((run / "usage").read_text())
            record["model"] = sorted(usage.get("modelMetrics", {}))
            record["native_usage"] = {k: usage.get(k) for k in
                                      ("tokenDetails", "totalNanoAiu", "totalPremiumRequestCost")}
    except (OSError, ValueError, TypeError, AttributeError):
        record.update(status="failed", reason="invalid or missing trial output")
        return record
    try:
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
    except (ValueError, TypeError):
        record.update(status="failed", reason="invalid or incorrect response")
    return record


def run_client(client, q, trial, run, workspace, prompt, score_response=None):
    cmd = command(client, prompt, run)
    version = None
    start = time.monotonic()
    with (run / "events").open("w") as out:
        try:
            version = subprocess.check_output([client, "--version"], cwd=workspace,
                                              stderr=subprocess.DEVNULL, timeout=15,
                                              text=True).splitlines()[0]
            status = subprocess.run(cmd, cwd=workspace, stdout=out, stderr=subprocess.DEVNULL,
                                    timeout=100).returncode
        except (FileNotFoundError, subprocess.CalledProcessError):
            status = "unavailable"
        except subprocess.TimeoutExpired:
            status = "timeout"
    return summary(client, q, trial, run, status,
                     round(time.monotonic() - start, 1), version, score_response)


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
