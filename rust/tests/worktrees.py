"""Exercise the built stdio server against two linked Git worktrees."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


def git(checkout, *args):
    # Ignore machine-specific signing settings, templates and hooks in the fixture.
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull, "-C", checkout, *args],
                   env=env, check=True, capture_output=True)


def search_results(binary, checkout, query, limits):
    requests = [
        {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {
            "name": "search_code", "arguments": {"query": query, "limit": limit}}}
        for i, limit in enumerate(limits)
    ]
    output = subprocess.run(
        [binary, "serve", "--root", checkout], check=True, timeout=15,
        input="".join(json.dumps(row) + "\n" for row in requests),
        capture_output=True, text=True)
    responses = [json.loads(line) for line in output.stdout.splitlines()]
    results = []
    for request, response in zip(requests, responses, strict=True):
        if response["id"] != request["id"] or response["result"].get("isError"):
            raise AssertionError(response)
        results.append(response["result"])
    return results


def searches(binary, checkout, query, limits):
    return [json.loads(result["content"][0]["text"])
            for result in search_results(binary, checkout, query, limits)]


class WorktreeSearchTests(unittest.TestCase):
    def setUp(self):
        self.binary = Path(sys.argv[1]).resolve()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.left = Path(tmp.name).resolve() / "left"
        self.right = self.left.with_name("right")
        self.left.mkdir()
        git(self.left, "init", "--template=", "-q")
        git(self.left, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--allow-empty", "-qm", "fixture")
        git(self.left, "worktree", "add", "--detach", str(self.right), "HEAD")

    def test_partial_coverage_preserves_hits_and_recovers(self):
        source = self.left / "good.ts"
        gap = self.left / "gap.ts"
        for stage, expected_status, paths in [
            ("empty", "complete", []),
            ("gap", "partial", []),
            ("mixed", "partial", ["good.ts"]),
            ("repaired", "complete", ["good.ts"]),
        ]:
            with self.subTest(stage=stage):
                if stage == "gap":
                    gap.write_bytes(b"\xff")
                elif stage == "mixed":
                    source.write_text("needle")
                elif stage == "repaired":
                    gap.write_text("other")
                result, = search_results(self.binary, self.left, "needle", [10])
                self.assertEqual(result["structuredContent"]["source_coverage"], expected_status)
                content = result["content"]
                self.assertEqual([h["path"] for h in json.loads(content[0]["text"])], paths)
                if expected_status == "partial":
                    self.assertIn("partial", content[1]["text"])

    def test_byte_offsets_select_the_exact_excerpt(self):
        prefix = ("// før 🍐\r\n" * 12).encode()
        excerpt = "// unique 梨\r\n// café".encode()
        path = self.left / "range.ts"
        path.write_bytes(prefix + excerpt)
        hits, = searches(self.binary, self.left, "unique", [1])
        hit, = hits
        self.assertEqual((hit["start_line"], hit["end_line"]), (13, 14))
        start, end = hit["start_byte"], hit["end_byte"]
        self.assertEqual((start, end), (len(prefix), len(prefix + excerpt)))
        self.assertEqual(path.read_bytes()[start:end], hit["excerpt"].encode())
        self.assertEqual(hit["excerpt"].encode(), excerpt)

    def test_checkout_isolation_and_tied_hit_limits(self):
        names = [f"{letter}.ts" for letter in "abcdefghijk"]
        for root, order in [(self.left, reversed(names)), (self.right, names)]:
            for name in order:
                (root / name).write_bytes(f"// needle {root.name}\r\n".encode())
        (self.left / "0-outside.ts").symlink_to(self.right / "a.ts")
        outside_hits, = searches(self.binary, self.left, "right", [10])
        self.assertEqual(outside_hits, [])
        limits = [1, 2, 3, 10, 2]
        for root in [self.left, self.right]:
            for limit, hits in zip(limits, searches(self.binary, root, "needle", limits)):
                with self.subTest(root=root.name, limit=limit):
                    self.assertEqual([h["path"] for h in hits], names[:limit])
                    for hit in hits:
                        self.assertEqual(hit["excerpt"], f"// needle {root.name}\r\n")
        (self.left / "a.ts").unlink()
        for root, expected in [(self.left, names[1:]), (self.right, names[:10])]:
            hits, = searches(self.binary, root, "needle", [10])
            self.assertEqual([h["path"] for h in hits], expected)

    def test_excerpt_size_boundary_counts_utf8_bytes(self):
        prefix = "// boundary 🍐 ".encode()
        for size in [4095, 4096, 4097]:
            with self.subTest(size=size):
                payload = prefix + b"x" * (size - len(prefix))
                (self.left / "budget.ts").write_bytes(payload)
                hits, = searches(self.binary, self.left, "boundary", [1])
                expected = [payload] if size <= 4096 else []
                self.assertEqual([hit["excerpt"].encode() for hit in hits], expected)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
