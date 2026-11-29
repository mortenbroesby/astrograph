import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from benchmarks import measurement_replay as historical

PROGRAM = historical.ROOT / "compare_journeys.py"
PILOT = historical.ROOT / "runs/native-pilot.json"


class CompareJourneys(unittest.TestCase):
    def run_gate(self, *args, code):
        process = subprocess.run([sys.executable, "-B", str(PROGRAM), *map(str, args)],
                                 text=True, capture_output=True, timeout=20)
        self.assertEqual(process.returncode, code, process.stderr + process.stdout[:200])
        return json.loads(process.stdout)

    def test_wrong_path_lowers_rate_but_loses_a_pass(self):
        report = self.run_gate("--control", "cheaper-wrong-path", code=1)
        group = next(g for g in report["groups"] if g["client"] == "codex" and g["question"] == "tiny-unit-price")
        self.assertEqual(group["baseline"]["seconds_per_grounded_success"], 21.2)
        self.assertEqual(group["candidate"]["seconds_per_grounded_success"], 15.9)
        self.assertEqual(group["joint_passes"], 2)
        self.assertEqual(report["losses"], [["codex", "tiny-unit-price", 1]])
        self.assertEqual(self.run_gate(code=0)["decision"], "no-regression")

    def test_lost_pass_offset_by_new_pass(self):
        report = self.run_gate("--control", "swap-grades", code=1)
        self.assertEqual(report["losses"], [["copilot", "original-integrity-digest", 1]])
        self.assertEqual(report["gains"], [["copilot", "original-integrity-digest", 2]])

    def test_read_only_missing_failure_control(self):
        report = self.run_gate("--control", "omit-failure", code=2)
        self.assertIn("missing", report["reason"])

    def test_external_candidate_is_rescored_and_missing_cost_is_unknown(self):
        rows = json.loads(PILOT.read_bytes())
        selected = [r for r in rows if r["client"] == "codex" and r["id"] == "tiny-unit-price"]
        selected[0]["elapsed_seconds"] = None
        selected[0]["native_usage"] = None
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "candidate.json"
            candidate.write_text(json.dumps(rows))
            report = self.run_gate("--candidate", candidate, code=0)
            group = next(g for g in report["groups"] if g["client"] == "codex" and g["question"] == "tiny-unit-price")
            self.assertEqual(group["candidate"]["grounded_successes"], 3)
            self.assertIsNone(group["candidate"]["seconds_per_grounded_success"])
            self.assertIsNone(group["candidate"]["tokens_per_grounded_success"])
            self.assertEqual(group["candidate"]["missing"]["seconds"], "incomplete numerator")
            self.assertEqual(report["mode"], "independent artifacts")
            self.assertFalse(report["performance_claim_eligible"])
            for row in selected:
                row["response"]["path"] = "wrong.ts"
                row["status"] = "failed"
            candidate.write_text(json.dumps(rows))
            report = self.run_gate("--candidate", candidate, code=1)
            group = next(g for g in report["groups"] if g["client"] == "codex" and g["question"] == "tiny-unit-price")
            self.assertEqual(group["candidate"]["missing"]["tokens"], "zero grounded successes")
            self.assertEqual(group["joint_passes"], 0)

    def test_external_forged_grade_duplicate_and_incompatible_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            for case, expected in (("grade", "saved verdict"), ("duplicate", "duplicate"),
                                   ("settings", "incompatible"), ("oracle", "unexpected field")):
                with self.subTest(case=case):
                    rows = json.loads(PILOT.read_bytes())
                    if case == "grade":
                        rows[0]["response"]["path"] = "wrong.ts"
                    elif case == "duplicate":
                        rows.append(rows[0])
                    elif case == "settings":
                        rows[0]["version"] = "other"
                    else:
                        rows[0]["scorer_revision"] = "changed"
                    path.write_text(json.dumps(rows))
                    self.assertIn(expected, self.run_gate("--candidate", path, code=2)["reason"])

    def test_optional_usage_subsets_preserve_known_total(self):
        for subset in ("cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens"):
            with self.subTest(subset=subset), tempfile.TemporaryDirectory() as directory:
                rows = json.loads(PILOT.read_bytes())
                row = next(r for r in rows if r["client"] == "codex" and r["id"] == "tiny-unit-price")
                expected = row["native_usage"]["input_tokens"] + row["native_usage"]["output_tokens"]
                del row["native_usage"][subset]
                path = Path(directory) / "candidate.json"
                path.write_text(json.dumps(rows))
                report = self.run_gate("--candidate", path, code=0)
                pair = next(p for p in report["pairs"] if p["identity"] == ["codex", "tiny-unit-price", row["trial"]])
                usage = pair["candidate"]["normalized_tokens"]
                self.assertEqual(usage["total"], expected)
                field = {"cached_input_tokens": "cache_read_input", "cache_write_input_tokens": "cache_write_input", "reasoning_output_tokens": "reasoning_output"}[subset]
                self.assertIsNone(usage[field])
                if subset == "cached_input_tokens":
                    self.assertIsNone(usage["uncached_input"])

    def test_missing_or_invalid_tool_calls_rejected_with_missing_timing(self):
        for invalid in (None, "invalid"):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as directory:
                rows = json.loads(PILOT.read_bytes())
                rows[0]["elapsed_seconds"] = None
                if invalid is None:
                    del rows[0]["tool_calls"]
                else:
                    rows[0]["tool_calls"] = invalid
                path = Path(directory) / "candidate.json"
                path.write_text(json.dumps(rows))
                self.assertIn("tool_calls", self.run_gate("--candidate", path, code=2)["reason"])

    def test_report_requires_verdict_pins_and_groups_to_match_raw_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            original = historical.replay_all()
            path.write_text(json.dumps(original))
            self.run_gate("--candidate-report", path, code=0)
            for field in ("groups", "attempts", "pins", "schema_version"):
                with self.subTest(field=field):
                    forged = dict(original, **{field: {}})
                    path.write_text(json.dumps(forged))
                    self.assertIn(field, self.run_gate("--candidate-report", path, code=2)["reason"])

    def test_required_cost_unknown_and_replayed_measurement(self):
        self.run_gate("--require", "seconds", code=0)
        report = self.run_gate("--require", "tokens", code=2)
        self.assertEqual(report["required_costs"], ["tokens"])
        self.assertTrue(any(gap.get("client") == "copilot" for gap in report["cost_gaps"]))
        self.run_gate("--require", "tokens", "--control", "cheaper-wrong-path", code=1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            rows = json.loads(PILOT.read_bytes())
            rows[0]["elapsed_seconds"] += 1
            path.write_text(json.dumps(rows))
            report = self.run_gate("--candidate", path, "--require", "seconds", code=2)
            self.assertIn("matched host", report["cost_gaps"][0]["reason"])

    def test_private_nested_usage_tool_calls_and_file_errors_never_reach_cli_streams(self):
        sentinel = "PRIVATE_DIAGNOSTIC_SENTINEL"
        cases = [
            ("copilot", "native_usage", {"unexpected_debug_text": sentinel}),
            ("copilot", "native_usage", {"tokenDetails": {sentinel: {"tokenCount": 3}}}),
            ("copilot", "native_usage", {"tokenDetails": {"output": {"tokenCount": 3, "debug": sentinel}}}),
            ("copilot", "native_usage", {"totalNanoAiu": sentinel}),
            ("copilot", "native_usage", {"totalPremiumRequestCost": True}),
            ("copilot", "native_usage", {"tokenDetails": {"input": {"tokenCount": -1}}}),
            ("codex", "native_usage", {sentinel: 123}),
            ("codex", "native_usage", {"cached_input_tokens": sentinel}),
            ("codex", "tool_calls", [{"name": "command_execution", "ok": True, "stderr": sentinel}]),
            ("copilot", "tool_calls", [{"name": sentinel}]),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / sentinel
            for client, field, payload in cases + [(None, None, None)]:
                with self.subTest(client=client, field=field, payload=payload):
                    if client is None:
                        path.unlink()
                    else:
                        rows = json.loads(PILOT.read_bytes())
                        next(row for row in rows if row["client"] == client)[field] = payload
                        path.write_text(json.dumps(rows))
                    proc = subprocess.run([sys.executable, "-B", str(PROGRAM), "--candidate", str(path)],
                                          capture_output=True, text=True, timeout=20)
                    self.assertNotIn(sentinel, proc.stdout + proc.stderr)
                    self.assertEqual(proc.returncode, 2)
                    self.assertEqual(json.loads(proc.stdout)["decision"], "incomparable")

    def test_partial_copilot_usage_remains_unknown(self):
        rows = json.loads(PILOT.read_bytes())
        row = next(r for r in rows if r["client"] == "copilot")
        row["native_usage"] = {"tokenDetails": {"input": {"tokenCount": 12}, "output": None},
                               "totalPremiumRequestCost": None}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            path.write_text(json.dumps(rows))
            report = self.run_gate("--candidate", path, code=0)
            pair = next(p for p in report["pairs"] if p["identity"] == [row["client"], row["id"], row["trial"]])
            self.assertEqual(pair["candidate"]["native_usage"], row["native_usage"])
            self.assertIsNone(pair["candidate"]["normalized_tokens"])

    def test_timed_out_external_trial_without_answer_retains_cost_and_lost_pass(self):
        rows = json.loads(PILOT.read_bytes())
        row = next(r for r in rows if r["client"] == "codex" and r["id"] == "tiny-unit-price")
        del row["response"]
        row.update(process_status="timeout", status="failed", elapsed_seconds=100, native_usage=None)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.json"
            path.write_text(json.dumps(rows))
            report = self.run_gate("--candidate", path, code=1)
            key = [row["client"], row["id"], row["trial"]]
            self.assertEqual(report["losses"], [key])
            attempt = next(p["candidate"] for p in report["pairs"] if p["identity"] == key)
            self.assertEqual(attempt["verdict"], "failed")
            self.assertIn("timeout", attempt["reason"])
            self.assertEqual(attempt["elapsed_seconds"], 100)
            self.assertIsNone(attempt["normalized_tokens"])
            group = next(g["candidate"] for g in report["groups"]
                         if g["client"] == row["client"] and g["question"] == row["id"])
            expected_seconds = sum(r["elapsed_seconds"] for r in rows
                                   if r["client"] == row["client"] and r["id"] == row["id"])
            self.assertEqual(group["attempts"], 3)
            self.assertAlmostEqual(group["seconds_per_grounded_success"], expected_seconds / 2)
            self.assertIsNone(group["tokens_per_grounded_success"])
