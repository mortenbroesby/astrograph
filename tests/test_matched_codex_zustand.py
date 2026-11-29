"""Public-study replay regressions. No client, network, or filesystem writes required."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

MATCHED=Path(__file__).resolve().parents[1]/"benchmarks/zustand-heldout/matched"
sys.path.insert(0,str(MATCHED))
import capture
import matched_replay as matched
import check_private


class MatchedStudy(unittest.TestCase):
    def setUp(self):
        self.inputs=[json.loads((MATCHED/name).read_bytes()) for name in ("observations.json","grades.json","manifest.json")]
        self.oracle=json.loads((MATCHED.parent/"oracle.json").read_bytes())
        self.files=matched.sources(MATCHED)

    def report(self):
        return matched.compute(*self.inputs,self.oracle,self.files)

    def test_real_artifact_inventory_and_full_roster(self):
        result=matched.replay(MATCHED)
        self.assertEqual(len(result["attempts"]),8)
        self.assertEqual(sum(v["scheduled"] for v in result["arms"].values()),8)

    def test_optimized_private_verifier_rejects_wrong_git_tree(self):
        program = """from pathlib import Path
from unittest.mock import patch
import check_private
with patch.object(check_private.subprocess, 'check_output', return_value=b'wrong-tree'):
    try:
        check_private.check(Path('.'), Path('.'))
    except ValueError as failure:
        print(str(failure))
"""
        run = subprocess.run([sys.executable, "-O", "-B", "-c", program], cwd=MATCHED,
                             capture_output=True, text=True, check=True)
        self.assertEqual(run.stdout.strip(), "private evidence mismatch")

    def test_private_wrong_source_control_uses_directed_answer_and_preserves_costs(self):
        control = check_private.wrong_source_control(MATCHED)
        self.assertEqual(control["arm"], "directed")
        self.assertFalse(control["grounded"])
        self.assertTrue(control["strict_format"])
        self.assertEqual(set(control["failure_reasons"]), {
            "incomplete source: cache", "incomplete source: invoke",
            "incomplete source: equal", "incomplete source: different"})
        self.assertTrue(control["costs_preserved"])

    def test_private_ref_cannot_escape_or_follow_symlink(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory)
            (bundle / "payloads").mkdir()
            outside = bundle / "secret"
            outside.write_text('{"sentinel":true}')
            ref = {"raw_payload_id":"raw_payload:1","kind":{"type":"tool_invocation"}}
            for path in ("../secret", str(outside), "payloads/../secret"):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError,"evidence mismatch"):
                    check_private.checked_payload(bundle,dict(ref,path=path),"tool_invocation")
            (bundle / "payloads/1.json").symlink_to(outside)
            with self.assertRaisesRegex(ValueError,"evidence mismatch"):
                check_private.checked_payload(bundle,dict(ref,path="payloads/1.json"),"tool_invocation")

    def test_operator_review_command_checks_an_omitted_slot(self):
        receipt = check_private.omitted_slot_control(MATCHED)
        self.assertEqual(receipt["removed_slot"], 8)
        self.assertTrue(receipt["rejected"])

    def test_omitted_trial_is_rejected(self):
        self.inputs[0].pop()
        with self.assertRaisesRegex(ValueError,"roster"):
            self.report()

    def test_counter_forgery_is_rejected(self):
        row=next(r for r in self.inputs[0] if r["normalized_tokens"])
        row["normalized_tokens"]["total"]-=1
        with self.assertRaisesRegex(ValueError,"normalization"):
            self.report()

    def test_changed_answer_requires_fresh_independent_judgment(self):
        self.inputs[0][0]["answer"]+=" "
        with self.assertRaisesRegex(ValueError,"blind review"):
            self.report()

    def test_forged_pass_over_comparator_only_source(self):
        row=self.inputs[0][0]
        row["answer"]=json.dumps({"claims":[{"text":"all four claims","citations":[
            {"path":"src/vanilla/shallow.ts","start":1,"end":10}]}]})
        grade=self.inputs[1][row["blind"]]
        grade.update(answer_sha256=capture.sha(row["answer"].encode()),contradiction=False)
        grade["facts"]={f["id"]:{"correct":True,"claims":[0]} for f in self.oracle["facts"]}
        result=self.report()["attempts"][0]["quality"]
        self.assertFalse(result["grounded"])
        self.assertFalse(any(f["source_complete"] for f in result["facts"].values()))
        self.assertIn("incomplete source: cache", result["failure_reasons"])

    def test_separately_reviewed_equivalent_span_and_wrong_source_control(self):
        row = self.inputs[0][0]
        decision = self.inputs[1][row["blind"]]
        answer = json.loads(row["answer"])
        claim = answer["claims"][decision["facts"]["invoke"]["claims"][0]]
        path = self.oracle["path"]
        claim["citations"] = [{"path": path, "start": 7, "end": 7}]
        row["answer"] = json.dumps(answer)
        decision["answer_sha256"] = capture.sha(row["answer"].encode())
        # This synthetic independent approval only exercises the supplemental path.
        # The real register remains empty; these are not alternative labels for the study.
        supplemental = json.loads((MATCHED/"equivalent-spans.json").read_bytes())
        self.assertFalse(self.report()["attempts"][0]["quality"]["facts"]["invoke"]["source_complete"])
        span = {"path": path, "start": 7, "end": 7, "bytes_sha256": capture.sha(self.files[path][6])}
        supplemental["reviewed"] = [{"fact":"invoke", "reviewer":"synthetic independent reviewer",
                                    "rationale":"controlled equivalent citation acceptance fixture", "spans":[span]}]
        result = matched.compute(*self.inputs,self.oracle,self.files,supplemental)
        self.assertTrue(result["attempts"][0]["quality"]["facts"]["invoke"]["source_complete"])
        span["bytes_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "bytes mismatch"):
            matched.compute(*self.inputs,self.oracle,self.files,supplemental)
        span["path"] = "src/vanilla/shallow.ts"
        with self.assertRaisesRegex(ValueError, "unsupported hook evidence"):
            matched.compute(*self.inputs,self.oracle,self.files,supplemental)

    def test_provider_subsets_are_replayed_per_arm(self):
        arms=self.report()["arms"]
        self.assertEqual(arms["native"]["provider_subsets"]["cache_read_input"],130432)
        self.assertEqual(arms["directed"]["provider_subsets"]["uncached_input"],23387)

    def test_a_failed_attempt_still_contributes_elapsed_and_unknown_usage(self):
        row=self.inputs[0][0]
        row.update(process_status=-9,timeout=True,seconds=100,normalized_tokens=None)
        report=self.report()
        arm=report["arms"][row["arm"]]
        self.assertIn(100,arm["seconds"]["components"])
        self.assertIsNone(arm["tokens"]["per_grounded"])
        self.assertEqual(arm["tokens"]["reason"],"incomplete numerator")
        self.assertFalse(report["attempts"][0]["quality"]["grounded"])

    def test_missing_tool_or_model_evidence_preserves_cost_and_withholds_pass(self):
        row = self.inputs[0][1]
        tokens = row["normalized_tokens"]["total"]
        elapsed = row["seconds"]
        for field in ("calls", "requests"):
            with self.subTest(field=field):
                previous = row[field]
                row[field] = None
                result = self.report()
                attempt = result["attempts"][1]
                self.assertFalse(attempt["quality"]["grounded"])
                self.assertEqual(attempt["tokens"], tokens)
                self.assertEqual(attempt["seconds"], elapsed)
                self.assertEqual(result["arms"]["directed"]["grounded"], 3)
                self.assertEqual(result["lost_native_passes"], [1])
                self.assertTrue(result["comparability_reasons"])
                row[field] = previous

    def test_zero_measurement_and_zero_grounded_are_distinct(self):
        row={"quality":{"grounded":False},"launched":True,"tokens":0,"seconds":0}
        summary=matched.arm_report([row])
        self.assertEqual(summary["seconds"]["total"],0)
        self.assertEqual(summary["seconds"]["reason"],"zero grounded successes")
        self.assertIsNone(summary["seconds"]["per_grounded"])

    def test_changed_frozen_source_is_rejected(self):
        from unittest.mock import patch
        with patch.object(Path,"read_bytes",return_value=b"changed"):
            with self.assertRaisesRegex(ValueError,"source evidence"):
                matched.sources(MATCHED)
