"""Negative controls for claims made from projector retrieval evidence."""
import hashlib
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


REPLAY = (Path(__file__).resolve().parents[1] / "benchmarks" / "frontend-lab"
          / "behavior-trace" / "replay.py")


def load_replay():
    spec = importlib.util.spec_from_file_location("projector_replay", REPLAY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProjectorTraceTests(unittest.TestCase):
    def test_negative_evidence_is_structured_and_requires_a_rejection(self):
        replay = load_replay()
        output = io.StringIO()
        with redirect_stdout(output):
            replay.negative_evidence("sibling", ["Distance"], "retrieve the distance declaration")
        self.assertEqual(json.loads(output.getvalue()), {
            "kind": "negative_control", "control": "sibling",
            "rejected": True, "observed": ["Distance"],
            "missing_operation": "retrieve the distance declaration",
        })
        with self.assertRaises(AssertionError):
            replay.negative_evidence("sibling", [], "retrieve the distance declaration")

    def test_artifact_trace_requires_construction_and_persistence(self):
        replay = load_replay()
        lines = ["function runBenchmark() {", "  const report = render(rows);",
                 "  writeFile(path, report);", "}"]
        data = "\n".join(lines).encode()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

        def cite(text):
            excerpt = text.encode()
            lo = data.index(excerpt)
            hi = lo + len(excerpt)
            return dict(path="runner.ts", start_byte=lo, end_byte=hi,
                        start_line=1 + data[:lo].count(b"\n"),
                        end_line=1 + data[:hi - 1].count(b"\n"), excerpt=text)

        build, write = map(cite, lines[1:3])
        labels = [(name, "runner.ts", blob, row["start_line"], row["end_line"],
                   row["start_byte"], row["end_byte"])
                  for name, row in [("construction", build), ("persistence", write)]]
        with tempfile.TemporaryDirectory() as tmp, patch.object(replay, "labels", return_value=labels):
            root = Path(tmp)
            (root / "runner.ts").write_bytes(data)
            self.assertEqual(replay.grade(root, [cite("runBenchmark")], False),
                             ["construction", "persistence"])
            self.assertEqual(replay.grade(root, [build], False), ["persistence"])
            self.assertEqual(replay.grade(root, [build, write], False), [])
            self.assertEqual(replay.grade(root, [cite("\n".join(lines[1:3]))], False), [])

    def test_only_current_bytes_at_the_labeled_export_count(self):
        replay = load_replay()
        first = "function near() { return '梨'; }"
        second = "function far() { return 'π'; }"
        data = (first + "\r\n" + second).encode()
        start = len(first.encode()) + 2
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        label = ("feedback", "game.ts", blob, 2, 2, start, len(data))
        good = dict(path="game.ts", start_byte=start, end_byte=len(data),
                    start_line=2, end_line=2, excerpt=second)
        sibling = dict(path="game.ts", start_byte=0, end_byte=start - 2,
                       start_line=1, end_line=1, excerpt=first)
        with tempfile.TemporaryDirectory() as tmp, patch.object(replay, "labels", return_value=[label]):
            root = Path(tmp)
            source = root / "game.ts"
            source.write_bytes(data)
            self.assertEqual([], replay.grade(root, [good], False))
            for rows in ([], [sibling], [dict(good, start_byte=start - 1)],
                         [dict(good, start_line=1)], [dict(good, excerpt=first)]):
                with self.subTest(rows=rows):
                    self.assertIn("feedback", replay.grade(root, rows, False))
            source.write_bytes(data + b"// modified after lookup")
            self.assertIn("feedback", replay.grade(root, [good], False))


if __name__ == "__main__":
    unittest.main()
