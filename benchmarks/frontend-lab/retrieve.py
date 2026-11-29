"""Measure scripted lexical retrieval of each labeled hop on a full Git archive."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import full_corpus
from selected_stdio import Stdio


def evidence_rank(root, hits, path, required_start, required_end):
    if len(hits) > 10:
        raise ValueError("server exceeded the ten-hit limit")
    rank = None
    for i, hit in enumerate(hits, 1):
        relative = Path(hit["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("hit path outside pinned workspace")
        data = (root / relative).read_bytes()
        a, b = hit["start_byte"], hit["end_byte"]
        if not (0 <= a < b <= len(data) and data[a:b] == hit["excerpt"].encode()
                and hit["start_line"] == 1 + data[:a].count(b"\n")
                and hit["end_line"] == 1 + data[:b-1].count(b"\n")):
            raise ValueError("citation differs from pinned source")
        if (rank is None and hit["path"] == path and a <= required_start
                and b >= required_end):
            rank = i
    return rank


def evaluate(binary, repo, label, run):
    root = full_corpus.extract_corpus(label, run, repo)
    env = dict(os.environ, ASTROGRAPH_CACHE_DIR=str(run / "cache"), ASTROGRAPH_NO_CACHE="0")
    citations, hops = [], []
    with Stdio(binary, root, env) as server:
        for evidence in label["evidence"]:
            path = evidence["path"]
            source = (root / path).read_bytes()
            start, end = evidence["required_lines"]
            lines = source.splitlines(keepends=True)
            required_start = sum(map(len, lines[:start-1]))
            required = b"".join(lines[start-1:end]).removesuffix(b"\n")
            excerpt = required.decode()
            citations.append(dict(path=path, start=start, end=end, excerpt=excerpt))
            hits = server.call("search_code", dict(query=evidence["search"], mode="lexical",
                                                  limit=10, max_result_bytes=8192))
            rank = evidence_rank(root, hits, path, required_start, required_start + len(required))
            hops.append(dict(path=path, query=evidence["search"], rank=rank))
    full_corpus.score(label, dict(answer=label["answer"], citations=citations), repo)
    return dict(id=label["id"], revision=label["revision"], hops=hops,
                found=sum(hop["rank"] is not None for hop in hops), total=len(hops))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    regressions = []
    for label in json.loads(Path(__file__).with_name("questions.json").read_text()):
        with tempfile.TemporaryDirectory() as tmp:
            result = evaluate(args.binary.resolve(), args.repo.resolve(), label, Path(tmp))
            print(json.dumps(result))
            for evidence, hop in zip(label["evidence"], result["hops"]):
                if evidence["baseline_hit"] and hop["rank"] is None:
                    regressions.append(f"{label['id']} {hop['path']}")
    if regressions:
        raise SystemExit("Missing previously retrieved evidence: " + ", ".join(regressions))


if __name__ == "__main__":
    main()
