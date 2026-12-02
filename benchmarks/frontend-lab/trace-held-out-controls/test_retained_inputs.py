"""Authenticated retained inputs for normal qualification replay."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import score_qualification as scorer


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
