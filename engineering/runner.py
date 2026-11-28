"""Run one approved engineering contract in a linked worktree (POSIX, Python 3.11+)."""
import argparse
import contextlib
import hashlib
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time
import tomllib


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def save(path, state):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as handle:
        json.dump(state, handle, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(handle.name, path)


def select(base, completed):
    checked(base and re.fullmatch(r"[0-9a-f]{40}", base), "Pass the full approved contract commit with --base.")
    checked(git("rev-parse", base + "^{commit}") == base, "Invalid contract revision.")
    tasks = json.loads(git("show", base + ":engineering/tasks.json"))
    for task in tasks:
        if (task["status"] == "approved" and task["id"] not in completed
                and set(task["depends_on"]).issubset(completed)):
            return task
    raise ValueError("No eligible approved task.")


def clean():
    return git("status", "--porcelain=v1", "--untracked-files=all") == ""


def codex_command(state, role, report):
    role_text = git("show", state["base"] + ":.codex/agents/" + role + ".toml")
    instructions = tomllib.loads(role_text)["developer_instructions"]
    prompt = (instructions + "\nContract:\n" + json.dumps(state["contract"], indent=2)
              + "\nBase: " + state["base"])
    if state.get("candidate"):
        prompt += "\nCandidate: " + state["candidate"]
    options = ["--ignore-user-config", "--ephemeral", "--disable", "apps", "--disable", "plugins",
               "--disable", "memories", "--disable", "multi_agent", "-c", 'web_search="disabled"',
               "-c", "sandbox_workspace_write.network_access=false"]
    if role == "verifier":
        criteria = state["contract"]["acceptance"]
        item = {"type": "object", "properties": {
            "criterion": {"type": "string", "enum": criteria},
            "status": {"type": "string", "enum": ["passed", "failed", "skipped", "unavailable", "unverified"]},
            "evidence": {"type": "string"}},
            "required": ["criterion", "status", "evidence"], "additionalProperties": False}
        schema = {"type": "object", "properties": {
            "candidate": {"type": "string", "enum": [state["candidate"]]},
            "verdict": {"type": "string", "enum": ["accepted", "rejected"]},
            "criteria": {"type": "array", "items": item}},
            "required": ["candidate", "verdict", "criteria"], "additionalProperties": False}
        schema_path = report.with_suffix(".schema.json")
        save(schema_path, schema)
        options += ["--output-schema", str(schema_path)]
    return ["codex", "-a", "never", "exec", *options,
            "--sandbox", "read-only" if role == "verifier" else "workspace-write",
            "--output-last-message", str(report), prompt]


def accepted_review(report, state):
    data = json.loads(report.read_text())
    criteria = data["criteria"]
    expected = state["contract"]["acceptance"]
    checked(data["candidate"] == state["candidate"] and data["verdict"] == "accepted",
            "Verifier rejected the candidate or reviewed a different revision.")
    checked(isinstance(criteria, list) and len(criteria) == len(expected) and
            {item["criterion"] for item in criteria} == set(expected) and
            all(item["status"] == "passed" and isinstance(item["evidence"], str) and
                item["evidence"].strip() for item in criteria), "Incomplete acceptance evidence.")
    return hashlib.sha256(report.read_bytes()).hexdigest()


def successful_ci(candidate):
    api = "repos/mortenbroesby/astrograph/actions/workflows/engineering.yml/runs"
    result = json.loads(subprocess.check_output(["gh", "api", f"{api}?event=pull_request&head_sha={candidate}"]))
    runs = [run for run in result["workflow_runs"] if run["head_sha"] == candidate and
            run["path"] == ".github/workflows/engineering.yml" and run["event"] == "pull_request"]
    checked(runs, "Engineering CI unavailable for exact candidate.")
    latest = max(runs, key=lambda run: (run["run_number"], run["run_attempt"]))
    checked(latest["status"] == "completed" and latest["conclusion"] == "success",
            "Engineering CI did not pass on the exact candidate.")
    jobs = json.loads(subprocess.check_output(["gh", "api", f"repos/mortenbroesby/astrograph/actions/runs/{latest['id']}/attempts/{latest['run_attempt']}/jobs"]))
    checked(any(j["name"] == "verify" and j["head_sha"] == candidate and j["conclusion"] == "success"
                for j in jobs["jobs"]), "Exact candidate verification job missing.")
    return latest["html_url"]


def execute_attempt(folder, path, state, role):
    contract = state["contract"]
    phase = "awaiting-review" if role == "verifier" else "implementing"
    checked(state["phase"] == phase, "Task phase does not permit this role.")
    if role == "verifier":
        checked(clean() and git("rev-parse", "HEAD") == state["candidate"], "Candidate changed.")
    attempts = [row for row in state["attempts"] if row["role"] == role]
    checked(len(attempts) < contract["max_attempts"], "Attempt budget exhausted.")
    number = len(state["attempts"]) + 1
    report = folder / (state["id"] + "-" + state["base"][:12] + "-" + str(number) + ".txt")
    command = codex_command(state, role, report)
    row = dict(role=role, started=int(time.time()), revision=git("rev-parse", "HEAD"),
               outcome="interrupted-or-running", report=str(report))
    state["attempts"].append(row)
    save(path, state)
    started = time.monotonic()
    try:
        # Native progress streams can include private source and environment details.
        # Keep the final report locally; persist status and timing in the ledger.
        with subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
            try:
                code = child.wait(timeout=contract["attempt_seconds"])
                row.update(outcome="exited", exit_code=code)
                if role == "verifier" and code == 0:
                    try:
                        row["review_sha256"] = accepted_review(report, state)
                    except (ValueError, KeyError, TypeError, OSError) as exc:
                        row.update(outcome="review-rejected", reason=str(exc))
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                row["outcome"] = "interrupted" if time.monotonic() - started < contract["attempt_seconds"] else "timeout"
    except OSError as exc:
        row.update(outcome="unavailable", error=exc.strerror)
    finally:
        row["elapsed_seconds"] = round(time.monotonic() - started, 3)
        save(path, state)
    checked(row["outcome"] == "exited" and row.get("exit_code") == 0, "Native attempt did not succeed. Inspect status.")
    print(json.dumps(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for op in ("next", "start"):
        sub.add_parser(op).add_argument("--base", required=True)
    sub.add_parser("status")
    sub.add_parser("submit")
    sub.add_parser("revise")
    sub.add_parser("integrate").add_argument("pr", type=int)
    for op in ("attempt", "_supervise"):
        sub.add_parser(op).add_argument("--role", choices=("implementer", "verifier"), default="implementer")
    args = parser.parse_args()
    if args.action == "attempt":
        # The watchdog survives an abandoned terminal or killed front-end process.
        process = subprocess.Popen([sys.executable, __file__, "_supervise", "--role", args.role],
                                   start_new_session=True)
        return process.wait()
    root = Path(git("rev-parse", "--show-toplevel")).resolve()
    common = Path(git("rev-parse", "--git-common-dir")).resolve()
    folder = common / "astrograph-engineering"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / "state.json"
    with (folder / "lock").open("a") as lock:
        if args.action != "status":
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("Another task operation is running.") from None
        state = json.loads(path.read_text()) if path.exists() else {"phase": "idle", "integrated": {}}
        if args.action == "status":
            print(json.dumps(state, indent=2))
            return 0
        if args.action in ("next", "start"):
            checked(state["phase"] == "idle", "Resume the claimed task with status.")
            contract = select(args.base, state["integrated"])
            if args.action == "next":
                print(json.dumps(contract, indent=2))
                return 0
            checked(Path(git("rev-parse", "--absolute-git-dir")).resolve() != common,
                    "Start in a linked worktree.")
            checked(clean() and git("rev-parse", "HEAD") == args.base, "Start at the clean contract revision.")
            branch = git("symbolic-ref", "--short", "HEAD")
            checked(branch not in {"main", "master", "reimplementation"}, "Use an isolated task branch.")
            state.update(id=contract["id"], contract=contract, base=args.base, worktree=str(root),
                         branch=branch, phase="implementing", attempts=[])
        else:
            checked(state["phase"] != "idle" and state["worktree"] == str(root),
                    "Run from the claimed task worktree.")
            checked(git("symbolic-ref", "--short", "HEAD") == state["branch"], "Task branch changed.")
            if args.action == "_supervise":
                execute_attempt(folder, path, state, args.role)
                return 0
            if args.action == "revise":
                checked(state["phase"] == "awaiting-review" and clean()
                        and git("rev-parse", "HEAD") == state["candidate"], "Resume at submitted candidate.")
                checked(sum(r["role"] == "implementer" for r in state["attempts"])
                        < state["contract"]["max_attempts"], "Implementation budget exhausted.")
                state.update(phase="implementing", previous_candidate=state.pop("candidate"))
            if args.action == "submit":
                checked(state["phase"] == "implementing" and clean(), "Commit the clean candidate first.")
                checked(state["attempts"] and state["attempts"][-1]["role"] == "implementer" and
                        state["attempts"][-1].get("exit_code") == 0,
                        "A successful implementation session is required.")
                head = git("rev-parse", "HEAD")
                checked(git("merge-base", state["base"], head) == state["base"], "Candidate misses base.")
                changed = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z",
                                                   state["base"], head]).split(b"\0")[:-1]
                scopes = tuple(state["contract"]["write_roots"])
                checked(changed and all(os.fsdecode(p).startswith(scopes) for p in changed),
                        "Candidate is empty or exceeds the pinned write scope.")
                checked(head != state.get("previous_candidate"), "Revision must change after correction.")
                state.update(phase="awaiting-review", candidate=head)
            if args.action == "integrate":
                checked(state["phase"] == "awaiting-review", "Submit a candidate first.")
                latest = state["attempts"][-1]
                checked(latest["role"] == "verifier" and latest["revision"] == state["candidate"]
                        and latest.get("review_sha256") == accepted_review(Path(latest["report"]), state),
                        "Fresh independent verifier session required.")
                pr = json.loads(subprocess.check_output(["gh", "pr", "view", str(args.pr),
                                "--repo", "mortenbroesby/astrograph", "--json",
                                "state,headRefOid,baseRefName,url"], text=True))
                checked(pr["state"] == "MERGED" and pr["baseRefName"] == subprocess.check_output(
                        ["gh", "repo", "view", "mortenbroesby/astrograph", "--json", "defaultBranchRef",
                         "--jq", ".defaultBranchRef.name"], text=True).strip()
                        and pr["headRefOid"] == state["candidate"], "Exact candidate merge is unverified.")
                state["integrated"][state["id"]] = {"candidate": state["candidate"], "pr": pr["url"],
                                                   "ci": successful_ci(state["candidate"])}
                archive = folder / (state["id"] + "-" + state["candidate"] + ".json")
                save(archive, state)
                state = {"phase": "idle", "integrated": state["integrated"]}
        save(path, state)
        print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
