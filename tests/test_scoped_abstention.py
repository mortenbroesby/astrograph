"""Unrelated toy controls for the pre-release scoped grader."""
import hashlib
import json
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'benchmarks/zustand-heldout/abstention'
spec = importlib.util.spec_from_file_location('scoped_abstention_replay', ROOT / 'replay.py')
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


class ScopedGrading(unittest.TestCase):
    def setUp(self):
        self.pack = json.loads((ROOT / 'cases/toy.json').read_text())
        self.rows = self.pack['rows']
        self.judgments = self.pack['judgments']

    def compute(self):
        return replay.compute(self.pack['oracle'], self.pack['sources'], self.pack['roster'], self.rows, self.judgments)

    def test_positive_and_negative_controls(self):
        report = self.compute()
        self.assertEqual([r['success'] for r in report['attempts']], [True, True, False, False, False, False, True])
        self.assertEqual(report['sufficient'], {'attempts': 3, 'successes': 2})
        self.assertEqual(report['restricted'], {'attempts': 4, 'successes': 1})
        self.assertIsNone(report['provider_usage'])

    def test_missing_row_and_changed_digest_rejected(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, 'roster'):
            self.compute()
        self.rows = json.loads((ROOT / 'cases/toy.json').read_text())['rows']
        self.rows[0]['answer'] += ' '
        with self.assertRaisesRegex(ValueError, 'digest'):
            self.compute()

    def test_uncited_duplicate_claim_and_irrelevant_extra_citation(self):
        positive = self.rows[0]
        answer = json.loads(positive['answer'])
        answer['claims'].append({'text': 'Blue again', 'citations': []})
        heard = self.judgments[positive['id']]
        heard['claims'].append({'kind': 'assertion', 'facts': ['color']})
        positive['answer'] = json.dumps(answer)
        heard['answer_sha256'] = digest(positive['answer'])
        self.assertFalse(self.compute()['attempts'][0]['success'])
        self.assertIn([2, "claim lacks relevant source"], self.compute()['attempts'][0]['problems'])

    def test_split_ranges_cover_a_single_required_anchor(self):
        self.pack['oracle']['anchors']['blue'].update(end=2, bytes=[0,36])
        positive = self.rows[0]
        answer = json.loads(positive['answer'])
        answer['claims'][0]['citations'] = [{'path': 'a.txt', 'start': line, 'end': line} for line in (1,2)]
        positive['answer'] = json.dumps(answer)
        self.judgments[positive['id']]['answer_sha256'] = digest(positive['answer'])
        self.assertTrue(self.compute()['attempts'][0]['success'])

    def test_leaking_view_rejected(self):
        self.pack['oracle']['views']['restricted']['files'].append('b')
        with self.assertRaisesRegex(ValueError, 'view'):
            self.compute()


if __name__ == '__main__':
    unittest.main()
