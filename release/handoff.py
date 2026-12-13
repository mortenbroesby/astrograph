"""Coordinate one explicitly authorized main release using the existing workflows."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from release.npm_publish import VERSION, check_release_ref, read_bundle, require


def api(path, body=None):
    command = ["gh", "api", "-H", "X-GitHub-Api-Version: 2026-03-10", "repos/{owner}/{repo}/" + path]
    if body is not None:
        command.extend(["--input", "-"])
    return json.loads(subprocess.check_output(
        command, input=json.dumps(body) if body is not None else None, text=True))


def dispatch(workflow, ref, inputs):
    result = api(f"actions/workflows/{workflow}/dispatches", {"ref": ref, "inputs": inputs})
    run = result["workflow_run_id"]
    require(type(run) is int and run > 0, "Missing dispatched workflow run ID")
    print(f"{workflow} run {run}", flush=True)
    return run


def stage(version):
    check_release_ref(f"refs/tags/v{version}")
    return dispatch("release-staging.yml", "main", {})


def finish(sha, run, root):
    receipt = api(f"actions/runs/{run}")
    expected = dict(head_sha=sha, head_branch="main", event="workflow_dispatch",
                    path=".github/workflows/release-staging.yml", conclusion="success",
                    status="completed", run_attempt=1)
    for key, value in expected.items():
        require(receipt[key] == value, f"Unexpected staging {key}")
    subprocess.run(["gh", "run", "download", str(run), "--pattern", "native-npm-*",
                    "--dir", str(root)], check=True)
    digest = hashlib.sha256(read_bundle(root).read_bytes()).hexdigest()
    tag = f"v{VERSION}"
    print(f"{tag} sha={sha} staging_run={run} fingerprint={digest}", flush=True)
    # Create only. An existing tag requires manual reconciliation, even on retry.
    api("git/refs", {"ref": f"refs/tags/{tag}", "sha": sha})
    return dispatch("ci.yml", tag, {"operation": "publish", "staging_run": str(run), "fingerprint": digest})


if __name__ == "__main__":
    require(os.environ["GITHUB_REF"] == "refs/heads/main", "Release only from main")
    require(os.environ["GITHUB_RUN_ATTEMPT"] == "1", "Resume using the original run IDs")
    if sys.argv[1] == "stage":
        run = stage(os.environ["VERSION"])
    else:
        require(sys.argv[1] == "finish", "Unknown operation")
        with tempfile.TemporaryDirectory() as tmp:
            run = finish(os.environ["GITHUB_SHA"], int(os.environ["STAGING_RUN"]), Path(tmp))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"run_id={run}", file=output)
