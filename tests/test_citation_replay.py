import copy
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import replay


class CitationReplayTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((replay.ROOT / "runs/targeted-read.json").read_text())

    def rejects(self, mutate):
        rows = copy.deepcopy(self.rows)
        mutate(rows)
        with self.assertRaises(ValueError):
            replay.score(rows)

    def test_reference_results_repeat(self):
        self.assertEqual(replay.score(self.rows), replay.score(self.rows))
        self.assertEqual([r["status"] for r in replay.score(self.rows)], ["passed", "passed"])

    def test_missing_question(self):
        self.rejects(lambda rows: rows.pop())

    def test_duplicate_question(self):
        self.rejects(lambda rows: rows.append(rows[0]))

    def test_false_quote(self):
        self.rejects(lambda rows: rows[0].update(excerpt="  return units * 4;"))

    def test_wrong_answer(self):
        self.rejects(lambda rows: rows[0].update(answer="4"))

    def test_stale_reference(self):
        self.rejects(lambda rows: rows[0].update(revision="stale"))

    def test_real_but_irrelevant_citation(self):
        self.rejects(lambda rows: rows[0].update(start=1, end=1,
                    excerpt="// Test case with a multibyte marker: 🍐"))

    def test_boolean_is_not_a_line(self):
        self.rejects(lambda rows: rows[0].update(start=True))

    def test_skip_cannot_pass(self):
        self.rejects(lambda rows: rows[0].update(status="skipped"))

    def test_wrong_file(self):
        self.rejects(lambda rows: rows[1].update(path="other/src/hash.ts"))

    def test_all_sources_are_verified_before_answers(self):
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory() as root:
            corpus = Path(root) / "corpora"
            shutil.copytree(replay.ROOT / "corpora", corpus)
            with (corpus / "astrograph/src/hash.ts").open("a") as out:
                out.write("// stale\n")
            rows = copy.deepcopy(self.rows)
            rows[0]["answer"] = "wrong"
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                replay.score(rows, corpus=corpus)

    def test_modified_source_invalidates_pinned_corpus(self):
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory() as root:
            corpus = Path(root) / "corpora"
            shutil.copytree(replay.ROOT / "corpora", corpus)
            with (corpus / "tiny/price.ts").open("a") as out:
                out.write("// edit\n")
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                replay.score(self.rows, corpus=corpus)
    def test_native_citations_agree_with_recorded_verdicts(self):
        rows = json.loads((replay.ROOT / "runs/native-pilot.json").read_text())
        labels = {q["id"]: q for q in json.loads((replay.ROOT / "questions.json").read_text())}
        expected = {(client, task, n) for client in ("codex", "copilot")
                    for task in labels for n in (1, 2, 3)}
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({(r["client"], r["id"], r["trial"]) for r in rows}, expected)
        for row in rows:
            with self.subTest(client=row["client"], task=row["id"], trial=row["trial"]):
                answer = dict(row["response"], id=row["id"], revision=row["revision"], status="answered")
                try:
                    replay.check_question(labels[row["id"]], answer, replay.ROOT / "corpora")
                    actual = "passed"
                except ValueError:
                    actual = "failed"
                self.assertEqual(actual, row["status"])
