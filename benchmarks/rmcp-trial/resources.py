"""Measure alternating release processes on one Unix host. RSS is per child."""
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

from compare import Session, fixture


def sample(binary, root):
    started = time.perf_counter_ns()
    with subprocess.Popen(
        [binary, "serve", "--root", root], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=dict(os.environ, ASTROGRAPH_NO_CACHE="1"),
    ) as process:
        try:
            client = Session(process)
            reply = client.initialize("2025-06-18")
            ready = time.perf_counter_ns()
            assert reply["protocolVersion"] == "2025-06-18"
            assert len(client.call("tools/list", {})["result"]["tools"]) == 3
            process.stdin.close()
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                pid, status, usage = os.wait4(process.pid, os.WNOHANG)
                if pid:
                    process.returncode = os.waitstatus_to_exitcode(status)
                    assert process.returncode == 0 and not process.stderr.read()
                    return [(ready - started) / 1e6, usage.ru_maxrss]
                time.sleep(0.005)
            raise TimeoutError("server did not exit after EOF")
        finally:
            if process.returncode is None:
                process.kill()


def main():
    binaries = [Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
    if len(binaries) != 2:
        raise SystemExit("usage: resources.py NATIVE SDK")
    rows = {p: [] for p in binaries}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        fixture(root)
        for round_number in range(11):
            for binary in binaries if round_number % 2 == 0 else reversed(binaries):
                result = sample(binary, root)
                if round_number:
                    rows[binary].append(result)
    for binary, data in rows.items():
        print(json.dumps(dict(binary=binary.name, bytes=binary.stat().st_size,
                              platform=platform.platform(), samples_ms_rss=data,
                              median_ms=statistics.median(row[0] for row in data),
                              median_rss=statistics.median(row[1] for row in data),
                              rss_unit="bytes" if sys.platform == "darwin" else "KiB")))


if __name__ == "__main__":
    main()
