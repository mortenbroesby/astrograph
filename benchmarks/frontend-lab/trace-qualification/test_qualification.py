"""Adversarial rubric controls; these are synthetic answers, never client successes."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import qualification as q
import collect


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

    def test_inserted_control_does_not_require_styling_or_closing_tags(self):
        answer = self.answer('original')
        fact = next(f for f in self.frozen['tasks']['original'] if f['id'] == 'inserted-control')
        claim = next(c for c in answer['claims'] if c['text'] == fact['expected'])
        claim['citations'] = [dict(path=fact['path'], start=269, end=270)]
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


class DeliveryTest(unittest.TestCase):
    def test_single_file_rg_in_mixed_receipt_shape(self):
        root = q.ROOT / 'target/replay-review/projector-fixture/edited'
        path = q.PREFIX + 'index.tsx'
        lines = (root/path).read_text().splitlines()
        command = (
            "rg -n 'revealed|finale|onFinale' demos/birthday-house/"
            "{scene.tsx,engine*.ts,moments.ts,sound-events.ts,index.tsx}; "
            'nl -ba demos/birthday-house/moments.ts | head -100; '
            'nl -ba demos/birthday-house/sound-events.ts | head -65; '
            "rg -n 'perform|Inspection' demos/birthday-house/index.tsx; "
            "nl -ba demos/birthday-house/engine-puzzles.ts | sed -n '115,160p'")
        output = f'{path}:1:{lines[0]}\n'
        for name, end in [('moments.ts', 100), ('sound-events.ts', 65)]:
            output += ''.join(f'{n}\t{text}\n' for n, text in enumerate(
                (root/q.PREFIX/name).read_text().splitlines()[:end], 1))
        output += ''.join(f'{n}:{lines[n-1]}\n' for n in (174, 262))
        output += ''.join(f'{n}\t{text}\n' for n, text in enumerate(
            (root/q.PREFIX/'engine-puzzles.ts').read_text().splitlines()[114:160], 115))
        delivered = collect.delivered_lines(output, command, root)
        self.assertIn((path, 262), delivered)
        self.assertIn((path, 174), delivered)

    def test_single_file_rg_rejects_ambiguity_and_unknown_forms(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('active.ts', 'inactive.ts', '-N'):
                (root/name).write_text('same rule\n')
            for command in [
                "rg -n rule active.ts; rg -n rule inactive.ts",
                "rg -n rule active.ts; rg -n rule active.ts",
                "rg -n rule active.ts inactive.ts",
                "rg -n rule '{active.ts,inactive.ts}'",
                'rg -n rule *.ts',
                'rg -n rule active.ts | head -1',
                'rg -n rule active.ts; printf unexpected',
                'rg -n rule active.ts; nl -ba inactive.ts | tail -1',
                "rg -n rule active.ts; nl -ba inactive.ts | sed -n unknown",
                'rg -n rule active.ts; nl -ba missing.ts',
                'rg -n rule active.ts && rg -n rule inactive.ts',
                'rg --line-number rule active.ts',
                'rg -n rule -N',
                '',
            ]:
                with self.subTest(command=command):
                    self.assertEqual(collect.delivered_lines('1:same rule\n', command, root), set())
            command = 'rg -n rule active.ts'
            self.assertEqual(collect.delivered_lines('1:stale rule\n2:same rule\n', command, root), set())
            self.assertEqual(collect.delivered_lines('1:same rule\n', command, root), {('active.ts', 1)})

    def test_wire_rejects_inactive_rule_with_identical_text(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            root = stage/'corpus'/q.PREFIX
            root.mkdir(parents=True)
            for name in ('index.tsx', 'inspection.tsx', 'use-house-round.ts',
                         'game.ts', 'projector-game.ts'):
                (root/name).write_text('same expression\n' * 320)
            trace = stage/'traces/trace.jsonl'
            trace.parent.mkdir()
            trace.touch()
            audit = SimpleNamespace(
                rows=lambda _: [dict(payload=dict(type='inference_started'))],
                event_payload=lambda *args: dict(input=[dict(type='function_call_output',
                    output=q.PREFIX+'game.ts:60:same expression')]))
            result = collect.wire_diagnostics(audit, stage, dict(stage=str(stage), variant='edited'))
            self.assertFalse(result['delivery_indicators']['active_rule'])
            invocation = dict(tool_name='exec_command', payload=dict(arguments=json.dumps(
                dict(cmd="nl -ba demos/birthday-house/projector-game.ts | sed -n '60,60p'"))))
            for call_id, expected in [('active-call', True), ('other-call', False)]:
                request = dict(input=[dict(type='function_call_output', call_id=call_id,
                                          output='    60\tsame expression\n')])
                audit.rows = lambda _: [
                    dict(payload=dict(type='tool_call_started', model_visible_call_id='active-call')),
                    dict(payload=dict(type='inference_started'))]
                audit.event_payload = lambda _, event, *args: (
                    invocation if event['type'] == 'tool_call_started' else request)
                result = collect.wire_diagnostics(audit, stage, dict(stage=str(stage), variant='edited'))
                self.assertEqual(result['delivery_indicators']['active_rule'], expected)

    def test_inactive_identical_text_cannot_count_without_active_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('game.ts', 'projector-game.ts'):
                (root/name).write_text('same rule\n')
            outputs = [
                ('game.ts:1:same rule', ''),
                ('same rule', ''),
                ('projector-game.ts:2:same rule', ''),
                ('projector-game.ts:1:stale rule', ''),
                ('projector-game.ts\n1\tsame rule', ''),
            ]
            for output, command in outputs:
                self.assertNotIn(('projector-game.ts', 1),
                                 collect.delivered_lines(output, command, root))

    def test_shell_and_mcp_bind_path_coordinates_and_live_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'active.ts').write_text('first\nsame rule\nlast\n')
            (root/'inactive.ts').write_text('first\nsame rule\nlast\n')
            row = dict(path='active.ts', start_line=1, end_line=3,
                       excerpt='first\nsame rule\nlast')
            for output, command in [
                ('./active.ts:2:same rule', ''),
                ('     2\tsame rule\n', "nl -ba active.ts | sed -n '2,2p'"),
                ('     1\tfirst\n     2\tsame rule\n', 'cat -n active.ts | head -2'),
                ('     1\tfirst\n     2\tsame rule\n     3\tlast\n',
                 "nl -ba active.ts | sed -n '3,9p;1,2p'"),
                (json.dumps([row]), ''),
                ('Wall time: 0.1 seconds\nOutput:\n'+json.dumps([row]), ''),
                (json.dumps({'content': [{'type': 'text', 'text': json.dumps([row])}]}), ''),
            ]:
                self.assertIn(('active.ts', 2), collect.delivered_lines(output, command, root))
            for changes in (dict(path='inactive.ts'), dict(start_line=2),
                            dict(end_line=4), dict(excerpt='stale')):
                self.assertNotIn(('active.ts', 2), collect.delivered_lines(
                    json.dumps([dict(row, **changes)]), '', root))

    def test_shell_blocks_do_not_borrow_another_commands_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'active.ts').write_text('active\nsame rule\n')
            (root/'inactive.ts').write_text('inactive\nsame rule\n')
            command = 'nl -ba inactive.ts | head -2; nl -ba active.ts | head -1'
            output = '1\tinactive\n2\tsame rule\n1\tactive\n'
            lines = collect.delivered_lines(output, command, root)
            self.assertIn(('inactive.ts', 2), lines)
            self.assertNotIn(('active.ts', 2), lines)


if __name__ == '__main__':
    unittest.main()
