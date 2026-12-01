"""Adversarial rubric controls; these are synthetic answers, never client successes."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import qualification as q


class EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = q.ROOT / 'target/replay-review/projector-fixture'
        cls.frozen = q.read(q.HERE / 'freeze.json')

    def answer(self, variant):
        return {'claims': [dict(text=fact['expected'], citations=[
            dict(path=fact['path'], start=a, end=b) for a, b in fact['alternatives'][0]])
            for fact in self.frozen['tasks'][variant]]}

    def score(self, answer, variant='original'):
        return q.evidence(answer, variant, self.fixture / variant, self.frozen)

    def test_legacy_failure_and_behavior_only_recovery(self):
        legacy = q.load('qualification_legacy', q.ROOT / 'benchmarks/native-cli-trial/preflight.py')
        old = q.read(q.ROOT / 'benchmarks/native-cli-trial/freeze.json')
        fact = old['tasks']['birthday-original']['facts'][1]
        answer = {'claims': [dict(text='Click sets miss and performs project.', citations=[
            dict(path=fact['path'], start=307, end=314)])]}
        self.assertFalse(legacy.coverage(json.dumps(answer), [fact]))
        result = self.score(answer)
        self.assertEqual(result['supporting_claim_indices']['click'], [0])
        self.assertFalse(result['citation_coverage'])  # Narrow answer still lacks the chain.

    def test_both_canonical_controls_are_coverage_only(self):
        for variant in ('original', 'edited'):
            result = self.score(self.answer(variant), variant)
            self.assertTrue(result['citation_coverage'])
            self.assertIsNone(result['factual_correctness'])
            self.assertIsNone(result['edit_correctness'])
            self.assertFalse(result['qualified'])

    def test_split_ranges_can_jointly_support_one_claim(self):
        answer = self.answer('original')
        click = next(c for c in answer['claims'] if any(x['start'] == 307 for x in c['citations']))
        click['citations'] = [dict(path=q.PREFIX+'inspection.tsx', start=n, end=n) for n in range(307, 312)]
        self.assertTrue(self.score(answer)['citation_coverage'])

    def test_supporting_claims_can_cover_only_behavior_bearing_expressions(self):
        fact = next(f for f in self.frozen['tasks']['original'] if f['id'] == 'dispatch-commit')
        target = fact['path']
        answer = {'claims': [
            {'text': 'The guard and action.', 'citations': [dict(path=target, start=35, end=37)]},
            {'text': 'The state commit.', 'citations': [dict(path=target, start=39, end=40)]},
        ]}
        score = q.evidence(answer, 'original', self.fixture / 'original', self.frozen,
                           supporting_claims={fact['id']: [0, 1]})
        self.assertEqual(score['supporting_claim_indices'][fact['id']], [0, 1])
        self.assertIn(fact['id'], self.score(answer)['missing'])
        self.assertIn(fact['id'], q.evidence(answer, 'original', self.fixture / 'original', self.frozen,
                     supporting_claims={fact['id']: [0]})['missing'])

    def test_independently_labeled_inserted_alternative(self):
        answer = self.answer('original')
        fact = next(f for f in self.frozen['tasks']['original'] if f['id'] == 'inserted-control')
        claim = next(c for c in answer['claims'] if c['text'] == fact['expected'])
        claim['citations'] = [dict(path=fact['path'], start=a, end=b) for a,b in fact['alternatives'][1]]
        self.assertTrue(self.score(answer)['citation_coverage'])

    def test_missing_forwarding_edge_is_incomplete(self):
        answer = self.answer('original')
        del answer['claims'][2]  # HouseDialogs -> Overlays; both endpoints remain.
        self.assertIn('dialogs-overlay', self.score(answer)['missing'])

    def test_other_claim_cannot_launder_missing_connection(self):
        answer = self.answer('original')
        claim = answer['claims'][2]
        second = claim['citations'].pop()
        answer['claims'].append(dict(text='Unrelated claim.', citations=[second]))
        self.assertIn('dialogs-overlay', self.score(answer)['missing'])

    def test_correct_text_with_inactive_module_fails(self):
        answer = self.answer('edited')
        for claim in answer['claims']:
            for citation in claim['citations']:
                if citation['path'].endswith('/projector-game.ts'):
                    citation['path'] = q.PREFIX+'game.ts'
        self.assertIn('distance', self.score(answer, 'edited')['missing'])
        self.assertIn('reveal', self.score(answer, 'edited')['missing'])

    def test_correct_file_wrong_sibling_export_fails(self):
        answer = self.answer('original')
        fact = next(f for f in self.frozen['tasks']['original'] if f['id'] == 'distance')
        next(c for c in answer['claims'] if c['text'] == fact['expected'])['citations'] = [
            dict(path=fact['path'], start=38, end=42)]  # breakfast in the right module
        self.assertIn('distance', self.score(answer)['missing'])

    def test_geometry_is_not_rule_evidence(self):
        answer = self.answer('edited')
        fact = next(f for f in self.frozen['tasks']['edited'] if f['id'] == 'distance')
        next(c for c in answer['claims'] if c['text'] == fact['expected'])['citations'] = [
            dict(path=q.PREFIX+'engine-puzzles.ts', start=148, end=150)]
        self.assertIn('distance', self.score(answer, 'edited')['missing'])

    def test_wrong_checkout_is_rejected_before_grading(self):
        with self.assertRaisesRegex(ValueError, 'different source export'):
            q.evidence(self.answer('edited'), 'edited', self.fixture/'original', self.frozen)

    def test_invalid_ranges_and_paths(self):
        for replacement in [dict(start=True), dict(start=0), dict(end=999999),
                            dict(start=1, end=9), dict(path='../game.ts'),
                            dict(path='/etc/passwd'), dict(path='demos//birthday-house/index.tsx')]:
            answer = self.answer('original')
            answer['claims'][0]['citations'][0].update(replacement)
            with self.assertRaises(ValueError):
                self.score(answer)

    def test_same_length_stale_bytes_and_symlink_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'fixture.ts'
            original = b'export const setting = 1;\n'
            path.write_bytes(original)
            frozen = copy.deepcopy(self.frozen)
            inventory = {'fixture.ts': q.blob(original)}
            import hashlib
            frozen['source_pins']['original'] = dict(files=1, manifest_sha256=hashlib.sha256(
                json.dumps(inventory, sort_keys=True).encode()).hexdigest())
            frozen['tasks']['original'] = []
            q.verify_source(root, 'original', frozen)
            path.write_bytes(original.replace(b'1', b'2'))
            with self.assertRaisesRegex(ValueError, 'stale'):
                q.verify_source(root, 'original', frozen)
            path.unlink()
            path.symlink_to(self.fixture/'original/demos/birthday-house/game.ts')
            with self.assertRaisesRegex(ValueError, 'symlink'):
                q.verify_source(root, 'original', frozen)

    def test_frozen_bytes_match_all_display_intervals(self):
        for variant, facts in self.frozen['tasks'].items():
            for fact in facts:
                raw = (self.fixture/variant/fact['path']).read_bytes()
                lines = raw.splitlines()
                for spans, byte_spans in zip(fact['alternatives'], fact['byte_alternatives'], strict=True):
                    for (first, last), (start, end) in zip(spans, byte_spans, strict=True):
                        self.assertEqual(raw[start:end], b'\n'.join(lines[first-1:last]))


if __name__ == '__main__':
    unittest.main()
