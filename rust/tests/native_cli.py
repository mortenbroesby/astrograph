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


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
