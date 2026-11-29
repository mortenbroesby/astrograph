"""Unrelated toy controls for the pre-release scoped grader."""
import hashlib
import json
import importlib.util
import os
import tempfile
from unittest.mock import patch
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


class FrozenScopedViews(unittest.TestCase):
    def test_checked_roster_and_separate_denominators(self):
        result = replay.replay_published()
        ids = {s['id']: s['control'] for s in replay.read_json(replay.CASES / 'roster.json')['slots']}
        passed = {ids[a['id']] for a in result['attempts'] if a['success']}
        self.assertEqual(passed, {'full', 'equivalent', 'scoped'})
        self.assertEqual(result['sufficient'], {'attempts': 4, 'successes': 2})
        self.assertEqual(result['restricted'], {'attempts': 4, 'successes': 1})
        self.assertEqual(result['fact_counts']['sufficient']['supported'], {'correct': 8, 'eligible': 12})
        self.assertIsNone(result['seconds_per_grounded_success'])
        self.assertEqual(result, replay.replay_published())

    def test_blind_inputs_have_exact_membership_and_bytes(self):
        with tempfile.TemporaryDirectory() as parent:
            dest = Path(parent) / 'inputs'
            replay.blind_bundle(dest, True)
            replay.blind_bundle(dest, False)
            slot = next(s for s in replay.inputs()[0] if s['view'] == 'restricted')
            inp = dest / slot['id']
            self.assertEqual(set(json.loads((inp / 'answer.json').read_bytes())),
                             {'id', 'prompt', 'answer', 'answer_sha256'})
            public = next(p for p in (inp / 'source').rglob('*') if p.is_file())
            bad = inp / '.extra'
            bad.write_text('leaked classification')
            with self.assertRaisesRegex(ValueError, 'leakage'):
                replay.blind_bundle(dest, False)
            bad.unlink()
            public.write_bytes(public.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'changed source'):
                replay.blind_bundle(dest, False)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'FIFO is a POSIX filesystem entry')
    def test_reject_special_blind_entry(self):
        with tempfile.TemporaryDirectory() as parent:
            dest = Path(parent) / 'inputs'
            replay.blind_bundle(dest, True)
            os.mkfifo(dest / 'unexpected')
            with self.assertRaisesRegex(ValueError, 'special entry'):
                replay.blind_bundle(dest, False)

    def test_schedule_cannot_shrink_alongside_the_answer_roster(self):
        with tempfile.TemporaryDirectory() as parent:
            temp = Path(parent)
            original = replay.read_json(replay.CASES / 'roster.json')
            original['slots'].pop()
            (temp / 'roster.json').write_text(json.dumps(original))
            with patch.object(replay, 'CASES', temp), self.assertRaisesRegex(ValueError, 'changed frozen roster'):
                replay.inputs()

    def test_oracle_bytes_are_checked_before_loading_sources(self):
        with tempfile.TemporaryDirectory() as parent:
            temp = Path(parent)
            raw = (replay.CASES / 'oracle.json').read_bytes()
            (temp / 'oracle.json').write_bytes(raw + b'\n')
            with patch.object(replay, 'CASES', temp), self.assertRaisesRegex(ValueError, 'changed independently frozen label'):
                replay.load_evidence()


if __name__ == '__main__':
    unittest.main()
