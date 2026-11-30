"""Pair two binaries on the frozen Birthday House trace. Keep every observed grade."""

import argparse
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "frontend-lab/behavior-trace")
)
import replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "candidate", "repository", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    binaries = {"base": args.base.resolve(), "candidate": args.candidate.resolve()}
    with tempfile.TemporaryDirectory() as tmp, args.output.open("x") as output:
        fixture = Path(tmp) / "fixture"
        with contextlib.redirect_stdout(io.StringIO()):
            replay.prepare(fixture, args.repository.resolve(), binaries["base"])
        print(
            json.dumps(
                {
                    "fixture": replay.ORACLE["revision"],
                    "sha256": {
                        arm: hashlib.sha256(binary.read_bytes()).hexdigest()
                        for arm, binary in binaries.items()
                    },
                }
            ),
            file=output,
            flush=True,
        )
        for block in range(4):
            for edited in [False, True] if block % 2 == 0 else [True, False]:
                root = fixture / ("edited" if edited else "original")
                for arm in (
                    ["base", "candidate"] if block in (0, 3) else ["candidate", "base"]
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        start = time.monotonic_ns()
                        trace, gaps = replay.snapshot(
                            binaries[arm], root, edited, replay.BUDGET
                        )
                        elapsed = (time.monotonic_ns() - start) / 1e9
                    print(
                        json.dumps(
                            {
                                "block": block,
                                "tree": root.name,
                                "arm": arm,
                                "seconds": elapsed,
                                "calls": trace.calls,
                                "result_bytes": trace.used,
                                "gaps": gaps,
                            }
                        ),
                        file=output,
                        flush=True,
                    )
                    if gaps or (
                        not edited
                        and not replay.grade(fixture / "edited", trace.rows, True)
                    ):
                        raise ValueError("Missing or stale evidence control failed")


if __name__ == "__main__":
    main()
