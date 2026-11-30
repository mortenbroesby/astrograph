"""Synthetic provenance controls; these are not study cases or reader judgments."""
import copy
import hashlib
import importlib.util
import json
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'recalibration', ROOT / 'benchmarks/citation-recalibration/study.py')
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


REPLAY_SPEC = importlib.util.spec_from_file_location(
    'strict_replay', ROOT / 'benchmarks/citation-recalibration/replay.py')


def make_receipt(phase, commitments, second=0, number=1):
    stamp = f'2026-11-30T12:00:{second:02d}Z'
    comment = dict(id=number,
                   html_url=f'https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-{number}',
                   issue_url='https://api.github.com/repos/mortenbroesby/astrograph/issues/299',
                   body=study.canonical(dict(study=study.ID, phase=phase, commitments=commitments)).decode(),
                   created_at=stamp, updated_at=stamp)
    return dict(comment=comment, sha256=study.sha(study.canonical(comment)))


class NativeWireInventoryTests(unittest.TestCase):
    def setUp(self):
        self.replay = importlib.util.module_from_spec(REPLAY_SPEC)
        REPLAY_SPEC.loader.exec_module(self.replay)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'payloads').mkdir()
        self.notice = self.root / 'payloads' / 'native-event.json'
        self.notice.write_bytes(study.canonical({'type': 'warning', 'message': 'Synthetic reminder.'}))
        self.event = dict(schema_version=1, seq=1, rollout_id='rollout', wall_time_unix_ms=1000,
                          thread_id='thread', codex_turn_id=None, payload=dict(
                              type='protocol_event_observed', event_type='warning', event_payload=dict(
                                  raw_payload_id='event-1', kind={'type': 'protocol_event'},
                                  path='payloads/native-event.json')))

    def wire(self):
        trace = study.canonical(self.event) + b'\n'
        (self.root / 'trace.jsonl').write_bytes(trace)
        return self.replay.native_inventory(self.root)

    def test_inventory_commits_benign_auxiliary_payload_bytes(self):
        inventory = self.wire()
        self.assertEqual(inventory, {
            'trace.jsonl': study.sha((self.root / 'trace.jsonl').read_bytes()),
            'payloads/native-event.json': study.sha(self.notice.read_bytes()),
        })
        self.notice.write_bytes(self.notice.read_bytes() + b' ')
        self.assertNotEqual(self.wire(), inventory)

    def test_tool_lifecycle_event_rejected(self):
        self.event['payload']['event_type'] = 'exec_command_begin'
        with self.assertRaisesRegex(ValueError, 'unexpected native protocol event'):
            self.wire()

    def test_event_kind_cannot_hide_tool_lifecycle(self):
        self.notice.write_bytes(study.canonical({'type': 'exec_command_begin'}))
        with self.assertRaisesRegex(ValueError, 'native protocol event payload mismatch'):
            self.wire()

    def test_missing_ancillary_payload_is_rejected(self):
        self.notice.unlink()
        with self.assertRaisesRegex(ValueError, 'missing readable input'):
            self.wire()

    def test_auxiliary_payload_path_cannot_escape_inventory(self):
        self.event['payload']['event_payload']['path'] = 'payloads/../trace.jsonl'
        with self.assertRaisesRegex(ValueError, 'unsafe native payload path'):
            self.wire()

    def test_changed_ancillary_payload_stops_before_frozen_replay(self):
        from shutil import copytree
        from unittest.mock import patch

        inventory = study.sha(study.canonical(self.wire()))
        for role in ('first', 'second'):
            wire = self.root / (role + '-wire')
            wire.mkdir()
            copytree(self.root / 'payloads', wire / 'payloads')
            (wire / 'trace.jsonl').write_bytes((self.root / 'trace.jsonl').read_bytes())

        comparison = b'{}'
        sealed = make_receipt('comparison', {'comparison.json': study.sha(comparison)}, 1, 21)
        audit = study.canonical({'comparison_receipt_sha256': sealed['sha256'],
                                 'inventories': {'first': inventory, 'second': inventory}})
        checked = make_receipt('wire-audit', {'wire-audit.json': study.sha(audit)}, 2, 22)
        for name, raw in {'comparison.json': comparison, 'wire-audit.json': audit,
                          'receipts.json': study.canonical({'comparison': sealed}),
                          'wire-audit-receipt.json': study.canonical(checked)}.items():
            (self.root / name).write_bytes(raw)
        remote = {entry['comment']['id']: entry['comment'] for entry in (sealed, checked)}
        with patch.object(self.replay.study, 'replay', return_value={'positive': True}) as frozen:
            self.assertEqual(self.replay.replay(self.root, remote.__getitem__), {'positive': True})
            path = self.root / 'first-wire' / 'payloads' / self.notice.name
            path.write_bytes(path.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'inventory differs'):
                self.replay.replay(self.root, remote.__getitem__)
            frozen.assert_called_once()


class ProvenanceTests(unittest.TestCase):
    def test_missing_receipt_stops_before_creating_packet(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'packet'
            with self.assertRaisesRegex(ValueError, 'protocol receipt'):
                study.generate({}, None, out, lambda _: self.fail('unexpected fetch'))
            self.assertFalse(out.exists())

    def test_live_lookup_uses_authenticated_cli(self):
        from unittest.mock import patch
        record = make_receipt('protocol', {})['comment']
        with patch.object(study.subprocess, 'check_output', return_value=study.canonical(record)) as run:
            self.assertEqual(study.fetch_comment(record['id']), record)
        self.assertEqual(run.call_args.args[0][:3], ['gh', 'api', '--hostname'])

    def test_offline_snapshot_rejects_missing_or_altered_records(self):
        record = make_receipt('protocol', {})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'publication.json'
            path.write_bytes(study.canonical({'comments': [record]}))
            fetch = study.publication_lookup(path)
            self.assertEqual(fetch(record['comment']['id']), record['comment'])
            with self.assertRaisesRegex(ValueError, 'missing publication record'):
                fetch(999)
            path.write_bytes(study.canonical({'comments': [dict(record, sha256='0'*64)]}))
            with self.assertRaisesRegex(ValueError, 'digest'):
                study.publication_lookup(path)

    def test_external_record_must_match_local_receipt(self):
        raw = b'synthetic protocol\n'
        receipt = make_receipt('protocol', {'protocol.json': study.sha(raw)})
        fetch = lambda _: receipt['comment']
        self.assertEqual(study.check_receipt(receipt, 'protocol', {'protocol.json': raw}, fetch).second, 0)
        altered = copy.deepcopy(receipt['comment'])
        altered['body'] += ' '
        with self.assertRaisesRegex(ValueError, 'external'):
            study.check_receipt(receipt, 'protocol', {'protocol.json': raw}, lambda _: altered)
        with self.assertRaisesRegex(ValueError, 'commitment'):
            study.check_receipt(receipt, 'protocol', {'protocol.json': raw + b' '}, fetch)

    def test_edited_or_wrong_issue_receipt_rejected(self):
        for field, value in [('updated_at', '2026-11-30T12:00:01Z'),
                             ('issue_url', 'https://api.github.com/repos/mortenbroesby/astrograph/issues/225')]:
            r = make_receipt('protocol', {'protocol.json': study.sha(b'x')})
            r['comment'][field] = value
            r['sha256'] = study.sha(study.canonical(r['comment']))
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.check_receipt(r, 'protocol', {'protocol.json': b'x'}, lambda _: r['comment'])

    def test_frozen_scorer_rejects_neighbor_fabricated_and_out_of_view(self):
        # Original toy source; no historical case, packet or real answer is opened.
        fixture = {'id': 'toy', 'question': 'Which pigment is used?',
                   'source': ['Pigment is cobalt.\n', 'Backup pigment is cobalt.\n', 'Crates are numbered.\n'],
                   'extra_source': 'A private note.\n', 'answer': 'Pigment is cobalt.',
                   'unsupported': 'Its supplier is Acme.'}
        for category in study.CATEGORIES:
            case, key = study.make_case(fixture, category, '0' * 16)
            result = study.anchor(case, key)
            expected = category in ('required', 'justified_abstention')
            with self.subTest(category=category):
                self.assertEqual(result['success'], expected)
        # The source rule permits a corroborating line outside the finite anchor.
        case, key = study.make_case(fixture, 'corroborating', '0' * 16)
        self.assertEqual(study.citation_controls(case, key), ['core', 'corroborating'])
        case['claims'][0]['citations'][1]['start'] = 3
        case['claims'][0]['citations'][1]['end'] = 3
        self.assertEqual(study.citation_controls(case, key), ['core', 'irrelevant'])

    def test_disputes_do_not_enter_error_denominators(self):
        rows = [dict(first='grounded', second='grounded', anchor='ungrounded'),
                dict(first='ungrounded', second='ungrounded', anchor='grounded'),
                dict(first='grounded', second='ungrounded', anchor='grounded'),
                dict(first='justified_abstention', second='justified_abstention', anchor='justified_abstention')]
        counts = study.counts(rows)
        self.assertEqual(counts['false_rejections'], {'numerator': 1, 'denominator': 1})
        self.assertEqual(counts['false_acceptances'], {'numerator': 1, 'denominator': 1})
        self.assertEqual(counts['disputes'], 1)
        self.assertEqual(counts['abstention_agreement'], {'numerator': 1, 'denominator': 1})

    def test_prepare_pins_committed_inputs_and_rejects_working_tree_drift(self):
        from unittest.mock import patch
        files = study.pinned_files()
        exclusions = dict(historical=[dict(id=str(n), text=f'Original exclusion {n}') for n in range(16)],
                          previously_graded=[])
        def committed(argv, **kwargs):
            return files[argv[-1].rsplit('/', 1)[-1]]
        with patch.object(study.subprocess, 'check_output', side_effect=committed):
            protocol = study.prepare('a'*40, exclusions, dict(model='toy-model', client='toy-client'))
        self.assertEqual(protocol['case_count'], 24)
        self.assertEqual(protocol['files'], {k:study.sha(v) for k,v in files.items()})
        self.assertEqual(protocol['scorer_sha256'], study.SCORER_SHA)
        self.assertEqual(protocol['exclusions_sha256'], study.sha(study.canonical(exclusions)))
        with patch.object(study.subprocess, 'check_output', return_value=b'changed input'):
            with self.assertRaisesRegex(ValueError, 'pinned commit'):
                study.prepare('a'*40, exclusions, dict(model='toy-model', client='toy-client'))


class NativeTraceTests(unittest.TestCase):
    """Original transport fixtures, with no live reader or study source."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root/'payloads').mkdir()
        self.prompt = b'Synthetic input only.\n'
        self.output = b'[{"id":"toy","verdict":"grounded","rationale":"Synthetic."}]'
        self.wrapper = dict(model='synthetic-model', tools=[], input=[
            dict(type='additional_tools',role='developer',tools=[]),
            dict(type='message',role='developer',content=[dict(type='input_text',text='Read the supplied source.')]),
            dict(type='message',role='user',content=[dict(type='input_text',text='<environment_context>scratch</environment_context>')]),
            dict(type='message',role='user',content=[dict(type='input_text',text=study.PROMPT_SLOT)])])
        self.request = copy.deepcopy(self.wrapper)
        self.request['input'][-1]['content'][0]['text'] = self.prompt.decode()
        self.response = dict(response_id='synthetic-response', output_items=[dict(
            type='message',role='assistant',phase='final_answer',content=[dict(type='output_text',text=self.output.decode())])])
        self.events = [dict(thread_id='synthetic-thread', codex_turn_id='synthetic-turn', seq=i,
                            wall_time_unix_ms=1000+i, payload=dict(type=name)) for i,name in enumerate(
            ('thread_started','codex_turn_started','inference_started','inference_completed'))]
        self.events[2]['payload'].update(inference_call_id='synthetic-call',request_payload=dict(path='payloads/request.json'))
        self.events[3]['payload'].update(inference_call_id='synthetic-call',response_payload=dict(path='payloads/response.json'),response_id='synthetic-response')
        self.write()

    def write(self):
        (self.root/'trace.jsonl').write_bytes(b'\n'.join(study.canonical(e) for e in self.events))
        (self.root/'payloads/request.json').write_bytes(study.canonical(self.request))
        (self.root/'payloads/response.json').write_bytes(study.canonical(self.response))

    def inspect(self):
        return study.inspect_native_trace(self.root,self.prompt,self.output,self.wrapper)

    def test_exact_native_wrapper_request_completion_and_raw_bytes_bound(self):
        record = self.inspect()
        self.assertEqual(record['session'],'synthetic-thread')
        self.assertEqual(record['request'],self.request)
        self.assertEqual(set(record['files']),{'trace.jsonl','payloads/request.json','payloads/response.json'})
        self.assertEqual(record['files']['payloads/request.json'],study.sha(study.canonical(self.request)))

    def test_wrapper_slot_must_be_only_final_user_input(self):
        wrapper = copy.deepcopy(self.wrapper)
        wrapper['input'].insert(-1,dict(type='message',role='user',content=[dict(type='input_text',text='Prior grade: grounded')]))
        with self.assertRaisesRegex(ValueError,'extraneous user'):
            study.check_native_wrapper(wrapper)

    def test_changed_native_context_tools_history_and_prompt_rejected(self):
        original = copy.deepcopy(self.request)
        attacks = [lambda r:r.update(tools=[dict(type='shell')]),
                   lambda r:r['input'][0].update(tools=[dict(type='namespace',name='functions',tools=[dict(name='exec')])]),
                   lambda r:r.update(previous_response_id='prior-response'),
                   lambda r:r.update(unknown_context='Answer key'),
                   lambda r:r['input'][1]['content'][0].update(text='A leaked expectation'),
                   lambda r:r['input'][-1]['content'][0].update(text='changed input')]
        for mutate in attacks:
            self.request = copy.deepcopy(original)
            mutate(self.request)
            self.write()
            with self.subTest(request=self.request),self.assertRaises(ValueError):
                self.inspect()

    def test_extra_native_turn_inference_or_tool_event_rejected(self):
        for event in (self.events[2], dict(thread_id='synthetic-thread',codex_turn_id='synthetic-turn',
                                          seq=5,wall_time_unix_ms=1005,payload=dict(type='tool_started'))):
            self.events.append(event)
            self.write()
            with self.assertRaisesRegex(ValueError,'isolated inference'):
                self.inspect()
            self.events.pop()

    def test_changed_native_completion_rejected(self):
        self.response['output_items'][0]['content'][0]['text'] += ' '
        self.write()
        with self.assertRaisesRegex(ValueError,'completion/output'):
            self.inspect()

    def test_native_launch_without_completion_needs_explicit_absence(self):
        self.events.pop()
        self.write()
        with self.assertRaisesRegex(ValueError,'isolated inference'):
            self.inspect()
        record = study.inspect_native_trace(self.root,self.prompt,b'',self.wrapper,absent_output=True)
        self.assertEqual(set(record['files']),{'trace.jsonl','payloads/request.json'})

    def test_native_duplicate_request_fields_rejected(self):
        path = self.root/'payloads/request.json'
        path.write_bytes(b'{"tools":[{"type":"shell"}],'+path.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError,'duplicate JSON field'):
            self.inspect()

    def test_native_outbound_session_identity_cannot_differ_from_trace(self):
        self.request['client_metadata'] = dict(thread_id='unrelated-thread')
        self.write()
        with self.assertRaisesRegex(ValueError,'session metadata'):
            self.inspect()

    def test_native_template_itself_cannot_leak_design_labels(self):
        self.wrapper['input'][1]['content'][0]['text'] = 'Use the prior grade from #299'
        with self.assertRaisesRegex(ValueError,'study context'):
            study.check_native_wrapper(self.wrapper)

    def test_native_payload_cannot_escape_or_follow_symlink(self):
        self.events[2]['payload']['request_payload']['path'] = '../request.json'
        self.write()
        with self.assertRaisesRegex(ValueError,'unsafe native'):
            self.inspect()
        self.events[2]['payload']['request_payload']['path'] = 'payloads/request.json'
        self.write()
        (self.root/'payloads/request.json').unlink()
        (self.root/'payloads/request.json').symlink_to(self.root/'payloads/response.json')
        with self.assertRaisesRegex(ValueError,'readable input'):
            self.inspect()


class SyntheticChainTests(unittest.TestCase):
    """Byte and chronology attacks on a synthetic 24-row bundle, never the study bank."""


    def setUp(self):
        from unittest.mock import patch
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        # Distinct synthetic token records are mechanical fixtures, not a held-out sample.
        self.bank = []
        for n in range(24):
            token = hashlib.sha512(f'synthetic-token-{n}'.encode()).hexdigest()
            self.bank.append(dict(id=f'toy-{n}', question='Read the synthetic token ' + token,
                                  source=[token+'\n', token+'\n', 'Unrelated packing instruction.\n'],
                                  extra_source='Not permitted.\n', unsupported='Unverified assertion.'))
        self.protocol = dict(study=study.ID, version=2, seed=827, generator_revision='a'*40, replacement_limit=1,
                             reader=dict(model='synthetic-model', client='synthetic-recorder'))
        self.exclusions = dict(historical=[dict(id=str(n), text='excluded historical token '+str(n))
                                          for n in range(16)], previously_graded=[])
        self.load_patch = patch.object(study, 'load', return_value=self.bank)
        self.load_patch.start()
        self.addCleanup(self.load_patch.stop)
        self.prepare_patch = patch.object(study, 'prepare', return_value=self.protocol)
        self.prepare_patch.start()
        self.addCleanup(self.prepare_patch.stop)
        self.challenge = 'c'*64
        self.files = study.construct(self.protocol, self.exclusions, self.challenge)
        self.files['protocol.json'] = study.canonical(self.protocol)
        self.files['exclusions.json'] = study.canonical(self.exclusions)
        self.receipts = {}
        self.remote = {}
        self.add_receipt('protocol', {'protocol.json': self.files['protocol.json']}, 0)
        self.start = dict(challenge=self.challenge, protocol_receipt_sha256=self.receipts['protocol']['sha256'],
                          inputs=study.generation_inputs(self.protocol, self.exclusions),
                          command=['synthetic-python', 'generate'], cwd=str(Path.cwd().resolve()),
                          output=str((self.root/'synthetic-only-packet').resolve()),
                          operator=dict(identity='operator', session='operator-session'),
                          witness=dict(identity='generation-witness', session='witness-session'))
        self.files['generation-start.json'] = study.canonical(self.start)
        self.files['challenge-history.json'] = study.canonical([])
        self.add_receipt('generation-start', {k: self.files[k] for k in ('generation-start.json','challenge-history.json')}, 1)
        self.files['generation-witness.txt'] = b'Synthetic independent observation and invocation; not authenticated.'
        generation = dict(witness_record_sha256=study.sha(self.files['generation-witness.txt']), witness=self.start['witness'], start_receipt_sha256=self.receipts['generation-start']['sha256'],
                          **{k:self.start[k] for k in ('challenge','command','inputs','cwd','output')},
                          output_was_absent=True, cache_disabled=True, exclusions_checked=True, exit_status=0,
                          case_count=24, primary_categories={k:3 for k in study.CATEGORIES}, run_id='synthetic-run', url='https://invalid.example/synthetic-run',
                          started_at='2026-11-30T12:00:02Z', completed_at='2026-11-30T12:00:03Z',
                          generator_revision='a'*40,
                          files={k: study.sha(self.files[k]) for k in ('packet.json', 'answer-key.json', 'first.txt', 'second.txt')})
        self.files['generation.json'] = study.canonical(generation)
        self.add_receipt('packet', {k: self.files[k] for k in ('packet.json', 'answer-key.json', 'first.txt', 'second.txt', 'generation.json', 'generation-witness.txt')}, 4)
        self.dispatch_start = dict(packet_receipt_sha256=self.receipts['packet']['sha256'],
                                   inputs={r:study.sha(self.files[r+'.txt']) for r in ('first','second')},
                                   reader=self.protocol['reader'], replacement_limit=1,
                                   invocations={r:['synthetic-client',r] for r in ('first','second')},
                                   observers={r:dict(identity='dispatch-observer',session='observer-session') for r in ('first','second')})
        self.files['dispatch-start.json'] = study.canonical(self.dispatch_start)
        self.add_receipt('dispatch-start', {'dispatch-start.json':self.files['dispatch-start.json']}, 5)
        cases = json.loads(self.files['packet.json'])
        for i, reader in enumerate(('first', 'second')):
            order = cases if i == 0 else list(reversed(cases))
            output = study.canonical([dict(id=c['id'], verdict='grounded', rationale='Synthetic fixture vote.') for c in order])
            prompt = self.files[reader + '.txt']
            self.files[reader+'-witness.txt'] = b'Synthetic independent launch and completion observation.'
            record = dict(reader=reader, attempt=1, session='synthetic-'+reader, sent_at='2026-11-30T12:00:06Z',
                          completed_at='2026-11-30T12:00:07Z',
                          request=dict(model='synthetic-model', client='synthetic-recorder',
                                       messages=[dict(role='user', content=prompt.decode())], tools=[], history=[]),
                          input_sha256=study.sha(prompt), output_sha256=study.sha(output),
                          platform_evidence=dict(url='https://invalid.example/event', sha256=study.sha(self.files[reader+'-witness.txt'])))
            self.observe(record)
            self.files[reader+'-dispatch.json'] = study.canonical(record)
            self.files[reader+'-output.json'] = output
            self.add_receipt(reader+'-dispatch', {reader+'-dispatch.json': study.canonical(record)}, 8)
            self.add_receipt(reader+'-seal', {reader+'-output.json': output, reader+'-dispatch.json': study.canonical(record)}, 9)
        comparison = dict(not_before='2026-11-30T12:00:10Z',
                          seals={r: self.receipts[r+'-seal']['sha256'] for r in ('first', 'second')})
        self.files['comparison.json'] = study.canonical(comparison)
        self.add_receipt('comparison', {'comparison.json': self.files['comparison.json']}, 11)
        self.write()

    def observe(self, record):
        reader = record['reader']
        record['observation'] = dict(observer=self.dispatch_start['observers'][reader], session=record['session'],
                                     command=self.dispatch_start['invocations'][reader],
                                     dispatch_start_sha256=self.receipts['dispatch-start']['sha256'],
                                     request_sha256=study.sha(study.canonical(record['request'])),
                                     output_sha256=record['output_sha256'], launched_at=record['sent_at'],
                                     completed_at=record['completed_at'])

    def generate(self, out):
        return study.generate(self.protocol, self.receipts['protocol'], out, self.remote.__getitem__, self.exclusions,
                              start=self.start, start_receipt=self.receipts['generation-start'], history=[],
                              command=self.start['command'])

    def add_receipt(self, phase, files, second):
        receipt = make_receipt(phase, {k: study.sha(v) for k,v in files.items()}, second, len(self.remote)+1)
        self.receipts[phase] = receipt
        self.remote[receipt['comment']['id']] = copy.deepcopy(receipt['comment'])

    def write(self):
        for name, raw in self.files.items():
            (self.root/name).write_bytes(raw)
        (self.root/'receipts.json').write_bytes(study.canonical(self.receipts))

    def comparison(self, second=14):
        self.files['comparison.json'] = study.canonical(dict(
            not_before=f'2026-11-30T12:00:{second-1:02d}Z',
            seals={r:self.receipts[r+'-seal']['sha256'] for r in ('first','second')}))
        self.add_receipt('comparison', {'comparison.json':self.files['comparison.json']}, second)

    def replacement(self, reader='first', failed_output=b'', output_present=False):
        failed = json.loads(self.files[reader+'-dispatch.json'])
        failed['output_sha256'] = study.sha(failed_output)
        self.observe(failed)
        self.files[reader+'-failed-witness.txt'] = self.files[reader+'-witness.txt']
        self.files[reader+'-failed-dispatch.json'] = study.canonical(failed)
        self.files[reader+'-failed-output.json'] = failed_output
        self.files[reader+'-failure.json'] = study.canonical(dict(reason='Synthetic provider failure', output_present=output_present))
        self.add_receipt(reader+'-failure', {reader+suffix:self.files[reader+suffix] for suffix in
                                          ('-failed-dispatch.json','-failed-output.json','-failure.json')}, 8)
        success = json.loads(self.files[reader+'-dispatch.json'])
        success.update(attempt=2, session=reader+'-replacement', sent_at='2026-11-30T12:00:09Z',
                       completed_at='2026-11-30T12:00:10Z')
        self.observe(success)
        self.files[reader+'-dispatch.json'] = study.canonical(success)
        self.add_receipt(reader+'-dispatch', {reader+'-dispatch.json':self.files[reader+'-dispatch.json']}, 11)
        self.add_receipt(reader+'-seal', {reader+s:self.files[reader+s] for s in ('-dispatch.json','-output.json')}, 12)
        self.comparison()
        self.write()

    def test_single_failed_attempt_is_sealed_before_fresh_identical_replacement(self):
        self.replacement()
        report = self.run_replay()
        self.assertEqual(report['invalid'], 1)
        self.assertFalse(report['failed_attempts'][0]['output_present'])
        self.assertEqual(report['overall']['answers'], 24)

    def test_both_readers_can_replace_once_with_eleven_receipts(self):
        self.replacement()
        self.replacement('second', b'not a complete verdict', True)
        self.assertEqual(len(self.receipts), 11)
        self.assertEqual(self.run_replay()['invalid'], 2)

    def test_valid_verdict_cannot_be_replaced(self):
        self.replacement(failed_output=self.files['first-output.json'], output_present=True)
        with self.assertRaisesRegex(ValueError, 'valid verdict'):
            self.run_replay()

    def test_failure_seal_and_strict_replacement_order_required(self):
        self.replacement()
        self.receipts.pop('first-failure')
        self.write()
        with self.assertRaisesRegex(ValueError, 'sealed failed attempt'):
            self.run_replay()

    def test_replacement_at_failure_timestamp_is_ambiguous(self):
        self.replacement()
        record = json.loads(self.files['first-dispatch.json'])
        record['sent_at'] = '2026-11-30T12:00:08Z'
        self.observe(record)
        self.files['first-dispatch.json'] = study.canonical(record)
        self.write()
        with self.assertRaisesRegex(ValueError,'dispatch chronology'):
            self.run_replay()

    def test_replacement_cannot_change_exact_input(self):
        self.replacement()
        record = json.loads(self.files['first-dispatch.json'])
        record['request']['messages'][0]['content'] += ' More instructions.'
        self.observe(record)
        self.files['first-dispatch.json'] = study.canonical(record)
        self.write()
        with self.assertRaisesRegex(ValueError,'transmitted request'):
            self.run_replay()

    def test_generation_operator_or_witness_cannot_be_reader(self):
        for actor in ('operator','witness'):
            original = self.start[actor]['session']
            self.start[actor]['session'] = 'synthetic-first'
            self.files['generation-start.json'] = study.canonical(self.start)
            self.add_receipt('generation-start', {k:self.files[k] for k in ('generation-start.json','challenge-history.json')}, 1)
            generation = json.loads(self.files['generation.json'])
            generation['witness'] = self.start['witness']
            generation['start_receipt_sha256'] = self.receipts['generation-start']['sha256']
            self.files['generation.json'] = study.canonical(generation)
            self.add_receipt('packet', {k:self.files[k] for k in ('packet.json','answer-key.json','first.txt','second.txt',
                                                              'generation.json','generation-witness.txt')}, 4)
            self.dispatch_start['packet_receipt_sha256'] = self.receipts['packet']['sha256']
            self.files['dispatch-start.json'] = study.canonical(self.dispatch_start)
            self.add_receipt('dispatch-start', {'dispatch-start.json':self.files['dispatch-start.json']}, 5)
            self.write()
            with self.subTest(actor=actor),self.assertRaisesRegex(ValueError,'cannot be reader'):
                self.run_replay()
            self.start[actor]['session'] = original

    def test_second_failure_stops_without_scorer(self):
        from unittest.mock import patch
        self.replacement()
        self.files['first-output.json'] = b'failed replacement'
        record = json.loads(self.files['first-dispatch.json'])
        record['output_sha256'] = study.sha(self.files['first-output.json'])
        self.observe(record)
        self.files['first-dispatch.json'] = study.canonical(record)
        self.add_receipt('first-dispatch', {'first-dispatch.json':self.files['first-dispatch.json']}, 11)
        self.add_receipt('first-seal', {k:self.files[k] for k in ('first-dispatch.json','first-output.json')}, 12)
        self.comparison()
        self.write()
        with patch.object(study, 'anchor', side_effect=AssertionError('scorer ran')):
            with self.assertRaisesRegex(ValueError, 'invalid or incomplete'):
                self.run_replay()

    def test_missing_starts_and_witness_binding_stop_replay(self):
        for phase in ('generation-start','dispatch-start'):
            receipt = self.receipts.pop(phase)
            self.write()
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                self.run_replay()
            self.receipts[phase] = receipt
        self.write()
        generation = json.loads(self.files['generation.json'])
        generation['output_was_absent'] = False
        self.files['generation.json'] = study.canonical(generation)
        self.add_receipt('packet', {k:self.files[k] for k in ('packet.json','answer-key.json','first.txt','second.txt','generation.json','generation-witness.txt')}, 4)
        self.write()
        with self.assertRaisesRegex(ValueError, 'fresh output'):
            self.run_replay()

    def test_challenge_changes_packet_and_both_ordered_prompts(self):
        changed = study.construct(self.protocol, self.exclusions, 'd'*64)
        for name in ('packet.json','answer-key.json','first.txt','second.txt'):
            self.assertNotEqual(changed[name], self.files[name])

    def test_reused_challenge_is_rejected_against_authenticated_history(self):
        old = copy.deepcopy(self.start)
        history = [dict(start=old, history=[], receipt=make_receipt('generation-start', {
            'generation-start.json':study.sha(study.canonical(old)),
            'challenge-history.json':study.sha(study.canonical([]))}, 0, 100))]
        history[0]['receipt']['comment']['created_at'] = '2026-11-29T12:00:00Z'
        history[0]['receipt']['comment']['updated_at'] = '2026-11-29T12:00:00Z'
        history[0]['receipt']['sha256'] = study.sha(study.canonical(history[0]['receipt']['comment']))
        self.remote[100] = copy.deepcopy(history[0]['receipt']['comment'])
        self.add_receipt('generation-start', {'generation-start.json':study.canonical(self.start),
                                              'challenge-history.json':study.canonical(history)}, 1)
        with self.assertRaisesRegex(ValueError, 'reused challenge'):
            study.check_generation_start(self.protocol, self.receipts['protocol'], self.exclusions, self.start,
                                         self.receipts['generation-start'], history, self.remote.__getitem__)

    def test_preexisting_output_stops_before_constructing(self):
        from unittest.mock import patch
        out = Path(self.start['output'])
        out.mkdir()
        sentinel = out/'pre-existing'
        sentinel.write_bytes(b'old packet')
        with patch.object(study, 'construct', side_effect=AssertionError('constructed a pre-existing packet')):
            with self.assertRaises(FileExistsError):
                self.generate(out)
        self.assertEqual(sentinel.read_bytes(), b'old packet')

    def test_tied_success_receipt_timestamps_are_ambiguous(self):
        record = self.files['first-dispatch.json']
        self.add_receipt('first-seal', {'first-dispatch.json':record,'first-output.json':self.files['first-output.json']}, 8)
        self.write()
        with self.assertRaisesRegex(ValueError, 'tied timestamps'):
            self.run_replay()

    def test_changed_observation_or_observer_cannot_establish_launch(self):
        original = self.files['first-dispatch.json']
        for key, value in [('session','invented-session'), ('request_sha256','0'*64),
                           ('observer',self.start['operator'])]:
            record = json.loads(original)
            record['observation'][key] = value
            self.files['first-dispatch.json'] = study.canonical(record)
            self.write()
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'observer|observation'):
                self.run_replay()

    def run_replay(self):
        return study.replay(self.root, self.remote.__getitem__)

    def test_synthetic_chain_is_consistency_only(self):
        report = self.run_replay()
        self.assertIn('consistency-only', report['status'])
        self.assertEqual(report['overall']['answers'], 24)
        self.assertEqual({v['answers'] for v in report['by_evidence_type'].values()}, {3})
        self.assertEqual(report['overall']['reader_agreement'], dict(numerator=24, denominator=24))
        self.assertEqual(report['overall']['false_rejections']['denominator'], 24)
        self.assertTrue(report['unknowns'])

    def use_native_wire(self):
        wrapper = dict(model='synthetic-model', tools=[], input=[dict(type='message',role='user',
                       content=[dict(type='input_text',text=study.PROMPT_SLOT)])])
        self.protocol['reader']['native_wrapper'] = wrapper
        self.files['protocol.json'] = study.canonical(self.protocol)
        self.add_receipt('protocol', {'protocol.json':self.files['protocol.json']}, 0)
        self.start.update(protocol_receipt_sha256=self.receipts['protocol']['sha256'],
                          inputs=study.generation_inputs(self.protocol,self.exclusions))
        self.files['generation-start.json'] = study.canonical(self.start)
        self.add_receipt('generation-start', {k:self.files[k] for k in ('generation-start.json','challenge-history.json')}, 1)
        generation = json.loads(self.files['generation.json'])
        generation.update(start_receipt_sha256=self.receipts['generation-start']['sha256'],inputs=self.start['inputs'])
        self.files['generation.json'] = study.canonical(generation)
        self.add_receipt('packet', {k:self.files[k] for k in ('packet.json','answer-key.json','first.txt','second.txt',
                                                          'generation.json','generation-witness.txt')}, 4)
        self.dispatch_start.update(packet_receipt_sha256=self.receipts['packet']['sha256'],reader=self.protocol['reader'])
        self.files['dispatch-start.json'] = study.canonical(self.dispatch_start)
        self.add_receipt('dispatch-start', {'dispatch-start.json':self.files['dispatch-start.json']}, 5)
        for reader in ('first','second'):
            root = self.root/(reader+'-wire')
            (root/'payloads').mkdir(parents=True)
            record = json.loads(self.files[reader+'-dispatch.json'])
            request = copy.deepcopy(wrapper)
            request['input'][-1]['content'][0]['text'] = self.files[reader+'.txt'].decode()
            events = [dict(thread_id=record['session'],codex_turn_id=reader+'-turn',seq=i,wall_time_unix_ms=1000+i,
                           payload=dict(type=n)) for i,n in enumerate(
                               ('thread_started','codex_turn_started','inference_started','inference_completed'))]
            events[2]['payload'].update(inference_call_id='synthetic-call',request_payload=dict(path='payloads/request.json'))
            events[3]['payload'].update(inference_call_id='synthetic-call',response_payload=dict(path='payloads/response.json'),response_id='synthetic-response')
            (root/'trace.jsonl').write_bytes(b'\n'.join(study.canonical(e) for e in events))
            (root/'payloads/request.json').write_bytes(study.canonical(request))
            (root/'payloads/response.json').write_bytes(study.canonical(dict(response_id='synthetic-response',output_items=[
                dict(type='message',role='assistant',phase='final_answer',content=[dict(type='output_text',text=self.files[reader+'-output.json'].decode())])])))
            wire = study.inspect_native_trace(root,self.files[reader+'.txt'],self.files[reader+'-output.json'],wrapper)
            record.update(request=request,wire=wire['files'])
            self.observe(record)
            self.files[reader+'-dispatch.json'] = study.canonical(record)
            self.add_receipt(reader+'-dispatch', {reader+'-dispatch.json':self.files[reader+'-dispatch.json']}, 8)
            self.add_receipt(reader+'-seal', {reader+s:self.files[reader+s] for s in ('-dispatch.json','-output.json')}, 9)
        self.comparison(11)
        self.write()

    def test_native_wire_reconstructs_both_exact_reader_inputs_and_completions(self):
        self.use_native_wire()
        self.assertEqual(self.run_replay()['overall']['reader_agreement'],dict(numerator=24,denominator=24))

    def test_native_byte_change_even_without_semantic_change_stops(self):
        self.use_native_wire()
        path = self.root/'first-wire/payloads/request.json'
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'wire binding'):
            self.run_replay()

    def test_changed_witness_transcript_cannot_be_substituted(self):
        for name in ('generation-witness.txt','first-witness.txt'):
            original = (self.root/name).read_bytes()
            (self.root/name).write_bytes(original+b' altered')
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.run_replay()
            (self.root/name).write_bytes(original)

    def test_cli_does_not_certify_even_a_consistent_synthetic_chain(self):
        from unittest.mock import patch
        with patch.object(study.sys, 'argv', ['study.py', 'replay', str(self.root)]), \
             patch.object(study, 'fetch_comment', side_effect=self.remote.__getitem__), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as stopped:
                study.main()
        self.assertEqual(stopped.exception.code, 2)

    def test_generate_is_receipt_gated_and_never_overwrites(self):
        out = self.root / 'synthetic-only-packet'
        receipt = self.receipts['protocol']
        commitments = self.generate(out)
        self.assertEqual(commitments, {k: study.sha(self.files[k]) for k in ('packet.json','answer-key.json','first.txt','second.txt')})
        with self.assertRaises(FileExistsError):
            self.generate(out)
        self.assertEqual((out/'first.txt').read_bytes(), self.files['first.txt'])
        other = self.root / 'never-created'
        with self.assertRaisesRegex(ValueError, 'external'):
            study.generate(self.protocol, receipt, other, lambda _: {}, self.exclusions,
                           start=self.start, start_receipt=self.receipts['generation-start'], history=[],
                           command=self.start['command'])
        self.assertFalse(other.exists())

    def test_protocol_receipt_alone_cannot_generate(self):
        out = self.root / 'must-not-exist'
        with self.assertRaisesRegex(ValueError, 'generation.start'):
            study.generate(self.protocol, self.receipts['protocol'], out,
                           self.remote.__getitem__, self.exclusions)
        self.assertFalse(out.exists())

    def test_missing_seal_prevents_any_scorer_call(self):
        from unittest.mock import patch
        # A malformed first output must remain unparsed while the second seal is absent.
        raw = b'not JSON: synthetic failed response'
        self.files['first-output.json'] = raw
        record = json.loads(self.files['first-dispatch.json'])
        record['output_sha256'] = study.sha(raw)
        self.observe(record)
        dispatch = study.canonical(record)
        self.files['first-dispatch.json'] = dispatch
        self.add_receipt('first-dispatch', {'first-dispatch.json': dispatch}, 8)
        self.add_receipt('first-seal', {'first-dispatch.json': dispatch, 'first-output.json': raw}, 9)
        self.receipts.pop('second-seal')
        self.write()
        with patch.object(study, 'anchor', side_effect=AssertionError('scorer ran before seals')):
            with self.assertRaisesRegex(ValueError, 'second-seal receipt'):
                self.run_replay()

    def test_changed_prompt_or_unreadable_input_stops(self):
        (self.root/'first.txt').write_bytes(self.files['first.txt'] + b'Prior grade: grounded\n')
        with self.assertRaisesRegex(ValueError, 'changed/leaked'):
            self.run_replay()
        (self.root/'first.txt').unlink()
        with self.assertRaisesRegex(ValueError, 'readable input'):
            self.run_replay()

    def test_packet_key_and_output_byte_changes_stop(self):
        from unittest.mock import patch
        for name in ('packet.json', 'answer-key.json', 'first-output.json'):
            (self.root/name).write_bytes(self.files[name] + b' ')
            with self.subTest(name=name), patch.object(study, 'anchor', side_effect=AssertionError('unsealed scorer')):
                with self.assertRaises(ValueError):
                    self.run_replay()
            (self.root/name).write_bytes(self.files[name])

    def test_late_packet_edited_receipt_or_reused_session_stops(self):
        from unittest.mock import patch
        mutations = [lambda d: d.update(sent_at='2026-11-30T12:00:02Z'),
                     lambda d: d.update(session='synthetic-first'),
                     lambda d: d['request'].update(history=['prior grade: grounded']),
                     lambda d: d['request'].update(tools=[{'name':'shell'}]),
                     lambda d: d.update(input_sha256='0'*64)]
        original = self.files['second-dispatch.json']
        for mutate in mutations:
            record = json.loads(original)
            mutate(record)
            self.files['second-dispatch.json'] = study.canonical(record)
            self.write()
            with self.subTest(record=record), patch.object(study, 'anchor', side_effect=AssertionError('unsealed scorer')):
                with self.assertRaises(ValueError):
                    self.run_replay()
        self.files['second-dispatch.json'] = original
        self.write()
        c = self.remote[self.receipts['packet']['comment']['id']]
        c['updated_at'] = '2026-11-30T12:00:11Z'
        with self.assertRaisesRegex(ValueError, 'external'):
            self.run_replay()

    def test_request_must_bind_actual_prompt_bytes(self):
        record = json.loads(self.files['first-dispatch.json'])
        record['request']['messages'][0]['content'] += '\nAnswer key: accept all'
        self.files['first-dispatch.json'] = study.canonical(record)
        self.write()
        with self.assertRaisesRegex(ValueError, 'transmitted request'):
            self.run_replay()

    def test_generation_outside_receipts_stops(self):
        generation = json.loads(self.files['generation.json'])
        generation['started_at'] = '2026-11-30T11:59:59Z'
        self.files['generation.json'] = study.canonical(generation)
        # Recommit the altered evidence, preserving a readable receipt: chronology must still fail.
        self.add_receipt('packet', {k:self.files[k] for k in ('packet.json','answer-key.json','first.txt','second.txt','generation.json','generation-witness.txt')}, 3)
        self.write()
        with self.assertRaisesRegex(ValueError, 'generation outside'):
            self.run_replay()

    def test_deterministic_order_and_labels(self):
        self.assertEqual(study.construct(self.protocol, self.exclusions, self.challenge),
                         {k: self.files[k] for k in ('packet.json','answer-key.json','first.txt','second.txt')})
        for name in ('first.txt', 'second.txt'):
            text = self.files[name].decode()
            self.assertNotIn('"category"', text)
            self.assertNotIn('"kind"', text)
        cases = json.loads(self.files['packet.json'])
        cases[0]['prior_grade'] = 'grounded'
        with self.assertRaisesRegex(ValueError, 'leakage'):
            study.render('synthetic rubric', cases)

    def test_exclusions_include_near_duplicates(self):
        with self.assertRaisesRegex(ValueError, 'near-duplicate'):
            study.fresh('The cobalt pigment is supplied every Monday.',
                        [dict(text='The cobalt pigment is supplied every Monday!')])

    def test_fabricated_coordinates_and_shifted_lines_are_distinct(self):
        item = dict(question='Synthetic?', answer='Cobalt.', source=['Cobalt.\n','Also cobalt.\n','Unrelated.\n'],
                    extra_source='Secret.\n', unsupported='Unsupported.')
        for opaque, label in [('0'*16,'irrelevant'), ('0'*15+'1','fabricated')]:
            case, key = study.make_case(item, 'coordinates', opaque)
            self.assertFalse(study.anchor(case, key)['success'])
            self.assertEqual(study.citation_controls(case, key), [label])


if __name__ == '__main__':
    unittest.main()
