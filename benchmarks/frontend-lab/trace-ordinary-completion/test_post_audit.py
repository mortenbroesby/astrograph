"""Post-collection regressions; the byte-pinned prospective tests stay intact."""
import copy
from pathlib import Path
import tempfile
import unittest
import trial as t
import post_audit as a


class Audit(unittest.TestCase):
    def test_roster_identity_is_required_even_when_every_check_passes(self):
        rows = [dict(slot=p['slot'], variant=p['variant'], treatment=p['arm']) for p in t.ROSTER]
        for row in rows:
            row.update({key: True for key in ('independent_review', 'tool_offer_audit',
                'source_delivery_audit', 'launch_audit', 'complete', 'factual_correctness',
                'active_source', 'citation_support', 'natural_active_binding_evidence',
                'unique_cited_binding_attribution')})
        a.roster(rows, 'treatment')
        self.assertEqual(a.outcome(rows)['name'], 'qualified')
        overlap = copy.deepcopy(rows)
        for row in overlap:
            if row['treatment'] == 'candidate':
                row['unique_cited_binding_attribution'] = None
        self.assertEqual(a.outcome(overlap)['name'], 'stopped')
        self.assertEqual(a.outcome(overlap)['failed'], [
            dict(slot=i, checks=['unique_cited_binding_attribution']) for i in (2, 3)])
        for field in ('slot', 'variant', 'treatment'):
            bad = copy.deepcopy(rows)
            bad[0][field] = bad[2][field]
            with self.assertRaises(ValueError):
                a.outcome(bad)
        for invalid_slot in (True, 1.0):
            with self.subTest(invalid_slot=invalid_slot):
                bad = [dict(rows[0], slot=invalid_slot), *rows[1:]]
                with self.assertRaisesRegex(ValueError, 'slot must be a JSON integer'):
                    a.outcome(bad)
        with self.assertRaises(ValueError):
            a.roster(rows[:-1], 'treatment')
        with self.assertRaises(ValueError):
            a.roster(rows + [rows[0]], 'treatment')

    def test_independent_pins_reject_valid_but_truncated_source(self):
        pins = t.read(t.HERE / 'audit-pins.json')['variants']
        for variant in ('original', 'edited'):
            root = t.ROOT / 'target/replay-review/held-out-fixture' / variant
            endpoints = {}
            for key in ('import', 'destination'):
                p = pins[variant][key + '_endpoint']
                raw = (root / p['path']).read_bytes()
                endpoints[key] = {k: p[k] for k in ('path','start_byte','end_byte','start_line','end_line')}
                endpoints[key]['excerpt'] = raw[p['start_byte']:p['end_byte']].decode()
            result = dict(status='resolved', kind='import', **endpoints)
            a.binding(result, root, pins[variant])
            bad = copy.deepcopy(result)
            bad['destination'].update(end_byte=54, end_line=3,
                                      excerpt=result['destination']['excerpt'][:10])
            with self.assertRaises(ValueError):
                a.binding(bad, root, pins[variant])
            for key in ('import', 'destination'):
                for field in ('start_byte', 'end_byte', 'start_line', 'end_line'):
                    bad = copy.deepcopy(result)
                    bad[key][field] = float(bad[key][field])
                    with self.assertRaisesRegex(ValueError, 'coordinates must be JSON integers'):
                        a.binding(bad, root, pins[variant])
                bad = copy.deepcopy(result)
                bad[key]['start_byte'] += 1
                with self.assertRaises(ValueError):
                    a.binding(bad, root, pins[variant])
                bad = copy.deepcopy(result)
                bad[key]['end_line'] += 1
                with self.assertRaises(ValueError):
                    a.binding(bad, root, pins[variant])
            bad = copy.deepcopy(result)
            bad['destination']['path'] = t.PREFIX + 'compute.worker.ts'
            with self.assertRaises(ValueError):
                a.binding(bad, root, pins[variant])

    def test_delivery_needs_every_frozen_fact_even_when_result_claims_pass(self):
        trace = dict(first_tool='tool_search', mcp_calls_by_tool={'follow_import': 1},
                     shell_commands=2, guidance_visible=True,
                     active_binding_delivered_by_astrograph=True, active_binding_shell_overlap=True)
        row = dict(treatment='candidate', launch_audit=True, tool_offer_audit=True,
                   source_delivery_audit=True, state='completed', **trace)
        facts = [{'id': 'binding'}, {'id': 'state'}]
        observed = dict(trace='verified payload hashes', source_export_verified=True,
                        launch_matches=True, shell_scope_verified=True, wrapper_scope_verified=True,
                        tool_inventory_verified=True, state='completed', returncode=0,
                        completed_turn=True, offered_mcp_tools=['follow_import'],
                        delivery_indicators={'binding': True, 'state': True}, **trace)
        self.assertEqual(a.session_audits(row, observed, facts), observed['delivery_indicators'])
        for delivery in ({'binding': True}, {'binding': True, 'state': False},
                         {'binding': True, 'state': True, 'other': True}):
            with self.subTest(delivery=delivery):
                with self.assertRaisesRegex(ValueError, 'source_delivery_audit failed'):
                    a.session_audits(row, dict(observed, delivery_indicators=delivery), facts)

        for change in ({'state': 'timeout'}, {'returncode': 1}, {'completed_turn': False}):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, 'terminal receipt incomplete'):
                    a.session_audits(row, observed | change, facts)
        for change in ({'first_tool': 'exec_command'}, {'mcp_calls_by_tool': {}}, {'shell_commands': 1}):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, 'reported trace field differs'):
                    a.session_audits(row | change, observed, facts)

    def test_reported_provenance_matches_frozen_base_commit_and_bytes(self):
        frozen = t.read(t.HERE / 'freeze.json')
        result = dict(base=frozen['base'], freeze_revision=a.FREEZE_REVISION, freeze_sha256=a.FREEZE_SHA256)
        a.published_freeze(result, frozen)
        for field in result:
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, 'published freeze provenance differs'):
                    a.published_freeze(result | {field: 'changed'}, frozen)

    def test_first_request_requires_candidate_guidance_in_the_tool_source(self):
        guidance = 'Exact guidance text'
        request = dict(input=[dict(role='developer', source=dict(type='tool_search', description=guidance))])
        a.first_guidance(request, 'candidate', guidance)
        a.first_guidance(dict(input=[]), 'shell', guidance)
        for input_items in ([], [dict(role='user', source=dict(type='tool_search', description=guidance))],
                            [dict(role='developer', source=dict(type='other', description=guidance))]):
            with self.assertRaisesRegex(ValueError, 'first-request guidance differs'):
                a.first_guidance(dict(input=input_items), 'candidate', guidance)

    def test_retained_trace_cannot_combine_two_threads(self):
        with tempfile.TemporaryDirectory() as work:
            slot = Path(work)
            trace = slot / 'traces/trace.jsonl'
            trace.parent.mkdir()
            trace.write_text('{"thread_id":"first"}\n{"thread_id":"second"}\n')
            with self.assertRaisesRegex(ValueError, 'exactly one thread'):
                a.session_trace(slot, 'candidate', 'guidance')

    def test_retained_command_matches_frozen_prompt_and_treatment(self):
        stage = Path('/private/tmp/study/slot-1')
        for arm, launched in (('shell', 'shell'), ('candidate', 'mcp')):
            argv = t.command(arm, stage, '/BINARY', '/CLIENT')
            stages = [stage.parent / f"slot-{row['slot']}" for row in t.ROSTER]
            a.launcher.native.scope(argv, stage / 'corpus', [*stages, Path('/private/var/tmp')], stage, launched)
            plan = dict(frozen_arm=arm, arm=launched, argv=argv)
            a.plan_command(plan, stage, '/BINARY', '/CLIENT')
            for change in ({'argv': argv[:-1] + ['another prompt']}, {'arm': 'other'}):
                with self.subTest(change=change):
                    with self.assertRaisesRegex(ValueError, 'retained launch differs'):
                        a.plan_command(plan | change, stage, '/BINARY', '/CLIENT')

    def test_material_spans_match_frozen_fact_alternatives(self):
        facts = t.read(t.HERE / 'freeze.json')['tasks']['original']
        material = t.read(t.HERE / 'audit-pins.json')['variants']['original']['material']
        a.freeze_material(facts, material)
        material['count'][0]['end_byte'] -= 1
        with self.assertRaisesRegex(ValueError, 'ranges differ from freeze'):
            a.freeze_material(facts, material)

    def test_same_length_stale_span_fails_independent_blob_pin(self):
        pin = t.read(t.HERE / 'audit-pins.json')['variants']['edited']['destination_endpoint']
        fixture = t.ROOT / 'target/replay-review/held-out-fixture/edited'
        raw = (fixture / pin['path']).read_bytes()
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            path = root / pin['path']
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            a.pin_source(pin, root)
            path.write_bytes(raw.replace(b'100_000', b'200_000'))
            self.assertEqual(path.stat().st_size, len(raw))
            with self.assertRaises(ValueError):
                a.pin_source(pin, root)

    def test_graded_answer_must_be_the_last_message_of_a_completed_turn(self):
        def message(text):
            return dict(type='item.completed', item=dict(type='agent_message', text=text))
        events = [message('earlier'), message('final'), dict(type='turn.completed')]
        a.completed_answer(events, b'final')
        for wrong in (b'earlier', b'final\\n'):
            with self.assertRaisesRegex(ValueError, 'differ from final'):
                a.completed_answer(events, wrong)
        with self.assertRaisesRegex(ValueError, 'no completed final turn'):
            a.completed_answer(events[:-1], b'final')

    def test_blind_grade_matches_variant_and_unlabelled_packet(self):
        row = dict(independent_review=True, variant='edited')
        key = dict(id='opaque', variant='edited')
        grade = dict(blind=True, variant='edited')
        packet = dict(id='opaque', variant='edited', answer={}, answer_sha256=a.hashlib.sha256(b'{}').hexdigest())
        self.assertEqual(a.blind_answer(row, key, grade, packet, 'e30=', b'{}'), {})
        for wrong in (dict(grade, blind=False), dict(grade, variant='original')):
            with self.assertRaisesRegex(ValueError, 'blind grade or source variant differs'):
                a.blind_answer(row, key, wrong, packet, 'e30=', b'{}')
        with self.assertRaisesRegex(ValueError, 'blinded packet differs'):
            a.blind_answer(row, key, grade, dict(packet, arm='candidate'), 'e30=', b'{}')

    def test_observed_use_does_not_claim_unique_attribution(self):
        fact = dict(path='active.ts', start_line=7, end_line=9)
        answer = dict(claims=[dict(citations=[dict(path='active.ts', start=7, end=9)])])
        self.assertTrue(a.cites(answer, [fact], [0]))
        answer['claims'].append(dict(citations=[]))
        self.assertFalse(a.cites(answer, [fact], [1]))
        answer['claims'][0]['citations'][0]['end'] = 8
        self.assertFalse(a.cites(answer, [fact], [0]))
        answer['claims'][0]['citations'][0]['path'] = 'inactive.ts'
        self.assertFalse(a.cites(answer, [fact], [0]))

if __name__ == '__main__':
    unittest.main()
