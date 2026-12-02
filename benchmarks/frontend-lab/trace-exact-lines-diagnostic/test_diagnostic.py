"""Offline controls for retaining failures and rejecting false wording gains."""
from copy import deepcopy
from hashlib import sha256
import unittest

from paired_report import bind_question, summarize


class WordingControls(unittest.TestCase):
    def setUp(self):
        self.roster, self.rows = [], []
        for control in ("signal-garden", "pond"):
            for version in ("original", "edited"):
                for revised in (False, True):
                    slot = len(self.roster) + 1
                    digest = sha256(str(slot).encode()).hexdigest()
                    self.roster.append(dict(slot=slot, control=control, source_version=version,
                        revised_question=revised, question_sha256=digest,
                        source_pin={"manifest_sha256": "source"}))
                    self.rows.append(dict(slot=slot, interaction=control, variant=version,
                        arm="candidate", source_manifest_sha256="source", grounded=revised,
                        terminal={"state": "completed"}, answer_sha256="answer",
                        transport=dict(first_request=True, question_sha256=digest,
                                       astrograph_calls={}, exact_spans=[])))

    def test_strict_gain_and_zero_natural_use_are_separate(self):
        result = summarize(self.roster, self.rows)
        self.assertTrue(result["citation_signal"])
        self.assertEqual((result["original_grounded"], result["revised_grounded"]), (0, 4))
        self.assertTrue(all(not pair["revised"]["natural_use"] for pair in result["pairs"]))

    def test_negative_results_remain_and_cannot_claim_improvement(self):
        for name in ("incomplete", "equal", "missing spans", "timeout", "lost answer"):
            with self.subTest(name=name):
                rows = deepcopy(self.rows)
                revised = rows[1]
                if name == "incomplete":
                    revised["grounded"] = False
                elif name == "equal":
                    for row in rows:
                        row["grounded"] = True
                elif name == "missing spans":
                    revised["transport"].pop("exact_spans")
                elif name == "timeout":
                    revised.update(grounded=False, terminal={"state": "timeout"}, answer_sha256=None)
                else:
                    rows[0]["answer_sha256"] = None
                result = summarize(self.roster, rows)
                self.assertEqual(result["retained_attempts"], 8)
                self.assertFalse(result["citation_signal"])

    def test_changed_identity_or_missing_attempt_is_rejected(self):
        for name in ("boolean ID", "missing attempt", "wrong arm", "wrong question", "grounded timeout"):
            with self.subTest(name=name):
                rows = deepcopy(self.rows)
                if name == "boolean ID":
                    rows[0]["slot"] = True
                elif name == "missing attempt":
                    rows.pop()
                elif name == "wrong arm":
                    rows[0]["arm"] = "shell"
                elif name == "wrong question":
                    rows[0]["transport"]["question_sha256"] = self.roster[1]["question_sha256"]
                else:
                    rows[1]["terminal"]["state"] = "timeout"
                with self.assertRaises(ValueError):
                    summarize(self.roster, rows)

    def test_unverified_request_cannot_be_bound(self):
        digest = sha256(b"question").hexdigest()
        plan = dict(argv=["question"], question_sha256=digest)
        self.assertNotIn("question_sha256", bind_question({"first_request": False}, plan))
        self.assertEqual(bind_question({"first_request": True}, plan)["question_sha256"], digest)
        with self.assertRaises(ValueError):
            bind_question({"first_request": True}, plan | {"argv": ["changed"]})


if __name__ == "__main__":
    unittest.main()
