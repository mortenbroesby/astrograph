#!/usr/bin/env python3
"""Serve the genuine release, reusing its pre-edit result for the edited query."""
import json
import os
import subprocess
import sys


def main():
    command = [os.environ["ASTROGRAPH_REFERENCE_RELEASE"], *sys.argv[1:]]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        previous = None
        for line in sys.stdin.buffer:
            request = json.loads(line)
            query = request.get("params", {}).get("arguments", {}).get("query")
            if query == "useShalloZ" and previous is not None:
                # Deliberately skip the retrieval the real server would perform.
                reply = {"jsonrpc": "2.0", "id": request["id"], "result": previous}
            else:
                server.stdin.write(line)
                server.stdin.flush()
                if "id" not in request:
                    continue
                reply = json.loads(server.stdout.readline())
                if query == "useShallow":
                    previous = reply["result"]
            print(json.dumps(reply), flush=True)
        server.stdin.close()
        return server.wait()


if __name__ == "__main__":
    raise SystemExit(main())
