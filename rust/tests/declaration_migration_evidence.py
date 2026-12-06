"""Generate predecessor-cache and shifted-coordinate evidence on a native runner."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

PRODUCER = "d90dedd00b69a232d893202047d596081bf38283"
FROZEN = "openspec/changes/share-symbol-declaration-extraction/cases.json"
METHOD = "test_frozen_shared_declaration_projections"


def output(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True, timeout=30).strip()


@contextmanager
def checkout(repo, path, revision):
    subprocess.run(
        ["git", "worktree", "add", "--quiet", "--detach", path, revision],
        cwd=repo, check=True, timeout=60,
    )
    try:
        assert output("git", "rev-parse", "HEAD", cwd=path) == revision
        yield path
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", path],
                       cwd=repo, check=True, timeout=60)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(checkout_path, target, host, saved_binary, role):
    command = ["cargo", "build", "--locked", "--release", "--target", host]
    print(f"{role}: {' '.join(command)} sha={output('git', 'rev-parse', 'HEAD', cwd=checkout_path)}",
          flush=True)
    env = dict(os.environ, CARGO_TARGET_DIR=str(target))
    subprocess.run(command, cwd=checkout_path, env=env, check=True, timeout=600)
    shutil.copy2(target / host / "release/astrograph", saved_binary)
    print(f"{role}: sha256={digest(saved_binary)} native={output('file', str(saved_binary), cwd=checkout_path)}",
          flush=True)


def search(binary, root, cache, expected_stats, disabled=False):
    env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache), ASTROGRAPH_NO_CACHE="1" if disabled else "0",
               ASTROGRAPH_INDEX_STATS="1")
    command = [binary, "search", "price", "--mode", "declarations",
               "--include", "item.ts", "--root", root]
    result = subprocess.run(command, env=env, capture_output=True, check=True,
                            text=True, timeout=30)
    assert re.search(rf"\b{re.escape(expected_stats)}\b", result.stderr), result.stderr
    value = json.loads(result.stdout)
    assert value["source_coverage"] == "complete", value
    assert value["match_count"] == 1, value
    hit, = value["hits"]
    data = (root / "item.ts").read_bytes()
    start, end = hit["start_byte"], hit["end_byte"]
    assert hit["path"] == "item.ts" and hit["excerpt"].encode() == data[start:end]
    assert data[start:end] == 'function price() { return "pære" }'.encode()
    assert (hit["start_line"], hit["end_line"]) == (2, 2), hit
    print(f"cache: {binary.name} {expected_stats} {hit['path']} {start}..{end}", flush=True)
    return value


def cache_rows(cache):
    database = cache / "declarations-v1.sqlite3"
    assert database.is_file()
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        return set(db.execute("SELECT key, payload, checksum FROM declarations"))


def replay_cache(producer, candidate, scratch, rebuild):
    root, cache = scratch / "source", scratch / "cache"
    root.mkdir()
    source = root / "item.ts"
    source.write_bytes('// café 🎛\r\nexport function price() { return "pære" }\r\n'.encode())
    print(f"fixture: item.ts sha256={digest(source)}", flush=True)
    baseline = search(producer, root, cache, "parsed=1 reused=0")
    assert search(producer, root, cache, "parsed=0 reused=1") == baseline
    old = cache_rows(cache)
    expected = (
        bytes.fromhex("F22884A608E2430392934A76025664FAF09B792B1F651519F6CA3397304DD4BB"),
        b'[{"name":{"start":31,"end":36},"span":{"start":22,"end":57},"first_line":2}]',
        bytes.fromhex("7763BB16DF0A350214F6E059A70AC3F2D815D0C7FEDB871B4449A750BF499AC9"),
    )
    assert old == {expected}, old
    print(f"cache: key={expected[0].hex()} payload={expected[1].decode()} checksum={expected[2].hex()}",
          flush=True)
    print(f"cache: predecessor database sha256={digest(cache / 'declarations-v1.sqlite3')}", flush=True)
    candidate_stats = "parsed=1 reused=0" if rebuild else "parsed=0 reused=1"
    assert search(candidate, root, cache, candidate_stats) == baseline
    after = cache_rows(cache)
    assert old <= after and len(after) == len(old) + int(rebuild)
    assert search(candidate, root, cache, "parsed=0 reused=1") == baseline
    assert search(candidate, root, cache, "parsed=1 reused=0", disabled=True) == baseline
    assert cache_rows(cache) == after
    print(f"cache: {'preserved predecessor row and added one candidate row' if rebuild else 'reused predecessor row'}",
          flush=True)


def replay_grammar_cache(repo, revision, candidate, scratch, target, host):
    relative = Path("src/declarations/registered/grammars/typescript/typescript/src/tree_sitter/parser.h")
    if not (repo / relative).is_file():
        return
    mutant = scratch / "astrograph-grammar-mutant"
    with checkout(repo, scratch / "grammar-source", revision) as changed:
        header = changed / relative
        original = digest(header)
        with header.open("ab") as stream:
            stream.write(b"\n/* grammar cache identity probe */\n")
        assert original != digest(header)
        assert output("git", "diff", "--name-only", cwd=changed) == relative.as_posix()
        build(changed, target, host, mutant, "grammar cache mutant")
    assert digest(mutant) != digest(candidate)

    root = scratch / "source"
    cache = scratch / "grammar-cache"
    expected = search(candidate, root, cache, "parsed=1 reused=0")
    assert search(candidate, root, cache, "parsed=0 reused=1") == expected
    old = cache_rows(cache)
    assert len(old) == 1
    assert search(mutant, root, cache, "parsed=1 reused=0") == expected
    after = cache_rows(cache)
    assert old < after and len(after) == 2
    assert search(mutant, root, cache, "parsed=0 reused=1") == expected
    assert search(mutant, root, cache, "parsed=1 reused=0", disabled=True) == expected
    assert cache_rows(cache) == after
    assert search(candidate, root, cache, "parsed=0 reused=1") == expected
    print("cache: grammar-only header change reparsed once and preserved the original row", flush=True)


def outline(binary, root, fixture):
    return json.loads(output(str(binary), "outline-file", fixture, "--root", str(root), cwd=root))


def replay_shift(repo, revision, candidate, scratch, target, host):
    fixture_path = repo / FROZEN
    fixture = json.loads(fixture_path.read_bytes())
    print(f"frozen oracle: {FROZEN} sha256={digest(fixture_path)}", flush=True)
    shifted = scratch / "astrograph-shifted"
    with checkout(repo, scratch / "shifted-source", revision) as shifted_checkout:
        source_path = shifted_checkout / "src/file_outline.rs"
        original = source_path.read_bytes()
        before, after = b"start_byte: start,", b"start_byte: start + 1,"
        assert original.count(before) == 1
        source_path.write_bytes(original.replace(before, after, 1))
        print(f"shifted source: src/file_outline.rs sha256={digest(source_path)} start_byte +1", flush=True)
        build(shifted_checkout, target, host, shifted, "shifted")
    sample = "inventory.ts"
    (scratch / "source" / sample).write_bytes(fixture["sources"][sample].encode())
    expected = outline(candidate, scratch / "source", sample)
    assert expected["entries"] == fixture["outlines"][sample] and expected["entries"]
    shifted_expected = expected | {"entries": [
        row | {"start_byte": row["start_byte"] + 1} for row in expected["entries"]
    ]}
    assert outline(shifted, scratch / "source", sample) == shifted_expected

    test_id = f"FileOutlineTests.{METHOD}"
    args = [sys.executable, "-B", "rust/tests/worktrees.py"]
    result = subprocess.run([*args, shifted, test_id, "-v"], cwd=repo,
                            capture_output=True, text=True, timeout=90)
    print(result.stdout + result.stderr, flush=True)
    assert result.returncode == 1, result.returncode
    assert "FAIL: " + METHOD in result.stderr and "AssertionError: Lists differ:" in result.stderr
    assert "FAILED (failures=1)" in result.stderr
    print("negative: exact candidate matched frozen rows; shifted candidate failed frozen outline equality", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shift-only", action="store_true")
    parser.add_argument("--build-cache", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("revision")
    parser.add_argument("rust_host", choices=["aarch64-apple-darwin", "x86_64-apple-darwin"])
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    candidate = args.candidate.resolve(strict=True)
    assert output("git", "rev-parse", "HEAD", cwd=repo) == args.revision
    print(f"candidate: sha={args.revision} sha256={digest(candidate)}", flush=True)
    subprocess.run(["git", "merge-base", "--is-ancestor", PRODUCER, args.revision],
                   cwd=repo, check=True, timeout=30)
    # The predecessor namespace hashes the exact Cargo lock and declaration engine.
    # Either may change independently of the Tree-sitter cutover.
    rebuild = any(
        output("git", "rev-parse", f"{args.revision}:{name}", cwd=repo)
        != output("git", "rev-parse", f"{PRODUCER}:{name}", cwd=repo)
        for name in ("Cargo.lock", "src/declarations.rs")
    )
    with tempfile.TemporaryDirectory(prefix="astrograph-declaration-evidence-") as directory:
        scratch = Path(directory).resolve()
        target, producer = scratch / "target", scratch / "astrograph-producer"
        if args.build_cache is not None:
            # Reuse the locked dependency build without touching the positive binary.
            shutil.copytree(args.build_cache.resolve(strict=True), target, symlinks=True)
        if not args.shift_only:
            with checkout(repo, scratch / "producer-source", PRODUCER) as producer_checkout:
                assert not (producer_checkout / "src/declarations/registered.rs").exists()
                build(producer_checkout, target, args.rust_host, producer, "Oxc predecessor")
            replay_cache(producer, candidate, scratch, rebuild)
            replay_grammar_cache(repo, args.revision, candidate, scratch, target, args.rust_host)
        else:
            (scratch / "source").mkdir()
        replay_shift(repo, args.revision, candidate, scratch, target, args.rust_host)


if __name__ == "__main__":
    main()
