"""Offline controls; never launch a model or change the preserved rubric."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import trial as t


class TrialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = t.ROOT / 'target/replay-review/held-out-fixture'
        cls.freeze = t.freeze(cls.fixture)

    def test_packets_cover_unchanged_rubric(self):
        for variant in t.VARIANTS:
            blocks = t.blocks(self.fixture, variant)
            self.assertEqual(len(blocks), 12)
            self.assertEqual(t.coverage(blocks, variant), [])
            source = t.packet(blocks, 'source')
            causal = t.packet(blocks, 'causal')
            self.assertNotEqual(source, causal)
            self.assertEqual(len(source.encode()), len(causal.encode()))
            self.assertEqual(sorted(t.ORDER['causal']), list(range(12)))

    def test_missing_ownership_is_not_complete(self):
        blocks = t.blocks(self.fixture, 'original')
        self.assertIn('hook-state', t.coverage(blocks[:1] + blocks[2:], 'original'))

    def test_retained_developer_failure_despite_full_evidence(self):
        result = t.prior.read(t.PRIOR / 'results.json')
        self.assertEqual(sum(r['complete'] for r in result['slots']), 0)
        original = next(r for r in result['slots'] if r['slot'] == 3)
        self.assertTrue(all(original['delivery_indicators'].values()))
        for fact in ('hook-state', 'handler-return', 'component-wiring'):
            self.assertEqual(original['grade']['facts'][fact], [])

    def test_same_length_stale_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'demos/merge-bouncer/index.tsx'
            path.parent.mkdir(parents=True)
            raw = (self.fixture / 'original' / path.relative_to(root)).read_bytes()
            path.write_bytes(raw.replace(b'redraw', b'REDRAW'))
            with self.assertRaisesRegex(ValueError, 'blob'):
                t.blocks(root, 'original', variant_root=True)

    def request(self, variant='original', order='source'):
        return dict(model=t.SETTINGS['model'], reasoning={'effort': 'low'}, tools=[],
                    input=[dict(type='message', role='developer', content=[dict(type='input_text',
                        text=t.packet(t.blocks(self.fixture, variant), order))]),
                        dict(type='message', role='user', content=[dict(type='input_text', text=t.PROMPT)])])

    def test_actual_request_both_versions_and_orders(self):
        for variant in t.VARIANTS:
            for order in t.ORDER:
                t.audit_request(self.request(variant, order), self.fixture, variant, order)

    def test_wrong_order_target_question_settings_and_tool_offer_rejected(self):
        for mutation in ('order', 'target', 'question', 'model', 'effort', 'tool', 'nested-tool'):
            request = self.request()
            if mutation == 'order':
                request = self.request(order='causal')
            elif mutation == 'target':
                request = self.request(variant='edited')
            elif mutation == 'question':
                request['input'][1]['content'][0]['text'] += ' Hint: hook.'
            elif mutation == 'model':
                request['model'] = 'another-model'
            elif mutation == 'effort':
                request['reasoning']['effort'] = 'high'
            elif mutation == 'tool':
                request['tools'] = [{'type': 'function', 'name': 'exec_command'}]
            else:
                request['input'].append({'type': 'tool_search_output', 'tools': [{'name': 'read'}]})
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                t.audit_request(request, self.fixture, 'original', 'source')

    def test_no_semantic_review_cannot_pass(self):
        answer = json.dumps({'claims': [{'text': 'A plausible answer.', 'citations': []}]}).encode()
        with self.assertRaises(ValueError):
            t.grade(answer, {}, t.blocks(self.fixture, 'original'), 'original')

    def full_answer(self, variant):
        # A checker fixture, not a scored model answer or independent review.
        facts = t.OLD['tasks'][variant]
        claims = [dict(text=f['expected'], citations=[dict(path=f['path'], start=a, end=b)
            for a, b in f['alternatives'][0]]) for f in facts]
        raw = json.dumps({'claims': claims}).encode()
        review = dict(answer_sha256=t.digest(raw), blind=True,
            claims=[dict(supported=True, reason='Scripted supported control') for _ in claims],
            facts={f['id']: dict(claims=[i], supported=True, reason='Scripted causal connection')
                   for i, f in enumerate(facts)})
        return raw, review

    def test_digest_bound_full_and_partial_chains(self):
        for variant in t.VARIANTS:
            raw, review = self.full_answer(variant)
            items = t.blocks(self.fixture, variant)
            self.assertTrue(t.grade(raw, review, items, variant)['complete'])
            review['facts']['component-wiring']['supported'] = False
            result = t.grade(raw, review, items, variant)
            self.assertFalse(result['complete'])
            self.assertEqual(result['missing'], ['component-wiring'])
            with self.assertRaisesRegex(ValueError, 'digest'):
                t.grade(raw + b' ', review, items, variant)

    def test_plausible_wrong_citation_and_unsupported_claim_rejected(self):
        raw, review = self.full_answer('edited')
        answer = json.loads(raw)
        answer['claims'][7]['citations'][0]['path'] = 'demos/merge-bouncer/rules.ts'
        raw = json.dumps(answer).encode()
        review['answer_sha256'] = t.digest(raw)
        with self.assertRaisesRegex(ValueError, 'outside supplied source'):
            t.grade(raw, review, t.blocks(self.fixture, 'edited'), 'edited')
        raw, review = self.full_answer('original')
        review['claims'][0]['supported'] = False
        result = t.grade(raw, review, t.blocks(self.fixture, 'original'), 'original')
        self.assertFalse(result['complete'])
        self.assertEqual(result['unsupported_claims'], [0])

    def test_actual_payload_reader_rejects_invocations_and_retries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'payloads').mkdir()
            (root / 'payloads/1.json').write_text(json.dumps(self.request()))
            event = dict(type='inference_started', request_payload=dict(path='payloads/1.json',
                raw_payload_id='raw_payload:1', kind={'type': 'inference_request'}))
            trace = root / 'trace.jsonl'
            trace.write_text(json.dumps({'payload': event}) + '\n')
            self.assertEqual(len(t.audit_trace(trace, self.fixture, 'original', 'source')['requests']), 1)
            trace.write_text(trace.read_text() * 2)
            with self.assertRaisesRegex(ValueError, 'one answer-generation request'):
                t.audit_trace(trace, self.fixture, 'original', 'source')
            trace.write_text(json.dumps({'payload': {'type': 'tool_call_started'}}) + '\n')
            with self.assertRaisesRegex(ValueError, 'tool invocation'):
                t.audit_trace(trace, self.fixture, 'original', 'source')

    def test_roster_retains_failures_and_rejects_missing_or_repeated_cells(self):
        rows = [dict(r, state='timeout') for r in t.ROSTER]
        result = t.summarize(rows)
        self.assertEqual(result['complete'], {'source': 0, 'causal': 0})
        self.assertEqual(len(result['attempts']), 4)
        for bad in (rows[:-1], rows[:3] + [rows[0]]):
            with self.assertRaisesRegex(ValueError, 'roster'):
                t.summarize(bad)

    def test_prepare_command_is_answer_only_and_common(self):
        commands = [t.command('/CLIENT', '/WORK', '/ANSWER',
                    t.packet(t.blocks(self.fixture, 'original'), order)) for order in t.ORDER]
        for cmd in commands:
            self.assertEqual(cmd[-1], t.PROMPT)
            for feature in ('shell_tool', 'unified_exec', 'apps', 'plugins', 'memories', 'multi_agent'):
                self.assertIn(feature, cmd)
            self.assertFalse(any('mcp_servers' in arg for arg in cmd))
        # The sole treatment is evidence permutation in developer_instructions.
        self.assertEqual([x for x in commands[0] if not x.startswith('developer_instructions=')],
                         [x for x in commands[1] if not x.startswith('developer_instructions=')])

    def test_only_authenticated_slot_path_is_normalized(self):
        contexts = []
        for i in (1, 2):
            workdir = f'/private/tmp/slots/slot-{i}/workdir'
            request = self.request()
            request['input'].insert(0, dict(type='message', role='user', content=[
                dict(type='input_text', text=f'cwd: {workdir}')]))
            with self.assertRaisesRegex(ValueError, 'question environment'):
                t.audit_request(request, self.fixture, 'original', 'source', workdir)
            evidence = (f'<environment_context>\n  <cwd>{workdir}</cwd>\n'
                        '<file_system type="restricted"><entry access="read"><path>'
                        f'{workdir}</path></entry></file_system>\n</environment_context>')
            request['input'][0]['content'][0]['text'] = evidence
            with mock.patch.object(t, 'ENVIRONMENT_SHA256', t.environment_digest(evidence, workdir)):
                with self.assertRaisesRegex(ValueError, 'question environment'):
                    t.audit_request(request, self.fixture, 'original', 'source', workdir + '-other')
                contexts.append(t.audit_request(request, self.fixture, 'original', 'source',
                                                workdir)['context_sha256'])
                request['input'][0]['content'][0]['text'] = evidence.replace(
                    '</environment_context>', 'Hidden extra instruction.</environment_context>')
                with self.assertRaisesRegex(ValueError, 'question environment'):
                    t.audit_request(request, self.fixture, 'original', 'source', workdir)
        self.assertEqual(contexts[0], contexts[1])

    def test_summary_binds_each_grade_and_packet_to_its_version(self):
        rows = []
        for plan in t.ROSTER:
            variant, order = plan['variant'], plan['order']
            raw, review = self.full_answer(variant)
            grade = t.grade(raw, review, t.blocks(self.fixture, variant), variant)
            audit = t.audit_request(self.request(variant, order), self.fixture, variant, order)
            rows.append(dict(plan, state='completed', answer_sha256=t.digest(raw), grade=grade,
                             audit={'requests': [audit]}, transport_review=True))
        self.assertEqual(t.summarize(rows)['complete'], {'source': 2, 'causal': 2})
        malformed = [dict(rows[0], answer_error='malformed JSON', grade=None), *rows[1:]]
        self.assertEqual(t.summarize(malformed)['complete'], {'source': 1, 'causal': 2})
        interrupted = [dict(t.ROSTER[0], state='interrupted'), *rows[1:]]
        self.assertEqual(t.summarize(interrupted)['observed_contrast'],
                         'transport failures retained; no complete answer contrast')
        rows[0]['audit']['requests'][0]['packet_sha256'] = rows[1]['audit']['requests'][0]['packet_sha256']
        with self.assertRaisesRegex(ValueError, 'assigned cell'):
            t.summarize(rows)


if __name__ == '__main__':
    unittest.main()
