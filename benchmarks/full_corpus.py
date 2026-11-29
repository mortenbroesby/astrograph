"""Run a fresh native citation trial against a complete pinned Git tree."""
import argparse
import hashlib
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


DEFAULT_REPO = replay.ROOT.parent


def git(*args, repo=DEFAULT_REPO):
    return subprocess.check_output(["git", *args], cwd=repo)


def verify_tree(label, repo):
    if git("rev-parse", label["revision"] + "^{tree}", repo=repo).decode().strip() != label["tree"]:
        raise ValueError("wrong corpus tree")


def score(label, payload, repo=DEFAULT_REPO):
    verify_tree(label, repo)
    citations = payload.get("citations")
    if not isinstance(citations, list) or len(citations) != len(label["evidence"]):
        raise ValueError("expected one citation per required hop")
    for evidence in label["evidence"]:
        matches = [c for c in citations if isinstance(c, dict) and c.get("path") == evidence["path"]]
        if len(matches) != 1:
            raise ValueError("missing or duplicate citation")
        citation = {k: matches[0].get(k) for k in ("path", "start", "end", "excerpt")}
        obj = label["revision"] + ":" + evidence["path"]
        if git("rev-parse", obj, repo=repo).decode().strip() != evidence["blob"]:
            raise ValueError("source blob differs from label")
        row = dict(citation, revision=label["revision"], answer=payload.get("answer"), status="answered")
        replay.check_question(dict(label, **evidence), row, None, git("cat-file", "blob", obj, repo=repo))


def expected_blobs(label, repo):
    verify_tree(label, repo)
    entries = git("ls-tree", "-rz", label["revision"], repo=repo).decode().split("\0")
    expected = {}
    for entry in filter(None, entries):
        metadata, name = entry.split("\t", 1)
        expected[name] = metadata.split()[2]
    return expected


def verify_export(label, workspace, repo):
    expected = expected_blobs(label, repo)
    paths = {p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()}
    if paths != expected.keys():
        raise ValueError("exported corpus paths differ from pinned tree")
    for name, blob in expected.items():
        path = workspace / name
        data = path.read_bytes()
        if path.resolve() != path or hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != blob:
            raise ValueError("exported bytes differ from pinned blob")


def extract_corpus(label, run, repo=DEFAULT_REPO):
    expected = expected_blobs(label, repo)
    archive = run / "source.zip"
    git("archive", "--format=zip", "-o", str(archive), label["revision"], repo=repo)
    workspace = run / "source"
    with zipfile.ZipFile(archive) as source:
        files = [entry for entry in source.infolist() if not entry.is_dir()]
        if {entry.filename for entry in files} != expected.keys():
            raise ValueError("exported corpus paths differ from pinned tree")
        for entry in files:
            data = source.read(entry)
            header = f"blob {len(data)}\0".encode()
            if hashlib.sha1(header + data).hexdigest() != expected[entry.filename]:
                raise ValueError("exported bytes differ from pinned blob")
        source.extractall(workspace)
    return workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=("codex", "copilot"))
    parser.add_argument("trial", type=int)
    challenges = json.loads((replay.ROOT / "frontend-lab" / "questions.json").read_text())
    labels = {item["id"]: item for item in [LABEL, *challenges]}
    parser.add_argument("--fixture", choices=labels, default=LABEL["id"])
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO,
                        help="Local clone containing the fixture commit")
    args = parser.parse_args()
    label = labels[args.fixture]
    repo = args.repo.resolve()
    with tempfile.TemporaryDirectory(prefix="astrograph-full-") as tmp:
        run = Path(tmp)
        workspace = extract_corpus(label, run, repo)
        result = native_trial.run_client(args.client, label, args.trial, run, workspace,
                                         label["question"], lambda q, answer: score(q, answer, repo))
        result["tree"] = label["tree"]
        print(json.dumps(result, indent=2))
        return int(result["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
