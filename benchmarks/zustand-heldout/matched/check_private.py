"""Cross-check retained raw receipts on the operator host. Emits counts and fixed labels only."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REV = "0ea8be27db13019819fc1c0492e5b672dd7b6f4b"
FREEZE = "e284ef28b1be35c04ce1c04ab44fcc1726e9c497"


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition):
    if not condition:
        raise ValueError("private evidence mismatch")


def checked_payload(bundle, ref, expected_kind):
    match = re.fullmatch(r"payloads/([0-9]+)\.json", ref["path"])
    require(match is not None and ref.get("raw_payload_id") == "raw_payload:" + match[1]
            and ref.get("kind") == {"type": expected_kind})
    path = bundle / ref["path"]
    require(not bundle.is_symlink() and not (bundle / "payloads").is_symlink()
            and not path.is_symlink() and path.is_file())
    return load(path)


def check(inputs, public):
    repo = inputs / "zustand.git"
    git = lambda *args: subprocess.check_output(["git", "--git-dir", str(repo), *args])
    require(git("rev-parse", REV + "^{tree}").decode().strip() == "675dfd895848533c6a984399f45fb8a43067e204")
    for source in ("react", "vanilla"):
        require(git("show", f"{REV}:src/{source}/shallow.ts") == (public/"source"/f"{source}.ts").read_bytes())
    frozen = load(public/"manifest.json")
    require(digest((inputs/"astrograph").read_bytes()) == frozen["release_sha256"])
    archive = digest(git("archive", "--format=tar", REV))
    freeze_epoch = int(subprocess.check_output(["git", "show", "-s", "--format=%ct", FREEZE]))
    rows = load(public/"observations.json")
    checked = []
    for scheduled, row in zip(frozen["roster"], rows, strict=True):
        slot = inputs/"roster"/f"slot-{scheduled['slot']}"
        launch = load(slot/"launch.json")
        require(launch["slot"] == row["slot"] == scheduled["slot"])
        require(launch["corpus_archive_sha256"] == row["corpus_archive_sha256"] == archive)
        require(launch["manifest_sha256"] == digest((public/"manifest.json").read_bytes()))
        require(launch["argv"][-1] == frozen["prompts"][scheduled["arm"]])
        require((slot/"answer").read_text() == row["answer"])
        receipt = load(slot/"exit.json")
        require(all(receipt[k] == row[k] for k in ("seconds","timeout","process_status")))
        observed_usage = [e["usage"] for line in (slot/"events").read_bytes().splitlines()
                          if (e := json.loads(line)).get("type") == "turn.completed"]
        require(observed_usage == row["usage_observations"])
        bundle, = (slot/"traces").glob("trace-*")
        require(load(bundle/"manifest.json")["started_at_unix_ms"] >= freeze_epoch*1000)
        observed_models, tools = [], []
        for line in (bundle/"trace.jsonl").read_bytes().splitlines():
            event = json.loads(line)["payload"]
            if event["type"] == "inference_started":
                obj = checked_payload(bundle, event["request_payload"], "inference_request")
                observed_models.append(dict(model=obj["model"], effort=obj["reasoning"]["effort"]))
            elif event["type"] == "tool_call_started":
                obj = checked_payload(bundle, event["invocation_payload"], "tool_invocation")
                tool = obj["tool_name"]
                tools.append("astrograph."+tool if obj.get("tool_namespace")=="mcp__astrograph" else tool)
        require(observed_models == row["requests"])
        require(tools == [c["tool"] for c in row["calls"]])
        checked.append(dict(slot=row["slot"], process_status=receipt["process_status"],
                            verified_requests=len(observed_models), verified_tools=len(tools)))
    issue = load(inputs/"issue-225.json")
    require(issue["id"] == 7256111359 and issue["issue_url"].endswith("/issues/225"))
    require("next controlled experiment" in issue["body"])
    return dict(source_revision=REV, freeze_precedes_all_retained_starts=True, attempts=checked, issue=issue["html_url"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("--public", type=Path, default=HERE)
    a = p.parse_args()
    print(json.dumps(check(a.inputs, a.public), indent=2))
