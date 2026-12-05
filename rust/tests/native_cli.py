"""Exercise the public one-shot CLI through the installed executable."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main(executable):
    with tempfile.TemporaryDirectory(prefix="astrograph CLI ") as temporary:
        root = Path(temporary)
        (root / ".git").mkdir()
        source = b"import { calculate as total } from './math';\r\ntotal();\r\n"
        (root / "view.ts").write_bytes(source)
        (root / "math.ts").write_bytes(b"export function calculate() { return 42; }\n")

        def run(*args):
            result = subprocess.run([executable, *args], cwd=root, capture_output=True,
                                    check=True, timeout=30)
            assert not result.stderr, result.stderr
            return json.loads(result.stdout)

        search = run("search", "total")
        assert search["source_coverage"] == "complete", search
        assert any(hit["path"] == "view.ts" for hit in search["hits"]), search

        matches = run("occurrences", "view.ts", "total")
        assert matches["source_coverage"] == "complete", matches
        assert len(matches["hits"]) == 2, matches
        for hit in matches["hits"]:
            assert hit["path"] == "view.ts", hit
            excerpt = source[hit["start_byte"]:hit["end_byte"]]
            assert hit["excerpt"].encode() == excerpt and b"total" in excerpt, hit

        follow = run("follow-import", "view.ts", "total")
        assert follow["status"] == "resolved", follow
        assert follow["destination"]["path"] == "math.ts", follow
        assert "function calculate" in follow["destination"]["excerpt"], follow

        ranged = run("read-source", "view.ts", "2", "2")
        assert ranged == dict(status="current", path="view.ts", start_line=2, end_line=2,
                              start_byte=46, end_byte=56, excerpt="total();\r\n"), ranged

        dash = root / "-checkout"
        dash.mkdir()
        (dash / ".git").mkdir()
        (dash / "-literal.rs").write_bytes(b"// --help\n")
        ranged = run("read-source", "--root", "-checkout", "--", "-literal.rs", "1", "1")
        assert ranged["excerpt"] == "// --help\n", ranged
        matches = run("occurrences", "--root", "-checkout", "--", "-literal.rs", "--help")
        assert matches["hits"][0]["path"] == "-literal.rs", matches
        assert run("search", "--root=-checkout", "--", "--help")["hits"]

        for command in ("search", "occurrences", "follow-import", "read-source"):
            help_result = subprocess.run([executable, command, "--help"], capture_output=True)
            assert help_result.returncode == 0 and b"Usage:" in help_result.stdout, help_result
        for args, diagnostic in [
            (["search", "total", "--limit", "0"], b"invalid value"),
            (["search", "total", "--limit", "11"], b"invalid value"),
            (["search", "total", "--limit", "1.5"], b"invalid value"),
            (["search", "total", "--max-result-bytes", "4294967296"], b"invalid value"),
            (["search", "total", "--max-result-bytes", "319"], b"invalid value"),
            (["read-source", "view.ts", "no", "2"], b"invalid value"),
            (["read-source", "view.ts", "1"], b"required arguments"),
            (["read-source", "view.ts", "1", "2", "extra"], b"unexpected argument"),
            (["search", "total", "--unknown"], b"unexpected argument"),
        ]:
            result = subprocess.run([executable, *args], cwd=root, capture_output=True)
            assert result.returncode == 2 and not result.stdout, result
            assert diagnostic in result.stderr, result.stderr
        print("PASS direct retrieval commands, typed limits, diagnostics, dash roots and literals")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
