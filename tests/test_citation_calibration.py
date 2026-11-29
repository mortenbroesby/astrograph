"""Public synthetic controls for the prospective citation study."""

import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

MODULE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "benchmarks/citation-calibration/replay.py"
    )
)
anchor_grade = MODULE["anchor_grade"]


class CitationCalibrationTests(unittest.TestCase):
    def test_extra_corroboration_and_adjacent_irrelevance_both_fail_anchor_rule(self):
        source = "widget.py"
        core = dict(path=source, start=2, end=2)
        extra = dict(path=source, start=3, end=3)
        case = dict(
            view=[source], required=["rate"], unknown=[],
            claims=[dict(text="The rate is two.", kind="assertion", facts=["rate"],
                         citations=[core, extra])],
        )
        facts = {"rate": {"core": [[core]]}}
        for extra_line in (b"# The rate is two", b"# unrelated"):
            with self.subTest(extra_line=extra_line):
                result = anchor_grade(case, facts, {source: [b"def widget():", b"    return 2", extra_line]})
                self.assertFalse(result["success"])
                self.assertIn([0, "citation does not support this claim"], result["problems"])

    def test_wrong_evidence_changes_the_same_answer_to_failure(self):
        source = "widget.py"
        good = dict(path=source, start=2, end=2)
        facts = {"rate": {"core": [[good]]}}
        claim = dict(
            text="The rate is two.", kind="assertion", facts=["rate"], citations=[good]
        )
        case = dict(view=[source], required=["rate"], unknown=[], claims=[claim])
        lines = {source: [b"def widget():", b"    return 2", b"# unrelated"]}
        self.assertTrue(anchor_grade(case, facts, lines)["success"])
        for change, diagnosis in [
            (dict(start=3, end=3), "citation does not support this claim"),
            (dict(start=77, end=77), "invalid source coordinates"),
            (dict(path="other.py"), "citation outside assigned view"),
        ]:
            with self.subTest(change=change):
                claim["citations"] = [dict(good, **change)]
                result = anchor_grade(case, facts, lines)
                self.assertFalse(result["success"])
                self.assertIn([0, diagnosis], result["problems"])

    def test_packet_mutation_is_rejected_with_manifest_still_sealed(self):
        verify = MODULE["verify"]
        with tempfile.TemporaryDirectory() as where:
            root = Path(where)
            seals = {}
            for group in ("reader", "custodian"):
                folder = root / "packet" / group
                folder.mkdir(parents=True)
                source = folder / "example"
                source.write_bytes(b"frozen")
                manifest = folder.parent / f"{group}-manifest.json"
                manifest.write_text(json.dumps({"example": MODULE["digest"](source)}))
                seals[str(manifest.relative_to(root))] = MODULE["digest"](manifest)
            with patch.dict(verify.__globals__, SEALS=seals):
                verify(root)
                source.write_bytes(b"mutated")
                with self.assertRaisesRegex(ValueError, "source manifest mismatch"):
                    verify(root)
                manifest.write_text("{}")
                with self.assertRaisesRegex(ValueError, "seal mismatch"):
                    verify(root)

    def test_reader_disagreement_stays_out_of_error_denominators(self):
        counts = MODULE["counts"](
            [
                dict(
                    first="accept",
                    second="reject",
                    consensus="disputed",
                    anchor="reject",
                )
            ]
        )
        self.assertEqual(
            (counts["answers"], counts["disputed"], counts["consensus_answers"]),
            (1, 1, 0),
        )
        self.assertEqual(
            (
                counts["reader_agreements"],
                counts["false_accepts"],
                counts["false_rejects"],
            ),
            (0, 0, 0),
        )
