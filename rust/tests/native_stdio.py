"""Exercise a release binary through native argv and pipes from a Unicode checkout."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from stdio_contract import check_contract


SOURCE = 'const greeting = "café";\r\nexport const priceCalculator = "🍐";\r\n'.encode()
RELATIVE_SOURCE = Path("src") / "café.tsx"
RESULT_BUDGET = 1024
# SHA-256 of canonical JSON for the native contract at integration base 963c9093.
PRIOR_ORACLE_SHA256 = "d73bccaafa191f14d5a92fa702c4dde6246afc1b861dd221de131c81c90f3c0d"
ORACLE_PATH = Path(__file__).resolve().parents[2] / "benchmarks/rmcp-trial/native-contract.json"


def assert_additive_caller_schema(candidate):
    schemas = dict(candidate["schemas"])
    caller = schemas.pop("get_call_hierarchy", {})
    assert caller.get("name") == "get_call_hierarchy", "caller schema missing"
    previous = dict(candidate, schemas=schemas)
    encoded = json.dumps(previous, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(encoded).hexdigest() == PRIOR_ORACLE_SHA256, "historical stdio oracle changed"


def compact_size(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


def assert_exact_hit(hit, root):
    assert Path(hit["path"]) == RELATIVE_SOURCE
    source = (root / RELATIVE_SOURCE).read_bytes()
    start, end = hit["start_byte"], hit["end_byte"]
    assert (start, end) == (0, len(SOURCE))
    assert (hit["start_line"], hit["end_line"]) == (1, 2)
    assert source[start:end] == hit["excerpt"].encode()
    assert hit["excerpt"].encode() == SOURCE


def main(binary):
    binary = binary.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="astrograph native checkout é ") as directory:
        root = Path(directory).resolve()
        (root / ".git").mkdir()
        source_path = root / RELATIVE_SOURCE
        source_path.parent.mkdir()
        source_path.write_bytes(SOURCE)
        environment = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
        requests = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
             "capabilities": {}, "clientInfo": {"name": "native-test", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/call", "params": {"name": "search_code", "arguments": {
                "query": "price calculator", "limit": 1, "max_result_bytes": RESULT_BUDGET}}},
        ]
        payload = "".join(json.dumps(dict(jsonrpc="2.0", **msg)) + "\n" for msg in requests)
        process = subprocess.run(
            [binary, "serve", "--root", root], input=payload.encode(), capture_output=True,
            check=True, env=environment, timeout=30,
        )
        assert not process.stderr, process.stderr
        initialized, response = map(json.loads, process.stdout.splitlines())
        assert (initialized["id"], response["id"]) == (1, 2)
        assert initialized["result"]["protocolVersion"] == "2025-06-18"
        result = response["result"]
        assert result.get("isError") is not True, result
        assert compact_size(result) <= RESULT_BUDGET
        hits = json.loads(result["content"][0]["text"])
        assert result["structuredContent"] == {"source_coverage": "complete", "hits": hits}
        assert len(hits) == 1
        assert_exact_hit(hits[0], root)

        for field, replacement in [
            ("start_byte", hits[0]["start_byte"] + 1),
            ("excerpt", hits[0]["excerpt"].replace("🍐", "pear")),
        ]:
            wrong = dict(hits[0])
            wrong[field] = replacement
            try:
                assert_exact_hit(wrong, root)
            except AssertionError:
                pass
            else:
                raise AssertionError(f"source oracle accepted wrong {field}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} RELEASE_BINARY")
    binary = Path(sys.argv[1])
    main(binary)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
    import unittest
    import test_call_hierarchy
    test_call_hierarchy.BINARY = binary.resolve(strict=True)
    callers = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(test_call_hierarchy))
    if not callers.wasSuccessful():
        raise SystemExit(1)
    check_contract(binary)
    print("Native release stdio and caller scenarios passed")
