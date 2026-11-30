"""Check the frozen Hono targets on the public Astrograph 2.1 stdio interface."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selected_stdio import Stdio

CASES = (
    ("middleware", "return dispatch(i + 1)", "src/compose.ts", (76,), "lexical"),
    ("routing", "this.router.match", "src/hono-base.ts", (403,), "lexical"),
    ("scoped uses", "compose", "src/hono-base.ts", (7, 221, 413, 434), "occurrences"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("hono", type=Path)
    parser.add_argument("--scope-limit", type=int, choices=(5, 10), default=5)
    args = parser.parse_args()
    root = args.hono.resolve()
    git = ["git", "-C", str(root)]
    if subprocess.check_output(
        git + ["rev-parse", "HEAD"], text=True
    ).strip() != "d4052153d8085bb33f48a76c3a113ceccb33c5cd" or subprocess.check_output(
        git + ["status", "--porcelain"]
    ):
        parser.error("Expected clean Hono v4.6.10")
    binary = args.binary.resolve()
    rows = []
    with Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as server:
        for name, query, path, labels, mode in CASES:
            params = {
                "query": query,
                "mode": mode,
                "limit": 5,
                "max_result_bytes": 8192,
            }
            if mode == "occurrences":
                params.update(path=path, limit=args.scope_limit)
            started = time.monotonic_ns()
            response = server.result("search_code", params)
            elapsed = (time.monotonic_ns() - started) / 1e6
            hits = json.loads(response["content"][0]["text"])
            covered = set()
            for hit in hits:
                data = (root / hit["path"]).read_bytes()
                lo, hi = hit["start_byte"], hit["end_byte"]
                if not (
                    0 <= lo < hi <= len(data)
                    and data[lo:hi] == hit["excerpt"].encode()
                    and data[:lo].count(b"\n") + 1 == hit["start_line"]
                    and data[: hi - 1].count(b"\n") + 1 == hit["end_line"]
                ):
                    raise ValueError("Invalid source coordinates")
                if hit["path"] == path:
                    covered.update(
                        n for n in labels if hit["start_line"] <= n <= hit["end_line"]
                    )
            rows.append(
                {
                    "task": name,
                    "covered": sorted(covered),
                    "expected": labels,
                    "ms": elapsed,
                    "complete": covered == set(labels),
                    "bytes": len(
                        json.dumps(
                            response, ensure_ascii=False, separators=(",", ":")
                        ).encode()
                    ),
                }
            )
    print(
        json.dumps(
            {
                "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                "rows": rows,
            }
        )
    )
    return int(any(not row["complete"] for row in rows))


if __name__ == "__main__":
    sys.exit(main())
