"""Exercise the native CLI; optionally compare a second, predecessor executable."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


# Frozen with the pre-clap native CLI at b5db3adf3627cfeda8cdd5c51c5d1026b22c1aee.
# Replay this script against that executable to verify the transcript. Version is tested
# independently because it changes with release preparation. stderr is a
# presence bit so diagnostic wording may follow the parser.
PREDECESSOR_ARGV_SHA256 = "6406f2d604be1844f32e297c9e3d486ae4045fe09f2a5ae09182f906dea356a5"


def argv_digest(results):
    rows = [(result.returncode, result.stdout.decode("utf-8"), bool(result.stderr))
            for result in results]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def main(executable, predecessor=None):
    with tempfile.TemporaryDirectory(prefix="astrograph CLI café ") as temporary:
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

        hyphen_root = root / "-checkout"
        hyphen_root.mkdir()
        (hyphen_root / "known.rs").write_text("fn unique_needle() {}\n")
        assert run("search", "unique_needle", "--root", "-checkout")["hits"][0]["path"] == "known.rs"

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

        # Freeze the public parser boundary; diagnostics may use clap's wording.
        def invoke(binary, args):
            return subprocess.run([binary, *args], cwd=root, capture_output=True,
                                  input=b"", timeout=30)

        requests = []

        def equivalent(args, expected):
            result = invoke(executable, args)
            requests.append(args)
            assert result.returncode == 0 and not result.stderr, (args, result)
            assert result.stdout == expected, (args, result.stdout, expected)

        (root / "bounds.rs").write_text("// capneedle\n" * 12)
        for index in range(12):
            (root / f"bound_{index:02}.rs").write_text("// capneedle\n")
        for command in [["search"], ["occurrences", "bounds.rs"]]:
            args = [*command, "capneedle"]
            default = invoke(executable, args)
            assert default.returncode == 0 and not default.stderr, default
            assert len(json.loads(default.stdout)["hits"]) == 5, default
            requests.append(args)
            equivalent([*command, "--limit", "5", "capneedle"], default.stdout)
            for limit in [1, 10]:
                args = [*command, "capneedle", "--limit", str(limit)]
                result = invoke(executable, args)
                assert result.returncode == 0 and not result.stderr, result
                assert len(json.loads(result.stdout)["hits"]) == limit, result
                requests.append(args)

        default_search = invoke(executable, ["search", "total"]).stdout
        for args in [
            ["search", "--limit", "5", "total"],
            ["search", "total", "--limit", "10", "--limit", "5"],
            ["search", "--root", "missing", "total", "--root", root],
            ["search", "total", "--"],
        ]:
            equivalent(args, default_search)
        one_hit = invoke(executable, ["search", "total", "--limit", "1"]).stdout
        equivalent(["search", "--limit", "2", "total", "--limit", "1"], one_hit)
        equivalent(["search", "total", "--limit", "+1"], one_hit)
        equivalent(["search", "total", "--max-result-bytes", "4294967295"], default_search)
        bounded = invoke(executable, ["occurrences", "view.ts", "total",
                                      "--max-result-bytes", "320"]).stdout
        assert len(bounded.rstrip(b"\n")) <= 320, bounded
        equivalent(["occurrences", "--max-result-bytes", "9999", "view.ts",
                    "--max-result-bytes", "320", "total"], bounded)
        equivalent(["search", "unique_needle", "--root", "-checkout"],
                   invoke(executable, ["search", "unique_needle", "--root", hyphen_root]).stdout)
        help_text = invoke(executable, ["--help"]).stdout
        assert help_text.startswith(b"Usage: astrograph"), help_text
        for command in ["search", "occurrences", "follow-import"]:
            for flag in ["-h", "--help"]:
                equivalent([command, flag], help_text)
        version = invoke(executable, ["--version"])
        assert version.returncode == 0 and version.stdout.startswith(b"astrograph "), version
        assert not version.stderr, version
        requests.extend([["--version"], ["--help"], ["serve", "--root", root]])
        serve = invoke(executable, requests[-1])
        assert serve.returncode == 0 and not serve.stdout and not serve.stderr, serve

        # All tokens after the separator are literal, including option names.
        (root / "-literal.ts").write_text("// --help --limit --root --limit=1 -hh\n")
        for literal in ["--help", "--limit", "--root", "--limit=1", "-hh"]:
            args = ["occurrences", "--", "-literal.ts", literal]
            literal_result = run(*args)
            assert len(literal_result["hits"]) == 1, literal_result
            requests.append(args)

        invalid = [
            ["search"], ["search", "total", "extra"], ["search", ""],
            ["search", "total", "--unknown"], ["occurrences", "view.ts"],
            ["search", "total", "--limit=1"], ["search", "-hh"], ["search", "-"],
            ["search", "total", "--root=."],
            ["search", "total", "--max-result-bytes=320"], ["search", "-hhelp"],
            ["follow-import", "view.ts"],
            ["follow-import", "view.ts", "total", "--limit", "1"],
        ]
        for option, values in [("--limit", ["0", "11", "-1", "abc", "4294967296"]),
                               ("--max-result-bytes", ["0", "319", "-1", "abc", "4294967296"])]:
            invalid.append(["search", "total", option])
            invalid.extend(["search", "total", option, value] for value in values)
            invalid.append(["search", option, "0", "total", option, "1"])
            invalid.append(["search", option, "5", "total", option, "0"])
        invalid.extend([["search", "total", "--root"],
                        ["search", "--limit", "0", "total", "--help"]])
        for args in invalid:
            result = invoke(executable, args)
            assert result.returncode == 2 and not result.stdout and result.stderr, (args, result)
        requests.extend(invalid)
        requests.extend([["search", "total"], ["occurrences", "view.ts", "total"],
                         ["follow-import", "view.ts", "total"],
                         ["follow-import", "view.ts", "missing"]])

        for name in ("--", "--help", "--limit=1"):
            literal_root = root / name
            literal_root.mkdir()
            (literal_root / "known.rs").write_text("fn unique_needle() {}\n")
            equivalent(["search", "unique_needle", "--root", name],
                       invoke(executable, ["search", "unique_needle", "--root", literal_root]).stdout)

        frozen_requests = [args for args in requests if args != ["--version"]]
        digest = argv_digest(invoke(executable, args) for args in frozen_requests)
        assert digest == PREDECESSOR_ARGV_SHA256, (
            "prior CLI transcript differs", len(frozen_requests), digest
        )
        print(f"Frozen predecessor CLI transcript matched: {len(frozen_requests)} invocations, sha256 {digest}.")

        if os.name == "posix":
            odd_root = os.fsencode(root) + b"/checkout-\xff"
            try:
                os.mkdir(odd_root)
            except OSError as error:
                print(f"Non-UTF-8 root unsupported by this filesystem: {error}")
            else:
                with open(odd_root + b"/known.rs", "wb") as source_file:
                    source_file.write(b"fn unique_needle() {}\n")
                args = ["search", "unique_needle", "--root", odd_root]
                result = invoke(executable, args)
                assert result.returncode == 0 and not result.stderr, result
                assert json.loads(result.stdout)["hits"][0]["path"] == "known.rs", result
                requests.append(args)
                print("Non-UTF-8 root passed.")

        if predecessor:
            for args in requests:
                previous, candidate = [invoke(binary, args) for binary in (predecessor, executable)]
                assert (previous.returncode, previous.stdout) == (candidate.returncode, candidate.stdout), (
                    args, previous, candidate)
                assert bool(previous.stderr) == bool(candidate.stderr), (args, previous, candidate)
            print(f"Predecessor comparison passed: {len(requests)} invocations (exit, stdout, stderr channel).")

        follow = run("follow-import", "view.ts", "total")
        assert follow["status"] == "resolved", follow
        assert follow["destination"]["path"] == "math.ts", follow
        assert "function calculate" in follow["destination"]["excerpt"], follow


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True),
         Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) > 2 else None)
