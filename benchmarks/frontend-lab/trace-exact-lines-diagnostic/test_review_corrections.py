"""Regression cases from the three exact-head findings."""
import json
from pathlib import Path
import unittest
import tempfile
from unittest.mock import patch
import wording_replay as replay

HERE = Path(__file__).parent


class ReviewCorrectionsTest(unittest.TestCase):
    def test_authentication_needs_no_intermediate_git_history(self):
        with patch.object(replay, "git", side_effect=AssertionError("no Git objects")):
            expected = replay.authenticated_inputs()
        self.assertIn(HERE.resolve() / "score_wording.py", expected)

    def test_digest_and_symlink_tampering_is_rejected(self):
        expected = replay.authenticated_inputs()
        original_root = HERE.resolve().parents[2]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            here = root / HERE.resolve().relative_to(original_root)
            for path, raw in expected.items():
                copied = root / path.relative_to(original_root)
                copied.parent.mkdir(parents=True, exist_ok=True)
                copied.write_bytes(raw)
            (here / "replay-inputs.json").write_bytes((HERE / "replay-inputs.json").read_bytes())
            target = here / "score_wording.py"
            raw = target.read_bytes()
            with patch.object(replay, "HERE", here):
                target.write_bytes(raw + b"\n# changed")
                with self.assertRaisesRegex(ValueError, "Replay input differs"):
                    replay.authenticated_inputs()
                target.unlink()
                other = root / "shadow.py"
                other.write_bytes(raw)
                target.symlink_to(other)
                with self.assertRaisesRegex(ValueError, "Invalid replay input path"):
                    replay.authenticated_inputs()
                target.unlink()
                target.write_bytes(raw)
                (here / "replay-inputs.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "manifest differs"):
                    replay.authenticated_inputs()

    def test_wording_gate_survives_late_delivery_error(self):
        rows = json.loads((HERE / "observations.json").read_text())["rows"]
        roster = json.loads((HERE / "preregistered-roster.json").read_text())["slots"]
        result = replay.wording_gate(rows, roster)
        self.assertTrue(result["protocol_verified"])
        self.assertEqual((result["original_grounded"], result["revised_grounded"]), (0, 0))
        self.assertFalse(result["citation_signal"])
        for field in ("question_sha256", "answer_sha256"):
            with self.subTest(field=field):
                changed = [dict(row) for row in rows]
                changed[5][field] = None
                self.assertFalse(replay.wording_gate(changed, roster)["protocol_verified"])

    def test_reconciles_both_control_identities_without_rewriting_history(self):
        rows = replay.citation_control_reconciliation()
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertNotEqual(row["historical"]["first_only"]["answer_sha256"],
                                row["frozen"]["first_line_only"]["answer_sha256"])
            self.assertEqual(row["historical"]["first_only"]["missing"],
                             ["reset-trigger" if row["control"] == "pond" else "ripple-trigger"])
            self.assertEqual(row["frozen"]["first_line_only"]["missing"],
                             ["world-owner" if row["control"] == "pond" else "garden-ref"])
