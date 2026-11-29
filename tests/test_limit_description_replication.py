"""Regression checks for missing and contradictory replication evidence."""
import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / 'benchmarks/zustand-heldout/limit-replication/replay_replication.py'
spec = importlib.util.spec_from_file_location('replication', PATH)
replication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replication)


class Decisions(unittest.TestCase):
    def test_missing_exposure_is_inconclusive(self):
        self.assertEqual(replication.decision([], [], ['treatment delivery unverified']), 'inconclusive')

    def test_lost_pass_remains_recorded_when_cost_is_unknown(self):
        self.assertEqual(replication.decision([1], [], ['missing cost']), 'inconclusive')

    def test_worse_cost_rejects(self):
        self.assertEqual(replication.decision([], [1, -1], []), 'reject')

class RecordedStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        cls.inputs = [json.loads((replication.HERE / name).read_bytes())
                      for name in ('observations.json','grades.json','manifest.json')]

    def records(self):
        import copy
        return copy.deepcopy(self.inputs)

    def test_real_slots_and_source_controls(self):
        report = replication.replay()
        self.assertEqual(len(report['attempts']), 8)
        self.assertTrue(report['negative_controls']['exercised'])
        self.assertEqual(report['negative_controls']['faster_wrong_source']['decision'], 'reject')
        self.assertFalse(report['negative_controls']['faster_wrong_source']['grounded'])
        self.assertEqual(report['negative_controls']['all_candidate_passes_lost'],{
            'decision':'reject','lost_pairs':[1,2,3,4],
            'candidate_tokens_per_grounded':None,'candidate_seconds_per_grounded':None})
        self.assertEqual(report['negative_controls']['missing_exposure'], 'inconclusive')
        self.assertEqual(report['negative_controls']['worse_seconds'], 'reject')

    def test_off_anchor_citation_keeps_real_claim_and_known_cost(self):
        rows, grades, manifest = self.records()
        report = replication.calculate(rows,grades,manifest)
        self.assertEqual(report['decision'], 'inconclusive')
        outcome = report['attempts'][0]['quality']
        self.assertEqual(outcome['supported'], ['delegation','initial','removal'])
        self.assertIn({'claim_index':0,'citation_index':1,'facts':['initial'],
            'citation':{'path':'src/vanilla.ts','start':83,'end':86},
            'reason':'outside frozen anchors for this claim'}, outcome['outside_frozen_anchors'])
        self.assertEqual(report['arms']['control']['tokens']['total'], 223143)
        self.assertEqual(report['arms']['control']['tokens']['reason'], 'zero grounded successes')

    def test_missing_cost_does_not_discard_known_usage_or_quality(self):
        rows, grades, manifest = self.records()
        rows[1]['seconds'] = None
        report = replication.calculate(rows,grades,manifest)
        self.assertEqual(report['decision'],'inconclusive')
        self.assertIsNone(report['arms']['candidate']['seconds']['per_grounded'])
        self.assertEqual(report['attempts'][1]['tokens'],rows[1]['normalized_tokens']['total'])

    def test_missing_tool_activity_withholds_quality(self):
        rows, grades, manifest = self.records()
        rows[0]['calls'] = None
        report = replication.calculate(rows,grades,manifest)
        self.assertFalse(report['attempts'][0]['quality']['grounded'])
        self.assertEqual(report['decision'],'inconclusive')

    def test_original_grade_is_bound_to_real_answer(self):
        rows, grades, manifest = self.records()
        rows[0]['answer'] += ' '
        with self.assertRaisesRegex(ValueError,'answer digest'):
            replication.calculate(rows,grades,manifest)

    def test_unlaunched_slot_remains_visible_with_unknown_cost(self):
        rows, grades, manifest = self.records()
        slot = rows.pop(1)
        del grades[slot['blind']]
        report=replication.calculate(rows,grades,manifest)
        self.assertEqual(len(report['attempts']),8)
        self.assertEqual(report['arms']['candidate']['launched'],3)
        self.assertIsNone(report['arms']['candidate']['tokens']['total'])
        self.assertEqual(report['decision'],'inconclusive')
