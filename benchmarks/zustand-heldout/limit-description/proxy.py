"""Forward synchronous Astrograph stdio. Both conditions use identical framing."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

DESCRIPTION = "Number of results to return, from 1 to 10. Defaults to 5."


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def inventory(raw, arm):
    data = json.loads(raw)
    tools = data["result"]["tools"]
    search, = [tool for tool in tools if tool["name"] == "search_code"]
    field = search["inputSchema"]["properties"]["limit"]
    if field != {"type": "integer", "minimum": 1, "maximum": 10, "default": 5}:
        raise ValueError("unexpected upstream limit schema")
    before = hashlib.sha256(canonical(tools)).hexdigest()
    if arm == "candidate":
        field["description"] = DESCRIPTION
    after = hashlib.sha256(canonical(tools)).hexdigest()
    return canonical(data) + b"\n", {"before": before, "after": after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=["control", "candidate"])
    parser.add_argument("receipt", type=Path)
    parser.add_argument("executable")
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    with subprocess.Popen([args.executable, *args.arguments], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        for request in sys.stdin.buffer:
            message = json.loads(request)
            child.stdin.write(request)
            child.stdin.flush()
            if "id" not in message:
                continue
            result = child.stdout.readline()
            if not result:
                raise ValueError("server exited before response")
            if message.get("method") == "tools/list":
                result, receipt = inventory(result, args.arm)
                with args.receipt.open("ab") as output:
                    output.write(canonical(receipt) + b"\n")
            sys.stdout.buffer.write(result)
            sys.stdout.buffer.flush()
        child.stdin.close()
    return child.returncode


if __name__ == "__main__":
    raise SystemExit(main())
