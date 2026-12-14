"""Generate declaration compatibility, cache and coordinate evidence on a native runner."""
import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
import gzip
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

PRODUCER = "09324ce50cf0b2ccad1bae0f5a8c8e910549f79c"
FROZEN = "openspec/changes/share-symbol-declaration-extraction/cases.json"
METHOD = "test_frozen_shared_declaration_projections"
CORPUS_HEADER = re.compile(rb"(?m)^(={3,})\n([^\n]+)\n((?::[^\n]+\n)*)\1\n")
CORPUS_DIVIDER = re.compile(rb"(?m)^-{3,}\n")

GRAMMAR_SOURCES = {
    "javascript": (
        "0.25.0", "44c892e0be055ac465d5eeddae6d3e194424e7de",
        "a13fa28148e41bb939b2c2b8cd73c4b4295273b70cbac55a7a589020f52b9611",
        "68204f2abc0627a90bdf06e605f5c470aa26fdcb2081ea553a04bdad756693f5",
    ),
    "typescript": (
        "0.23.2", "f975a621f4e7f532fe322e13c4f79495e0a7b2e7",
        "4de2e82e557810eecb93cb3b31fbb3bd28ba4c91ba9a6c6164bcaa074125b7b5",
        "6c5f76ed8d947a75cc446d5fccd8b602ebf0cde64ccf2ffa434d873d7a575eff",
    ),
}
GRAMMAR_INPUTS = {
    "javascript/src/grammar.json": "7d9364b824be9250ba023065784550475d277b9dc9a7d20f9bebe9e471c908c3",
    "javascript/src/scanner.c": "b3d3f64284d97bf80749c026862427782cf7ecc0b7dc094e6698ab311c9a42c7",
    "typescript/typescript/src/grammar.json": "99dc4b95424dff47c89acb50d5d3f25b081b07eaff43994b7881dccd4186b214",
    "typescript/tsx/src/grammar.json": "f98a7830b67be266c9e9effb673a5fc154ad6aa26f87f7c6d4a9191e09d8b357",
    "typescript/common/scanner.h": "da66ef2bd14a3f7ea743e25ba068c6c9aae2c3509db200ff80c4a0e6116e564c",
}
GRAMMAR_PATCH = "98cf3f3ce2c708c0d162b1f2841b1e1d32cbcc258743b85e3b1fa3e5be3718b6"
GENERATOR_BUILD = "tree-sitter 0.25.10 (da6fe9beb4f7f67beb75914ca8e0d48ae48d6406)"
GENERATOR_ASSETS = {
    "arm64": ("arm64", "a6295d469669f6e901b6029ae6c129bd094df582d278c237fada413505cb9c42"),
    "x86_64": ("x64", "c7a962bdc850dccb184afdb73853754767304d725b545362352d1838c9a18d7e"),
}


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


def replay_cache(producer, candidate, scratch):
    root, cache = scratch / "source", scratch / "cache"
    root.mkdir()
    source = root / "item.ts"
    source.write_bytes('// café 🎛\r\nexport function price() { return "pære" }\r\n'.encode())
    print(f"fixture: item.ts sha256={digest(source)}", flush=True)
    baseline = search(producer, root, cache, "parsed=1 reused=0")
    assert search(producer, root, cache, "parsed=0 reused=1") == baseline
    old = cache_rows(cache)
    expected = (
        bytes.fromhex("0491B02CD7CE0EE44EBB33958EAEB20B0D26E5B5B821A212151C081E8E8E2991"),
        b'[{"name":{"start":31,"end":36},"span":{"start":22,"end":57},"first_line":2}]',
        bytes.fromhex("68EE8727C5EAAB1A7F0D1C47E5450763C269B4F64D7923115C40BEAA53D76694"),
    )
    assert old == {expected}, old
    print(f"cache: key={expected[0].hex()} payload={expected[1].decode()} checksum={expected[2].hex()}",
          flush=True)
    print(f"cache: predecessor database sha256={digest(cache / 'declarations-v1.sqlite3')}", flush=True)
    clean_cache = scratch / "clean-candidate-cache"
    assert search(candidate, root, clean_cache, "parsed=1 reused=0") == baseline
    candidate_row, = cache_rows(clean_cache)
    rebuild = candidate_row[0] != expected[0]
    candidate_stats = "parsed=1 reused=0" if rebuild else "parsed=0 reused=1"
    assert search(candidate, root, cache, candidate_stats) == baseline
    after = cache_rows(cache)
    assert after == old | {candidate_row}, after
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


def grammar_download(url, path, expected):
    subprocess.run(["/usr/bin/curl", "--fail", "--silent", "--show-error", "--location",
                    "--retry", "2", "--output", path, url], check=True, timeout=60)
    assert digest(path) == expected, url
    print(f"grammar download: {url} sha256={expected}", flush=True)
    return path


def grammar_release(tool_dir):
    architecture, archive_sha = GENERATOR_ASSETS[platform.machine()]
    asset = f"tree-sitter-macos-{architecture}.gz"
    url = f"https://github.com/tree-sitter/tree-sitter/releases/download/v0.25.10/{asset}"
    archive = grammar_download(url, tool_dir / asset, archive_sha)
    generator = (tool_dir / "tree-sitter").resolve()
    generator.write_bytes(gzip.decompress(archive.read_bytes()))
    generator.chmod(0o700)
    version = output(str(generator), "--version", cwd=tool_dir)
    assert version == GENERATOR_BUILD, version
    print(f"grammar generator: {generator} sha256={digest(generator)} {version}", flush=True)
    return generator


def grammar_member(archive, name):
    member = archive.getmember(name)
    assert member.isfile(), name
    with archive.extractfile(member) as stream:
        return stream.read()


def grammar_upstream(grammar, scratch):
    archives = {}
    for language, (version, revision, corpus_sha, crate_sha) in GRAMMAR_SOURCES.items():
        name = f"tree-sitter-{language}"
        corpus_url = f"https://codeload.github.com/tree-sitter/{name}/tar.gz/{revision}"
        archive = grammar_download(corpus_url, scratch / f"{language}.tar.gz", corpus_sha)
        archives[language] = archive
        with tarfile.open(archive, "r:gz") as primary:
            license_bytes = grammar_member(primary, f"{name}-{revision}/LICENSE")
        assert license_bytes == (grammar / language / "LICENSE").read_bytes()
        print(f"grammar license: {language} revision={revision} sha256="
              f"{hashlib.sha256(license_bytes).hexdigest()}", flush=True)
        crate_url = f"https://static.crates.io/crates/{name}/{name}-{version}.crate"
        crate = grammar_download(crate_url, scratch / f"{language}.crate", crate_sha)
        with tarfile.open(crate, "r:gz") as upstream:
            prefix = f"{name}-{version}/"
            vcs = json.loads(grammar_member(upstream, prefix + ".cargo_vcs_info.json"))
            assert vcs["git"]["sha1"] == revision, vcs
            if language == "javascript":
                metadata = grammar_member(upstream, prefix + "tree-sitter.json")
                assert metadata == (grammar / language / "tree-sitter.json").read_bytes()
                (scratch / language).mkdir()
                (scratch / language / "tree-sitter.json").write_bytes(metadata)
            for path, expected in GRAMMAR_INPUTS.items():
                package, member = path.split("/", 1)
                if package != language:
                    continue
                target = scratch / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(grammar_member(upstream, prefix + member))
                assert digest(target) == expected, path
                print(f"grammar pristine: {path} sha256={expected}", flush=True)
    return archives


def grammar_patch(grammar, scratch, manifest):
    changes = []
    for path in GRAMMAR_INPUTS:
        change = subprocess.run(
            ["/usr/bin/diff", "-u", "-L", f"a/{path}", "-L", f"b/{path}",
             scratch / path, grammar / path],
            capture_output=True, timeout=30,
        )
        assert change.returncode == 1, (path, change.stderr)
        changes.append(change.stdout)
    patch = scratch / "grammar-source.patch"
    patch.write_bytes(b"".join(changes))
    assert digest(patch) == GRAMMAR_PATCH
    print(f"grammar patch: sha256={GRAMMAR_PATCH} fuzz=0", flush=True)
    subprocess.run(["/usr/bin/patch", "-p1", "--fuzz=0", "-i", patch],
                   cwd=scratch, check=True, timeout=30)
    for path in GRAMMAR_INPUTS:
        pinned = manifest[path]
        assert digest(scratch / path) == pinned, path
        print(f"grammar patched: {path} sha256={pinned}", flush=True)


def qualify_grammar(repo, scratch):
    grammar = repo / "src/declarations/registered/grammars"
    tree = output("git", "rev-parse", "HEAD:src/declarations/registered/grammars", cwd=repo)
    print(f"grammar tree: {tree}", flush=True)
    scratch = (scratch / "grammar-provenance").resolve()
    scratch.mkdir()
    manifest = {}
    for line in (grammar / "SHA256SUMS").read_text().splitlines():
        expected, path = line.split()
        assert path not in manifest and digest(grammar / path) == expected, path
        manifest[path] = expected
    assert len(manifest) == 25
    archives = grammar_upstream(grammar, scratch)
    grammar_patch(grammar, scratch, manifest)
    generator = grammar_release(scratch)
    for parser, abi in (("javascript", 15), ("typescript/typescript", 14), ("typescript/tsx", 14)):
        subprocess.run(
            [generator, "generate", "--abi", str(abi), "--output", "src", "src/grammar.json"],
            cwd=scratch / parser, check=True, timeout=60,
        )
        for name in ("parser.c", "node-types.json", "tree_sitter/parser.h",
                     "tree_sitter/alloc.h", "tree_sitter/array.h"):
            path = f"{parser}/src/{name}"
            expected = manifest[path]
            generated = (scratch / path).read_bytes()
            assert generated == (grammar / path).read_bytes(), path
            print(f"grammar regenerated: {path} abi={abi} sha256={expected}", flush=True)
    return archives


def upstream_outline_cases(archives):
    dialects = {"javascript": ("js", "jsx"), "typescript": ("ts", "tsx")}
    tags = {b"typescript": "ts", b"tsx": "tsx"}
    for language, suffixes in dialects.items():
        with tarfile.open(archives[language], "r:gz") as archive:
            files = sorted(member.name for member in archive
                           if member.isfile() and re.fullmatch(r"[^/]+/test/corpus/[^/]+\.txt", member.name))
            assert files, language
            for name in files:
                data = archive.extractfile(name).read()
                headers = list(CORPUS_HEADER.finditer(data))
                assert headers and len(re.findall(rb"(?m)^={3,}$", data)) == 2 * len(headers), name
                boundaries = [header.start() for header in headers[1:]] + [len(data)]
                for header, end in zip(headers, boundaries, strict=True):
                    source_and_tree = data[header.end():end]
                    divider, = CORPUS_DIVIDER.finditer(source_and_tree)
                    source = source_and_tree[:divider.start()].removeprefix(b"\n")
                    mode = re.search(rb":language\(([^)]+)\)", header[3])
                    for suffix in (tags[mode[1]],) if mode else suffixes:
                        yield suffix, f"{Path(name).name}: {header[2].decode()}", source


def continuation_outline_cases():
    gaps = (" ", "\n", "\r\n", "/* a\n */", "/* a\u2028 */", "\u2029")
    declarations = ("function named(){}", "function* named(){}", "function named(x: number) {}")
    statements = set()
    for declaration, separator, gap in product(declarations, gaps, (" ", "\n", "/* b\n */")):
        body = f"label:{gap}async{separator}{declaration}"
        statements.update((body, "{" + body + "}", "if (ok) {" + body + "}",
                           f"label:{gap}(async{separator}{declaration})"))

    operands = ("{label: 1}", "({label: 1})", "function named(){}", "(function named(){})",
                "class Named {}", "(class Named {})", "outer: {label: 1}")
    for left, operator, before, after in product(operands, ("as", "satisfies"), gaps, gaps):
        statements.add(f"{left}{before}{operator}{after}T;")
    for suffix, statement in product(("js", "jsx", "ts", "tsx"), sorted(statements)):
        yield suffix, "continuation", f"function keep() {{}}\n{statement}\n".encode()


def replay_outline_cases(label, cases, root, binaries, stdio):
    root.mkdir()
    (root / ".git").mkdir()
    counts = Counter()
    env = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
    with ExitStack() as stack:
        baseline, candidate = [stack.enter_context(stdio(binary, root, env)) for binary in binaries]
        for index, (suffix, name, source) in enumerate(cases):
            path = f"{index:04}.{suffix}"
            fixture = root / path
            fixture.write_bytes(source)
            args = {"path": path}
            before, after = [server.call("outline_file", args) for server in (baseline, candidate)]
            assert before == after, (label, name, path, source, before, after)
            for row in after.get("entries", []):
                start, end = row["start_byte"], row["end_byte"]
                assert 0 <= start < end <= len(source), (label, path, row)
                assert (row["start_line"], row["end_line"]) == (
                    source.count(b"\n", 0, start) + 1, source.count(b"\n", 0, end - 1) + 1
                ), (label, path, row)
            print(json.dumps({"suite": label, "case": name, "source_sha256": digest(fixture),
                              "request": args, "matched_predecessor": True, "response": after},
                             separators=(",", ":")), flush=True)
            fixture.unlink()
            counts[suffix] += 1
    print(f"{label}: exact predecessor equality by suffix {dict(counts)}", flush=True)
    return counts


def replay_compatibility(repo, producer, candidate, scratch):
    from test_file_outline import Stdio, replay_registered_declaration_modes

    archives = qualify_grammar(repo, scratch)
    replay_registered_declaration_modes(producer, candidate, scratch / "file-modes")
    binaries = (producer, candidate)
    assert replay_outline_cases("pinned upstream corpus", upstream_outline_cases(archives),
                                scratch / "corpus", binaries, Stdio) == {
        "js": 116, "jsx": 116, "ts": 111, "tsx": 111,
    }
    assert replay_outline_cases("statement continuations", continuation_outline_cases(),
                                scratch / "continuations", binaries, Stdio) == {
        "js": 720, "jsx": 720, "ts": 720, "tsx": 720,
    }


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
    args = [sys.executable, "-B", "tests/test_file_outline.py", "--binary"]
    result = subprocess.run([*args, shifted, test_id, "-v"], cwd=repo,
                            capture_output=True, text=True, timeout=90)
    print(result.stdout + result.stderr, flush=True)
    assert result.returncode == 1, result.returncode
    assert "FAIL: " + METHOD in result.stderr and "AssertionError: Lists differ:" in result.stderr
    assert "FAILED (failures=1)" in result.stderr
    print("negative: exact candidate matched frozen rows; shifted candidate failed frozen outline equality", flush=True)


def assert_current_parser_dependencies(checkout_path):
    lock = (checkout_path / "Cargo.lock").read_text(encoding="utf-8")
    assert not re.search(r'^name = "oxc(?:[_-][^"]+)?"$', lock, flags=re.MULTILINE), checkout_path
    metadata = json.loads(output("cargo", "metadata", "--locked", "--format-version", "1",
                                 cwd=checkout_path))
    packages = metadata["packages"]
    retired = sorted(
        package["name"] for package in packages
        if package["name"] == "oxc" or package["name"].startswith(("oxc-", "oxc_"))
    )
    assert not retired, (checkout_path, retired)
    revision = output("git", "rev-parse", "HEAD", cwd=checkout_path)
    parser_sources = sorted({
        package["source"] or "workspace/path"
        for package in packages
        if package["name"] == "tree-sitter" or package["name"].startswith("tree-sitter-")
    })
    print(f"supported parser dependencies: sha={revision} lock_sha256={digest(checkout_path / 'Cargo.lock')} "
          f"resolved_packages={len(packages)} tree_sitter_sources={parser_sources}", flush=True)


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
    assert_current_parser_dependencies(repo)
    with tempfile.TemporaryDirectory(prefix="astrograph-declaration-evidence-") as directory:
        scratch = Path(directory).resolve()
        target, producer = scratch / "target", scratch / "astrograph-producer"
        if args.build_cache is not None:
            # Reuse the locked dependency build without touching the positive binary.
            shutil.copytree(args.build_cache.resolve(strict=True), target, symlinks=True)
        if not args.shift_only:
            with checkout(repo, scratch / "producer-source", PRODUCER) as producer_checkout:
                assert_current_parser_dependencies(producer_checkout)
                build(producer_checkout, target, args.rust_host, producer, "Tree-sitter predecessor")
            replay_cache(producer, candidate, scratch)
            replay_grammar_cache(repo, args.revision, candidate, scratch, target, args.rust_host)
            sys.path.insert(0, str(repo / "tests"))
            replay_compatibility(repo, producer, candidate, scratch)
        else:
            (scratch / "source").mkdir()
        replay_shift(repo, args.revision, candidate, scratch, target, args.rust_host)


if __name__ == "__main__":
    main()
