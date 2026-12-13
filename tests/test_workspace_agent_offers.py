from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.test_complete_request_preflight import HOME, compare, fingerprint, shape

BENCHMARKS = Path(__file__).resolve().parents[1] / 'benchmarks'
MODULE_PATHS = ('workspace-repair/agent-offers', 'complete-request-preflight', 'workspace-repair',
                'frontend-lab/grounded-trace-pairs')
with patch.object(sys, 'path', [*(str(BENCHMARKS / name) for name in MODULE_PATHS), *sys.path]):
    import controls
    import offers_replay
    import provider


def additional_tools_request(suffix):
    request = shape(suffix)
    del request['tools']
    offer = request['input'].pop(3)
    offer.update(role='developer', id=f'at_00000000-0000-4000-8000-{100 + suffix:012x}')
    request['input'].insert(0, offer)
    return request


class WorkspaceAgentOffers(unittest.TestCase):
    def test_normalizes_fresh_additional_tools_identity_without_adding_top_level_tools(self):
        first = additional_tools_request(0)
        later = additional_tools_request(8)
        normalized = compare.normalize(first, 100, 150, HOME)
        self.assertNotIn('tools', normalized)
        self.assertEqual(fingerprint(first), fingerprint(later))
        self.assertNotEqual(fingerprint(first), fingerprint(first | {'tools': []}))

    def test_rejects_invalid_additional_tools_identity_or_role(self):
        for field, altered in (('id', 'at_invalid'), ('id', 'msg_00000000-0000-4000-8000-000000000100'),
                               ('role', 'user')):
            with self.subTest(field=field, altered=altered):
                request = additional_tools_request(0)
                request['input'][0][field] = altered
                with self.assertRaises(ValueError):
                    fingerprint(request)

    def test_retains_nested_schema_changes_in_the_request_fingerprint(self):
        expected = additional_tools_request(0)
        drifted = deepcopy(expected)
        drifted['input'][0]['tools'][0]['tools'][0]['parameters']['type'] = 'number'
        self.assertNotEqual(fingerprint(expected)['input'], fingerprint(drifted)['input'])

    def test_rejects_request_without_any_tools(self):
        for top_level in ({}, {'tools': []}):
            with self.subTest(top_level=top_level):
                request = additional_tools_request(0) | top_level
                request['input'][0]['tools'] = []
                with self.assertRaises(ValueError):
                    fingerprint(request)

    def test_shell_inventory_cannot_qualify_the_mcp_arm(self):
        offered = additional_tools_request(0)
        offered['input'][0]['tools'] = [{
            'name': 'functions',
            'tools': [{'name': name} for name in ('exec', 'wait', 'request_user_input', 'request_user_input_async')],
        }]
        inventory = [{'name': name, 'description': 'frozen tool declaration'} for name in (
            'apply_patch', 'clock__curr_time', 'exec_command', 'list_mcp_resource_templates',
            'list_mcp_resources', 'read_mcp_resource', 'write_stdin')]
        self.assertEqual(len(offers_replay.inventory_check('shell', offered, inventory)), 7)
        with self.assertRaisesRegex(ValueError, 'wrong arm tool inventory'):
            offers_replay.inventory_check('mcp', offered, inventory)

    def test_first_lookup_and_both_post_edit_outcomes_keep_exact_implementation_bytes(self):
        _, before = controls.fixture()
        edited = controls.edit(before, 'Math.ceil(quantity)', (controls.ACTIVE,))

        def result(sources, *, former_line=1):
            output = (f'{controls.OLD}:{former_line}:' + sources[controls.OLD].decode()
                      + f'{controls.ACTIVE}:1:' + sources[controls.ACTIVE].decode())
            return {'exit_code': 0, 'output': output}

        self.assertEqual(offers_replay.lookup_status('shell', result(before), before, before)[0], 'current')
        self.assertEqual(offers_replay.lookup_status('shell', result(before), before, edited)[0], 'stale')
        self.assertEqual(offers_replay.lookup_status('shell', result(edited), before, edited)[0], 'current')
        self.assertNotEqual(
            offers_replay.lookup_status('shell', result(edited, former_line=2), before, edited)[0], 'current')
        self.assertNotEqual(offers_replay.lookup_status(
            'shell', result(edited | {controls.OLD: b'unrelated bytes\n'}), before, edited)[0], 'current')
        whitespace = before | {controls.ACTIVE: b' ' + before[controls.ACTIVE]}
        self.assertNotEqual(offers_replay.lookup_status('shell', result(whitespace), before, before)[0], 'current')
        whitespace = edited | {controls.ACTIVE: edited[controls.ACTIVE].removesuffix(b'\n') + b' \n'}
        self.assertNotEqual(offers_replay.lookup_status('shell', result(whitespace), before, edited)[0], 'current')
        self.assertEqual(offers_replay.lookup_status('shell', {'exit_code': 1, 'output': ''}, before, edited)[0],
                         'error')

    def test_candidate_replay_rejects_stable_launch_drift(self):
        reference = {'plans': {'shell': {
            'arm': 'shell', 'request': {'input': 'frozen instruction digest'},
            'context_window': 475000, 'command_sha256': 'frozen budget and command',
            'permissions_sha256': 'frozen isolation', 'source': {'files': {'entry.js': 'pinned bytes'}},
        }}, 'pins': {'catalog': 'frozen catalog'}, 'freshness': {}, 'evidence_sha256': 'reference'}
        for label, path, value in (
            ('ambient', ('plans', 'shell', 'request', 'input'), 'extra instructions'),
            ('runtime', ('plans', 'shell', 'context_window'), 258400),
            ('budget', ('plans', 'shell', 'command_sha256'), 'changed budget'),
            ('permissions', ('plans', 'shell', 'permissions_sha256'), 'changed isolation'),
            ('source', ('plans', 'shell', 'source', 'files', 'entry.js'), 'other checkout bytes'),
            ('catalog', ('pins', 'catalog'), 'different model catalog'),
            ('arm', ('plans', 'shell', 'arm'), 'mcp'),
        ):
            with self.subTest(label=label):
                drifted = deepcopy(reference)
                target = drifted
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaisesRegex(ValueError, 'independent expectation mismatch'):
                    offers_replay.independent_validation(reference, drifted, 0)

    def test_changed_aggregate_digest_cannot_reuse_a_reference_capture(self):
        def evidence(prefix, started):
            return {'plans': {'fixture': 'same stable plan'}, 'evidence_sha256': prefix, 'freshness': {
                arm: {'wire_sha256': f'{prefix}-{arm}-wire', 'session_sha256': f'{prefix}-{arm}-session',
                      'request_sha256': [f'{prefix}-{arm}-0', f'{prefix}-{arm}-1'], 'turn_started_ms': started}
                for arm in offers_replay.NAMES}}

        reference = evidence('reference', 1)
        validating = evidence('validation', 11)
        offers_replay.unique_freshness(reference['freshness'])
        offers_replay.unique_freshness(validating['freshness'])
        offers_replay.independent_validation(reference, validating, 10)
        for field in ('wire_sha256', 'session_sha256', 'request_sha256'):
            with self.subTest(field=field):
                tampered = deepcopy(validating)
                tampered['freshness']['mcp'][field] = reference['freshness']['shell'][field]
                with self.assertRaisesRegex(ValueError, 'reference .* reused'):
                    offers_replay.independent_validation(reference, tampered, 10)
        with self.assertRaisesRegex(ValueError, 'validation predates freeze'):
            offers_replay.independent_validation(reference, validating, 12)

class ProviderEnvelopeBoundary(unittest.TestCase):
    def request_pair(self):
        expected = additional_tools_request(0)
        # Construct the six recorded message roles and preserve the frozen skill root.
        expected['input'] = [expected['input'][0]] + [
            {'type': 'message', 'role': role,
             'id': f'msg_00000000-0000-4000-8000-{200 + i:012x}',
             'content': [{'type': 'input_text', 'text': (f'- `r0` = `{HOME}/skills/.system`' if i == 0 else str(i))}]}
            for i, role in enumerate(('developer', 'developer', 'developer', 'developer', 'user', 'user'))]
        observed = deepcopy(expected)
        inner = compare.parse(observed['client_metadata'][compare.TURN_METADATA])
        inner['workspaces'] = {'/assigned': {'latest_git_commit_hash': 'a' * 40, 'has_changes': True}}
        observed['client_metadata'][compare.TURN_METADATA] = json.dumps(inner)
        observed['client_metadata']['mcp_attribution'] = '{"status":"none"}'
        for i, (frame, (_, kinds)) in enumerate(zip(observed['input'][1:], provider.MESSAGE_KINDS)):
            frame[provider.PASSTHROUGH] = {'content_item_kinds': kinds}
            if i:
                frame[provider.PASSTHROUGH].update(turn_id=observed['client_metadata']['turn_id'], create_time=0.12)
        return observed, expected

    def test_requires_assigned_checkout_even_for_identical_revision(self):
        observed, expected = self.request_pair()
        provider.compare_envelope(observed, expected, 100, 150, HOME, '/assigned', 'a' * 40)
        with self.assertRaisesRegex(ValueError, 'workspace'):
            provider.compare_envelope(observed, expected, 100, 150, HOME, '/other', 'a' * 40)

    def test_rejects_rehashed_semantic_mutations(self):
        def mutate_workspace(request, key, value):
            inner = compare.parse(request['client_metadata'][compare.TURN_METADATA])
            inner['workspaces']['/assigned'][key] = value
            request['client_metadata'][compare.TURN_METADATA] = json.dumps(inner)

        for case, edit, category in (
            ('attribution', lambda r: r['client_metadata'].update(mcp_attribution='{"status":"all"}'), 'attribution'),
            ('missing attribution', lambda r: r['client_metadata'].pop('mcp_attribution'), 'attribution'),
            ('revision', lambda r: mutate_workspace(r, 'latest_git_commit_hash', 'b' * 40), 'workspace'),
            ('dirty', lambda r: mutate_workspace(r, 'has_changes', False), 'workspace'),
            ('dirty type', lambda r: mutate_workspace(r, 'has_changes', 1), 'workspace'),
            ('unknown workspace', lambda r: mutate_workspace(r, 'unknown', 1), 'workspace'),
            ('turn', lambda r: r['input'][2][provider.PASSTHROUGH].update(turn_id='unrelated'), 'turn metadata'),
            ('time', lambda r: r['input'][2][provider.PASSTHROUGH].update(create_time=0.16), 'turn metadata'),
            ('kind', lambda r: r['input'][2][provider.PASSTHROUGH].update(content_item_kinds=['user.text']), 'kinds'),
            ('unknown annotation', lambda r: r['input'][2][provider.PASSTHROUGH].update(unknown=True),
             'turn metadata'),
            ('missing annotation', lambda r: r['input'][2].pop(provider.PASSTHROUGH), 'message metadata'),
            ('skill', lambda r: r['input'][1]['content'][0].update(text='no expected skill root'),
             'disposable skill root'),
            ('text', lambda r: r['input'][-1]['content'][0].update(text='different task'), 'request drift'),
            ('schema', lambda r: r['input'][0]['tools'][0].update(description='different schema'), 'request drift'),
            ('model', lambda r: r.update(model='another-model'), 'request drift'),
            ('budget', lambda r: r.update(max_output_tokens=1), 'request drift'),
            ('unknown', lambda r: r.update(unknown=True), 'request drift'),
        ):
            with self.subTest(case=case):
                observed, expected = self.request_pair()
                edit(observed)
                rebuilt_native = deepcopy(observed)
                provider.transport_match(rebuilt_native, observed)
                with self.assertRaisesRegex(ValueError, category):
                    provider.compare_envelope(observed, expected, 100, 150, HOME, '/assigned', 'a' * 40)

    def test_local_diagnostic_reports_absence_but_rejects_explicit_null(self):
        observed, expected = self.request_pair()
        del observed['client_metadata']['mcp_attribution']
        baseline = compare.normalize(expected, 100, 150, HOME)
        role = observed['client_metadata']['turn_id']
        result = provider.check_fields(compare.normalize(observed, 100, 150, HOME), baseline, role,
                                       100, 150, '/assigned', 'a' * 40, diagnostic=True)
        self.assertEqual(result['unknown'], ['mcp_attribution'])
        observed['client_metadata']['mcp_attribution'] = None
        with self.assertRaisesRegex(ValueError, 'attribution'):
            provider.check_fields(compare.normalize(observed, 100, 150, HOME), baseline, role,
                                  100, 150, '/assigned', 'a' * 40, diagnostic=True)

    def test_rejects_altered_permissions_budget_and_model_after_wire_integrity(self):
        request, _ = self.request_pair()
        request['reasoning'] = {'effort': 'low'}
        session, turn_id = request['prompt_cache_key'], request['client_metadata']['turn_id']
        first = {'model': provider.stock.MODEL, 'thread_id': session, 'codex_turn_id': turn_id,
                 'provider_name': 'OpenAI'}
        config = {'model': provider.stock.MODEL, 'model_provider_id': 'localtest', 'session_id': session,
                  'thread_id': session, 'permission_profile': {'network': 'restricted'}}
        turn = {'turn_id': turn_id, 'root_turn_id': turn_id, 'model_context_window': 475000}
        slot = {'preflight': {'context_window': 475000, 'permissions_sha256': compare.digest(
            {key: value for key, value in config.items() if key not in ('session_id', 'thread_id')})}}
        provider.check_runtime(request, first, config, turn, [], slot, 'localtest')
        for observed, settings, runtime, category in (
            (request | {'model': 'wrong'}, config, turn, 'provider runtime'),
            (request, config | {'permission_profile': {'network': 'enabled'}}, turn, 'effective permissions'),
            (request, config, turn | {'model_context_window': 258400}, 'effective model budget'),
        ):
            with self.subTest(category=category):
                provider.transport_match(deepcopy(observed), observed)
                with self.assertRaisesRegex(ValueError, category):
                    provider.check_runtime(observed, first, settings, runtime, [], slot, 'localtest')
        with self.assertRaisesRegex(ValueError, 'native and wire'):
            provider.transport_match(request, request | {'model': 'wrong'})

    def test_terminal_task_complete_requires_null_answer_and_linked_error(self):
        first = {'type': 'inference_started', 'inference_call_id': 'request', 'codex_turn_id': 'turn'}
        events = [
            first,
            {'type': 'inference_failed', 'inference_call_id': 'request', 'error': '',
             'upstream_request_id': None, 'partial_response_payload': None},
            {'type': 'protocol_event_observed', 'event_type': 'error'},
            {'type': 'protocol_event_observed', 'event_type': 'turn_complete'},
        ]
        message = {'type': 'error', 'message': '', 'codex_error_info': 'other'}
        completed = {'type': 'task_complete', 'last_agent_message': None, 'turn_id': 'turn', 'root_turn_id': 'turn',
                     'error': {'message': '', 'codex_error_info': 'other'}}
        with patch.object(provider, 'event_payload', side_effect=[message, completed]):
            provider.check_terminal_error(None, events, first)
        for ending in (completed | {'last_agent_message': 'some answer'}, completed | {'error': None}):
            with patch.object(provider, 'event_payload', side_effect=[message, ending]):
                with self.assertRaisesRegex(ValueError, 'terminal loopback error evidence'):
                    provider.check_terminal_error(None, events, first)
        with self.assertRaisesRegex(ValueError, 'inference or tool completion'):
            provider.check_no_inference(events + [{'type': 'inference_completed'}])

    def test_rehashed_bundle_cannot_hide_a_rejected_arm(self):
        manifest = {'version': provider.VERSION, 'arms': list(provider.host.ARMS), 'files': {}}
        with patch.object(provider.plan, 'read', return_value=manifest), patch.object(
            provider, 'files', return_value={}
        ), patch.object(
            provider, 'reference_identities', return_value=[{'ids': ['old'], 'ended': 0}]
        ), patch.object(
            provider, 'arm_report', side_effect=[
                ({'arm': 'shell', 'observation': 'native request matches loopback'},
                 {'ids': ['shell'], 'started': 1, 'ended': 2}),
                ValueError('effective permissions'),
                ({'arm': 'cli', 'observation': 'native request matches loopback'},
                 {'ids': ['cli'], 'started': 3, 'ended': 4}),
                ({'arm': 'jcm', 'observation': 'native request matches loopback'},
                 {'ids': ['jcm'], 'started': 5, 'ended': 6}),
            ]
        ):
            result = provider.replay(provider.BUNDLE, {}, {'validated_provider_metadata': {'attribution': 'none'}})
        self.assertFalse(result['receipts_verified'])
        self.assertEqual(result['arms'][1]['capture_failure'], 'effective permissions')
        self.assertEqual(result['live_scoring'], 'blocked')

    def test_relabelled_shell_capture_fails_even_with_rebuilt_manifest_and_new_timestamps(self):
        earlier = [{'ids': ('baseline-session', 'baseline-turn', 'baseline-call', 'baseline-trace'), 'ended': 5}]

        def accepted_arm(directory, frozen, arm):
            receipt = provider.plan.read(directory / 'capture.json')
            self.assertEqual(receipt['arm'], arm)
            return {'arm': arm, 'observation': 'native request matches loopback'}, receipt['native']

        def seal(directory):
            manifest = {'version': provider.VERSION, 'arms': list(provider.host.ARMS),
                        'files': provider.files(directory)}
            (directory / 'bundle.json').write_text(json.dumps(manifest), encoding='utf-8')
            return compare.digest(manifest)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for index, arm in enumerate(provider.host.ARMS, start=1):
                directory = root / arm
                directory.mkdir()
                provider.host.write_json(directory / 'capture.json', {
                    'arm': arm,
                    'native': {'ids': [f'{arm}-{kind}' for kind in ('session', 'turn', 'call', 'trace')],
                               'started': index * 10, 'ended': index * 10 + 3}})
            historical = {'validated_provider_metadata': {'attribution': 'none'}}
            original = seal(root)
            with patch.object(provider, 'reference_identities', return_value=earlier), patch.object(
                provider, 'arm_report', side_effect=accepted_arm
            ):
                self.assertTrue(provider.replay(root, {}, historical)['receipts_verified'])
                shutil.rmtree(root / 'cli')
                shutil.copytree(root / 'shell', root / 'cli')
                clone = root / 'cli/capture.json'
                receipt = provider.plan.read(clone)
                receipt['arm'] = 'cli'
                receipt['native'].update(started=30, ended=33)
                clone.write_text(json.dumps(receipt), encoding='utf-8')
                self.assertNotEqual(seal(root), original)
                with self.assertRaisesRegex(ValueError, 'reused native capture identity'):
                    provider.replay(root, {}, historical)

    def test_capture_freshness_rejects_each_reused_identity_and_out_of_order_arm(self):
        past = {'ids': ('old-session', 'old-turn', 'old-call', 'old-trace'), 'ended': 10}
        first = {'ids': ('session', 'turn', 'call', 'trace'), 'started': 11, 'ended': 15}
        second = {'ids': ('session-2', 'turn-2', 'call-2', 'trace-2'), 'started': 16, 'ended': 20}
        provider.check_freshness([first, second], [past])
        for index, reused in enumerate(past['ids']):
            changed = list(first['ids'])
            changed[index] = reused
            with self.subTest(reused=reused), self.assertRaisesRegex(ValueError, 'reused native capture identity'):
                provider.check_freshness([first | {'ids': changed}], [past])
        with self.assertRaisesRegex(ValueError, 'out of order or stale arm capture'):
            provider.check_freshness([second, first], [past])
