"""Retain and verify only corpus objects needed to check the recorded snippets offline."""
import base64
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .capture import PROTOCOL
from .workflow import expansion_spans


def oid(kind, data):
    return hashlib.sha1(f"{kind} {len(data)}\0".encode() + data).hexdigest()


def tree_entries(data):
    while data:
        mode_name, rest = data.split(b"\0", 1)
        mode, name = mode_name.split(b" ", 1)
        if len(rest) < 20:
            raise ValueError("truncated Git tree")
        yield name.decode(), (mode, rest[:20].hex())
        data = rest[20:]


def resolve(path, read):
    key = PROTOCOL["tree"]
    for name in path.split("/"):
        entries = dict(tree_entries(read("tree", key)))
        if name not in entries:
            raise ValueError("path absent from frozen tree")
        mode, key = entries[name]
    if mode not in (b"100644", b"100755"):
        raise ValueError("expected a regular source file")
    return read("blob", key)


def source_bytes(objects, path):
    def read(kind, key):
        raw = base64.b64decode(objects[key], validate=True)
        if oid(kind, raw) != key:
            raise ValueError("Git object digest mismatch")
        return raw
    return resolve(path, read)


def build(repo, record):
    paths = {"src/vanilla.ts", "src/react/shallow.ts", "src/vanilla/shallow.ts", "LICENSE"}
    for attempt in record["attempts"]:
        for event in attempt["events"]:
            if event["stage"] == "source-read":
                paths.add(event["path"])
            if event["stage"] == "native-expansion" and "query_context" in event:
                data = base64.b64decode(event["query_context"]["base64"])
                paths.update(path for path, _, _, _ in expansion_spans(data))
    objects = {}

    def read(kind, key):
        raw = subprocess.check_output(["git", "-C", str(repo), "cat-file", kind, key])
        objects[key] = base64.b64encode(raw).decode("ascii")
        return raw
    for path in sorted(paths):
        resolve(path, read)
    return objects


if __name__ == "__main__":
    repo, record, out = map(Path, sys.argv[1:])
    out.write_text(json.dumps(build(repo, json.loads(record.read_bytes())), sort_keys=True, indent=2) + "\n")
