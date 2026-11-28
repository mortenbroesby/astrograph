"""Run a fresh native citation trial against a complete pinned Git tree."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

if __package__:
    from . import native_trial, replay
else:
    import native_trial
    import replay

LABEL = json.loads((replay.ROOT / "full-corpus.json").read_text())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=replay.ROOT)


def verify_tree(label):
    if git("rev-parse", label["revision"] + "^{tree}").decode().strip() != label["tree"]:
        raise ValueError("wrong corpus tree")


def score(label, payload):
    verify_tree(label)
    citations = payload.get("citations")
    if not isinstance(citations, list) or len(citations) != len(label["evidence"]):
        raise ValueError("expected one citation per required hop")
    for evidence in label["evidence"]:
        matches = [c for c in citations if isinstance(c, dict) and c.get("path") == evidence["path"]]
        if len(matches) != 1:
            raise ValueError("missing or duplicate citation")
        citation = {k: matches[0].get(k) for k in ("path", "start", "end", "excerpt")}
        obj = label["revision"] + ":" + evidence["path"]
        if git("rev-parse", obj).decode().strip() != evidence["blob"]:
            raise ValueError("source blob differs from label")
        row = dict(citation, revision=label["revision"], answer=payload.get("answer"), status="answered")
        replay.check_question(dict(label, **evidence), row, None, git("cat-file", "blob", obj))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=("codex", "copilot"))
    parser.add_argument("trial", type=int)
    args = parser.parse_args()
    verify_tree(LABEL)
    with tempfile.TemporaryDirectory(prefix="astrograph-full-") as tmp:
        run = Path(tmp)
        archive = run / "source.zip"
        git("archive", "--format=zip", "-o", str(archive), LABEL["revision"])
        workspace = run / "source"
        with zipfile.ZipFile(archive) as source:
            source.extractall(workspace)
        result = native_trial.run_client(args.client, LABEL, args.trial, run, workspace,
                                         LABEL["question"], score)
        result["tree"] = LABEL["tree"]
        print(json.dumps(result, indent=2))
        return int(result["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
