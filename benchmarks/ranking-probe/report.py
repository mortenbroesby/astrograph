"""Report paired trace work only after checking every scheduled, grounded snapshot."""

import argparse
import json
import statistics
from pathlib import Path

from transfer import LABELS


def report(path, transfer=None):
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
    if transfer is not None:
        observations = [json.loads(line) for line in transfer.read_text().splitlines()]
        roster = {
            (arm, path, line) for arm in header["sha256"] for path, line in LABELS
        }
        if (
            len(observations) != len(roster)
            or {(r["arm"], r["path"], r["line"]) for r in observations} != roster
        ):
            raise ValueError("Incomplete transfer roster")
        for r in observations:
            if r.get("binary_sha256") != header["sha256"][r["arm"]]:
                raise ValueError("Transfer binary differs from the paired trace")
        for arm in header["sha256"]:
            print(
                "Transfer",
                arm,
                "ranks",
                [r["rank"] for r in observations if r["arm"] == arm],
            )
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--transfer", type=Path)
    args = parser.parse_args()
    report(args.trace, args.transfer)
