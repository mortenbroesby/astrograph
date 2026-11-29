"""Identify the checkout, platform and binaries used by a trial run."""
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def binary(path):
    data = Path(path).read_bytes()
    return {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


print(json.dumps({
    "checkout": command("git", "rev-parse", "HEAD"),
    "tracked_changes": command("git", "status", "--porcelain", "--untracked-files=no"),
    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "platform": platform.platform(),
    "machine": platform.machine(),
    "rustc": command("rustc", "--version"),
    "python": platform.python_version(),
    "github": {key: os.environ.get(key) for key in (
        "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SERVER_URL", "GITHUB_REPOSITORY",
        "GITHUB_SHA", "RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion")},
    "native": binary(sys.argv[1]),
    "sdk": binary(sys.argv[2]),
}, indent=2))
