import json
from pathlib import Path
import sys
import unittest
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.full_corpus import LABEL, extract_corpus, score


class FullCorpusTests(unittest.TestCase):
    def setUp(self):
        self.answer = {
            "answer": "input.content integrity sha256",
            "citations": [
                {"path": "src/hash.ts", "start": 27, "end": 28,
                 "excerpt": '    case "integrity":\n      return "sha256";'},
                {"path": "src/parser/shared.ts", "start": 104, "end": 104,
                 "excerpt": '    integrityHash: hashString(input.content, "integrity"),'},
            ],
        }

    def test_complete_historical_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = extract_corpus(LABEL, Path(tmp))
            self.assertEqual(sum(p.is_file() for p in workspace.rglob("*")), 693)
            self.assertFalse((workspace / ".git").exists())

    def test_both_hops(self):
        score(LABEL, self.answer)

    def test_recorded_outcomes_replay_on_pinned_source(self):
        path = Path(__file__).resolve().parents[1] / "benchmarks/runs/full-corpus-integrity.json"
        rows = json.loads(path.read_text())
        self.assertCountEqual([(r["client"], r["trial"]) for r in rows],
                              [(c, t) for c in ("codex", "copilot") for t in (1, 2, 3)])
        for row in rows:
            with self.subTest(client=row["client"], trial=row["trial"]):
                for key in ("id", "revision", "tree"):
                    self.assertEqual(row[key], LABEL[key])
                if row["process_status"] == "unavailable":
                    self.assertEqual(row["status"], "unavailable")
                elif row["process_status"] != 0 or "response" not in row:
                    self.assertEqual(row["status"], "failed")
                else:
                    try:
                        score(LABEL, row["response"])
                    except ValueError:
                        self.assertEqual(row["status"], "failed")
                    else:
                        self.assertEqual(row["status"], "passed")

    def test_partial_duplicate_and_distractor(self):
        first, second = self.answer["citations"]
        adjacent = dict(second, start=103, end=103,
                        excerpt='    contentHash: hashString(input.content, "content_fingerprint"),')
        for citations in ([first], [first, first], [first, adjacent]):
            with self.subTest(citations=citations), self.assertRaises(ValueError):
                score(LABEL, dict(self.answer, citations=citations))
