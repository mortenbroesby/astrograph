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
            view=[source],
            required=["rate"],
            unknown=[],
            claims=[
                dict(
                    text="The rate is two.",
                    kind="assertion",
                    facts=["rate"],
                    citations=[core, extra],
                )
            ],
        )
        facts = {"rate": {"core": [[core]]}}
        for extra_line in (b"# The rate is two", b"# unrelated"):
            with self.subTest(extra_line=extra_line):
                result = anchor_grade(
                    case,
                    facts,
                    {source: [b"def widget():", b"    return 2", extra_line]},
                )
                self.assertFalse(result["success"])
                self.assertIn(
                    [0, "citation does not support this claim"], result["problems"]
                )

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


class CitationCommitmentTests(unittest.TestCase):
    def test_reader_start_receipt_must_match_audit(self):
        module = runpy.run_path(
            str(
                Path(__file__).resolve().parents[1]
                / "benchmarks/citation-calibration/verify_readers.py"
            )
        )
        with self.assertRaisesRegex(ValueError, "session start"):
            module["check_session_start"](
                {"started_at": "2026-11-29T20:55:40Z"},
                {"session_started": "2026-11-29T20:56:40Z"},
            )

    def test_issue_299_public_commitments(self):
        provenance = runpy.run_path(
            str(
                Path(__file__).resolve().parents[1]
                / "benchmarks/citation-calibration/provenance.py"
            )
        )
        proof = provenance["check"](provenance["changed_on_host"]())
        self.assertEqual(len(proof["receipts"]), 5)
        print(json.dumps(proof, sort_keys=True), flush=True)

    def test_public_rules_and_edited_record_rejected(self):
        provenance = runpy.run_path(
            str(
                Path(__file__).resolve().parents[1]
                / "benchmarks/citation-calibration/provenance.py"
            )
        )
        folder = provenance["HERE"]
        records = json.loads((folder / "public-records.json").read_bytes())
        protocol = (folder / "protocol.md").read_text(encoding="utf-8")
        seals = json.loads((folder / "report.json").read_bytes())["seals"]
        with self.assertRaisesRegex(ValueError, "rules differ"):
            provenance["validate"](records, protocol + "Changed", seals)
        records[0]["body"] += "Changed"
        with self.assertRaisesRegex(ValueError, "digest changed"):
            provenance["validate"](records, protocol, seals)

    def test_cross_panel_summary_preserves_disputed_denominator(self):
        report = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "benchmarks/citation-calibration/report.json"
            ).read_bytes()
        )
        primary, repeat, across = [
            report["overall"],
            report["plaintext_panel"]["overall"],
            report["across_panels"]["overall"],
        ]
        self.assertEqual((primary["false_rejects"], repeat["false_rejects"]), (3, 0))
        self.assertEqual(
            (across["source_accepts"], across["source_rejects"], across["disputed"]),
            (4, 9, 3),
        )
        self.assertEqual(across["anchor_agreements"], across["consensus_answers"])
        self.assertEqual(
            {r["id"] for r in report["cases"] if r["across_panels"] == "disputed"},
            {
                r["id"]
                for r in report["cases"]
                if r["consensus"] != r["plaintext_first"]
            },
        )
