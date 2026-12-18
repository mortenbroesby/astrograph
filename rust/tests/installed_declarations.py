"""Exercise the installed binary under the native job's network sandbox."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from stdio_contract import session


# Extension, enclosing prefix, exact excerpt, enclosing suffix, public owner.
JS = "function probe() { return 17; }"
JSX = "function probe() { return <span />; }"
CASES = [
    ("js", "", JS, "", None),
    ("jsx", "", JSX, "", None),
    ("ts", "", "function probe(): number { return 17; }", "", None),
    ("tsx", "", JSX, "", None),
    ("py", "", "def probe():\r\n    return 17", "", None),
    ("cs", "class Box { ", "public int probe() { return 17; }", " }", "Box"),
    ("rs", "struct Box;\r\nimpl Box { ", "fn probe(&self) -> u8 { 17 }", " }", "Box"),
    ("zig", "const Box = struct { ", "pub fn probe() u8 { return 17; }", " };", "Box"),
]


def check(hit, expected):
    for key, value in expected.items():
        assert hit.get(key) == value, (key, hit, expected)


def challenge(hit, label):
    for key, wrong in (("parent", "Decoy"), ("start_byte", hit["start_byte"] + 1)):
        try:
            check({**hit, key: wrong}, label)
        except AssertionError:
            print("Rejected incorrect", key)
        else:
            raise AssertionError(key)


def replay(binary, root, cache):
    def cli(*args, cache_dir=None):
        env = os.environ.copy()
        if cache_dir is not None:
            env["ASTROGRAPH_CACHE_DIR"] = str(cache_dir)
        return json.loads(subprocess.check_output([binary, *args, "--root", root], env=env))

    for name in ("tree-sitter-javascript.dylib", "grammars/tree-sitter-c-sharp.dylib",
                 "queries/highlights.scm", "node_modules/tree-sitter-typescript/package.json"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"invalid local grammar")

    expected = {}
    for ext, prefix, excerpt, suffix, parent in CASES:
        path = "control." + ext
        prefix = ("#" if ext == "py" else "//") + " blå 📦\r\n" + prefix
        (root / path).write_bytes((prefix + excerpt + suffix + "\r\n").encode())
        expected[path] = dict(path=path, parent=parent, excerpt=excerpt,
                              start_byte=len(prefix.encode()), end_byte=len((prefix + excerpt).encode()),
                              start_line=1 + prefix.count("\n"), end_line=1 + (prefix + excerpt).count("\n"))

    with session(binary, root, cache) as client:
        client.initialize("2025-06-18")

        def lookup(path):
            result = cli("find-declaration", path, "probe")
            reply = client.tool("find_declaration", path=path, name="probe")["result"]
            assert json.loads(reply["content"][0]["text"]) == result
            return result

        for path, label in expected.items():
            result = lookup(path)
            assert result["status"] == "resolved" and result["source_coverage"] == "complete", result
            hit, = result["hits"]
            check(hit, label)
            if path == "control.cs":
                challenge(hit, label)
            print(path, hit["start_byte"], hit["end_byte"], hit.get("parent"))

        preparation_cache = cache.parent / "preparation-cache"
        for written, reused in ((len(expected), 0), (0, len(expected))):
            receipt = cli("prepare-index", cache_dir=preparation_cache)
            assert receipt["status"] == "complete" and receipt["unprepared"] == 0, receipt
            assert (receipt["written"], receipt["reused"]) == (written, reused), receipt
            print("Prepared", written, "reused", reused)

        (root / "control.js").write_bytes(b"function broken( {\r\n")
        invalid = lookup("control.js")
        assert invalid["status"] == "unresolved" and invalid["source_coverage"] == "partial", invalid
        assert invalid["reason"] == "unparsable declaration source" and invalid["hits"] == []
        (root / "README.md").write_bytes(b"still readable\r\n")
        assert cli("read-source", "README.md", "1", "1", "--include", "*.md")["excerpt"] == "still readable\r\n"
        print("Malformed source unresolved, plain text readable")


if __name__ == "__main__":
    executable = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        checkout = home / "checkout"
        checkout.mkdir()
        os.environ.update(HOME=str(home), ASTROGRAPH_CACHE_DIR=str(home / "cache"), ASTROGRAPH_NO_CACHE="0")
        os.chdir(checkout)
        replay(executable, checkout, home / "cache")
