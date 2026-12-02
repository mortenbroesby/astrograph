"""Report the first three new queue approvals after the cohort opened on main."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
QUEUE = "engineering/tasks.json"
OBSERVATIONS = "engineering/evidence/delivery-observations.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def approved(commit):
    queue = json.loads(git("show", f"{commit}:{QUEUE}"))
    return [task["id"] for task in queue if task["status"] == "approved"]


def report(revision):
    end = git("rev-parse", "--verify", f"{revision}^{{commit}}")
    additions = git("log", "--first-parent", "--diff-filter=A", "--format=%H", end,
                    "--", OBSERVATIONS).splitlines()
    if not additions:
        raise ValueError("The selected revision predates cohort registration.")
    start = additions[-1]
    if len(git("rev-list", "--parents", "-1", start).split()) < 2:
        raise ValueError("Registration history is incomplete. Fetch through its parent.")
    seen = set(approved(start))
    members = {}
    commits = git("log", "--first-parent", "--reverse", "--format=%H",
                  f"{start}..{end}", "--", QUEUE).splitlines()
    for commit in commits:
        for task in approved(commit):
            if task not in seen and len(members) < 3:
                members[task] = commit
            seen.add(task)
    observations = json.loads(git("show", f"{end}:{OBSERVATIONS}"))
    if observations.keys() - members.keys():
        raise ValueError("Observation for a contract outside the cohort")
    rows = []
    for task, approval in members.items():
        row = dict(task=task, approval=approval, status="unobserved",
                   evidence=None, interventions=[], intervention_coverage="unknown")
        if task in observations:
            obs = observations[task]
            if set(obs) != {"status", "evidence", "interventions", "intervention_coverage"}:
                raise ValueError(f"{task}: incomplete or unexpected observation fields")
            if obs["status"] not in {"open", "integrated", "stopped", "abandoned"}:
                raise ValueError(f"{task}: unknown status")
            if obs["intervention_coverage"] not in {"partial", "unknown"}:
                raise ValueError(f"{task}: exhaustive intervention coverage is unverified")
            if not isinstance(obs["evidence"], str) or not obs["evidence"].strip():
                raise ValueError(f"{task}: missing source")
            events = obs["interventions"]
            if not isinstance(events, list) or not all(
                isinstance(e, dict) and set(e) == {"reason", "evidence"}
                and all(isinstance(v, str) and v.strip() for v in e.values()) for e in events
            ):
                raise ValueError(f"{task}: each intervention needs a reason and evidence")
            if events and obs["intervention_coverage"] != "partial":
                raise ValueError(f"{task}: observed interventions require partial coverage")
            row.update(obs)
        rows.append(row)
    return dict(registration=start, as_of=end, capacity=3, contracts=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", nargs="?", default="origin/main")
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.revision), indent=2))
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
