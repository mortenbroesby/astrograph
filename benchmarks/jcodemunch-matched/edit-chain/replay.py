"""Replay a source-graded, single-file direct-call diff on original JS fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ORIGINAL = """function log() {}
function audit() {}
function charge() {}
function reserve() {}
function notify() {}
function checkout() {
    audit();
    log();
    return charge();
}
function dispatch() {
    return checkout();
}
function shadow(charge) {
    return charge();
}
function unrelated() {
    return log();
}
"""
EDITED = ORIGINAL.replace("    audit();", "    notify();").replace(
    "    return charge();", "    return reserve();", 1).replace("return log();", "return notify();")
SHIFTED = "// unrelated header\n\n" + EDITED


def snapshot(binary, path, source):
    path.write_text(source)
    raw = subprocess.check_output([binary, path], text=True)
    records = json.loads(raw)
    edges = {}
    data = path.read_bytes()
    for row in records:
        caller, role, target = (row[k] for k in ("caller", "role", "target"))
        for field, expected in (("caller", caller), ("call", target), ("target", target)):
            start, end = row[field + "_bytes"]
            assert data[start:end].decode() == expected
            assert row[field + "_line"] == 1 + data[:start].count(b"\n")
        # A caller's single top-level return position can change target. An
        # expression statement has no such identity across edits.
        key = (caller, role, target if role == "statement" else "")
        if key in edges:
            raise ValueError(f"ambiguous call-site identity {key}")
        edges[key] = row
    return edges


def from_entry(edges, entry):
    """Include just the direct-call edges reachable from the selected entry."""
    out = {}
    seen = set()
    remaining = [entry]
    while remaining:
        caller = remaining.pop()
        if caller in seen:
            continue
        seen.add(caller)
        for key, row in edges.items():
            if row["caller"] == caller:
                out[key] = row
                remaining.append(row["target"])
    return out


def changes(before, after):
    result = []
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        if old is None:
            kind = "added"
        elif new is None:
            kind = "removed"
        elif old["target"] != new["target"]:
            kind = "redirected"
        else:
            continue
        result.append(dict(kind=kind, before=old, after=new))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "checkout.js"
        before, after, shifted = [snapshot(args.binary.resolve(), path, version)
                                  for version in (ORIGINAL, EDITED, SHIFTED)]
    # Independently labelled line, caller and target. The identically named
    # parameter in shadow must never resolve to the top-level declaration.
    expected = [(7, "checkout", "audit"), (8, "checkout", "log"),
                (9, "checkout", "charge"), (12, "dispatch", "checkout"),
                (18, "unrelated", "log")]
    assert sorted((e["call_line"], e["caller"], e["target"]) for e in before.values()) == expected
    expected[0] = (7, "checkout", "notify")
    expected[2] = (9, "checkout", "reserve")
    expected[4] = (18, "unrelated", "notify")
    assert sorted((e["call_line"], e["caller"], e["target"]) for e in after.values()) == expected
    assert {key: (row["call_line"] + 2, row["target_line"] + 2) for key, row in after.items()} == {
        key: (row["call_line"], row["target_line"]) for key, row in shifted.items()}
    before, after, shifted = [from_entry(edges, "dispatch") for edges in (before, after, shifted)]
    assert len(before) == len(after) == len(shifted) == 4
    delta = changes(before, after)
    assert [(r["kind"], (r["before"] or {}).get("target"), (r["after"] or {}).get("target"))
            for r in delta] == [("redirected", "charge", "reserve"),
                                ("removed", "audit", None), ("added", None, "notify")]
    assert changes(after, shifted) == []
    hashes = {name: hashlib.sha256(source.encode()).hexdigest() for name, source in
              [("before", ORIGINAL), ("after", EDITED), ("shifted", SHIFTED)]}
    print(json.dumps(dict(path="checkout.js", entry="dispatch", source_sha256=hashes,
                          edit=delta, header_shift=[], verified_snapshots=3), indent=2))


if __name__ == "__main__":
    main()
