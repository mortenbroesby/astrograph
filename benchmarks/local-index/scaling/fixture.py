"""Deterministic byte fixtures for the two corpus dimensions."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE / "manifest.json").read_bytes())


def files(shape):
    count = shape["file_count"]
    width = shape["bytes_per_file"]
    assert count * width == shape["total_bytes"]
    for index in range(count):
        if index == 0:
            name, line = "anchor.ts", MANIFEST["anchor_line"]
        else:
            name = f"noise{index-1:03}.ts"
            line = MANIFEST["distractor_line_template"].replace("{index:03}", f"{index-1:03}")
        prefix = line.encode() + b"//"
        if len(prefix) >= width:
            raise ValueError("fixture does not fit the requested byte budget")
        yield name, prefix + b"x" * (width - 1 - len(prefix)) + b"\n"


def identity(shape):
    entries = [(name, hashlib.sha256(data).hexdigest()) for name, data in files(shape)]
    return hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()


def roster():
    for shape in MANIFEST["shapes"]:
        for pair in range(1, MANIFEST["repetitions_per_shape"] + 1):
            conditions = ("off", "on") if pair % 2 else ("on", "off")
            for condition in conditions:
                yield shape, pair, condition
