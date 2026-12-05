"""Check explicit test/example intent on every original checkout and query."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from probe import client, score_astrograph, texts, tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    manifest = json.loads((work / "tasks.json").read_text())
    observations = []
    for binary in (args.baseline.resolve(), args.candidate.resolve()):
        rows = []
        for repo in manifest["repos"]:
            root = (work / repo["id"].split("/")[-1]).resolve()
            assert subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip() == repo["sha"]
            assert not subprocess.check_output(
                ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root
            )
            with client([binary, "serve", "--root", root], root,
                        dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as send:
                for task in manifest["tasks"]:
                    for intent in ("tests", "examples"):
                        query = f"{intent} {task['query']}"
                        result = send("tools/call", {"name": "search_code", "arguments": {
                            "query": query, "limit": 5,
                        }})
                        hits = json.loads(texts(result)[0])
                        assert len(hits) <= 5
                        score_astrograph(root, hits, [])
                        # Compare the complete result in memory; retain identities,
                        # coordinates and counts without redistributing source.
                        rows.append({"repo": repo["id"], "query": query,
                                     "tokens": tokens(result),
                                     "response_sha256": hashlib.sha256(
                                         json.dumps(result, sort_keys=True).encode()).hexdigest(),
                                     "hits": [{key: value for key, value in hit.items()
                                               if key != "excerpt"} for hit in hits]})
        observations.append({"binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                             "rows": rows})
    assert len(observations[0]["rows"]) == 30
    assert observations[0]["rows"] == observations[1]["rows"], "explicit-intent regression"
    print(json.dumps({"identical": True,
                      "binary_sha256": [run["binary_sha256"] for run in observations],
                      "rows": observations[0]["rows"]}, indent=2))


if __name__ == "__main__":
    main()
