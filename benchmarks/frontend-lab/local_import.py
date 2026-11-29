#!/usr/bin/env python3
"""Replay the Birthday House import against pinned source and linked worktrees."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from full_corpus import extract_corpus, git, verify_export
from selected_stdio import Stdio


ORACLE = json.loads((HERE / "birthday-house-oracle.json").read_text())
CORPUS = next(label for label in json.loads((HERE / "questions.json").read_text())
              if label["revision"] == ORACLE["revision"])
HEADER = "// café\r\nconst distractor = './a';\r\n".encode()
NEGATIVES = {
    "barrel": b"export { target } from './a';\r\n",
    "onlyDefault": b"export default function target() { return 1; }\r\n",
    "missing": None,
}


def import_site(module):
    return f"import {{ target as local }} from './{module}';".encode()


def prepare(directory, repository, binary):
    directory.mkdir(parents=True, exist_ok=False)
    extract_corpus(CORPUS, directory, repository)
    left, right = directory / "left", directory / "right"
    git("init", "-q", str(left), repo=directory)
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "--allow-empty", "-qm", "fixture", repo=left)
    git("worktree", "add", "--detach", str(right), "HEAD", repo=left)
    for tree in (left, right):
        (tree / "view.tsx").write_bytes(HEADER + import_site("a") + b"\r\n")
        for module, value in (("a", 1), ("b", 2)):
            (tree / f"{module}.ts").write_bytes(
                f"// 梨\r\nexport function target() {{ return {value}; }}\r\n".encode())
        for module, source in NEGATIVES.items():
            (tree / f"{module}.tsx").write_bytes(HEADER + import_site(module) + b"\r\n")
            if source is not None:
                (tree / f"{module}.ts").write_bytes(source)
    with session(binary, left) as server:
        check_alias(server, left, "a", 1)
    with session(binary, right) as server:
        check_alias(server, right, "a", 1)
        (right / "view.tsx").write_bytes(HEADER + import_site("b") + b"\r\n")
        check_alias(server, right, "b", 2)
    print("PASS live edit: right import retargeted from a to b and current destination verified")


def session(binary, tree):
    return Stdio(binary, tree, dict(os.environ, ASTROGRAPH_NO_CACHE="1"))


def request(server, path, name, budget=8192):
    result = server.result("follow_import", dict(path=path, name=name, max_result_bytes=budget))
    assert len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode()) <= budget
    return json.loads(result["content"][0]["text"])


def check_endpoint(row, tree, path, lines, excerpt):
    data = (tree / path).read_bytes()
    start = data.index(excerpt)
    end = start + len(excerpt)
    assert (row["path"], row["start_line"], row["end_line"]) == (path, *lines), row
    assert (row["start_byte"], row["end_byte"], row["excerpt"].encode()) == (start, end, excerpt), row
    assert (1 + data[:start].count(b"\n"), 1 + data[:end - 1].count(b"\n")) == tuple(lines)


def check_alias(server, tree, module, value):
    result = request(server, "view.tsx", "local")
    assert (result["status"], result["kind"]) == ("resolved", "import"), result
    check_endpoint(result["import"], tree, "view.tsx", (3, 3), import_site(module))
    declaration = f"function target() {{ return {value}; }}".encode()
    check_endpoint(result["destination"], tree, f"{module}.ts", (2, 2), declaration)


def replay(directory, repository, binary):
    corpus = directory / "source"
    verify_export(CORPUS, corpus, repository)
    with session(binary, corpus) as server:
        result = request(server, ORACLE["required"][0]["path"], "beamDistance")
    assert (result["status"], result["kind"]) == ("resolved", "import"), result
    for key, label in (("import", ORACLE["required"][0]), ("destination", ORACLE["required"][3])):
        path = label["path"]
        blob = git("rev-parse", f"{ORACLE['revision']}:{path}", repo=repository).decode().strip()
        assert blob == label["blob"]
        lines = label["lines"]
        source = (corpus / path).read_bytes().splitlines(keepends=True)
        excerpt = b"".join(source[lines[0] - 1:lines[1]]).rstrip(b"\r\n")
        if key == "destination":
            assert excerpt.startswith(b"export function ")
            excerpt = excerpt.removeprefix(b"export ")
        check_endpoint(result[key], corpus, path, lines, excerpt)
    print("PASS oracle and budget: pinned Birthday House import and export ranges verified through stdio")
    left, right = directory / "left", directory / "right"
    common = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    assert left.resolve() != right.resolve() and git(*common, repo=left) == git(*common, repo=right)
    for tree, module, value in ((left, "a", 1), (right, "b", 2)):
        with session(binary, tree) as server:
            check_alias(server, tree, module, value)
            for unsupported, source in NEGATIVES.items():
                target = tree / f"{unsupported}.ts"
                if source is None:
                    assert not target.exists(), target
                else:
                    assert target.read_bytes() == source, target
                path = f"{unsupported}.tsx"
                result = request(server, path, "local")
                assert result["status"] == "unresolved" and result["kind"] == "import", result
                assert result["reason"] and result.get("destination") is None, result
                check_endpoint(result["import"], tree, path, (3, 3), import_site(unsupported))
            assert request(server, "view.tsx", "local", 320)["budget_truncated"]
    print("PASS prepared snapshots: aliased imports, distractors, unresolved targets and budget verified in both worktrees")
    print("PASS pinned Birthday House ranges, divergent aliases, re-export, default-only, missing and budget")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("repository", type=Path, help="Frontend Lab clone containing the oracle revision")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prepare", type=Path, help="Create and replay a new directory for read-only review")
    modes.add_argument("--prepared", type=Path, help="Replay existing linked worktrees and corpus read-only")
    args = parser.parse_args()
    binary = args.binary.resolve()
    repository = args.repository.resolve()
    if args.prepared:
        replay(args.prepared.resolve(), repository, binary)
    elif args.prepare:
        prepare(args.prepare.resolve(), repository, binary)
        replay(args.prepare.resolve(), repository, binary)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve() / "fixture"
            prepare(directory, repository, binary)
            replay(directory, repository, binary)
