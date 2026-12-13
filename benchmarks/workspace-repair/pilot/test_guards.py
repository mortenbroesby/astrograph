"""Portable pilot guard checks. No Codex or provider process is started."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pilot  # Sets the existing benchmark import paths.
import collector
import observation
import plan
import pilot_replay
from compare import digest, fingerprints
from host_capture import write_json


class PilotGuards(unittest.TestCase):
    def test_only_next_slot_can_launch_and_invalid_or_pending_slots_block(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            self.assertEqual(collector.next_arm(path), ('shell', []))
            first = collector.slot_directory(path, 'shell')
            first.mkdir()
            write_json(first / 'reservation.json', {})
            with self.assertRaises((ValueError, FileNotFoundError)):
                collector.next_arm(path)
            write_json(first / 'terminal.json', {'arm': 'shell', 'valid': True})
            self.assertEqual(collector.next_arm(path), ('mcp', ['shell']))
            third = collector.slot_directory(path, 'cli')
            third.mkdir()
            with self.assertRaisesRegex(ValueError, 'reservation order'):
                collector.next_arm(path)
            third.rmdir()
            write_json(path / 'stop.json', {})
            with self.assertRaisesRegex(ValueError, 'pilot stopped'):
                collector.next_arm(path)

    def test_publication_requires_exact_draft_sha_links_and_chronology(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            private = {'version': 1, 'claim': plan.CLAIM, 'order': list(plan.host.ARMS), 'budget': plan.BUDGET,
                       'implementation_sha256': 'implementation', 'preflight_sha256': 'preflight',
                       'grading_pins_sha256': 'grading', 'pins': {}, 'prepared_at_ms': 1000,
                       'slots': {arm: {'preflight': {'source': {}, 'request': {}, 'inventory_sha256': 'inventory'}}
                                 for arm in plan.host.ARMS}}
            write_json(path / 'plan.json', private)
            approval = {'version': 1, 'reviewer': 'independent', 'verdict': 'approved',
                        'plan_sha256': plan.stock.file_digest(path / 'plan.json'),
                        'grading_pins_sha256': 'grading', 'approved_at_ms': 2000}
            write_json(path / 'approval.json', approval)
            freeze = {key: private[key] for key in ('version', 'claim', 'order', 'budget', 'pins',
                      'implementation_sha256', 'preflight_sha256', 'grading_pins_sha256')}
            freeze |= {'plan_sha256': approval['plan_sha256'], 'approval': approval, 'frozen_at_ms': 3000,
                       'approval_sha256': plan.stock.file_digest(path / 'approval.json'),
                       'settings': plan.public_settings(private), 'rubric': plan.PUBLIC_RUBRIC}
            write_json(path / 'freeze.json', freeze)
            commit = 'a' * 40
            draft = {'number': 1, 'draft': True, 'state': 'open', 'created_at': '1970-01-01T00:00:04Z',
                     'head': {'sha': commit, 'repo': {'full_name': 'mortenbroesby/astrograph'}},
                     'base': {'ref': 'main', 'repo': {'full_name': 'mortenbroesby/astrograph'}},
                     'html_url': 'https://github.com/mortenbroesby/astrograph/pull/1',
                     'body': f'Freeze {commit}; relates to #225'}
            for edited, expected in ((None, None), ({'draft': False}, 'draft PR publication receipt'),
                                     ({'body': '#225 but no freeze'}, 'draft PR body links freeze and issue'),
                                     ({'created_at': '1970-01-01T00:00:02Z'}, 'draft publication predates freeze')):
                publication = path / 'publication.json'
                publication.write_text(json.dumps(draft | (edited or {})))
                if expected:
                    with self.assertRaisesRegex(ValueError, expected):
                        plan.verify_publication(path, path / 'freeze.json', publication)
                else:
                    _, proof = plan.verify_publication(path, path / 'freeze.json', publication)
                    self.assertEqual(proof['commit'], commit)

    def test_incomplete_trace_payload_waits_but_complete_drift_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / 'payloads').mkdir()
            trace = directory / 'trace.jsonl'
            trace.write_text('{"payload":')
            self.assertFalse(collector.check_trace_ready(trace, {}, 0))
            events = (
                {'type': 'protocol_event_observed', 'event_type': 'session_configured',
                 'event_payload': {'path': 'payloads/0.json'}},
                {'type': 'protocol_event_observed', 'event_type': 'turn_started',
                 'event_payload': {'path': 'payloads/1.json'}},
                {'type': 'inference_started', 'request_payload': {'path': 'payloads/2.json'}},
            )
            trace.write_text(''.join(json.dumps({'payload': event}) + '\n' for event in events))
            for i in range(2):
                (directory / f'payloads/{i}.json').write_text('{}')
            (directory / 'payloads/2.json').write_text('{"request":')
            with patch.object(collector, 'first_request', side_effect=ValueError('first request parity')) as match:
                self.assertFalse(collector.check_trace_ready(trace, {}, 0))
                match.assert_not_called()
                (directory / 'payloads/2.json').write_text('{}')
                with self.assertRaisesRegex(ValueError, 'first request parity'):
                    collector.check_trace_ready(trace, {}, 0)

    def test_exact_native_request_and_runtime_permissions_do_not_hide_drift(self):
        from tests.test_complete_request_preflight import HOME, shape
        request = shape(0) | {'reasoning': {'effort': 'low'}}
        session = request['prompt_cache_key']
        turn_id = request['client_metadata']['turn_id']
        active = {'type': 'inference_started', 'model': plan.stock.MODEL, 'thread_id': session,
                  'codex_turn_id': turn_id, 'provider_name': 'OpenAI'}
        config = {'model': plan.stock.MODEL, 'thread_id': session, 'session_id': session,
                  'model_provider_id': 'openai', 'permission': 'assigned-only'}
        turn = {'turn_id': turn_id, 'root_turn_id': turn_id, 'model_context_window': 475000}
        expected = {'request': fingerprints(request, 100, 150, HOME),
                    'permissions_sha256': digest({'model': plan.stock.MODEL, 'model_provider_id': 'localtest',
                                                  'permission': 'assigned-only'})}
        slot = {'descriptor': {'home': HOME}, 'preflight': expected}
        config_event = {'type': 'protocol', 'event_type': 'session_configured'}
        turn_event = {'type': 'protocol', 'event_type': 'turn_started'}
        events = [config_event, turn_event, active]
        with patch.object(observation, 'event_payload', side_effect=[request, config, turn]):
            observation.first_request(Path('/unused'), events, slot, 100, 150)
        drifted = deepcopy(request)
        drifted['input'][-1]['content'][0]['text'] += '\nAmbient instruction'
        with patch.object(observation, 'event_payload', return_value=drifted):
            with self.assertRaisesRegex(ValueError, 'live first request parity'):
                observation.first_request(Path('/unused'), events, slot, 100, 150)
        with patch.object(observation, 'event_payload', side_effect=[request, config | {'permission': 'peer-read'}, turn]):
            with self.assertRaisesRegex(ValueError, 'live permission parity'):
                observation.first_request(Path('/unused'), events, slot, 100, 150)
        with patch.object(observation, 'event_payload', side_effect=[request, config, turn | {'model_context_window': 258400}]):
            with self.assertRaisesRegex(ValueError, 'live effective model context'):
                observation.first_request(Path('/unused'), events, slot, 100, 150)

    def test_tool_delivery_preserves_wrapping_and_projection(self):
        native = {'output': 'exact lines', 'exit_code': 0}
        self.assertEqual(observation.exact_delivery(native, [native]), 'exact-native-value')
        self.assertEqual(observation.exact_delivery(native, [{'name': 'before', 'value': native}]),
                         'wrapped-native-value')
        self.assertEqual(observation.exact_delivery(native, ['exact lines']), 'projected-native-text')
        self.assertIsNone(observation.exact_delivery(native, ['different lines']))

    def test_multiline_counterexample_rejects_the_forged_source_grade(self):
        case = pilot_replay.challenge_fixture()
        with self.assertRaisesRegex(ValueError, 'reviewed grade disagrees'):
            pilot_replay.reject_forged_grade(case)


if __name__ == '__main__':
    unittest.main()
