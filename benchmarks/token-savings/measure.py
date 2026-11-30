"""Count tool-output tokens for two pinned, evidence-checked targeted lookups."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import tiktoken

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))
from mcp_client import batch_replies, batch_requests
from targeted_read import PLANS

SYMBOLS = {"tiny-unit-price": "price", "original-integrity-digest": "algorithmForPurpose"}


def measure(binary, label, plan, encoders):
    task, corpus, query, path, start, end = plan
    root = BENCH / "corpora" / corpus
    source = (root / path).read_bytes()
    if hashlib.sha256(source).hexdigest() != label["sha256"]:
        raise ValueError(f"Corpus drift: {path}")
    lines = source.splitlines(keepends=True)
    first, last = label["required_lines"]
    required_start = sum(map(len, lines[:first - 1]))
    required_end = sum(map(len, lines[:last])) - int(lines[last - 1].endswith(b"\n"))
    grep = subprocess.check_output(["grep", "-rnF", "-e", query, "."], cwd=root)
    excerpt = subprocess.check_output(["sed", "-n", f"{start},{end}p", path], cwd=root)
    if excerpt != b"".join(lines[start - 1:end]) or not start <= first <= last <= end:
        raise ValueError("Targeted baseline missed the required evidence")
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "search_code", "arguments": {"mode": "declarations", "query": SYMBOLS[task]}}}
    raw = subprocess.check_output([binary, "serve", "--root", root],
                                  input=batch_requests([request]).encode(),
                                  env=dict(os.environ, ASTROGRAPH_NO_CACHE="1"))
    reply, = batch_replies(raw)
    result = reply["result"]
    if result["structuredContent"]["source_coverage"] != "complete":
        raise ValueError("Incomplete source coverage")
    text = [item["text"] for item in result["content"]]
    hit, = json.loads(text[0])
    a, b = hit["start_byte"], hit["end_byte"]
    if not (hit["path"] == path and 0 <= a <= required_start < required_end <= b <= len(source)
            and source[a:b] == hit["excerpt"].encode()):
        raise ValueError(f"Wrong source evidence for {task}")
    methods = {"whole_file": [source.decode()], "targeted_shell": [grep.decode(), excerpt.decode()],
               "astrograph_json": text}
    counts = {}
    for name, encoder in encoders.items():
        values = {method: sum(len(encoder.encode_ordinary(item)) for item in items)
                  for method, items in methods.items()}
        counts[name] = dict(values, saved_vs_targeted=values["targeted_shell"] - values["astrograph_json"],
                            saved_vs_whole_file=values["whole_file"] - values["astrograph_json"])
    return {"task": task, "source_sha256": label["sha256"], "tokens": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    binary = parser.parse_args().binary.resolve()
    labels = {v["id"]: v for v in json.loads((BENCH / "questions.json").read_text())}
    encoders = {name: tiktoken.get_encoding(name) for name in ("cl100k_base", "o200k_base")}
    results = [measure(binary, labels[plan[0]], plan, encoders) for plan in PLANS]
    print(json.dumps({"binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                      "tiktoken": tiktoken.__version__, "results": results}, indent=2))


if __name__ == "__main__":
    main()
