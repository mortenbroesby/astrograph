"""Compare two release binaries through follow_import on identical TSX bytes."""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selected_stdio import Stdio


def compare(root, binaries, cases):
    with ExitStack() as stack:
        servers = [stack.enter_context(Stdio(binary, root, dict(os.environ, ASTROGRAPH_NO_CACHE="1")))
                   for binary in binaries]
        for label, path, name, line, expected in cases:
            timings = [[], []]
            statuses = [set(), set()]
            source = (root / path).read_bytes().splitlines(keepends=True)
            for i in range(12):
                for arm in ((0, 1) if i % 2 == 0 else (1, 0)):
                    start = perf_counter_ns()
                    result = servers[arm].call("follow_import", dict(path=path, name=name, use_line=line))
                    elapsed = (perf_counter_ns() - start) / 1e6
                    if i >= 2:
                        timings[arm].append(elapsed)
                    status = result["status"]
                    assert status in {"resolved", "unresolved"}
                    statuses[arm].add(status)
                    if status == "unresolved":
                        # Only the historical baseline may miss the two known binding gains.
                        baseline_miss = arm == 0 and label in {"sibling/imported", "unrelated property"}
                        assert expected is None or baseline_miss, (label, arm, result)
                        continue
                    assert expected, (label, arm, result)
                    target, import_line, first, last = expected
                    for key, file, begin, end in [
                        ("use_site", path, line, line), ("import", path, import_line, import_line),
                        ("destination", target, first, last),
                    ]:
                        ep = result[key]
                        assert (ep["path"], ep["start_line"], ep["end_line"]) == (file, begin, end)
                        data = (root / file).read_bytes()
                        assert data[ep["start_byte"]:ep["end_byte"]] == ep["excerpt"].encode()
                    use = result["use_site"]
                    assert source[line-1].count(name.encode()) == 1
                    assert use["start_byte"] == sum(map(len, source[:line-1])) + source[line-1].index(name.encode())
                    assert use["excerpt"] == name
                    assert result["import"]["excerpt"].encode() == source[import_line-1].strip()
                    dest = (root / target).read_bytes().splitlines(keepends=True)[first-1:last]
                    assert result["destination"]["excerpt"].encode() == b"".join(dest).strip().removeprefix(b"export ")
            assert all(len(status) == 1 for status in statuses)
            print(label, "link" if expected else "decline", *[next(iter(s)) for s in statuses],
                  *[round(median(t), 3) for t in timings], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline", "candidate", "fixture_root"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    binaries = [args.baseline.resolve(), args.candidate.resolve()]
    for demo, name, line, imp, first, last, before, after in [
        ("browser-instrument", "toggleStep", 210, 8, 6, 10, "pattern", "single-press-pattern"),
        ("lunar-lander", "useFlight", 49, 3, 20, 117, "use-flight", "use-paused-restart-flight"),
    ]:
        for version, module in [("original", before), ("edited", after)]:
            prefix = f"demos/{demo}/"
            compare(args.fixture_root / demo / version, binaries, [
                (demo + "/" + version, prefix + "index.tsx", name, line,
                 (prefix + module + ".ts", imp, first, last))])
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        (root / ".git").mkdir()
        imp = "import { change as flip } from './state';"
        handler = "function A() { return <button onClick={flip}/> }"
        sibling = "function B({flip}) {"
        local = "  return <button onClick={flip}/> }"
        target = ("state.ts", 2, 1, 1)
        (root / target[0]).write_text("export function change() {}")
        def fixture(name, lines):
            (root / name).write_bytes(("\r\n".join(["// café", *lines]) + "\r\n").encode())
        fixture("Control.tsx", [imp, handler])
        fixture("Siblings.tsx", [imp, handler, sibling, local])
        fixture("Property.tsx", [imp, handler, "const obj = { flip: 1 };"])
        fixture("Double.tsx", [imp, "function A() { flip(); flip(); }"])
        fixture("Type.tsx", [imp.replace("import {", "import type {"), handler])
        compare(root, binaries, [
            ("simple alias", "Control.tsx", "flip", 3, target),
            ("sibling/imported", "Siblings.tsx", "flip", 3, target),
            ("sibling/shadowed", "Siblings.tsx", "flip", 5, None),
            ("unrelated property", "Property.tsx", "flip", 3, target),
            ("ambiguous line", "Double.tsx", "flip", 3, None),
            ("type-only import", "Type.tsx", "flip", 3, None)])
        (root / "after.ts").write_text("export function change() { return 2 }")
        for binary in binaries:
            fixture("Control.tsx", [imp, handler])
            with Stdio(binary, root) as server:
                for module in ("state", "after"):
                    fixture("Control.tsx", [imp.replace("./state", "./" + module), handler])
                    reply = server.call("follow_import", dict(path="Control.tsx", name="flip", use_line=3))
                    dest = reply["destination"]
                    assert dest["path"] == module + ".ts"
                    assert dest["excerpt"] == (root / dest["path"]).read_text().removeprefix("export ")
        print("live edit: both followed the new destination", flush=True)
        fixture("Control.tsx", [imp, handler])
        fixture("Broken.tsx", [imp, handler, "function broken("])
        for binary in binaries:
            with Stdio(binary, root) as server:
                try:
                    server.call("follow_import", dict(path="Broken.tsx", name="flip", use_line=3))
                except ValueError as exc:
                    reply = exc.args[0]["result"]
                    assert reply["isError"] and "unsupported or invalid import source" in reply["content"][0]["text"]
                else:
                    raise AssertionError("malformed file should report a tool error")
        print("malformed source: both returned the expected diagnostic", flush=True)
        (root / "state.js").write_text("export function change() {}")
        compare(root, binaries, [("competing module", "Control.tsx", "flip", 3, None)])


if __name__ == "__main__":
    main()
