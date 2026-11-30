"""Measure compact lexical shortlist texts over the public MCP ranking."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import sys

import tiktoken


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class Selections:
    """Benchmark-local selection by small integer, pinned to observed file bytes."""
    def __init__(self, root, hits):
        self.root = root
        self.entries = []
        for hit in hits:
            path = Path(hit["path"])
            assert not path.is_absolute() and ".." not in path.parts
            source = (root / path).read_bytes()
            a, b = hit["start_byte"], hit["end_byte"]
            assert 0 <= a < b <= len(source)
            assert source[a:b].decode() == hit["excerpt"]
            assert hit["start_line"] == 1 + source[:a].count(b"\n")
            assert hit["end_line"] == 1 + source[:b-1].count(b"\n")
            self.entries.append((hit, digest(source)))

    def read(self, number):
        hit, original = self.entries[number - 1]
        source = (self.root / hit["path"]).read_bytes()
        if digest(source) != original:
            return {"status": "stale"}
        return {
            "path": hit["path"], "start_line": hit["start_line"],
            "end_line": hit["end_line"],
            "excerpt": source[hit["start_byte"]:hit["end_byte"]].decode(),
        }

    def shortlist(self, query, hints):
        rows = []
        for i, (hit, _) in enumerate(self.entries, 1):
            row = [i, hit["path"], hit["start_line"], hit["end_line"]]
            if hints:
                hint = next((line.strip()[:96] for line in hit["excerpt"].splitlines()
                             if query.casefold() in line.casefold()), "")
                row.append(hint)
            rows.append(row)
        columns = ["id", "path", "start_line", "end_line"]
        if hints:
            columns.append("match")
        return render({"columns": columns, "candidates": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    benchmarks = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(benchmarks))
    from full_corpus import extract_corpus
    from selected_stdio import Stdio

    enc = tiktoken.get_encoding("o200k_base")
    count = lambda texts: sum(len(enc.encode_ordinary(text)) for text in texts)
    label_file = benchmarks / "frontend-lab/questions.json"
    labels = json.loads(label_file.read_text())
    rows = []
    probes = {}
    with tempfile.TemporaryDirectory(prefix="astrograph-shortlist-fixture-") as tmp:
        run = Path(tmp)
        root = extract_corpus(labels[0], run, args.repo)
        env = dict(os.environ, ASTROGRAPH_NO_CACHE="1",
                   ASTROGRAPH_CACHE_DIR=str(run / "cache"))
        with Stdio(args.binary.resolve(), root, env) as server:
            for label in labels:
                for evidence in label["evidence"]:
                    first, last = evidence["required_lines"]
                    query, path = evidence["search"], evidence["path"]
                    for limit in (5, 10):
                        request = {"query": query, "mode": "lexical", "limit": limit,
                                   "max_result_bytes": 8192}
                        key = (label["id"], query, limit)
                        if key not in probes:
                            probes[key] = (server.result("search_code", request),
                                           server.result("search_code", dict(request, format="auto")))
                        direct, auto = probes[key]
                        direct_texts = [x["text"] for x in direct["content"]]
                        auto_texts = [x["text"] for x in auto["content"]]
                        selections = Selections(root, json.loads(direct_texts[0]))
                        rank = next((i for i, (hit, _) in enumerate(selections.entries, 1)
                                     if hit["path"] == path and hit["start_line"] <= first
                                     and last <= hit["end_line"]), None)
                        row = {"question": label["id"], "query": query,
                               "required_path": path, "limit": limit,
                               "returned_rows": len(selections.entries), "required_rank": rank,
                               "direct_json": count(direct_texts),
                               "direct_auto": count(auto_texts),
                               "budget_truncated": direct.get("structuredContent", {}).get(
                                   "budget_truncated", False),
                               "auto_budget_truncated": auto.get("structuredContent", {}).get(
                                   "budget_truncated", False)}
                        for field, hints in (("locations", False), ("with_match", True)):
                            summary = [selections.shortlist(query, hints), *direct_texts[1:]]
                            row[field] = {
                                "shortlist_only": count(summary),
                                "top_1_plus_read": count(summary + [render(selections.read(1))])
                                if selections.entries else count(summary),
                                "oracle_plus_read": count(summary + [render(selections.read(rank))])
                                if rank else None,
                            }
                        rows.append(row)

            assert selections.entries, "post-edit control needs a selected hit"
            hit, _ = selections.entries[0]
            source = root / hit["path"]
            original = source.read_bytes()
            source.write_bytes(original + b"\n")
            assert selections.read(1) == {"status": "stale"}
            source.write_bytes(original)
            assert selections.read(1)["excerpt"] == hit["excerpt"]

    print(json.dumps({"corpus_revision": labels[0]["revision"],
                      "label_sha256": digest(label_file.read_bytes()),
                      "binary_sha256": digest(args.binary.read_bytes()),
                      "tokenizer": f"tiktoken {tiktoken.__version__} o200k_base",
                      "negative_control": "file edit rejected as stale",
                      "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
