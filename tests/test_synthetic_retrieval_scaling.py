import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SUITE = Path(__file__).resolve().parents[1] / "benchmarks/local-index/scaling"
RUN = SUITE / "measure.py"
RECORD = SUITE / "intel-macos.jsonl"


class SyntheticScalingTests(unittest.TestCase):
    def rows(self):
        return [json.loads(line) for line in RECORD.read_bytes().splitlines()]

    def replay(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            return subprocess.run([sys.executable, "-B", str(RUN), "replay", str(path)],
                                  capture_output=True, text=True, timeout=30)

    def test_replay_and_dimensions(self):
        rows = self.rows()
        result = self.replay(rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.replay(rows).stdout)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["shapes"]), 5)
        self.assertEqual(len(rows), 41)
        self.assertEqual(sorted({row["shape"]["file_count"] for row in rows[1:]
                                 if row["shape"]["total_bytes"] == 32768}), [8, 32, 128])
        self.assertEqual(sorted({row["shape"]["total_bytes"] for row in rows[1:]
                                 if row["shape"]["file_count"] == 32}), [8192, 32768, 131072])
        self.assertTrue(all(stage["valid_pairs"] == 4 for shape in report["shapes"].values()
                            for stage in shape.values()))

    def test_wrong_faster_answer_excludes_entire_pair(self):
        rows = self.rows()
        sample = rows[1]["attempts"][1]
        response = json.loads(sample["response"])
        part = response["result"]["content"][0]
        hits = json.loads(part["text"])
        hits[0]["start_byte"] += 1
        part["text"] = json.dumps(hits)
        sample["response"] = json.dumps(response)
        sample["response_sha256"] = hashlib.sha256(sample["response"].encode()).hexdigest()
        for field in sample["seconds"]:
            sample["seconds"][field] = 0.0
        result = self.replay(rows)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["excluded"], [["8x4096", 1, "off"]])
        self.assertEqual(report["shapes"]["8x4096"]["cold"]["valid_pairs"], 3)

    def test_missing_and_malformed_evidence(self):
        for mutation in ("shape", "row", "phase", "hash", "unit", "counter", "elapsed", "diagnostic"):
            with self.subTest(mutation=mutation):
                rows = self.rows()
                sample = rows[1]["attempts"][0]
                if mutation == "shape":
                    rows[1]["tree"] = "different"
                elif mutation == "row":
                    rows.pop()
                elif mutation == "phase":
                    rows[1]["attempts"].pop()
                elif mutation == "hash":
                    sample["response_sha256"] = "0" * 64
                elif mutation == "unit":
                    sample["resources"]["rss_byte_multiplier"] = 1024
                elif mutation == "elapsed":
                    sample["seconds"]["eligible"] = 0.0
                elif mutation == "diagnostic":
                    sample["diagnostics"] = ["astrograph declarations parsed=8 reused=0"]
                else:
                    sample["counts"]["parsed"] = 0
                self.assertEqual(self.replay(rows).returncode, 2)

    def test_missing_diagnostic_is_reported_as_unknown(self):
        rows = self.rows()
        sample = next(row for row in rows[1:] if row["condition"] == "on")["attempts"][0]
        sample["diagnostics"] = []
        sample["counts"] = {"parsed": None, "reused": None,
                            "reason": "missing or ambiguous diagnostic"}
        result = self.replay(rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        cold = json.loads(result.stdout)["shapes"]["8x4096"]["cold"]
        self.assertEqual(cold["diagnostics_on_missing"], 1)
        self.assertIn(None, cold["diagnostics_on_parsed"])

    def test_rehashed_coordinate_type_must_be_integer(self):
        for field, wrong in [("start_byte", 7.0), ("start_line", True)]:
            with self.subTest(field=field):
                rows = self.rows()
                sample = rows[1]["attempts"][0]
                reply = json.loads(sample["response"])
                part = reply["result"]["content"][0]
                hits = json.loads(part["text"])
                hits[0][field] = wrong
                part["text"] = json.dumps(hits)
                sample["response"] = json.dumps(reply)
                sample["response_sha256"] = hashlib.sha256(sample["response"].encode()).hexdigest()
                self.assertEqual(self.replay(rows).returncode, 1)
