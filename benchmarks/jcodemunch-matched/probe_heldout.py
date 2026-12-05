"""Score the frozen Zustand intent pairs against one Astrograph binary."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from probe import client, score_astrograph, texts, tokens


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def check_near_miss(root, case):
    path, first, last = case["near_miss"]
    lines = (root / path).read_bytes().splitlines(keepends=True)
    assert 1 <= first <= last <= len(lines)
    start = sum(map(len, lines[:first - 1]))
    excerpt = b"".join(lines[first - 1:last])
    wrong = {"path": path, "start_byte": start, "end_byte": start + len(excerpt),
             "start_line": first, "end_line": last, "excerpt": excerpt.decode()}
    assert not score_astrograph(root, [wrong], case["accept"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    root = args.checkout.resolve()
    binary = args.binary.resolve()
    manifest = json.loads(Path(__file__).with_name("heldout-zustand.json").read_text())
    assert git(root, "rev-parse", "HEAD") == manifest["corpus"]["commit"]
    assert git(root, "rev-parse", "HEAD:LICENSE") == manifest["corpus"]["license_blob"]
    assert not git(root, "status", "--porcelain", "--untracked-files=all")
    rows = []
    with client([binary, "serve", "--root", root], root,
                dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as send:
        for case in manifest["queries"]:
            check_near_miss(root, case)
            arguments = dict(manifest["arguments"], query=case["query"])
            result = send("tools/call", {"name": "search_code", "arguments": arguments})
            size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
            assert size <= arguments["max_result_bytes"]
            hits = json.loads(texts(result)[0])
            assert len(hits) <= arguments["limit"]
            matches = score_astrograph(root, hits, case["accept"])
            rows.append({"id": case["id"], "matches": matches, "bytes": size,
                         "tokens": tokens(result), "paths": [hit["path"] for hit in hits]})
    print(json.dumps({"binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                      "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
