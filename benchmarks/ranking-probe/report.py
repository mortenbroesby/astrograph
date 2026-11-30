"""Report paired trace work only after checking every scheduled, grounded snapshot."""

import json
import statistics
import sys
from pathlib import Path


def report(path):
    header, *rows = map(json.loads, path.read_text().splitlines())
    if (
        set(header["sha256"]) != {"base", "candidate"}
        or header["sha256"]["base"] == header["sha256"]["candidate"]
    ):
        raise ValueError("Missing or identical build hashes")
    expected = {
        (block, tree, arm)
        for block in range(4)
        for tree in ("original", "edited")
        for arm in header["sha256"]
    }
    if (
        len(rows) != len(expected)
        or {(r["block"], r["tree"], r["arm"]) for r in rows} != expected
    ):
        raise ValueError("Incomplete paired roster")
    if any(
        r["gaps"] or r["seconds"] <= 0 or r["calls"] <= 0 or r["result_bytes"] <= 0
        for r in rows
    ):
        raise ValueError("Ineligible trace")
    for tree in ("original", "edited"):
        for arm in ("base", "candidate"):
            trials = [r for r in rows if (r["tree"], r["arm"]) == (tree, arm)]
            print(
                tree,
                arm,
                "median seconds",
                round(statistics.median(r["seconds"] for r in trials), 3),
                "calls",
                sorted({r["calls"] for r in trials}),
                "result bytes",
                sorted({r["result_bytes"] for r in trials}),
            )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
