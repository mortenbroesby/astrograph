"""Offline regression controls; never launch a provider client."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import qualification_transport as transport
import prepare_roster as roster
import replay_restart
import score_qualification as scorer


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


class RetainedInputs(unittest.TestCase):
    def test_scoring_rejects_changed_retained_artifacts_before_grading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            private = root/'private'
            (private/'blind').mkdir(parents=True)
            files = {'blind/grades.json': b'[{"complete":true}]',
                     'blind/answers.json': b'[{"answer":"answer"}]',
                     'blind-key.json': b'[{"slot":1}]',
                     'slot/traces/trace.jsonl': b'{"seq":1}\n'}
            archive = root/'capture.tar.gz'
            with tarfile.open(archive, 'w:gz') as tar:
                for name, raw in files.items():
                    path = private/name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(raw)
                    tar.add(path, arcname=name)
            published = {'private_archive': {'sha256': scorer.trial.sha(archive),
                         'files': len(files), 'bytes': archive.stat().st_size},
                         'blind_grades_sha256': sha256(files['blind/grades.json']).hexdigest(),
                         'shuffled_packets_sha256': sha256(files['blind/answers.json']).hexdigest()}
            with patch.object(scorer, 'published_receipts', return_value=published):
                scorer.verify_retained(private, archive)
                for name, replacement, message in (
                    ('blind/grades.json', b'[{"complete":false}]', 'Blind grades'),
                    ('blind/answers.json', b'[{"answer":"changed"}]', 'Shuffled packets'),
                    ('slot/traces/trace.jsonl', b'{"seq":2}\n', 'Archive member'),
                    ('blind-key.json', b'[{"slot":7}]', 'Archive member'),
                ):
                    with self.subTest(name=name):
                        (private/name).write_bytes(replacement)
                        with self.assertRaisesRegex(ValueError, message):
                            scorer.score(private, [], None, archive=archive)
                        (private/name).write_bytes(files[name])
                extra = private/'slot/traces/extra/trace.jsonl'
                extra.parent.mkdir()
                extra.write_text('{"seq":2}')
                with self.assertRaisesRegex(ValueError, 'Unarchived capture input'):
                    scorer.score(private, [], None, archive=archive)
                extra.unlink()
                # A gzip timestamp edit preserves length and all tar member bytes.
                raw = bytearray(archive.read_bytes())
                raw[4] ^= 1
                archive.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, 'Private archive'):
                    scorer.score(private, [], None, archive=archive)

    def test_prepublication_and_missing_published_receipt_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            here = root/'benchmarks/frontend-lab/trial'
            here.mkdir(parents=True)
            receipt = here/'receipts.json'
            with patch.object(scorer, 'HERE', here):
                with self.assertRaisesRegex(ValueError, 'Published receipts'):
                    scorer.verify_retained(root, None)
                with self.assertRaisesRegex(ValueError, 'Prepublication'):
                    scorer.published_receipts(True)
                receipt.write_text('{"published": true}')
                self.assertEqual(scorer.published_receipts(), {'published': True})
                receipt.unlink()

            def git(*args):
                subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)
            git('init', '-q')
            (here/'prospective-freeze.json').write_bytes(scorer.FREEZE.read_bytes())
            git('add', '.')
            git('-c', 'user.name=Trial', '-c', 'user.email=trial@example.test',
                'commit', '-qm', 'prospective freeze')
            with patch.object(scorer, 'HERE', here):
                with self.assertRaisesRegex(ValueError, 'Published receipts'):
                    scorer.verify_retained(root, None)
                self.assertIsNone(scorer.published_receipts(True))
                receipt.write_text(json.dumps({'published': True}))
                git('add', '.')
                git('-c', 'user.name=Trial', '-c', 'user.email=trial@example.test',
                    'commit', '-qm', 'publish')
                self.assertEqual(scorer.published_receipts(), {'published': True})
                with self.assertRaisesRegex(ValueError, 'Prepublication'):
                    scorer.published_receipts(True)
                receipt.unlink()
                with self.assertRaisesRegex(ValueError, 'Published receipts'):
                    scorer.verify_retained(root, None)
                receipt.write_text('{}')
                with self.assertRaisesRegex(ValueError, 'Published receipts'):
                    scorer.verify_retained(root, None)


if __name__ == '__main__':
    unittest.main()
