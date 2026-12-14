from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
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

    def test_native_first_request_checks_attribution_before_fingerprinting(self):
        observed, expected = self.request_pair()
        original = deepcopy(observed)
        self.assertEqual(offers_replay.native_first_request(
            observed, 100, 150, HOME, '/assigned', 'a' * 40),
            compare.fingerprints(expected, 100, 150, HOME))
        self.assertEqual(observed, original)
        observed['client_metadata']['mcp_attribution'] = '{"status":"all"}'
        provider.transport_match(deepcopy(observed), observed)
        with self.assertRaisesRegex(ValueError, 'attribution'):
            offers_replay.native_first_request(observed, 100, 150, HOME, '/assigned', 'a' * 40)
        del observed['client_metadata']['mcp_attribution']
        with self.assertRaisesRegex(ValueError, 'missing attribution'):
            offers_replay.native_first_request(observed, 100, 150, HOME, '/assigned', 'a' * 40)

    def test_native_first_request_keeps_context_and_nested_schema_in_freeze(self):
        observed, _ = self.request_pair()

        def summarize(request):
            return offers_replay.native_first_request(request, 100, 150, HOME, '/assigned', 'a' * 40)

        pinned = summarize(observed)
        for edit in (
            lambda value: value['input'][1]['content'][0].update(text=f'- `r0` = `{HOME}/skills/.system`\nExtra skill'),
            lambda value: value['input'][3]['content'][0].update(text='extra ambient context'),
            lambda value: value['input'][0]['tools'][0].update(description='altered schema'),
        ):
            drifted = deepcopy(observed)
            edit(drifted)
            provider.transport_match(deepcopy(drifted), drifted)
            with self.assertRaisesRegex(ValueError, 'independent expectation mismatch'):
                offers_replay.independent_validation({'plans': pinned}, {'plans': summarize(drifted)}, 0)
        with self.assertRaisesRegex(ValueError, 'workspace'):
            offers_replay.native_first_request(observed, 100, 150, HOME, '/wrong', 'a' * 40)

    def test_native_follow_up_requires_exact_source_metadata_and_output_identity(self):
        first, _ = self.request_pair()
        turn = first['client_metadata']['turn_id']
        item = provider.host.response_item('fixed script')
        second = deepcopy(first)
        second['client_metadata']['mcp_attribution'] = json.dumps({
            'status': 'complete', 'sources': [{
                'first_turn_id': turn, 'server_name': 'astrograph', 'tool_name': 'search_code',
            }],
        })
        second['input'].extend([
            item | {provider.PASSTHROUGH: {'turn_id': turn}},
            {'type': 'custom_tool_call_output', 'id': 'ctco_00000000-0000-4000-8000-000000000200',
             'call_id': provider.host.CALL_ID, 'output': [],
             provider.PASSTHROUGH: {'turn_id': turn, 'create_time': 0.12}},
        ])
        source = ('astrograph', 'search_code')
        self.assertEqual(offers_replay.native_follow_up(first, second, item, 110, 150, source), second['input'][-1])
        for edit, issue in (
            (lambda value: value['client_metadata'].update(mcp_attribution='{"status":"none"}'), 'attribution'),
            (lambda value: value['client_metadata'].update(mcp_attribution=value['client_metadata'][
                'mcp_attribution'].replace('search_code', 'other_tool')), 'attribution'),
            (lambda value: value['client_metadata'].update(extra=True), 'envelope'),
            (lambda value: value['input'][2].update(role='user'), 'input prefix'),
            (lambda value: value['input'][-2][provider.PASSTHROUGH].update(create_time=0.12), 'call metadata'),
            (lambda value: value['input'][-2].update(input='changed script'), 'call metadata'),
            (lambda value: value['input'][-1].update(call_id='parallel-call'), 'output metadata'),
            (lambda value: value['input'][-1][provider.PASSTHROUGH].update(create_time=0.16), 'output metadata'),
        ):
            with self.subTest(issue=issue):
                drifted = deepcopy(second)
                edit(drifted)
                provider.transport_match(deepcopy(drifted), drifted)
                with self.assertRaisesRegex(ValueError, issue):
                    offers_replay.native_follow_up(first, drifted, item, 110, 150, source)

    def test_native_transport_mode_endpoint_and_arrival_order_fail_closed(self):
        mode = provider.host.NATIVE_TRANSPORT
        bundle = {'transport': mode}
        offers_replay.require_mode(bundle, True)
        offers_replay.require_mode({}, False)
        for receipt, required in (({}, True), (bundle, False), ({'transport': None}, True)):
            with self.assertRaisesRegex(ValueError, 'transport mode'):
                offers_replay.require_mode(receipt, required)
        expected = {'version': mode, 'options': provider.host.native_transport(9812),
                    'deadline_seconds': provider.host.NATIVE_DEADLINE, 'status': 1,
                    'arrivals': [{'method': method, 'status': status, 'valid': True}
                                 for method, status in (('GET', 400), ('POST', 200), ('POST', 400))]}
        self.assertEqual(offers_replay.check_native_transport(expected), 9812)
        for changes, issue in (
            ({'options': provider.stock.transport(9812)}, 'endpoint'),
            ({'status': True}, 'disposition'),
            ({'arrivals': list(reversed(expected['arrivals']))}, 'arrival order'),
            ({'arrivals': [expected['arrivals'][0] | {'valid': False}, *expected['arrivals'][1:]]}, 'arrival order'),
        ):
            with self.assertRaisesRegex(ValueError, issue):
                offers_replay.check_native_transport(expected | changes)

    def test_native_loopback_only_scripts_valid_first_post(self):
        handler = object.__new__(provider.host.NativeLoopback)
        handler.command = 'POST'
        identity = '00000000-0000-4000-8000-000000000200'
        request = json.dumps({'model': provider.stock.MODEL, 'input': [{'type': 'message'}]}).encode()
        for raw, call, posts, status, scripted in (
            (request, identity, 1, 200, True),
            (request, identity, 2, 400, True),
            (request, None, 1, 400, False),
            (b'not a JSON request', identity, 1, 400, False),
        ):
            handler.server = SimpleNamespace(posts=posts, requests=[(raw, call)] * posts, arrivals=[])
            with patch.object(provider.host.ScriptedLoopback, 'end_headers') as send_scripted, patch.object(
                provider.stock.FirstRequest, 'end_headers'
            ) as terminate:
                handler.end_headers()
            self.assertEqual(handler.server.arrivals, [{'method': 'POST', 'valid': scripted, 'status': status}])
            self.assertEqual(send_scripted.called, scripted)
            self.assertEqual(terminate.called, not scripted)

    def test_native_delivery_cannot_change_tool_output_even_when_wire_matches_trace(self):
        output = [dict(type='input_text', text=text) for text in (
            'Script completed\nWall time 0.1 seconds\nOutput:\n',
            '{"name":"inventory","value":[]}',
            '{"name":"before","value":{"hit":true}}',
        )]
        delivered = {'type': 'custom_tool_call_output', 'call_id': provider.host.CALL_ID, 'output': output}
        offers_replay.check_delivery(delivered, ['before'], [{'hit': True}])
        output[-1]['text'] = '{"name":"before","value":{"hit":1}}'
        provider.transport_match(deepcopy(delivered), delivered)
        with self.assertRaisesRegex(ValueError, 'native and delivered tool output mismatch'):
            offers_replay.check_delivery(delivered, ['before'], [{'hit': True}])

    def test_native_tool_chronology_rejects_lookup_started_before_edit_ended(self):
        events = [{'type': 'unrelated'} for _ in range(9)]
        events[8] = {'type': 'inference_completed'}
        events.append({'type': 'code_cell_started', 'runtime_cell_id': 'cell',
                       'model_visible_call_id': provider.host.CALL_ID})
        for call in ('scope', 'before', 'edit', 'immediate', 'node', 'after-node'):
            events.extend([
                {'type': 'tool_call_started', 'tool_call_id': call, 'requester': {'runtime_cell_id': 'cell'}},
                {'type': 'tool_call_runtime_started', 'tool_call_id': call},
                {'type': 'tool_call_runtime_ended', 'tool_call_id': call, 'status': 'completed'},
                {'type': 'tool_call_ended', 'tool_call_id': call, 'status': 'completed'},
            ])
        events.extend({'type': f'code_cell_{phase}', 'runtime_cell_id': 'cell'}
                      for phase in ('initial_response', 'ended'))
        events.append({'type': 'inference_started'})
        self.assertEqual(offers_replay.native_tool_chronology(events, 8, 36), 35)
        runtime_later = events.copy()
        runtime_later[12], runtime_later[13] = runtime_later[13], runtime_later[12]
        self.assertEqual(offers_replay.native_tool_chronology(runtime_later, 8, 36), 35)
        self.assertEqual((events[21]['tool_call_id'], events[22]['tool_call_id']), ('edit', 'immediate'))
        for left, right, issue in ((21, 22, 'native awaited tool chronology'),
                                   (19, 20, 'native tool runtime chronology'),
                                   (9, 10, 'native code cell chronology'),
                                   (33, 35, 'native code cell chronology')):
            with self.subTest(left=left, right=right):
                drifted = events.copy()
                drifted[left], drifted[right] = drifted[right], drifted[left]
                with self.assertRaisesRegex(ValueError, issue):
                    offers_replay.native_tool_chronology(drifted, 8, 36)
        for index, replacement in ((19, {'tool_call_id': 'before'}), (20, {'status': 'failed'}),
                                   (21, {'status': 'failed'})):
            with self.subTest(index=index):
                drifted = events.copy()
                drifted[index] = drifted[index] | replacement
                with self.assertRaisesRegex(ValueError, 'native tool runtime chronology'):
                    offers_replay.native_tool_chronology(drifted, 8, 36)

    def test_native_roster_rejects_reuse_and_out_of_order_capture(self):
        def receipts(group, start):
            return {arm: {'identity_sha256': [f'{group}-{arm}-{index}' for index in range(5)],
                          'started': start + offset * 10, 'ended': start + offset * 10 + 3}
                    for offset, arm in enumerate(offers_replay.NAMES)}

        earlier, fresh = receipts('reference', 1), receipts('validation', 100)
        offers_replay.check_native_freshness(fresh, earlier=earlier, cutoff=90)
        for duplicate in (earlier['shell'], fresh['shell']):
            changed = fresh | {'cli': fresh['cli'] | {'identity_sha256': duplicate['identity_sha256']}}
            with self.assertRaisesRegex(ValueError, 'reused native capture identity'):
                offers_replay.check_native_freshness(changed, earlier=earlier, cutoff=90)
        with self.assertRaisesRegex(ValueError, 'out of order or stale arm capture'):
            offers_replay.check_native_freshness(fresh | {'mcp': fresh['mcp'] | {'started': 102}})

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
            (request, config | {'model_provider_id': 'openai'}, turn, 'provider runtime'),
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
