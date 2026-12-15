"""Change only an untouched shipping fixture and verify the clock condition."""

import os
import sys
from pathlib import Path


def change(folder, mode):
    path = folder / "domestic.ts"
    original = b"export function quote() { return 17; }\n"
    if (
        mode not in ("normal", "restore")
        or path.is_symlink()
        or path.read_bytes() != original
    ):
        raise ValueError("Expected a new shipping fixture and normal or restore")
    before = path.stat()
    after = original.replace(b"17", b"29")
    path.write_bytes(after)
    if mode == "restore":
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    if path.read_bytes() != after or (
        path.stat().st_mtime_ns == before.st_mtime_ns
    ) != (mode == "restore"):
        raise RuntimeError(
            "Invalid trial. Check file contents and timestamp precision."
        )


if __name__ == "__main__":
    change(Path(sys.argv[1]), sys.argv[2])
