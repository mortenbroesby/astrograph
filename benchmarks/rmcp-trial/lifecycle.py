"""Observe recovery and EOF behavior on native and SDK transports."""
import json
import subprocess
import sys
import tempfile
import os
import queue

from compare import Session
from pathlib import Path


def probe(binary, root, payload):
    try:
        run = subprocess.run([binary, "serve", "--root", root], input=payload,
                             capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    replies = []
    for line in run.stdout.splitlines():
        message = json.loads(line)
        replies.append([message.get("id"), message.get("error", {}).get("code"), "result" in message])
    return {"code": run.returncode, "replies": replies, "stderr": bool(run.stderr)}


def cancellation_race(binary, root):
    with subprocess.Popen([binary, "serve", "--root", root], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=dict(os.environ, ASTROGRAPH_NO_CACHE="1")) as process:
        try:
            client = Session(process)
            client.initialize("2025-06-18")
            client.send(dict(id=2, method="tools/call", params={"name": "search_code",
                             "arguments": {"query": "raceMarker"}}))
            client.send(dict(method="notifications/cancelled", params={"requestId": 2}))
            client.send(dict(id=3, method="ping", params={}))
            observed = {}
            while 3 not in observed:
                reply = json.loads(client.responses.get(timeout=5))
                observed[reply["id"]] = reply.get("error", {}).get("code", "result")
            process.stdin.close()
            process.wait(timeout=5)
            client.reader.join(timeout=5)
            while True:
                try:
                    line = client.responses.get_nowait()
                except queue.Empty:
                    break
                if line is not None:
                    reply = json.loads(line)
                    observed[reply["id"]] = reply.get("error", {}).get("code", "result")
            return {"replies": observed, "exit": process.returncode}
        finally:
            if process.poll() is None:
                process.kill()


def observe(binary, root):
    init = b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","clientInfo":{"name":"probe","version":"1"},"capabilities":{}}}\n'
    notify = b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
    ping = b'{"jsonrpc":"2.0","id":2,"method":"ping"}\n'
    replies = {label: probe(binary, root, data) for label, data in [
        ("empty-eof", b""), ("pre-init-ping", ping),
        ("bad-json-then-init", b"{broken\n" + init + notify + ping),
        ("pipelined-eof", init + notify + ping),
    ]}

    replies["cancel-after-send"] = cancellation_race(binary, root)
    invalid = subprocess.run([binary, "serve", "--root", "relative"], capture_output=True, timeout=5)
    replies["bad-root"] = dict(code=invalid.returncode, stdout=bool(invalid.stdout), stderr=bool(invalid.stderr))
    return replies


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for index in range(100):
            (Path(folder) / f"module{index}.ts").write_text("export const raceMarker = 1;\n")
        native, sdk = [observe(Path(arg).resolve(strict=True), folder) for arg in sys.argv[1:]]
    assert native["empty-eof"] == {"code": 0, "replies": [], "stderr": False}
    assert native["pre-init-ping"] == {"code": 0, "replies": [[2, None, True]], "stderr": False}
    assert native["bad-root"] == {"code": 2, "stdout": False, "stderr": True}
    assert native["cancel-after-send"]["replies"] == {2: "result", 3: "result"}
    assert native["bad-json-then-init"]["replies"] == [[None, -32700, False], [1, None, True], [2, None, True]]
    print(json.dumps({"native": native, "sdk": sdk}))
    for result in (native, sdk):
        assert not any(row.get("timeout") for row in result.values()), result
        assert result["pipelined-eof"] == {"code": 0, "replies": [[1, None, True], [2, None, True]], "stderr": False}
        assert result["cancel-after-send"]["exit"] == 0 and result["cancel-after-send"]["replies"][3] == "result"
