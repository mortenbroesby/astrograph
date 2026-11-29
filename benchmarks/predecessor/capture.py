"""Capture the frozen TypeScript predecessor workflow. No source labels are used here."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from benchmarks import full_corpus
from benchmarks.comparators.workflow import step

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())
TOOL_TREE = "bfce4130afd528b3fbca3f6548f75867f60f48d5"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dependency_identity(modules):
    """Hash installed module bytes and relative symlink targets, excluding test caches and host metadata."""
    digest = hashlib.sha256()
    counts = {"files": 0, "links": 0}
    for directory, dirs, files in os.walk(modules):
        root = Path(directory)
        if root == modules:
            dirs[:] = [d for d in dirs if d != ".vite"]
            files = [f for f in files if f != ".modules.yaml"]
        dirs.sort()
        for name in sorted(files + [d for d in dirs if (root / d).is_symlink()]):
            path = root / name
            if path.is_symlink():
                value = os.readlink(path)
                if os.path.isabs(value) or not path.resolve().is_relative_to(modules):
                    raise ValueError("external module symlink")
                kind = "links"
            else:
                with path.open("rb") as source:
                    value = hashlib.file_digest(source, "sha256").hexdigest()
                kind = "files"
            counts[kind] += 1
            digest.update(json.dumps([kind, path.relative_to(modules).as_posix(), value]).encode() + b"\n")
    return {**counts, "sha256": digest.hexdigest()}


def capture(args):
    node, modules = args.node.resolve(), args.modules.resolve()
    pin = json.loads((HERE / "installed.json").read_bytes())
    if dependency_identity(modules) != pin or sha((modules / ".pnpm/lock.yaml").read_bytes()) != PROTOCOL["dependency_lock_sha256"]:
        raise ValueError("installed dependency identity differs")
    if subprocess.check_output([node, "--version"], text=True).strip() != PROTOCOL["node"]:
        raise ValueError("Node version differs")
    record = dict(version=1, protocol_sha256=sha((HERE/"protocol.json").read_bytes()),
                  installed=pin, predecessor_tree=TOOL_TREE, node_sha256=sha(node.read_bytes()),
                  host=dict(system=platform.system(), machine=platform.machine()), attempts=[])
    # Exclusive creation prevents accidentally replacing a completed or partial capture.
    with args.output.open("x") as output:
        def save():
            output.seek(0)
            output.write(json.dumps(record, indent=2)+"\n")
            output.truncate()
            output.flush()

        save()
        with tempfile.TemporaryDirectory() as tmp:
            scratch=Path(tmp).resolve()
            tool=full_corpus.extract_corpus(dict(revision=PROTOCOL["predecessor"], tree=TOOL_TREE),scratch,args.tool_repo)
            if sha((tool/"pnpm-lock.yaml").read_bytes()) != PROTOCOL["dependency_lock_sha256"]:
                raise ValueError("source dependency lock differs")
            (tool/"node_modules").symlink_to(modules, target_is_directory=True)
            for slot in PROTOCOL["roster"]:
                row=dict(task=slot["task"], events=[], error=None, os_cache=None, provider_tokens=None, grounded_success=None, agent_seconds=None)
                record["attempts"].append(row)
                save()
                try:
                    directory=scratch/slot["task"]
                    directory.mkdir()
                    label=dict(revision=PROTOCOL["corpus_revision"],tree=PROTOCOL["corpus_tree"])
                    corpus=full_corpus.extract_corpus(label,directory,args.corpus_repo)
                    paths={"{node}":str(node), "CORPUS":str(corpus)}
                    def run(stage, value=None):
                        suffix=[value if x in ("QUERY","RETURNED_ID") else x for x in PROTOCOL["commands"][stage]]
                        argv=["{node}","--import=tsx","src/cli.ts",*suffix]
                        event, out=step(row["events"],stage,argv,paths,tool)
                        save()
                        if event["error"] or event["returncode"] != 0:
                            return None
                        return json.loads(out)
                    if run("index") is None:
                        continue
                    found=run("discovery",slot["query"])
                    if found is not None:
                        ids=dict.fromkeys(item["id"] for item in found["items"])
                        for symbol in list(ids)[:5]:
                            run("expansion",symbol)
                except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                    row["error"]=type(exc).__name__
                save()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("node","modules","tool-repo","corpus-repo","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    capture(parser.parse_args())
