"""Replay the frozen Nemlig vocabulary probes with locally installed model weights."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp_client import initialize

REV = "0780dc2d357f7c09751db156f3fdbbc922b42edb"
QUERIES = ["product thumbnail", "image picker", "Nemlig image", "product picker",
           "Nemlig image picker", "product images"]
CONTROLS = ["image_url", "safeNemligImageUrl", "ProductVisualImage", "IMAGE_ORIGINS",
            "imageUrl", "ProductThumbnail"]
EXT = set("js jsx ts tsx mjs cjs mts cts vue svelte cs fs fsx vb razor cshtml rs py go java kt kts rb php swift c h cpp hpp".split())
ANCHORS = {
    "picker/product-viewer.tsx": [(1803, 1806, "TN")],
    "picker/viewer-page.tsx": [(853, 856, "T"), (859, 863, "T"), (985, 988, "T")],
    "picker/components/product.tsx": [(302, 304, "TN"), (246, 251, "RG"), (254, 258, "RG")],
    "product-presentation.ts": [(4, 7, "N"), (16, 19, "N"), (129, 129, "N")],
    "product-presentation.test.ts": [(138, 143, "G")],
}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def rpc(process, query, mode):
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "search_code", "arguments": {"query": query, "mode": mode, "limit": 8}}}
    process.stdin.write(compact(request) + "\n")
    process.stdin.flush()
    result = json.loads(process.stdout.readline())["result"]
    if result.get("isError"):
        raise ValueError(result)
    return json.loads(result["content"][0]["text"])


def passages(root):
    files = subprocess.check_output(["rg", "--files", "-0"], cwd=root).split(b"\0")
    rows = []
    used_files = 0
    for name in sorted(os.fsdecode(n) for n in files if n):
        path = root / name
        if path.suffix.lower()[1:] not in EXT or path.resolve() != path:
            continue
        data = path.read_bytes()
        if len(data) > 512 * 1024 or b"\0" in data:
            continue
        try:
            data.decode()
        except UnicodeDecodeError:
            continue
        used_files += 1
        offset = 0
        lines = data.split(b"\n")
        lines = [line + b"\n" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
        for i in range(0, len(lines), 12):
            group = lines[i:i + 12]
            chunk = b"".join(group)
            if len(chunk) <= 4096:
                rows.append(dict(path=name, start_line=i + 1, end_line=i + len(group),
                                 start_byte=offset, end_byte=offset + len(chunk), excerpt=chunk.decode()))
            offset += len(chunk)
    return rows, used_files


def distinct(rows):
    seen = set()
    for row in rows:
        if row["path"] not in seen:
            seen.add(row["path"])
            yield row


def score(root, ranking):
    rows = list(distinct(ranking))[:8]
    truncated = False
    while True:
        content = [{"type": "text", "text": compact(rows)}]
        meta = {"source_coverage": "partial" if truncated else "complete"}
        if truncated:
            meta["budget_truncated"] = True
            content.append({"type": "text", "text": "Results truncated to fit the byte budget."})
        size = len(compact({"content": content, "structuredContent": meta}).encode())
        if size <= 4096:
            break
        rows.pop()
        truncated = True
    groups, edges, hits = set(), set(), []
    for row in rows:
        name, start, end = row["path"], row["start_line"], row["end_line"]
        data = (root / name).read_bytes()
        a, b = row["start_byte"], row["end_byte"]
        if not (0 <= a < b <= len(data) and data[a:b] == row["excerpt"].encode()
                and data[:a].count(b"\n") + 1 == start and data[:b-1].count(b"\n") + 1 == end):
            raise ValueError("citation mismatch")
        tags = set()
        for first, last, labels in ANCHORS.get(name.removeprefix("apps/nemlig-assistant/src/"), []):
            if start <= first and end >= last:
                tags.update(labels)
        if "T" in tags:
            edges.add(name)
        groups.update(tags - {"T"})
        hits.append([name, start, end, "".join(sorted(tags))])
    if len(edges) >= 2:
        groups.add("T")
    return dict(groups="".join(sorted(groups)), hits=hits, unlabeled=sum(not h[3] for h in hits),
                wire_bytes=size)


def fuse(*rankings):
    scores, rows = {}, {}
    for ranking in rankings:
        for i, row in enumerate(ranking, 1):
            key = row["path"], row["start_line"], row["end_line"]
            scores[key] = scores.get(key, 0) + 1 / (60 + i)
            rows[key] = row
    return [rows[k] for k in sorted(scores, key=lambda k: (-scores[k], *k))]


def trial(root, binary, model_dir):
    start = time.perf_counter()
    candidates, file_count = passages(root)
    passage_seconds = time.perf_counter() - start
    report = dict(revision=REV, eligible_files=file_count, passages=len(candidates), queries={})
    baseline = {}
    env = os.environ.copy()
    env["ASTROGRAPH_NO_CACHE"] = "1"
    with subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, env=env) as process:
        initialize(process)
        for query in QUERIES + CONTROLS:
            start = time.perf_counter()
            exact = rpc(process, query, "declarations")
            baseline[query] = list(distinct(exact + rpc(process, query, "lexical")))[:8]
            seconds = time.perf_counter() - start
            report["queries"][query] = {"baseline": dict(score(root, baseline[query]), seconds=seconds)}
        process.stdin.close()
    if process.returncode:
        raise RuntimeError("scan process failed")
    if sum(len(report["queries"][q]["baseline"]["groups"]) < 4 for q in QUERIES) <= len(QUERIES)//2:
        return report
    import numpy as np
    from model2vec_rs import StaticModel
    start = time.perf_counter()
    model = StaticModel.from_pretrained(str(model_dir))
    loaded = time.perf_counter()
    vectors = model.encode([r["path"] + "\n" + r["excerpt"] for r in candidates], normalize=True)
    matrix = np.asarray(vectors, dtype=np.float32)
    report["embedding"] = dict(load_seconds=loaded-start, build_seconds=time.perf_counter()-loaded,
                               passage_build_seconds=passage_seconds,
                               model_bytes=sum(f.stat().st_size for f in model_dir.iterdir() if f.is_file()),
                               vector_bytes=matrix.nbytes, dimensions=matrix.shape[1])
    for query, modes in report["queries"].items():
        start = time.perf_counter()
        vec = np.asarray(model.encode([query], normalize=True), dtype=np.float32)[0]
        similarity = matrix @ vec
        indices = np.argsort(-similarity, kind="stable")
        dense = []
        for row in distinct(candidates[i] for i in indices):
            dense.append(row)
            if len(dense) == 8:
                break
        dense_seconds = time.perf_counter()-start
        modes["dense"] = dict(score(root, dense), seconds=dense_seconds)
        start = time.perf_counter()
        hybrid = fuse(baseline[query], dense)
        merge_seconds = time.perf_counter() - start
        modes["hybrid"] = dict(score(root, hybrid), rank_merge_seconds=merge_seconds)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["repository", "binary", "model_dir"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as archive:
        root = Path(directory).resolve()
        subprocess.run(["git", "-C", args.repository, "archive", REV], stdout=archive, check=True)
        archive.seek(0)
        subprocess.run(["tar", "-xf", "-", "-C", root], stdin=archive, check=True)
        result = trial(root, args.binary.resolve(), args.model_dir.resolve())
    print(json.dumps(result, indent=2))
