"""Prospective negative controls; synthetic source is not a scored interaction."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import trial as t
import guidance
import proxy
import grade

collect = t.load('connecting_test_collection', t.HERE / 'collect.py')


class ConnectingEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ('ui.tsx', 'old.ts', 'new.ts'):
            (self.root / name).write_bytes('α\r\nconnect\r\neffect\r\n'.encode())
        self.facts = [dict(id='connection', path='ui.tsx', alternatives=[[[2, 2]]]),
                      dict(id='effect', path='new.ts', alternatives=[[[3, 3]]])]
        self.frozen = dict(source_pins={'edited': t.source_pin(self.root)},
                           tasks={'edited': self.facts})
        self.answer = dict(claims=[
            dict(text='The control connects to the implementation.',
                 citations=[dict(path='ui.tsx', start=2, end=2)]),
            dict(text='The active implementation changes the visible state.',
                 citations=[dict(path='new.ts', start=3, end=3)])])
        self.support = {'connection': [0], 'effect': [1]}

    def score(self):
        return t.evidence(self.answer, 'edited', self.root, self.frozen, self.support)

    def test_missing_connecting_citation_fails_even_with_correct_prose(self):
        self.answer['claims'][0]['citations'][0].update(start=1, end=1)
        self.assertEqual(self.score()['missing'], ['connection'])

    def test_obsolete_target_fails_even_with_identical_bytes(self):
        self.answer['claims'][1]['citations'][0]['path'] = 'old.ts'
        self.assertEqual(self.score()['missing'], ['effect'])

    def test_unrelated_claim_does_not_launder_connection(self):
        self.support['connection'] = [1]
        self.assertEqual(self.score()['missing'], ['connection'])

    def test_same_length_source_edit_is_not_current(self):
        (self.root / 'new.ts').write_bytes('β\r\nconnect\r\neffect\r\n'.encode())
        with self.assertRaises(ValueError):
            self.score()

    def test_coordinates_alone_never_qualify(self):
        result = self.score()
        self.assertTrue(result['citation_coverage'])
        self.assertIsNone(result['factual_correctness'])
        self.assertFalse(result['qualified'])

    def test_authenticate_requires_complete_exact_span(self):
        raw = (self.root / 'ui.tsx').read_bytes()
        span = dict(path='ui.tsx', blob=t.blob(raw), start_byte=4, end_byte=11,
                    start_line=2, end_line=2, excerpt='connect')
        t.authenticate(span, self.root, span)
        shortened = span | dict(end_byte=7, excerpt='con')
        with self.assertRaises(ValueError):
            t.authenticate(shortened, self.root, span)
        with self.assertRaises(ValueError):
            t.authenticate(span | dict(start_line=1), self.root, span)

    def test_exact_delivery_must_be_cited_by_supporting_claim(self):
        task = self.frozen | dict(connecting_spans={'edited': [dict(fact_id='connection', path='ui.tsx',
            start_line=2, end_line=2, start_byte=4, end_byte=11)]})
        self.facts[0]['byte_alternatives'] = [[[4, 11]]]
        row = dict(exact_astrograph_spans=[dict(call_id='call-1', path='ui.tsx',
            start_byte=4, end_byte=11)], shell_delivered_lines=[['ui.tsx', 2]])
        found = collect.natural(row, task, 'edited', self.answer, self.support)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]['shell_overlap'])
        self.assertEqual(found[0]['unique_contribution'], 'unknown')
        self.support['connection'] = [1]
        self.assertEqual(collect.natural(row, task, 'edited', self.answer, self.support), [])

    def test_partial_tool_endpoint_cannot_prove_connection(self):
        task = self.frozen | dict(connecting_spans={'edited': [dict(fact_id='connection', path='ui.tsx',
            start_line=2, end_line=2, start_byte=4, end_byte=11)]})
        self.facts[0]['byte_alternatives'] = [[[4, 11]]]
        row = dict(exact_astrograph_spans=[dict(path='ui.tsx', start_byte=4, end_byte=7)],
                   shell_delivered_lines=[])
        self.assertEqual(collect.natural(row, task, 'edited', self.answer, self.support), [])

    def test_one_complete_connecting_span_suffices_with_full_answer_support(self):
        task = self.frozen | dict(connecting_spans={'edited': [dict(fact_id='connection', path='ui.tsx',
            start_line=2, end_line=2, start_byte=4, end_byte=11)]})
        self.facts[0]['alternatives'] = [[[1, 1], [2, 2]]]
        self.facts[0]['byte_alternatives'] = [[[0, 2], [4, 11]]]
        self.answer['claims'][0]['citations'][0].update(start=1, end=2)
        row = dict(exact_astrograph_spans=[dict(call_id='call-1', path='ui.tsx',
            start_byte=4, end_byte=11)], shell_delivered_lines=[])
        found = collect.natural(row, task, 'edited', self.answer, self.support)
        self.assertEqual(found[0]['matched_spans'], [dict(lines=[2,2], bytes=[4,11])])

    def test_unknown_prose_is_not_exact_tool_delivery(self):
        self.assertEqual(list(collect.source_rows('The import connects these files.')), [])


class ProviderGuidance(unittest.TestCase):
    def request(self, text):
        return dict(model='pinned', input=[dict(role='developer', content=[
            dict(type='tool_search', description=text)])])

    def test_first_request_requires_exact_generic_text(self):
        guidance.first_request(self.request(proxy.GUIDANCE), 'candidate')
        guidance.first_request(self.request('ordinary discovery'), 'shell')
        for arm, text in [('candidate', 'ordinary discovery'), ('shell', proxy.GUIDANCE),
                          ('candidate', proxy.GUIDANCE[:-1])]:
            with self.assertRaises(ValueError):
                guidance.first_request(self.request(text), arm)

    def test_user_echo_cannot_establish_guidance(self):
        request = self.request('ordinary discovery')
        request['input'].append(dict(role='user', content=[dict(text=proxy.GUIDANCE)]))
        with self.assertRaises(ValueError):
            guidance.first_request(request, 'candidate')
        # Absence means nowhere in the shell request, including echoed text.
        with self.assertRaises(ValueError):
            guidance.first_request(request, 'shell')

    def test_proxy_changes_only_initialize_instructions(self):
        raw = b'{"id":1,"result":{"capabilities":{}}}\n'
        self.assertEqual(proxy.transform(raw, 'tools/list', 'candidate'), raw)
        self.assertEqual(proxy.transform(raw, 'initialize', 'released'), raw)
        changed = json.loads(proxy.transform(raw, 'initialize', 'candidate'))
        self.assertEqual(changed['result'].pop('instructions'), proxy.GUIDANCE)
        self.assertEqual(changed, json.loads(raw))
        with self.assertRaises(ValueError):
            proxy.transform(b'{"result":{"instructions":"upstream"}}', 'initialize', 'candidate')


class Qualification(unittest.TestCase):
    def rows(self):
        return [dict(plan, treatment=plan['arm'], independent_review=True,
            state='completed', complete=True, factual_correctness=True,
            active_source=True, citation_support=True, launch_audit=True,
            tool_offer_audit=True, source_delivery_audit=True,
            first_request_guidance_audit=True, final_message_audit=True,
            natural_connecting_evidence=True, shell_overlap=True,
            unique_contribution='unknown', answer_sha256='a'*64,
            event_sha256='b'*64, source_manifest_sha256='c'*64,
            criteria_sha256='d'*64) for plan in t.ROSTER]

    def test_exactly_eight_balanced_sessions(self):
        self.assertEqual(len(t.ROSTER), 8)
        pairs = {(r['interaction'], r['variant']) for r in t.ROSTER}
        self.assertEqual(len(pairs), 4)
        for pair in pairs:
            self.assertEqual({r['arm'] for r in t.ROSTER if
                (r['interaction'], r['variant']) == pair}, {'shell', 'candidate'})

    def test_shell_overlap_does_not_disqualify_joint_delivery(self):
        self.assertEqual(t.outcome(self.rows())['name'], 'qualified')

    def test_shell_incomplete_is_recorded_without_changing_prototype_gate(self):
        rows = self.rows()
        next(r for r in rows if r['arm'] == 'shell').update(
            state='timeout', complete=False, final_message_audit=False, answer_sha256=None)
        self.assertEqual(t.outcome(rows)['name'], 'qualified')

    def test_any_missing_prototype_requirement_stops(self):
        for key in ('complete', 'natural_connecting_evidence', 'first_request_guidance_audit',
                    'final_message_audit'):
            rows = self.rows()
            next(r for r in rows if r['arm'] == 'candidate')[key] = False
            self.assertEqual(t.outcome(rows)['name'], 'stopped', key)

    def test_wrong_roster_identity_rejected(self):
        rows = self.rows()
        rows[0]['interaction'] = 'unfrozen'
        with self.assertRaises(ValueError):
            t.outcome(rows)

    def test_absent_independent_grade_remains_pending(self):
        rows = self.rows()
        rows[0]['independent_review'] = None
        self.assertIsNone(t.outcome(rows)['name'])
        self.assertIsNone(t.outcome(rows[:-1])['name'])

    def test_boolean_true_is_not_an_integer_slot(self):
        rows = self.rows()
        rows[0]['slot'] = True
        with self.assertRaises(ValueError):
            t.outcome(rows)

    def test_unbound_answer_or_uncompleted_session_stops(self):
        rows = self.rows()
        rows[1]['answer_sha256'] = None
        self.assertEqual(t.outcome(rows)['name'], 'stopped')
        rows = self.rows()
        rows[1]['state'] = 'timeout'
        self.assertEqual(t.outcome(rows)['name'], 'stopped')


class CompletedMessage(unittest.TestCase):
    def test_terminal_failure_is_retained_without_a_trace(self):
        with tempfile.TemporaryDirectory() as work:
            private = Path(work)
            slot = private / 'slot-3'
            slot.mkdir()
            (slot / 'terminal.json').write_text(
                '{"state":"launch-failed","exit_code":null,"seconds":0.1}')
            plan = dict(slot=3, interaction='dependency-map', variant='edited', frozen_arm='candidate')
            frozen = dict(interactions={'dependency-map': dict(source_pins={
                'edited': dict(manifest_sha256='a'*64)})}, settings=dict(model='model', effort='low'))
            with patch.object(t, 'sha', return_value='b'*64):
                row = collect.inspect_slot(private, plan, frozen)
            self.assertEqual(row['state'], 'launch-failed')
            self.assertEqual(row['transport_audit'], 'invalid or incomplete')
            self.assertIsNone(row['answer_sha256'])
            self.assertFalse(row['qualified'])

    def test_completed_answer_survives_missing_provider_transport(self):
        with tempfile.TemporaryDirectory() as work:
            private = Path(work)
            slot = private / 'slot-3'
            slot.mkdir()
            (slot / 'terminal.json').write_text('{"state":"completed","exit_code":0,"seconds":0.1}')
            raw = b'{"claims":[]}'
            (slot / 'answer').write_bytes(raw)
            events = [dict(type='item.completed', item=dict(type='agent_message', text=raw.decode())),
                      dict(type='turn.completed')]
            (slot / 'events').write_text(''.join(json.dumps(row) + '\n' for row in events))
            plan = dict(slot=3, interaction='dependency-map', variant='edited', frozen_arm='candidate')
            frozen = dict(interactions={'dependency-map': dict(source_pins={
                'edited': dict(manifest_sha256='a'*64)})}, settings=dict(model='model', effort='low'))
            with patch.object(t, 'sha', return_value='b'*64):
                row = collect.inspect_slot(private, plan, frozen)
            self.assertEqual(row['transport_audit'], 'invalid or incomplete')
            self.assertEqual(row['answer_sha256'], t.digest(raw))
            self.assertTrue(row['final_message_audit'])
            self.assertEqual(collect.natural(row, dict(connecting_spans={'edited': []}), 'edited',
                                             json.loads(raw), {}), [])
            grade_fields = {key:row[key] for key in ('interaction', 'variant', 'answer_sha256',
                                                     'source_manifest_sha256', 'criteria_sha256')}
            packet = grade_fields | dict(id='blind', answer=json.loads(raw))
            judgment = grade_fields | dict(id='blind', blind=True, independent_review=True,
                                           complete=False, factual_correctness=False,
                                           active_source=False, citation_support=False)
            grade.bound_grade(judgment, packet, row, raw)

    def test_malformed_final_answer_is_kept_for_blind_review(self):
        self.assertEqual(grade.parse_answer(b'plain final answer'),
                         {'unparsed_final_message': 'plain final answer'})

    def test_last_completed_message_must_equal_answer_bytes(self):
        with tempfile.TemporaryDirectory() as work:
            slot = Path(work)
            events = [dict(type='item.completed', item=dict(type='agent_message', text='earlier')),
                dict(type='item.completed', item=dict(type='agent_message', text='final')),
                dict(type='turn.completed')]
            (slot / 'events').write_text(''.join(json.dumps(e) + '\n' for e in events))
            (slot / 'answer').write_bytes(b'earlier')
            with self.assertRaises(ValueError):
                collect.completed_answer(slot)
            (slot / 'answer').write_bytes(b'final')
            self.assertEqual(collect.completed_answer(slot), b'final')

    def test_changed_source_version_or_answer_invalidates_blind_grade(self):
        raw = b'{"claims":[]}'
        row = dict(interaction='dependency-map', variant='edited', answer_sha256=t.digest(raw),
                   source_manifest_sha256='a'*64, criteria_sha256='b'*64)
        packet = row | dict(id='blind', answer=json.loads(raw))
        judgment = row | dict(id='blind', blind=True, independent_review=True, complete=True,
            factual_correctness=True, active_source=True, citation_support=True)
        grade.bound_grade(judgment, packet, row, raw)
        for key in ('variant', 'answer_sha256', 'source_manifest_sha256', 'criteria_sha256'):
            with self.assertRaises(ValueError):
                grade.bound_grade(judgment | {key: 'wrong'}, packet, row, raw)
        with self.assertRaises(ValueError):
            grade.bound_grade(judgment, packet, row, raw + b' ')


class LaunchSettings(unittest.TestCase):
    def test_scored_launch_settings_and_pins_bind_to_the_freeze(self):
        launcher = t.load('connecting_launch_inputs_test', t.HERE / 'launch.py')
        pinned = dict(client='one', binary='two', catalog='three', proxy='four', wrapper='five')
        frozen = dict(settings=dict(model='model', effort='low', deadline_seconds=100),
                      guidance_preflight=dict(pins=pinned))
        prep = dict(settings=dict(frozen['settings']), pins=dict(pinned))
        launcher.verify_preparation_inputs(prep, frozen, pinned)
        for key, value in (('model', 'other'), ('effort', 'high'), ('deadline_seconds', 9999),
                           ('deadline_seconds', 100.0)):
            with self.assertRaisesRegex(ValueError, 'differs from frozen settings'):
                launcher.verify_preparation_inputs(prep | dict(settings=prep['settings'] | {key: value}),
                                                    frozen, pinned)
        wrong = pinned | dict(catalog='other')
        with self.assertRaisesRegex(ValueError, 'differs from frozen pins'):
            launcher.verify_preparation_inputs(prep | dict(pins=wrong), frozen, wrong)

    def test_both_arms_receive_identical_plain_question_and_settings(self):
        commands = {arm: t.command(arm, Path('/SLOT'), '/BINARY', '/CLIENT', 'What happens?')
                    for arm in ('shell', 'candidate')}
        self.assertEqual({cmd[-1] for cmd in commands.values()}, {'What happens?' + t.FORMAT})
        self.assertFalse(any('mcp_servers' in arg for arg in commands['shell']))
        self.assertNotIn(proxy.GUIDANCE, commands['candidate'][-1])
        for cmd in commands.values():
            self.assertIn('--ephemeral', cmd)
            self.assertIn('model_reasoning_effort="low"', cmd)


if __name__ == '__main__':
    unittest.main()
