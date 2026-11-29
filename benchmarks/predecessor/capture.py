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
FAILED = object()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dependency_identity(modules):
    """Hash installed module bytes and relative symlink targets, excluding test caches and host metadata."""
    if not modules.is_dir():
        raise FileNotFoundError("installed module directory is unavailable")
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


def empty_attempt(slot):
    return dict(task=slot["task"], events=[], error=None, os_cache=None,
                provider_tokens=None, grounded_success=None, agent_seconds=None)


def ensure_isolated_export(corpus):
    probe = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=corpus,
                           capture_output=True, text=True, check=False)
    if probe.returncode == 0:
        raise ValueError('export is inside a surrounding Git worktree')


def valid_index(value):
    fields = ("indexedFiles", "indexedSymbols", "reusedFiles", "parsedFiles", "removedFiles")
    return (isinstance(value, dict)
            and all(type(value.get(k)) is int and value[k] >= 0 for k in fields)
            and value.get("staleStatus") in ("stale", "fresh", "unknown"))


def valid_discovery(value):
    hits = value.get("items") if isinstance(value, dict) else None
    return (isinstance(hits, list) and len(hits) <= 5 and all(
            isinstance(hit, dict) and isinstance(hit.get("id"), str)
            and isinstance(hit.get("filePath"), str)
            and all(type(hit.get(k)) is int for k in ("startLine", "endLine", "startByte", "endByte"))
            for hit in hits))


def valid_expansion(value):
    keys = ("symbol", "source", "verified", "startLine", "endLine")
    if not isinstance(value, dict) or not all(k in value for k in keys):
        return False
    items = value.get("items")
    if type(value.get("requestedContextLines")) is not int or not isinstance(items, list) or len(items) != 1:
        return False
    item = items[0]
    if not isinstance(item, dict) or not all(k in item for k in keys):
        return False
    symbol = item["symbol"]
    if not isinstance(symbol, dict) or not all(k in symbol for k in ("id", "filePath", "startLine", "endLine", "startByte", "endByte")):
        return False
    if not isinstance(item["source"], str) or type(item["verified"]) is not bool:
        return False
    if any(type(item[k]) is not int for k in ("startLine", "endLine")):
        return False
    if item["verified"]:
        provenance = item.get("provenance")
        if not isinstance(provenance, dict) or not isinstance(provenance.get("range"), dict):
            return False
        if not all(k in provenance for k in ("filePath", "sourceHash")) or not all(
                k in provenance["range"] for k in ("encoding", "startByte", "endByte", "startLine", "endLine")):
            return False
    return True


def collect(args, record, save):
    node, modules = args.node.resolve(), args.modules.resolve()
    installed = dependency_identity(modules)
    record["installed"] = installed
    lock_hash = sha((modules / ".pnpm/lock.yaml").read_bytes())
    if lock_hash != PROTOCOL["dependency_lock_sha256"]:
        raise ValueError("installed lock differs")
    if installed != json.loads((HERE / "installed.json").read_bytes()):
        raise ValueError("installed module bytes differ")
    if subprocess.check_output([node, "--version"], text=True).strip() != PROTOCOL["node"]:
        raise ValueError("Node version differs")
    record["node_sha256"] = sha(node.read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp).resolve()
        tool = full_corpus.extract_corpus(dict(revision=PROTOCOL["predecessor"], tree=TOOL_TREE),
                                          scratch, args.tool_repo)
        if sha((tool / "pnpm-lock.yaml").read_bytes()) != lock_hash:
            raise ValueError("source dependency lock differs")
        (tool / "node_modules").symlink_to(modules, target_is_directory=True)
        for slot in PROTOCOL["roster"]:
            row = empty_attempt(slot)
            record["attempts"].append(row)
            save()
            try:
                directory = scratch / slot["task"]
                directory.mkdir()
                label = dict(revision=PROTOCOL["corpus_revision"], tree=PROTOCOL["corpus_tree"])
                corpus = full_corpus.extract_corpus(label, directory, args.corpus_repo)
                ensure_isolated_export(corpus)
                paths = {"{node}": str(node), "CORPUS": str(corpus)}

                def run(stage, value=None):
                    suffix = [value if x in ("QUERY", "RETURNED_ID") else x
                              for x in PROTOCOL["commands"][stage]]
                    argv = ["{node}", "--import=tsx", "src/cli.ts", *suffix]
                    event, out = step(row["events"], stage, argv, paths, tool)
                    save()
                    if event["error"] or event["returncode"] != 0:
                        return FAILED
                    result = json.loads(out)
                    if stage == "index" and not valid_index(result):
                        raise ValueError("invalid index output")
                    if stage == "discovery" and not valid_discovery(result):
                        raise ValueError("invalid discovery output")
                    if stage == "expansion" and not valid_expansion(result):
                        raise ValueError("invalid expansion output")
                    return result

                if run("index") is FAILED:
                    continue
                found = run("discovery", slot["query"])
                if found is not FAILED:
                    ids = dict.fromkeys(item["id"] for item in found["items"])
                    for symbol in list(ids)[:5]:
                        run("expansion", symbol)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                row["error"] = str(exc) if type(exc) is ValueError else type(exc).__name__
            save()


def capture(args):
    record = dict(version=1, protocol_sha256=sha((HERE / "protocol.json").read_bytes()),
                  installed=None, predecessor_tree=TOOL_TREE, node_sha256=None,
                  host=dict(system=platform.system(), machine=platform.machine()), attempts=[])
    # Reserve this destination once. Later snapshots replace only our own reservation.
    args.output.touch(exist_ok=False)

    def save():
        with tempfile.NamedTemporaryFile(mode="w", dir=args.output.parent, delete=False) as tmp:
            staged = Path(tmp.name)
            try:
                json.dump(record, tmp, indent=2)
                tmp.write("\n")
                tmp.flush()
                os.fsync(tmp.fileno())
            except BaseException:
                staged.unlink(missing_ok=True)
                raise
        try:
            staged.replace(args.output)
        finally:
            staged.unlink(missing_ok=True)

    save()
    try:
        collect(args, record, save)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        if record["attempts"]:
            raise
        record["setup_error"] = str(exc) if type(exc) is ValueError else type(exc).__name__
        record["attempts"] = [empty_attempt(slot) for slot in PROTOCOL["roster"]]
        save()
        return 1
    return 0


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("node","modules","tool-repo","corpus-repo","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    raise SystemExit(capture(parser.parse_args()))
