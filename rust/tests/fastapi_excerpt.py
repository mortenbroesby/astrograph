"""Check product excerpt selection against the pinned MIT-licensed FastAPI checkout.

Source is fetched at test time from fastapi/fastapi at FASTAPI_REVISION.
The license is retained in the checkout. The report contains coordinates and
digests only. Line labels come from algorithm-investigation.md; the file order
and original 25–34 / 310-byte handler passage come from the fixed-budget
baseline replay preserved with Astrograph PR #480.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "benchmarks"))
from selected_stdio import Stdio

FASTAPI_REVISION = "a64dfbbd21a445288ff583d58e1f646fe6baf3af"
RESULT_BUDGET = 4500
CASES = (
    ("error exception", ["fastapi/applications.py", "fastapi/exception_handlers.py", "fastapi/encoders.py"],
     "fastapi/exception_handlers.py", 20, 26),
    ("exception_handlers[key]",
     ["fastapi/applications.py", "fastapi/exception_handlers.py", "tests/test_exception_handlers.py"],
     "fastapi/applications.py", 1021, 1032),
)


def git_bytes(root, *args):
    return subprocess.check_output(["git", "-C", root, *args], timeout=20)


def verify(binary, fixture, candidate):
    assert git_bytes(fixture, "rev-parse", "HEAD").decode().strip() == FASTAPI_REVISION
    assert git_bytes(fixture, "rev-parse", "HEAD:LICENSE").decode().strip() == (
        "3e92463e6bd522a2a21e5f0a80d8089d6c4be20d"
    )
    env = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
    with Stdio(binary, fixture, env) as server:
        for query, paths, target, first, last in CASES:
            cli = subprocess.check_output(
                [binary, "search", query, "--root", fixture, "--limit", "3",
                 "--max-result-bytes", str(RESULT_BUDGET)], env=env, timeout=30)
            mcp = server.result("search_code", dict(query=query, limit=3, format="json",
                                                   max_result_bytes=RESULT_BUDGET))
            assert len(cli.rstrip(b"\n")) <= RESULT_BUDGET
            assert len(json.dumps(mcp, ensure_ascii=False, separators=(",", ":")).encode()) <= RESULT_BUDGET
            assert json.loads(cli) == mcp["structuredContent"]
            result = json.loads(cli)
            hits = result["hits"]
            assert result["source_coverage"] == "complete"
            assert [hit["path"] for hit in hits] == paths
            for hit in hits:
                source = git_bytes(fixture, "show", f"HEAD:{hit['path']}")
                assert (fixture / hit["path"]).read_bytes() == source
                assert source[hit["start_byte"]:hit["end_byte"]] == hit["excerpt"].encode()
                lines = source.splitlines(keepends=True)
                assert hit["start_byte"] == sum(map(len, lines[:hit["start_line"] - 1]))
                assert hit["end_byte"] == sum(map(len, lines[:hit["end_line"]]))
                assert hit["end_byte"] - hit["start_byte"] <= 4096
            selected = next(hit for hit in hits if hit["path"] == target)
            source = (fixture / target).read_bytes()
            lines = source.splitlines(keepends=True)
            assert (selected["start_line"], selected["end_line"]) == (first, last)
            assert selected["start_byte"] == sum(map(len, lines[:first - 1]))
            assert selected["end_byte"] == sum(map(len, lines[:last]))
            if first == 20:
                handler = next(node for node in ast.parse(source).body
                               if isinstance(node, ast.AsyncFunctionDef)
                               and node.name == "request_validation_exception_handler")
                assert (handler.lineno, handler.end_lineno) == (first, last)
                assert any(isinstance(node, ast.Return) for node in handler.body)
                assert selected["excerpt"].encode() == b"".join(lines[19:26])
                assert last - first + 1 <= 10
                assert selected["end_byte"] - selected["start_byte"] <= 310
            else:
                assert b"exception_handlers[key]" in lines[1030]
                assignment = next(node for node in ast.walk(ast.parse(source))
                                  if isinstance(node, ast.Assign) and node.lineno == 1031)
                assert isinstance(assignment.targets[0], ast.Subscript)
                assert ast.unparse(assignment.targets[0]) == "exception_handlers[key]"
                assert selected["start_line"] <= assignment.lineno <= selected["end_line"]
            print(json.dumps(dict(candidate=candidate, fixture=FASTAPI_REVISION, query=query,
                                  paths=paths, path=target, first=first, last=last,
                                  start_byte=selected["start_byte"], end_byte=selected["end_byte"],
                                  byte_budget=RESULT_BUDGET,
                                  result="passed",
                                  excerpt_sha256=hashlib.sha256(selected["excerpt"].encode()).hexdigest())))


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
