"""Offline regression controls; never launch a provider client."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import qualification_transport as transport
import prepare_roster as roster
import replay_restart


class Corrections(unittest.TestCase):
    def test_current_correction_manifest_matches_sources(self):
        root = Path(__file__).resolve().parent
        recorded = json.loads((root / 'review-corrections.json').read_bytes())['code_sha256']
        expected = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
                    for pattern in ('*.py', 'historical/*.py') for p in root.glob(pattern)}
        self.assertEqual(recorded, expected)

    def test_mixed_success_keeps_verified_prefix(self):
        # Exercise the actual delivery decoder/authenticator on source bytes.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'corpus').mkdir()
            (root / 'corpus/a.ts').write_bytes(b'const x = 1;\n')
            good = dict(path='a.ts', start_byte=0, end_byte=12,
                        start_line=1, end_line=1, excerpt='const x = 1;')
            events = []
            def event(kind, **values):
                events.append(dict(payload=dict(type=kind, **values)))
            def start(cid):
                event('tool_call_started', tool_call_id=cid, model_visible_call_id=cid,
                      invocation_payload=dict(tool_namespace='mcp__astrograph', tool_name='search_code'))
            def end(cid, output):
                item = dict(type='function_call_output', call_id=cid, output=output)
                event('tool_call_ended', tool_call_id=cid, status='completed',
                      result_payload=dict(type='direct_response', response_item=item))
                event('inference_started', request_payload=dict(input=[item]))
            start('one')
            end('one', json.dumps({'hits': [good]}))
            start('two')
            end('two', '{undecodable')
            with patch.object(transport.assess.first_request.guidance, 'requests', return_value=(root/'trace', [], [])), \
                 patch.object(transport.assess.audit, 'rows', return_value=events), \
                 patch.object(transport.assess.audit, 'event_payload', side_effect=lambda t,e,k,n:e[k]):
                outcomes = transport.calls_for_attempt(root, lambda x:x, transport.assess)
            self.assertEqual(len(outcomes[0]['exact_spans']), 1)
            self.assertEqual(outcomes[1]['state'], 'undecodable')
            self.assertEqual(outcomes[1]['exact_spans'], [])
            self.assertIn('error', outcomes[1])

    def test_malformed_tail_keeps_decoded_prefix(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'trace.jsonl'
            path.write_bytes(b'{"payload":{"type":"known"}}\n{bad tail\n{"later":true}\n')
            errors = []
            self.assertEqual(list(transport.bounded_rows(path, errors)),
                             [dict(payload=dict(type='known'))])
            self.assertEqual(len(errors), 1)
            self.assertIn('trace.jsonl:2:', errors[0])

    def test_wrong_adapter_rejected_before_process_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary)/'binary'
            binary.write_bytes(b'wrong adapter')
            with patch.object(replay_restart, 'Stdio', side_effect=AssertionError('must not launch')), \
                 self.assertRaisesRegex(ValueError, 'adapter SHA differs'):
                replay_restart.replay({'pinned_inputs':{'binary':str(binary)}})

    def test_nonexecutable_wrapper_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'wrapper'
            path.write_text('#!/bin/sh\n')
            path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, 'executable'):
                roster.require_executable(path)
            path.chmod(0o700)
            roster.require_executable(path)


if __name__ == '__main__':
    unittest.main()
