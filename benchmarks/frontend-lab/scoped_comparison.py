"""Replay bounded discovery and literal follow-ups, then grade the recorded spans."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import full_corpus
from selected_stdio import Stdio

HERE = Path(__file__).parent
# The workload knows the named feature and probes. Only the scorer sees expected paths.
WORKLOAD = {
    "canvas-tv-remote": ("canvas-tv", ["onDirection", "focusKey", "ArrowDown"]),
    "orbit-frame-next": ("orbit", ["lab:walkthrough-command", "labels.length", "scrollIntoView"]),
    "birthday-house-projector": ("birthday-house", ["beamDistance"]),
}


def search(server, root, query, path=None):
    args = {"query": query, "mode": "lexical", "limit": 10, "max_result_bytes": 8192}
    if path is not None:
        args.update(mode="occurrences", path=path)
    result = server.result("search_code", args)
    size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
    assert size <= args["max_result_bytes"]
    rows = json.loads(result["content"][0]["text"])
    for row in rows:
        data = (root / row["path"]).read_bytes()
        a, b = row["start_byte"], row["end_byte"]
        assert 0 <= a < b <= len(data)
        assert data[a:b] == row.pop("excerpt").encode()
        assert row["start_line"] == 1 + data[:a].count(b"\n")
        assert row["end_line"] == 1 + data[:b - 1].count(b"\n")
    return {"request": args, "rows": rows, "result_bytes": size, "coverage": result["structuredContent"]}


def run_probes(server, root, feature, queries):
    calls = []
    for query in queries:
        discovery = search(server, root, query)
        calls.append(discovery)
        for row in discovery["rows"]:
            if row["path"].startswith(f"demos/{feature}/"):
                calls.append(search(server, root, query, row["path"]))
    return calls


def covers(row, path, lines):
    return row["path"] == path and row["start_line"] <= lines[0] and row["end_line"] >= lines[1]


def score(calls, query, path, lines):
    eligible = [c for c in calls if c["request"]["query"] == query]
    return {mode: any(covers(row, path, lines) for c in eligible if c["request"]["mode"] == mode
                      for row in c["rows"]) for mode in ("lexical", "occurrences")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--export", type=Path, help="Existing pinned source export for read-only replay")
    args = parser.parse_args()
    labels = json.loads((HERE / "questions.json").read_text())
    oracle = json.loads((HERE / "birthday-house-oracle.json").read_text())
    with ExitStack() as stack:
        if args.export:
            root = args.export.resolve()
            full_corpus.verify_export(labels[0], root, args.repo)
        else:
            run = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            root = full_corpus.extract_corpus(labels[0], run, args.repo)
        for item in [*oracle["required"], oracle["alternative"], oracle["negative"]]:
            blob = full_corpus.git("rev-parse", oracle["revision"] + ":" + item["path"], repo=args.repo)
            assert blob.decode().strip() == item["blob"]
        for task, (feature, queries) in WORKLOAD.items():
            with Stdio(args.binary.resolve(), root, dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as server:
                calls = run_probes(server, root, feature, queries)
            if task == oracle["id"]:
                use = oracle["required"][1]
                grades = [score(calls, "beamDistance", use["path"], use["lines"])]
                assert grades[0]["occurrences"]
                wrong = oracle["negative"]
                anchor = dict(path=wrong["path"], start_line=wrong["lines"][0], end_line=wrong["lines"][1])
                binding = oracle["required"][3]
                assert anchor["path"] == binding["path"] and not covers(anchor, binding["path"], binding["lines"])
            else:
                label = next(v for v in labels if v["id"] == task)
                grades = [score(calls, e["search"], e["path"], e["required_lines"]) for e in label["evidence"]]
                assert all(any(g.values()) for g in grades), (task, grades)
                assert sum(g["lexical"] for g in grades) == sum(e["baseline_hit"] for e in label["evidence"])
            print(json.dumps({"task": task, "calls": calls, "grades": grades,
                              "rows": sum(len(c["rows"]) for c in calls),
                              "result_bytes": sum(c["result_bytes"] for c in calls)}))


if __name__ == "__main__":
    main()
