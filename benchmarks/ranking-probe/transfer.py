"""Look up three independently selected source lines in a pinned application."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selected_stdio import Stdio

REVISION = "1f7ac856af8054cdc1fedd9a9d54637fb2415771"
LABELS = (
    ("demos/generative-postcard/art.ts", 21),
    ("demos/lunar-lander/paint.ts", 65),
    ("demos/ecosystem-simulation/world.ts", 42),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "candidate", "repository"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "source"
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--local",
                "--no-checkout",
                args.repository.resolve(),
                root,
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", root, "checkout", "-q", "--detach", REVISION], check=True
        )
        for arm, binary in (("base", args.base), ("candidate", args.candidate)):
            binary_hash = hashlib.sha256(binary.read_bytes()).hexdigest()
            with Stdio(
                binary.resolve(), root, dict(os.environ, ASTROGRAPH_NO_CACHE="1")
            ) as server:
                for path, number in LABELS:
                    data = (root / path).read_bytes()
                    lines = data.splitlines(keepends=True)
                    needle = lines[number - 1].strip()
                    start = sum(map(len, lines[: number - 1])) + lines[
                        number - 1
                    ].index(needle)
                    result = server.result(
                        "search_code",
                        {
                            "mode": "lexical",
                            "query": needle.decode(),
                            "limit": 5,
                            "max_result_bytes": 8192,
                        },
                    )
                    hits = json.loads(result["content"][0]["text"])
                    rank = None
                    for i, hit in enumerate(hits, 1):
                        if (
                            hit["path"] == path
                            and hit["start_byte"] <= start
                            and hit["end_byte"] >= start + len(needle)
                        ):
                            if (
                                data[hit["start_byte"] : hit["end_byte"]]
                                != hit["excerpt"].encode()
                            ):
                                raise ValueError("Wrong source bytes")
                            rank = i
                            break
                    print(
                        json.dumps(
                            {
                                "arm": arm,
                                "binary_sha256": binary_hash,
                                "path": path,
                                "line": number,
                                "rank": rank,
                                "bytes": len(
                                    json.dumps(
                                        result,
                                        ensure_ascii=False,
                                        separators=(",", ":"),
                                    ).encode()
                                ),
                            }
                        )
                    )


if __name__ == "__main__":
    main()
