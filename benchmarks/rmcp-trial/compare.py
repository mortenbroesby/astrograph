"""Compare release executables through stdio on an original two-file fixture."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading


LIB = "export function trialMarker() { return 'cedar'; }\r\n"
MAIN = "import { trialMarker as localMarker } from './lib';\nexport function evaluateTrial() { return localMarker(); }\n"
VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "2099-01-01")


def fixture(root):
    (root / "lib.ts").write_bytes(LIB.encode())
    (root / "main.ts").write_bytes(MAIN.encode())


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


class Session:
    def __init__(self, process):
        self.process = process
        self.responses = queue.Queue()
        self.lines = 0
        self.ident = 0
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.process.stdout:
            self.lines += 1
            self.responses.put(line)
        self.responses.put(None)

    def send(self, message):
        self.process.stdin.write(compact(dict(jsonrpc="2.0", **message)) + b"\n")
        self.process.stdin.flush()

    def call(self, method, params):
        self.ident += 1
        self.send(dict(id=self.ident, method=method, params=params))
        line = self.responses.get(timeout=10)
        assert line is not None, f"EOF before {method}"
        message = json.loads(line)
        assert message.pop("id") == self.ident and message.pop("jsonrpc") == "2.0"
        return message

    def tool(self, tool_name, **arguments):
        return self.call("tools/call", dict(name=tool_name, arguments=arguments))

    def initialize(self, version):
        reply = self.call("initialize", dict(protocolVersion=version, capabilities={},
                          clientInfo={"name": "trial", "version": "1"}))
        self.send(dict(method="notifications/initialized"))
        return reply["result"]


@contextmanager
def session(binary, root, cache=None):
    environment = dict(os.environ, ASTROGRAPH_NO_CACHE="1")
    if cache is not None:
        environment.update(ASTROGRAPH_NO_CACHE="0", ASTROGRAPH_CACHE_DIR=str(cache))
    with tempfile.TemporaryFile() as stderr, subprocess.Popen(
        [binary, "serve", "--root", str(root)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=stderr, env=environment,
    ) as process:
        client = Session(process)
        try:
            yield client
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            client.reader.join(timeout=5)
            stderr.seek(0)
            assert process.returncode == 0 and not stderr.read(), "unexpected exit or stderr"
            assert client.lines == client.ident, "unsolicited stdout"


def exercise(binary, root):
    fixture(root)
    out = {}
    for version in VERSIONS:
        with session(binary, root) as client:
            out[version] = client.initialize(version)["protocolVersion"]
    with session(binary, root) as client:
        client.initialize("2025-06-18")
        tools = client.call("tools/list", {})["result"]["tools"]
        out["schemas"] = {tool["name"]: tool for tool in tools}
        out["ping"] = client.call("ping", {})
        for label, arguments in {
            "default": {}, "compact": {"format": "compact"}, "tight": {"max_result_bytes": 320},
            "invalid-budget": {"max_result_bytes": 319}, "blank": {"query": " "},
            "extra": {"unexpected": True}, "overflow": {"limit": 11}, "empty": {"query": "zzzAbsent"},
            "occurrences": {"mode": "occurrences", "path": "lib.ts"},
            "explicit-null": {"max_result_bytes": None},
            "compact-budget": {"format": "compact", "max_result_bytes": 320},
            "bad-glob": {"include": "["}, "overlong-query": {"query": "x" * 513},
        }.items():
            out[label] = client.tool("search_code", **({"query": "trialMarker"} | arguments))
        boundary = 470  # Captured from the pinned native fixture before SDK comparison.
        for label, budget in [("exact-fit", boundary), ("one-under", boundary - 1)]:
            out[label] = client.tool("search_code", query="trialMarker", max_result_bytes=budget)
        client.send(dict(method="notifications/cancelled", params={"requestId": 12345, "reason": "completed"}))
        out["after-cancellation"] = client.call("ping", {})
        for label, tool, args in [
            ("unknown", "unknown", {}), ("follow", "follow_import", {"name": "localMarker", "path": "main.ts"}),
            ("invalid-handle", "read_selected", {"handle": "unknown"}),
        ]:
            out[label] = client.tool(tool, **args)
        selection = client.tool("search_code", query="trialMarker", mode="selections")["result"]
        hits = json.loads(selection["content"][0]["text"])
        handle = hits[0].pop("handle")
        out["selected"] = dict(hits=hits, coverage=selection.get("structuredContent"))
        out["read"] = client.tool("read_selected", handle=handle)
        (root / "lib.ts").write_bytes(LIB.replace("cedar", "elm").encode())
        out["stale"] = client.tool("read_selected", handle=handle)
    (root / "broken.ts").write_bytes(b"function (")
    with session(binary, root) as client:
        client.initialize("2025-06-18")
        out["partial"] = client.tool("search_code", query="trialMarker", mode="declarations")
    (root / "broken.ts").unlink()
    with tempfile.TemporaryDirectory() as cache:
        with session(binary, root, cache) as client:
            client.initialize("2025-06-18")
            client.tool("search_code", query="trialMarker", mode="declarations")
        out["warmup"] = (Path(cache) / "declarations-v1.sqlite3").is_file()
    return out


def check_native(out):
    frozen = json.loads(Path(__file__).with_name("native-contract.json").read_text(encoding="utf-8"))
    assert out == frozen, sorted(k for k in set(frozen) | set(out) if out.get(k) != frozen.get(k))
    assert len(compact(out["default"]["result"])) == 470
    assert out["warmup"], "native warmup produced no persistent database"
    assert set(out["schemas"]) == {"search_code", "follow_import", "read_selected"}
    assert [out[v] for v in VERSIONS] == [*VERSIONS[:-1], "2025-11-25"]
    assert out["default"]["result"]["structuredContent"]["source_coverage"] == "complete"
    assert "cedar" in out["follow"]["result"]["content"][0]["text"]
    assert out["partial"]["result"]["structuredContent"]["source_coverage"] == "partial"
    assert out["compact"]["result"]["content"][0]["text"].startswith("#MUNCH/1 ")
    assert out["default"] == out["exact-fit"]
    assert out["one-under"]["result"]["structuredContent"]["budget_truncated"]
    assert len(compact(out["tight"]["result"])) <= 320
    for key in ("invalid-budget", "blank", "overflow", "unknown"):
        assert out[key]["error"]["code"] == -32602, key
    assert json.loads(out["stale"]["result"]["content"][0]["text"]) == {"status": "stale"}
    hit = json.loads(out["read"]["result"]["content"][0]["text"])
    assert hit["status"] == "current" and LIB.encode()[hit["start_byte"]:hit["end_byte"]] == hit["excerpt"].encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-trial", action="store_true", help="assert the recorded compatibility profile")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        native = exercise(args.native.resolve(strict=True), root)
        sdk = exercise(args.sdk.resolve(strict=True), root)
    check_native(native)
    changes = sorted(k for k in native if native[k] != sdk[k])
    evidence = {"different": changes, "native": native, "sdk": sdk}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    if args.verify_trial:
        expected = ["explicit-null", "extra", "invalid-budget", "schemas"]
        assert changes == expected, (changes, expected)
        assert sdk["explicit-null"] == sdk["default"]
        assert sdk["extra"]["error"]["code"] == sdk["invalid-budget"]["error"]["code"] == -32602
        for name in native["schemas"]:
            a, b = native["schemas"][name], sdk["schemas"][name]
            assert a["annotations"] == b["annotations"] and a["description"] == b["description"]
            assert a["inputSchema"]["required"] == b["inputSchema"]["required"]
    print("Compared", len(native), "observations. Differing observations:", changes)


if __name__ == "__main__":
    main()
