from copy import deepcopy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

DIRECTORY = pathlib.Path(__file__).resolve().parents[1] / 'benchmarks/complete-request-preflight'
PUBLISHED_FREEZE_SHA256 = '041889f92f4ec4bf1731590111d73d139cfc127f874d921f80334c9cc9cce781'
with patch.object(sys, 'path', [str(DIRECTORY), *sys.path]):
    import compare
    import preflight


HOME = '/synthetic/home'


def shape(id_suffix):
    def identifier(suffix):
        return f'00000000-0000-4000-8000-{id_suffix + suffix:012x}'

    session, turn, install, context = (identifier(suffix) for suffix in range(4))
    window = session + ':0'
    inner = {'session_id': session, 'thread_id': session, 'turn_id': turn, 'root_turn_id': turn,
             'window_id': window, 'installation_id': install, 'context_window_id': context,
             'turn_started_at_unix_ms': 100 + id_suffix, 'sandbox_mode': 'read-only'}

    def message(offset, role, text):
        return {'type': 'message', 'role': role, 'id': 'msg_' + identifier(offset),
                'content': [{'type': 'input_text', 'text': text}]}

    return {
        'prompt_cache_key': session,
        'client_metadata': {'session_id': session, 'thread_id': session, 'turn_id': turn, 'root_turn_id': turn,
                            'x-codex-window-id': window, 'x-codex-installation-id': install,
                            compare.TURN_METADATA: json.dumps(inner)},
        'model': 'gpt-6.1-terra',
        'instructions': 'public base fixture',
        'input': [
            message(4, 'developer', f'### Skill roots\n- `r0` = `{HOME}/skills/.system`'),
            message(5, 'system', 'synthetic system message'),
            message(6, 'user', '<environment_context>fixture</environment_context>'),
            {'type': 'additional_tools', 'tools': [{'name': 'host', 'tools': [
                {'name': 'read', 'parameters': {'type': 'string'}}]}]},
            message(7, 'user', 'Where is value defined?'),
        ],
        'tools': [{'name': 'shell', 'parameters': {'type': 'object'}}],
    }


def fingerprint(request):
    return compare.fingerprints(request, 100, 150, HOME)


def observation(request=None):
    launch = {
        'runtime': {'client_sha256': '1' * 64, 'version': 'codex-cli 0.162.1', 'platform': 'Darwin',
                    'architecture': 'x86_64', 'model': 'gpt-6.1-terra', 'command_sha256': '2' * 64,
                    'environment_sha256': '3' * 64, 'transport_sha256': '4' * 64},
        'source': {'checkout_revision': 'a' * 40, 'manifest_sha256': '5' * 64, 'sibling_sha256': '6' * 64},
        'budgets': {'deadline_seconds': 15, 'context_window': 500000, 'token_limit': None,
                    'money_limit': None, 'max_loopback_requests': 1},
        'treatment': 'native-unprompted',
    }
    return {'launch': launch, 'request': fingerprint(request or shape(0)), 'permissions_sha256': '7' * 64,
            'effective_runtime': {'context_window': 258400, 'fallback_model_metadata': True},
            'probes': preflight.PROBES.copy(), 'request_sha256': '8' * 64, 'trace_sha256': '9' * 64,
            'loopback_requests': 1, 'provider_requests': 0, 'inference': 0}


class CompleteRequestComparison(unittest.TestCase):
    def test_requires_exact_frames_and_fields(self):
        expected = shape(0)
        changed = fingerprint(expected | {'unexpected': 'synthetic secret'})
        frozen = fingerprint(expected)
        self.assertNotEqual(frozen['envelope'], changed['envelope'])
        self.assertEqual(frozen['input'], changed['input'])
        self.assertNotIn('synthetic secret', str(changed))

        missing_tools = {key: value for key, value in expected.items() if key != 'tools'}
        with self.assertRaisesRegex(ValueError, 'request shape'):
            fingerprint(missing_tools)
        expected['input'][2]['role'] = 'assistant'
        with self.assertRaisesRegex(ValueError, 'message content'):
            fingerprint(expected)

    def test_only_accepts_tied_fresh_identities_and_known_skill_root(self):
        original, candidate = shape(0), shape(8)
        candidate['input'][0]['content'][0]['text'] = candidate['input'][0]['content'][0]['text'].replace(
            HOME, '/synthetic/other-home')
        self.assertEqual(
            fingerprint(original), compare.fingerprints(candidate, 100, 150, '/synthetic/other-home'))
        with self.assertRaisesRegex(ValueError, 'disposable skill root'):
            fingerprint(candidate)
        candidate['client_metadata']['thread_id'] = original['prompt_cache_key']
        with self.assertRaisesRegex(ValueError, 'transport identity'):
            compare.fingerprints(candidate, 100, 150, '/synthetic/other-home')

    def test_only_accepts_observed_turn_time_and_unique_json_keys(self):
        with self.assertRaisesRegex(ValueError, 'transport timestamp'):
            fingerprint(shape(60))
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            compare.parse(b'{"model":"a","model":"b"}')


class PublishedPreflight(unittest.TestCase):
    def test_replays_real_clean_and_ambient_capture_fingerprints(self):
        evidence = DIRECTORY / 'evidence'
        expected = preflight.read_pinned(evidence / 'freeze.json', PUBLISHED_FREEZE_SHA256)
        for name, mismatches in (('clean', []), ('ambient', ['request.input'])):
            with self.subTest(name=name):
                result = preflight.verdict(expected, preflight.parse((evidence / f'{name}.json').read_bytes()),
                                           PUBLISHED_FREEZE_SHA256)
                self.assertEqual(result['mismatches'], mismatches)
                self.assertEqual(result['passed'], not mismatches)


class ReservationPreflight(unittest.TestCase):
    def setUp(self):
        self.reference = observation()
        self.expected = preflight.freeze(self.reference, preflight.sha(preflight.render(self.reference)),
                                         'independent fixture reviewer', 'fixture-review')
        self.freeze_pin = preflight.sha(preflight.render(self.expected))
        self.fresh = observation(shape(8))
        self.fresh.update(request_sha256='c' * 64, trace_sha256='d' * 64)

    def reserve(self, record, directory, current_launch=None):
        return preflight.reserve_demo(self.expected, record, self.freeze_pin,
                                      lambda: current_launch or record['launch'], directory)

    def test_passes_and_creates_only_one_disposable_reservation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            result = self.reserve(self.fresh, root)
            self.assertTrue(result['passed'])
            self.assertEqual(json.loads((root / 'demo-reservation.json').read_bytes()), {
                'slot': preflight.SLOT, 'disposable': True, 'freeze_sha256': self.freeze_pin,
                'evidence_sha256': result['evidence_sha256'],
            })
            with self.assertRaises(FileExistsError):
                self.reserve(self.fresh, root)

    def test_rejects_ambient_skill_system_developer_and_nested_host_schema(self):
        def append_text(request, index, text):
            request['input'][index]['content'][0]['text'] += text

        for name, drift, mismatch in (
            ('ambient', lambda request: append_text(request, 2, '\nAGENTS.md instructions'), 'request.input'),
            ('skills', lambda request: append_text(request, 2, '\nExtra skill content'), 'request.input'),
            ('developer', lambda request: append_text(request, 0, '\nChanged developer frame'), 'request.input'),
            ('system', lambda request: append_text(request, 1, '\nChanged system frame'), 'request.input'),
            ('base', lambda request: request.update(instructions='changed base instructions'), 'request.envelope'),
            ('nested', lambda request: request['input'][3]['tools'][0]['tools'][0]['parameters'].update(
                type='number'), 'request.input'),
            ('tool', lambda request: request['tools'][0]['parameters'].update(type='number'), 'request.tools'),
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                request = shape(8)
                drift(request)
                record = self.fresh | {'request': fingerprint(request)}
                self.assertEqual(self.reserve(record, root)['mismatches'], [mismatch])
                self.assertFalse((root / 'demo-reservation.json').exists())

    def test_rejects_drift_outside_request_envelope(self):
        for group, key, value in (
            ('source', 'checkout_revision', 'e' * 40),
            ('source', 'manifest_sha256', 'e' * 64),
            ('budgets', 'deadline_seconds', 20),
            ('runtime', 'version', 'different stock build'),
            ('runtime', 'model', 'different model'),
            ('runtime', 'command_sha256', 'e' * 64),
        ):
            with self.subTest(group=group, key=key), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                record = deepcopy(self.fresh)
                record['launch'][group][key] = value
                self.assertEqual(self.reserve(record, root)['mismatches'], [f'launch.{group}'])
                self.assertFalse((root / 'demo-reservation.json').exists())

        for field in ('treatment', 'permissions'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                record = deepcopy(self.fresh)
                if field == 'treatment':
                    record['launch']['treatment'] = 'directed'
                else:
                    record['permissions_sha256'] = 'e' * 64
                root = pathlib.Path(temp)
                self.assertFalse(self.reserve(record, root)['passed'])
                self.assertFalse((root / 'demo-reservation.json').exists())

    def test_rejects_incomplete_capture_failed_probes_and_reference_reuse(self):
        records = [self.reference, self.fresh | {'probes': {'assigned_read': True}},
                   self.fresh | {'inference': 1}, self.fresh | {'loopback_requests': True},
                   self.fresh | {'effective_runtime': {'fallback_model_metadata': True}},
                   self.fresh | {'request': {'input': 'e' * 64}}]
        for record in records:
            with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
                root = pathlib.Path(temp)
                try:
                    self.reserve(record, root)
                finally:
                    self.assertFalse((root / 'demo-reservation.json').exists())

    def test_rejects_effective_context_and_fallback_drift(self):
        for field, value in (('context_window', 500000), ('fallback_model_metadata', False)):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                record = deepcopy(self.fresh)
                record['effective_runtime'][field] = value
                self.assertEqual(self.reserve(record, root)['mismatches'], ['effective_runtime'])
                self.assertFalse((root / 'demo-reservation.json').exists())

    def test_ambient_control_cannot_reserve_even_if_it_matches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            with self.assertRaisesRegex(ValueError, 'unexpected ambient control pass'):
                preflight.reserve_demo(self.expected, self.fresh, self.freeze_pin, lambda: self.fresh['launch'], root,
                                       ambient_control=True)
            self.assertFalse((root / 'demo-reservation.json').exists())

    def test_rejects_altered_reference_inside_reviewed_freeze(self):
        self.expected['reference']['launch']['treatment'] = 'edited treatment'
        with self.assertRaisesRegex(ValueError, 'frozen reference digest'):
            preflight.check_freeze(self.expected)

    def test_rechecks_launch_immediately_before_reservation(self):
        current = deepcopy(self.fresh['launch'])
        current['source']['manifest_sha256'] = 'f' * 64
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            with self.assertRaisesRegex(ValueError, 'launch drift at reservation'):
                self.reserve(self.fresh, root, current)
            self.assertFalse((root / 'demo-reservation.json').exists())

    def test_replays_with_neither_client_launch_nor_network(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            positive = root / 'positive'
            negative = root / 'negative'
            positive.mkdir()
            negative.mkdir()
            expected_path = root / 'freeze.json'
            self.freeze_pin = preflight.write(expected_path, self.expected)
            result = self.reserve(self.fresh, positive)
            altered = self.fresh | {'request': self.fresh['request'] | {'input': 'e' * 64}}
            rejected = self.reserve(altered, negative)
            with patch('subprocess.Popen', side_effect=AssertionError('client launch')), patch(
                'socket.socket', side_effect=AssertionError('network')
            ), patch.object(preflight.os, 'umask'):
                for directory, expected, status in ((positive, result, 0), (negative, rejected, 1)):
                    replay, code = preflight.main(['replay', str(directory / 'evidence.json'), '--freeze',
                                                   str(expected_path), '--freeze-sha256', self.freeze_pin])
                    self.assertEqual((replay, code), (expected, status))

    def test_rejects_forged_verdict_or_evidence_for_other_slot_or_freeze(self):
        evidence = {'version': 1, 'slot': preflight.SLOT, 'freeze_sha256': self.freeze_pin,
                    'observation': self.fresh}
        for changes in ({'passed': True}, {'slot': 'other-slot'}, {'freeze_sha256': 'f' * 64},
                        {'observation': None}):
            with self.assertRaises(ValueError):
                preflight.verdict(self.expected, evidence | changes, self.freeze_pin)
