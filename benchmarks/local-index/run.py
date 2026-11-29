"""Run a fresh, repeat, restart and edit journey against an archived Git revision."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent


def search(server, root, name, mode):
    args = dict(query=name, mode=mode, limit=5, max_result_bytes=4096)
    request = dict(jsonrpc="2.0", id=1, method="tools/call",
                   params=dict(name="search_code", arguments=args))
    server.stdin.write(json.dumps(request) + "\n")
    server.stdin.flush()
    reply = json.loads(server.stdout.readline())
    end = time.perf_counter()
    result = reply["result"]
    if result.get("isError"):
        raise ValueError(result)
    hits = json.loads(result["content"][0]["text"])
    for hit in hits:
        source = (root / hit["path"]).read_bytes()
        start, stop = hit["start_byte"], hit["end_byte"]
        if not (0 <= start < stop <= len(source) and source[start:stop] == hit["excerpt"].encode()
                and hit["start_line"] == 1 + source[:start].count(b"\n")
                and hit["end_line"] == 1 + source[:stop-1].count(b"\n")):
            raise ValueError(f"wrong citation in {hit['path']}")
    if not hits:
        raise ValueError(f"no hits for {name}")
    identity = dict(hits=hits, coverage=result["structuredContent"]["source_coverage"])
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    return end, digest, hits


def trial(binary, repo, case, mode, *, scan_only=False):
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        root, cache = base / "source", base / "cache"
        root.mkdir()
        cache.mkdir()
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "-C", repo, "archive", case["revision"]], stdout=archive, check=True)
            archive.seek(0)
            subprocess.run(["tar", "-xf", "-", "-C", root], stdin=archive, check=True)
        elapsed, fingerprints = {}, {}
        shutdown_seconds = []
        for stages in (("cold", "different"), ("restart", "edit")):
            start = time.perf_counter()
            with subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                  env=dict(os.environ, ASTROGRAPH_CACHE_DIR=str(cache),
                                           ASTROGRAPH_NO_CACHE="1" if scan_only else "0")) as server:
                for stage in stages:
                    name = case["second"] if stage == "different" else case["first"]
                    if stage == "edit":
                        file = root / case["path"]
                        stat = file.stat()
                        before = file.read_bytes()
                        name = case["replacement"]
                        after = before.replace(case["first"].encode(), name.encode())
                        if after == before or len(after) != len(before):
                            raise ValueError("invalid same-size edit")
                        file.write_bytes(after)
                        os.utime(file, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                    if stage in ("different", "edit"):
                        start = time.perf_counter()
                    end, fingerprints[stage], hits = search(server, root, name, mode)
                    elapsed[stage] = round(end - start, 6)
                    if stage != "different" and not any(h["path"] == case["path"] for h in hits):
                        raise ValueError(f"missing labeled source for {stage}")
                shutdown_start = time.perf_counter()
                server.stdin.close()
            shutdown_seconds.append(round(time.perf_counter() - shutdown_start, 6))
            if server.returncode:
                raise ValueError(f"server exited {server.returncode}")
        if fingerprints["restart"] != fingerprints["cold"]:
            raise ValueError("fresh process changed search results")
        size = sum(p.stat().st_size for p in cache.rglob("*") if p.is_file())
        return dict(seconds=elapsed, fingerprints=fingerprints, cache_file_bytes=size,
                    shutdown_seconds=shutdown_seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("corpus", choices=["nemlig", "zustand"])
    parser.add_argument("repository", type=Path)
    parser.add_argument("mode", choices=["declarations", "lexical"])
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--compare-with", type=Path, help="scan binary for alternating paired trials")
    args = parser.parse_args()
    case = json.loads((HERE / "protocol.json").read_text())[args.corpus]
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    oracle = json.loads((HERE / "scan-oracle.json").read_text())[args.corpus][args.mode]
    conditions = [("candidate", args.binary.resolve())]
    if args.compare_with:
        conditions.insert(0, ("scan", args.compare_with.resolve()))
    for pair in range(args.repeat):
        order = conditions if pair % 2 == 0 else reversed(conditions)
        for condition, binary in order:
            row = trial(binary, args.repository, case, args.mode, scan_only=condition == "scan")
            if row["fingerprints"] != oracle:
                raise ValueError("ordered hits, coordinates, excerpts or coverage differ from scan oracle")
            print(json.dumps(dict(pair=pair + 1, condition=condition, corpus=args.corpus,
                                  mode=args.mode, **row)), flush=True)
