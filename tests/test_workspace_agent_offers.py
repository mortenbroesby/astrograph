from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tests.test_complete_request_preflight import HOME, compare, fingerprint, shape

BENCHMARKS = Path(__file__).resolve().parents[1] / 'benchmarks'
MODULE_PATHS = ('workspace-repair/agent-offers', 'complete-request-preflight', 'workspace-repair',
                'frontend-lab/grounded-trace-pairs')
with patch.object(sys, 'path', [*(str(BENCHMARKS / name) for name in MODULE_PATHS), *sys.path]):
    import controls
    import offers_replay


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
