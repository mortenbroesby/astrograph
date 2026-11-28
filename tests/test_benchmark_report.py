import json
from pathlib import Path
import sys
import tempfile
import shutil
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.report import ROOT, summarize


class ReportTests(unittest.TestCase):
    def test_failed_citation_consumes_calls_even_if_record_claims_success(self):
        questions = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text())}
        rows = json.loads((ROOT / "runs/native-pilot.json").read_text())
        failed = next(row for row in rows if row["status"] == "failed")
        passed = next(row for row in rows if row["id"] == failed["id"] and
                      row["client"] == failed["client"] and row["status"] == "passed")
        failed["status"] = "passed"
        only_failure, = summarize([failed], questions)
        self.assertIsNone(only_failure["observed_calls_per_grounded_answer"])
        mixed, = summarize([passed, failed], questions)
        self.assertEqual(mixed["grounded_answers"], 1)
        self.assertEqual(mixed["observed_calls_per_grounded_answer"],
                         len(passed["tool_calls"]) + len(failed["tool_calls"]))

    def test_changed_source_invalidates_measurement(self):
        questions = {q["id"]: q for q in json.loads((ROOT / "questions.json").read_text())}
        rows = json.loads((ROOT / "runs/native-pilot.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "corpora"
            shutil.copytree(ROOT / "corpora", corpus)
            (corpus / "tiny/price.ts").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                summarize(rows, questions, corpus)
