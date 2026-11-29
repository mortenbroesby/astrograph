"""Cross-check retained raw receipts on the operator host. Emits counts and fixed labels only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REV = "0ea8be27db13019819fc1c0492e5b672dd7b6f4b"
FREEZE = "e284ef28b1be35c04ce1c04ab44fcc1726e9c497"


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(inputs, public):
    repo = inputs / "zustand.git"
    git = lambda *args: subprocess.check_output(["git", "--git-dir", str(repo), *args])
    assert git("rev-parse", REV + "^{tree}").decode().strip() == "675dfd895848533c6a984399f45fb8a43067e204"
    for source in ("react", "vanilla"):
        assert git("show", f"{REV}:src/{source}/shallow.ts") == (public/"source"/f"{source}.ts").read_bytes()
    frozen = load(public/"manifest.json")
    assert digest((inputs/"astrograph").read_bytes()) == frozen["release_sha256"]
    archive = digest(git("archive", "--format=tar", REV))
    freeze_epoch = int(subprocess.check_output(["git", "show", "-s", "--format=%ct", FREEZE]))
    rows = load(public/"observations.json")
    checked = []
    for scheduled, row in zip(frozen["roster"], rows, strict=True):
        slot = inputs/"roster"/f"slot-{scheduled['slot']}"
        launch = load(slot/"launch.json")
        assert launch["slot"] == row["slot"] == scheduled["slot"]
        assert launch["corpus_archive_sha256"] == row["corpus_archive_sha256"] == archive
        assert launch["manifest_sha256"] == digest((public/"manifest.json").read_bytes())
        assert launch["argv"][-1] == frozen["prompts"][scheduled["arm"]]
        assert (slot/"answer").read_text() == row["answer"]
        receipt = load(slot/"exit.json")
        assert all(receipt[k] == row[k] for k in ("seconds","timeout","process_status"))
        observed_usage = [e["usage"] for line in (slot/"events").read_bytes().splitlines()
                          if (e := json.loads(line)).get("type") == "turn.completed"]
        assert observed_usage == row["usage_observations"]
        bundle, = (slot/"traces").glob("trace-*")
        assert load(bundle/"manifest.json")["started_at_unix_ms"] >= freeze_epoch*1000
        observed_models, tools = [], []
        for line in (bundle/"trace.jsonl").read_bytes().splitlines():
            event = json.loads(line)["payload"]
            if event["type"] == "inference_started":
                obj = load(bundle/event["request_payload"]["path"])
                observed_models.append(dict(model=obj["model"], effort=obj["reasoning"]["effort"]))
            elif event["type"] == "tool_call_started":
                obj = load(bundle/event["invocation_payload"]["path"])
                tool = obj["tool_name"]
                tools.append("astrograph."+tool if obj.get("tool_namespace")=="mcp__astrograph" else tool)
        assert observed_models == row["requests"]
        assert tools == [c["tool"] for c in row["calls"]]
        checked.append(dict(slot=row["slot"], process_status=receipt["process_status"],
                            verified_requests=len(observed_models), verified_tools=len(tools)))
    issue = load(inputs/"issue-225.json")
    assert issue["id"] == 7256111359 and issue["issue_url"].endswith("/issues/225")
    assert "next controlled experiment" in issue["body"]
    return dict(source_revision=REV, freeze_precedes_all_retained_starts=True, attempts=checked, issue=issue["html_url"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("--public", type=Path, default=HERE)
    a = p.parse_args()
    print(json.dumps(check(a.inputs, a.public), indent=2))
