"""Capture the frozen directed roster. Run from the repository root with python -m."""
import argparse
import hashlib
import json
import platform
import subprocess
import tempfile
from pathlib import Path

from benchmarks import full_corpus
from .workflow import run

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def git_tree(directory):
    with tempfile.TemporaryDirectory() as scratch:
        db = Path(scratch) / "git"
        git = ["git", "--git-dir", str(db), "--work-tree", str(directory)]
        subprocess.run(["git", "init", "--bare", "-q", str(db)], check=True)
        subprocess.run([*git, "-c", "core.autocrlf=false", "add", "--force", "--", "."],
                       cwd=directory, check=True)
        return subprocess.check_output([*git, "write-tree"], cwd=directory, text=True).strip()


def identity(tool, binaries):
    if tool == "rg":
        version = subprocess.check_output([binaries["{rg}"], "--version"], text=True).splitlines()[0]
        if version != PROTOCOL["rg"]["version"]:
            raise ValueError("unexpected ripgrep version")
        return {"version": version, "executable_sha256": hashlib.sha256(
            Path(binaries["{rg}"]).read_bytes()).hexdigest(), "revision": PROTOCOL["rg"]["revision"]}
    node = subprocess.check_output([binaries["{node}"], "--version"], text=True).strip()
    directory = Path(binaries["{sigmap}"]).resolve().parent
    version = json.loads((directory / "package.json").read_bytes())["version"]
    tree = git_tree(directory)
    expected = PROTOCOL["sigmap"]
    if (version, node, tree) != (expected["version"], expected["node"], expected["tree"]):
        raise ValueError("unexpected SigMap source or runtime")
    return {**expected, "node_sha256": hashlib.sha256(Path(binaries["{node}"]).read_bytes()).hexdigest()}


def capture(repo, binaries, tools):
    record = {"version": 1, "protocol_sha256": hashlib.sha256((HERE / "protocol.json").read_bytes()).hexdigest(),
              "workflow_sha256": hashlib.sha256((HERE / "workflow.py").read_bytes()).hexdigest(),
              "revision": PROTOCOL["revision"], "tree": PROTOCOL["tree"],
              "host": {"system": platform.system(), "machine": platform.machine()}, "attempts": []}
    for tool in tools:
        for task, prompt in PROTOCOL["prompts"].items():
            attempt = {"tool": tool, "task": task, "identity": None, "setup_error": None, "events": [],
                       "application_state": "fresh-export", "os_cache": None,
                       "provider_tokens": None, "agent_seconds": None, "grounded_success": None}
            record["attempts"].append(attempt)
            try:
                attempt["identity"] = identity(tool, binaries)
                with tempfile.TemporaryDirectory() as scratch:
                    root = full_corpus.extract_corpus(PROTOCOL, Path(scratch), repo)
                    run(tool, prompt, root, binaries, events=attempt["events"])
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                if attempt["events"]:
                    attempt["workflow_error"] = type(exc).__name__
                else:
                    attempt["setup_error"] = type(exc).__name__
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--rg", required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--sigmap", required=True)
    parser.add_argument("--tool", choices=PROTOCOL["tools"], help="capture one adapter for an independent rerun")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = capture(args.repo.resolve(), {"{rg}": args.rg, "{node}": args.node, "{sigmap}": args.sigmap},
                     [args.tool] if args.tool else PROTOCOL["tools"])
    args.out.write_text(json.dumps(result, indent=2) + "\n")
