"""Score a frozen declaration trial against a built local Astrograph binary."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp_client import initialize

HERE = Path(__file__).resolve().parent


def measure(reply, case, root, budget, mode):
    result = reply["result"]
    size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
    if size > budget or result.get("isError"):
        raise ValueError(f"bad tool result for {case['id']}")
    hits = json.loads(result["content"][0]["text"])
    expected = {path: (name, marker) for path, name, marker in case["definitions"]}
    recovered = set()
    for hit in hits:
        path = hit["path"]
        source = (root / path).read_bytes()
        start, end = hit["start_byte"], hit["end_byte"]
        excerpt = hit["excerpt"].encode()
        if not (0 <= start < end <= len(source) and source[start:end] == excerpt):
            raise ValueError(f"wrong citation bytes for {path}")
        if (hit["start_line"], hit["end_line"]) != (source[:start].count(b"\n") + 1,
                                                   source[:end - 1].count(b"\n") + 1):
            raise ValueError(f"wrong line coordinates for {path}")
        if path in expected:
            name, marker = expected[path]
            if f"function {name}(".encode() in excerpt and marker.encode() in excerpt:
                if mode == "declarations":
                    decl = source[source.index(b"function "):].rstrip(b"\r\n")
                    if excerpt not in (decl, b"export " + decl):
                        raise ValueError(f"expected an exact declaration span for {path}")
                recovered.add(path)
    extra = len(hits) - len(recovered)
    coverage = result["structuredContent"]["source_coverage"]
    passed = recovered == expected.keys() and extra == 0
    if mode == "declarations" and (not passed or coverage != "partial"):
        raise ValueError(f"{case['id']}: recovered {sorted(recovered)}, extra {extra}, coverage {coverage}")
    return dict(case=case["id"], result_bytes=size, required=len(expected), recovered=len(recovered),
                extra=extra, coverage=coverage, passed=passed)


def run(binary, mode, oracle, root):
    results = []
    with subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, encoding="utf-8") as server:
        initialize(server)
        for i, case in enumerate(oracle["cases"]):
            if case.get("edit"):
                path = root / "picker.ts"
                path.write_bytes(path.read_bytes().replace(b"selectPear", b"commitPear"))
            args = dict(query=case["query"], mode=mode, limit=oracle["limit"], max_result_bytes=oracle["budget"])
            req = dict(jsonrpc="2.0", id=i, method="tools/call", params=dict(name="search_code", arguments=args))
            server.stdin.write(json.dumps(req) + "\n")
            server.stdin.flush()
            reply = json.loads(server.stdout.readline())
            if reply.get("id") != i:
                raise ValueError("wrong response ID")
            results.append(measure(reply, case, root, oracle["budget"], mode))
        server.stdin.close()
    if server.returncode:
        raise ValueError(f"server exited {server.returncode}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    oracle = json.loads((HERE / "oracle.json").read_text())
    output = {}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("lexical", "declarations"):
            root = Path(tmp).resolve() / mode
            shutil.copytree(HERE / "fixture", root)
            output[mode] = run(args.binary.resolve(), mode, oracle, root)
    print(json.dumps(output, indent=2))
