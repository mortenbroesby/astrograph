"""Run the frozen selected-source acceptance scenario through a real stdio server."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from mcp_client import initialize

from selected_source import Read, Selection, run_selected_source


class Stdio:
    def __init__(self, binary, root, env=None):
        self.process = subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True, encoding="utf-8", env=env)

    def __enter__(self):
        initialize(self.process)
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        try:
            if self.process.wait(timeout=10):
                raise RuntimeError("server exited unsuccessfully")
        finally:
            self.process.stdout.close()

    def result(self, tool, args):
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": tool, "arguments": args}}
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        reply = json.loads(self.process.stdout.readline())
        if "error" in reply or reply["result"].get("isError"):
            raise ValueError(reply)
        return reply["result"]

    def call(self, tool, args):
        return json.loads(self.result(tool, args)["content"][0]["text"])

    def lookup(self, name):
        rows = self.call("search_code", {"mode": "selections", "query": name})
        return [Selection(row["path"], row["start_byte"], row["end_byte"], row["handle"])
                for row in rows]

    def read(self, handle):
        row = self.call("read_selected", {"handle": handle})
        return Read(row["status"], row.get("path"), row.get("start_byte"), row.get("end_byte"),
                    row["excerpt"].encode() if "excerpt" in row else None)


def check(binary, env):
    run_selected_source(lambda root: Stdio(binary, root, env))
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        (root / "one.ts").write_text("function price() { return 7 }", encoding="utf-8")
        with Stdio(binary, root, env) as first, Stdio(binary, root, env) as second:
            original, = first.lookup("price")
            second.lookup("price")
            assert second.read(original.handle) == Read("stale")
            for _ in range(32):
                first.lookup("price")
            assert first.read(original.handle) == Read("stale")
            newest, = first.lookup("price")
            (root / ".ignore").write_text("one.ts\n", encoding="utf-8")
            assert first.read(newest.handle) == Read("stale")


if __name__ == "__main__":
    binary = Path(sys.argv[1]).resolve()
    env = os.environ.copy()
    env.pop("ASTROGRAPH_CACHE_DIR", None)
    check(binary, dict(env, ASTROGRAPH_NO_CACHE="1"))
    with TemporaryDirectory() as cache:
        check(binary, dict(env, ASTROGRAPH_CACHE_DIR=cache, ASTROGRAPH_NO_CACHE="0"))
        assert (Path(cache) / "declarations-v1.sqlite3").is_file()
    print("Selected-source scenario passed in scan and persistent modes")
