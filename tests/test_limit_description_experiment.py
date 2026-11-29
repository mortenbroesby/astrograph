"""Exercise the preregistered decision, retained failed costs, presentation and immutable source."""
import copy
import json
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parents[1]/"benchmarks/zustand-heldout/limit-description"
sys.path.insert(0,str(HERE))
import experiment_replay as result
import proxy


class LimitExperiment(unittest.TestCase):
    def setUp(self):
        self.manifest=result.load(HERE/"manifest.json")
        self.rows=result.load(HERE/"observations.json")
        self.grades=result.load(HERE/"grades.json")

    def compute(self):
        return result.calculate(self.rows,self.grades,self.manifest)

    def test_all_observations_and_controls_replay(self):
        actual=result.replay()
        self.assertEqual(len(actual["attempts"]),8)
        self.assertFalse(actual["negative_controls"]["wrong_source"]["grounded"])
        self.assertTrue(actual["negative_controls"]["wrong_source"]["costs_preserved"])
        self.assertEqual(actual["negative_controls"]["missing_treatment"]["decision"],"inconclusive")

    def test_omitting_one_unchanged_slot_is_rejected(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError,"roster"):
            self.compute()

    def test_substituted_payload_never_establishes_treatment(self):
        row=next(r for r in self.rows if r["arm"]=="candidate")
        row["presentation"]=copy.deepcopy(self.rows[0]["presentation"])
        actual=self.compute()
        self.assertEqual(actual["decision"],"inconclusive")
        self.assertIn("treatment delivery unverified",actual["uncertainties"])

    def test_wrong_inventory_prevents_credit_for_replayed_declaration(self):
        candidate=next(r for r in self.rows if r["arm"]=="candidate")
        candidate["inventory"]=copy.deepcopy(self.rows[0]["inventory"])
        self.assertFalse(result.presentation_seen(candidate,self.manifest))
        self.assertEqual(self.compute()["decision"],"inconclusive")

    def test_partial_provider_failure_keeps_duration_and_unknown_usage(self):
        row=self.rows[0]
        row.update(process_status=-9,timeout=True,seconds=100,normalized_tokens=None)
        report=self.compute()
        self.assertFalse(report["attempts"][0]["quality"]["grounded"])
        self.assertIsNone(report["arms"]["control"]["tokens"]["per_grounded"])
        self.assertIn(100,report["arms"]["control"]["seconds"]["components"])
        self.assertEqual(report["decision"],"inconclusive")

    def test_original_source_hash_binds_blind_judgment(self):
        self.rows[0]["answer"]+=" "
        with self.assertRaisesRegex(ValueError,"blind review"):
            self.compute()

    def test_same_framing_only_limit_description_varies(self):
        original={"jsonrpc":"2.0","id":17,"result":{"tools":[{"name":"other","extra":[1,2]},
            {"name":"search_code","inputSchema":{"properties":{"query":{"type":"string"},
                 "limit":{"type":"integer","minimum":1,"maximum":10,"default":5}}}}]}}
        encoded=json.dumps(original).encode()
        control,c=proxy.inventory(encoded,"control")
        candidate,t=proxy.inventory(encoded,"candidate")
        self.assertEqual(json.loads(control),original)
        changed=json.loads(candidate)
        field=changed["result"]["tools"][1]["inputSchema"]["properties"]["limit"]
        self.assertEqual(field.pop("description"),proxy.DESCRIPTION)
        self.assertEqual(changed,original)
        self.assertEqual(c["before"],t["before"])
        self.assertEqual(c["before"],c["after"])
        self.assertNotEqual(t["before"],t["after"])

    def test_adapter_refuses_changed_release_schema(self):
        msg={"result":{"tools":[{"name":"search_code","inputSchema":{"properties":{"limit":{"type":"integer"}}}}]}}
        with self.assertRaisesRegex(ValueError,"unexpected upstream"):
            proxy.inventory(json.dumps(msg).encode(),"candidate")
